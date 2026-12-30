"""Workflow tests: compare whole ways of working on the same tasks.

  python3 strategies.py --cheap claude-haiku-5-5 --strong claude-opus-5-5 \
      --reviewer claude-sonnet-5-5 [--runs 3] [--only code fiction]

Each strategy is run end to end and scored by the same hidden tests or judge panel as the
model tests. The measure is total usage over every call the strategy made (builds, checks,
retries, escalation, reviews) to reach its final result.

Code strategies (tasks: integration, sql_engine; sandboxed shell):
  strong-only       one build session on the strong model
  cheap-only        one build session on the cheap model
  cheap-escalate    cheap model builds; acceptance checks run; one retry on the cheap model
                    with the failures named; then the strong model fixes what is left
  design-first      strong model writes the design only; cheap model builds from it; then
                    the same check, retry and escalation as cheap-escalate

The workflow only ever sees the acceptance checks (every second hidden check). The final
score uses all hidden checks.

Fiction strategies (tasks: story_writing, roleplay):
  strong-only       one draft on the strong model
  cheap-only        one draft on the cheap model
  cheap-review      cheap draft; reviewer scores it against the quality bar; one revision
                    with the reviewer's notes; then the strong model writes it if still short

Results are saved like a model run, with the strategy name in place of the model, so
summarize.py, rejudge.py and prose_metrics.py work on them unchanged (effort = "workflow").
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import compare_models as c
import rejudge

HERE = Path(__file__).resolve().parent
CODE_TASKS = [("integration", "orchestrator"), ("sql_engine", "minisql")]
FICTION_TASKS = [("story_writing", "baker"), ("story_writing", "continuation"),
                 ("roleplay", "captain"), ("roleplay", "archivist")]
BAR = {"accuracy": 8, "score": 8, "engagement": 8, "variety": 7, "creativity": 7}
SUM = ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd", "seconds", "turns")


def add(total, r, step):
    for k in SUM:
        total[k] = total.get(k, 0) + (r.get(k) or 0)
    total["steps"].append({"step": step, "stop": r.get("stop_reason"),
                           "output_tokens": r.get("output_tokens"),
                           "cost_usd": r.get("cost_usd"), "error": r.get("error")})
    total["raw"].append(r.get("raw"))


def new_total():
    return {"steps": [], "raw": [], "authors": []}


# ------------------------------------------------------------------------------ code

def checks(d, t, visible):
    """Run the task's checks in the build folder. Returns (passed, total, failure lines)."""
    c._write_fixture(d, t)
    bad = False
    if t.get("forbid_source") and (Path(d) / t["forbid_in"]).is_dir():
        bad = any(re.search(t["forbid_source"], f.read_text(errors="ignore"))
                  for f in (Path(d) / t["forbid_in"]).rglob("*.py"))
    (Path(d) / "_hidden_tests.py").write_text(t["hidden_tests"])
    env = dict(os.environ, **({"VISIBLE": "1"} if visible else {}))
    env.pop("PYTHONPATH", None)
    try:
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], capture_output=True,
                           text=True, timeout=600, cwd=d, env=env)
    except subprocess.TimeoutExpired:
        return 0, 0, ["checks timed out"]
    finally:
        (Path(d) / "_hidden_tests.py").unlink(missing_ok=True)
    m = re.search(r"PASSED (\d+)/(\d+)", p.stdout)
    fails = [x[5:] for x in p.stdout.splitlines() if x.startswith("FAIL ")]
    if not m:
        return 0, 0, ["checks crashed: " + (p.stderr.strip().splitlines() or ["?"])[-1]]
    k, n = int(m.group(1)), int(m.group(2))
    if bad:
        return 0, n, ["the package uses a forbidden module"]
    return k, n, fails


def session(model, effort, prompt, d, t):
    return c.call(model, prompt, effort, d, tools=c.SHELL_TOOLS, settings=c.SANDBOX_SETTINGS,
                  timeout=t.get("timeout", 2400))


def fix_prompt(t, fails):
    return (t["prompt"] + "\n\n---\nThe project for this brief already exists in the current "
            "directory, written by another engineer. It fails these acceptance checks:\n"
            + "\n".join("- " + f for f in fails[:25])
            + "\n\nRead the existing code, find the causes, and fix them. Keep what works. "
              "Run your own tests before you finish. Reply with a short summary of the fixes.")


def run_code(strategy, t, a):
    d = tempfile.mkdtemp(prefix="wf-")
    c._write_fixture(d, t)
    total = new_total()
    rung = None

    def build(model, effort, prompt, step):
        nonlocal rung
        r = session(model, effort, prompt, d, t)
        add(total, r, step)
        total["authors"].append(model)
        rung = step
        return r["stop_reason"] != "error"

    if strategy == "strong-only":
        build(a.strong, a.strong_effort, t["prompt"], "strong build")
    elif strategy == "cheap-only":
        build(a.cheap, a.cheap_effort, t["prompt"], "cheap build")
    else:
        prompt = t["prompt"]
        if strategy == "design-first":
            design = (t["prompt"] + "\n\n---\nFor now do only the first deliverable: write "
                      "DESIGN.md (at most 400 words) and nothing else. Do not write code. "
                      "Another engineer will build from your design.")
            build(a.strong, a.strong_effort, design, "strong design")
            prompt = (t["prompt"] + "\n\n---\nDESIGN.md has already been written by the lead "
                      "engineer and is in the current directory. Read it, then build exactly "
                      "to it and to the brief above.")
        build(a.cheap, a.cheap_effort, prompt, "cheap build")
        k, n, fails = checks(d, t, visible=True)
        total["steps"].append({"step": "acceptance checks", "result": f"{k}/{n}"})
        if not n or k < n:
            build(a.cheap, a.cheap_effort, fix_prompt(t, fails), "cheap retry")
            k, n, fails = checks(d, t, visible=True)
            total["steps"].append({"step": "acceptance checks", "result": f"{k}/{n}"})
        if not n or k < n:
            build(a.strong, a.strong_effort, fix_prompt(t, fails), "strong fix")
            k, n, fails = checks(d, t, visible=True)
            total["steps"].append({"step": "acceptance checks", "result": f"{k}/{n}"})

    k, n, fails = checks(d, t, visible=False)
    files = sorted(str(p.relative_to(d)) for p in Path(d).rglob("*.py")
                   if str(p.relative_to(d)) not in set(t.get("fixture") or {}))
    total.update(k=k, n=n, passed=bool(n) and k == n, final_rung=rung, build_dir=d,
                 note=f"PASSED {k}/{n}" + (" | " + "; ".join(fails) if fails else ""),
                 stop_reason="success" if n else "error",
                 text="Files: " + ", ".join(files), served_by=[], session_id=None)
    if not n:
        total["error"] = "; ".join(fails)[:300]
    return total


# --------------------------------------------------------------------------- fiction

def review(model, t, cat, text, workdir, total):
    """A reviewer scores the draft against the quality bar. Returns (clears bar, notes)."""
    template = rejudge.with_prose_dims(t.get("judge_prompt", c.JUDGE_PROMPT))
    v = c.call(model, template.format(task=t["prompt"], response=text,
                                      words=len(text.split())), "medium", workdir)
    add(total, v, "review")
    scores = {}
    for key, name in (("accuracy", "ACCURACY"), ("score", "SCORE"), ("variety", "VARIETY"),
                      ("creativity", "CREATIVITY"), ("engagement", "ENGAGEMENT")):
        m = re.search(name + r":\s*(\d+)", v["text"])
        scores[key] = int(m.group(1)) if m else 0
    total["steps"][-1]["scores"] = scores
    return all(scores[k] >= bar for k, bar in BAR.items()), v["text"]


# Draft, edit and revise loops. Each entry: (name, writer, writer effort, editor, editor
# effort, maximum revisions). The editor is never a panel judge, so the loop cannot simply
# learn one judge's taste. A piece stops being revised as soon as the editor passes it; the
# version the editor scored highest is the one kept.
FICTION_LOOPS = [
    ("loop:haiku-5-5+haiku-5-5", "claude-haiku-5-5", "high", "claude-haiku-5-5", "low", 2),
    ("loop:haiku-5-5+fable-5-2", "claude-haiku-5-5", "high", "claude-fable-5-2", "low", 2),
    ("loop:opus-5-5+fable-5-2", "claude-opus-5-5", "low", "claude-fable-5-2", "low", 2),
    ("loop:fable-5-2+fable-5-2", "claude-fable-5-2", "high", "claude-fable-5-2", "low", 2),
]


def run_fiction_loop(cfg, cat, t, workdir):
    name, writer, w_effort, editor, e_effort, max_rev = cfg
    total = new_total()
    total["authors"] = [writer]
    versions = []

    def write(prompt, step):
        r = c.call(writer, prompt, w_effort, workdir)
        add(total, r, step)
        return r["text"]

    def edit(text):
        template = rejudge.with_prose_dims(t.get("judge_prompt", c.JUDGE_PROMPT))
        v = c.call(editor, template.format(task=t["prompt"], response=text,
                                           words=len(text.split())), e_effort, workdir)
        add(total, v, "edit")
        scores = {}
        for key, tag in (("accuracy", "ACCURACY"), ("score", "SCORE"), ("variety", "VARIETY"),
                         ("creativity", "CREATIVITY"), ("engagement", "ENGAGEMENT")):
            m = re.search(tag + r":\s*(\d+)", v["text"])
            scores[key] = int(m.group(1)) if m else 0
        total["steps"][-1]["scores"] = scores
        return all(scores[k] >= bar for k, bar in BAR.items()), v["text"], scores

    text = write(t["prompt"], "draft")
    for rev in range(max_rev + 1):
        if not text:
            break
        ok, notes, scores = edit(text)
        versions.append((sum(scores.values()), len(versions), text, scores))
        if ok or rev == max_rev:
            break
        text = write(
            t["prompt"] + "\n\n---\nHere is your previous version and an editor's notes on "
            "it. Write a new version that fixes every problem the editor names while still "
            "meeting the brief. Do not just patch the quoted lines: rework whatever causes "
            "the problem. Output only the new version.\n\n<previous_version>\n" + text
            + "\n</previous_version>\n\n<editor_notes>\n" + notes + "\n</editor_notes>",
            f"revision {rev + 1}")
    if versions:
        best = max(versions)
        text = best[2]
        total["editor_scores"] = [v[3] for v in versions]
        total["kept_version"] = best[1] + 1
    total.update(text=text or "", stop_reason="success" if text else "error", served_by=[],
                 session_id=None, final_rung=f"version {total.get('kept_version', 1)} of "
                                             f"{len(versions)}")
    if not text:
        total["error"] = "no text produced"
    return total


# ------------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cheap")
    ap.add_argument("--strong")
    ap.add_argument("--cheap-effort", default="low")
    ap.add_argument("--strong-effort", default="low")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", nargs="+", choices=["code", "fiction"], default=["code", "fiction"])
    a = ap.parse_args()
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-workflow")
    (outdir / "outputs").mkdir(parents=True)
    (outdir / "raw").mkdir()
    workdir = tempfile.mkdtemp(prefix="wf-text-")

    jobs = []
    if "code" in a.only:
        for cat, name in CODE_TASKS:
            for s in ("strong-only", "cheap-only", "cheap-escalate", "design-first"):
                jobs += [(cat, name, s, i) for i in range(a.runs)]
    if "code" in a.only and not (a.cheap and a.strong):
        ap.error("code strategies need --cheap and --strong")
    loops = {cfg[0]: cfg for cfg in FICTION_LOOPS}
    if "fiction" in a.only:
        for cat, name in FICTION_TASKS:
            for s in loops:
                jobs += [(cat, name, s, i) for i in range(a.runs)]
    print(f"Running {len(jobs)} workflow runs with {a.workers} workers...", flush=True)

    def run(job):
        cat, name, s, i = job
        t = c.TASKS[cat][name]
        r = (run_code(s, t, a) if "hidden_tests" in t
             else run_fiction_loop(loops[s], cat, t, workdir))
        tag = f"{cat}-{name}-{s}-run{i + 1}"
        (outdir / "raw" / f"{tag}.json").write_text(json.dumps(r.pop("raw"), indent=2))
        (outdir / "outputs" / f"{tag}.md").write_text(r["text"])
        return job, r

    tasks, done = {}, 0
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(run, j) for j in jobs]):
            (cat, name, s, i), r = f.result()
            tasks.setdefault(f"{cat}/{name}/{s}", []).append(r)
            done += 1
            print(f"  [{done}/{len(jobs)}] {cat}/{name} {s}: cost=${r['cost_usd']:.3f} "
                  f"out={r['output_tokens']} rung={r.get('final_rung')} {r.get('note', '')[:60]}",
                  flush=True)
            strategies = sorted({k.split("/")[2] for k in tasks})
            (outdir / "results.json").write_text(json.dumps(
                {"effort": "workflow", "runs": a.runs, "judge": None, "models": strategies,
                 "config": vars(a), "tasks": tasks}, indent=2))
    print(f"\nSaved under {outdir}. Next: python3 rejudge.py, then python3 summarize.py")


if __name__ == "__main__":
    main()
