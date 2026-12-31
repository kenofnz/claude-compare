"""Render the way of working from the test results and the policy.

  python3 build_prompt.py [--out dist]

Inputs:
  runs/                                   test results (read-only)
  prompt/policy.json                      hand-edited settings: folder names, limits, session
                                          rows that are choices rather than measurements
  prompt/way-of-working.template.md       the wording of the instructions
  prompt/playbook.template.md             the wording of the playbook
Outputs, under dist/:
  CLAUDE.md          the instruction block the installer puts in ~/.claude/CLAUDE.md
  PLAYBOOK.md        session settings, starting text for special sessions, and the evidence
  agents/*.md        subagent definitions (only those the results justify)
  tools/             the media helper, the state hook and the script that registers it
  system-prompt.md   the same instructions as plain text, for a custom harness
  sessions.json      the session settings as data, for code that picks models itself
"""
import argparse
import glob
import json
import shutil
import statistics
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
BEGIN = "<!-- BEGIN claude-compare way of working (generated; do not edit by hand) -->"
END = "<!-- END claude-compare way of working -->"


def nice(model):
    fam, *ver = model.replace("claude-", "").split("-")
    return f"{fam.capitalize()} {'.'.join(ver)}"


def load_results():
    """Pool every run: (category, model, effort) -> list of result dicts."""
    pool = {}
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        d = json.loads(Path(f).read_text())
        for key, rs in d.get("tasks", {}).items():
            cat, _, model = key.split("/")
            if cat.endswith("_ffmpeg"):
                continue      # raw ffmpeg runs were blocked by command approval; not valid
            pool.setdefault((cat, model, d.get("effort")), []).extend(rs)
    return pool


def score(rs):
    k = sum(r["k"] if "k" in r else bool(r.get("passed")) for r in rs)
    n = sum(r.get("n", 1) for r in rs)
    return k, n, sum(r.get("cost_usd", 0) for r in rs) / max(len(rs), 1)


def cheapest(pool, cats, min_rate=0.95, effort="low"):
    """Cheapest model that clears min_rate on every listed category at the given effort."""
    best = None
    for m in {m for (c, m, e) in pool if c in cats and e == effort}:
        if not m.startswith("claude-"):
            continue
        k = n = 0
        cost = 0.0
        for c in cats:
            rs = pool.get((c, m, effort))
            if not rs:
                break
            kk, nn, cc = score(rs)
            k, n, cost = k + kk, n + nn, cost + cc
        else:
            if n and k / n >= min_rate and (best is None or cost < best[3]):
                best = (m, k, n, cost)
    return best


def latest(pattern):
    files = sorted(glob.glob(str(HERE / "runs" / pattern)))
    return json.loads(Path(files[-1]).read_text()) if files else None


def long_sessions():
    """Every finished long-build session from every context run; sessions that were stopped
    or cut short (a stage with an error or no cost) are left out."""
    d = []
    for f in sorted((HERE / "runs").glob("*-context/context.json")):
        d += [r for r in json.loads(f.read_text())
              if not r.get("stopped")
              and not any(s.get("error") or not (s.get("cost") or s.get("session_total"))
                          for s in r.get("stages", []))]
    return d


def evidence(pool):
    """Short evidence lines computed from saved results; a missing test is simply skipped."""
    out = []
    eng = cheapest(pool, ["coding_hard", "integration", "sql_engine"])
    if eng:
        out.append(("Engineering", f"{nice(eng[0])} at low effort passed {eng[1]} of {eng[2]} hidden "
                    "checks across hard coding and the two complex builds, at the lowest cost of any "
                    "model that cleared 95%."))
    d = long_sessions()
    groups = sorted({(r["model"], r.get("effort", "low"), bool(r.get("setup"))) for r in d})
    for model, effort, setup in groups:
        g = [r for r in d if (r["model"], r.get("effort", "low"), bool(r.get("setup"))) == (model, effort, setup)]
        parts = []
        for w in sorted({r["window"] for r in g}):
            v = [r["cost"] for r in g if r["window"] == w]
            parts.append((f"${min(v):.2f} to ${max(v):.2f}" if len(v) > 1 else f"${v[0]:.2f}") + f" at {w // 1000}k")
        good = all(r["final_k"] == r["final_n"] for r in g)
        passed = sum(r["final_k"] == r["final_n"] for r in g)
        out.append(("Long sessions", f"{nice(model)} at {effort} effort"
                    f"{' with these instructions' if setup else ''}, seven-stage build in one "
                    f"continuing session, {'every run passing' if good else f'{passed} of {len(g)} runs passing'}: "
                    + "; ".join(parts) + "."))
    d = latest("*-retry/retry.json")
    if d:
        first = [x for x in d if x["retries"]]
        ok = sum(x["retries"][0]["k"] == x["n"] for x in first)
        out.append(("Retries", f"One retry with the failing checks quoted recovered {ok} of "
                    f"{len(first)} failed builds; further retries recovered none."))
    d = latest("*-review/review.json")
    if d:
        w = [x for x in d if not x["broken"] and x["verdict"]]
        out.append(("Reviews", f"Read-through reviewers rejected {sum(x['verdict'] == 'FAIL' for x in w)} "
                    f"of {len(w)} working builds, so a review is not used as a gate."))
    d = latest("*-mixed/mixed.json")
    if d:
        for model in sorted({r["model"] for r in d}):
            parts = []
            for mode in ("measure", "look", "delegate"):
                v = [r["cost"] for r in d if r["model"] == model and r["mode"] == mode]
                if v:
                    parts.append(f"{mode} ${min(v):.2f} to ${max(v):.2f}")
            good = all(r["final_k"] == r["final_n"] for r in d if r["model"] == model)
            out.append(("3D sessions", f"{nice(model)}, five-stage rig session"
                        f"{', every check passing' if good else ''}: " + "; ".join(parts) + "."))
    cats = ["media_tool", "keyframe_tool"]
    for m in sorted({m for (c, m, e) in pool if c in cats}):
        rows = [pool.get((c, m, "low")) for c in cats]
        if not all(rows):
            continue
        k, n = sum(score(r)[0] for r in rows), sum(score(r)[1] for r in rows)
        cost = statistics.mean(score(r)[2] for r in rows)
        eye = [pool.get((c.replace("_tool", "_hi"), m, "low")) for c in cats]
        extra = ""
        if all(eye):
            ek, en = sum(score(r)[0] for r in eye), sum(score(r)[1] for r in eye)
            ec = statistics.mean(score(r)[2] for r in eye)
            extra = f" By eye on full-size frames: {ek} of {en} at ${ec:.4f}."
        out.append(("Media", f"{nice(m)} with the media helper: {k} of {n} at ${cost:.4f} a task." + extra))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    args = ap.parse_args()
    policy = json.loads((HERE / "prompt" / "policy.json").read_text())
    pool = load_results()
    out = HERE / args.out
    for sub in ("agents", "tools"):
        if (out / sub).exists():
            shutil.rmtree(out / sub)
        (out / sub).mkdir(parents=True)

    # Session settings: measured rows where the tests decide, policy rows where they cannot.
    eng = cheapest(pool, ["coding_hard", "integration", "sql_engine"])
    media = cheapest(pool, ["media_tool", "keyframe_tool"])
    work = eng[0] if eng else policy["fallback_model"]
    window = policy["window"].get(work, "default")
    same = (not media) or media[0] == work
    sessions = [
        {"session": "Orchestrator", "model": work, "effort": "low", "window": window, "basis": "measured"},
        {"session": "Region session: well-defined engineering, 3D, media, or any mix" if same
         else "Region session: well-defined engineering and 3D",
         "model": work, "effort": "low", "window": window, "basis": "measured"}]
    # Kinds of work where the harder tests found that the cheapest setting is not enough.
    # Each row is added only when the measured choice differs from the ordinary region setting.
    import routing_validation as rv
    rows = rv.load()
    for kind, name in (("design-change", "Region session: a design change across many modules"),
                       ("vague-request", "Region session: working from a vague request")):
        cfg = rv.choose({c: v for c, v in rv.table([r for r in rows if r[0] == kind]).items() if c[2]})
        if cfg and ("claude-" + cfg[0], cfg[1]) != (work, "low"):
            sessions.append({"session": name, "model": "claude-" + cfg[0], "effort": cfg[1],
                             "window": policy["window"].get("claude-" + cfg[0], "default"), "basis": "measured"})
    risky, _ = rv.safest([r for r in rows if r[2][2] == "v2"])
    model, effort = ("claude-" + risky[0], risky[1]) if risky else ("claude-opus-5-5", "low")
    sessions.append({"session": "Region session: a request to change how a live system behaves that does not say "
                                "what should happen to its existing data",
                     "model": model, "effort": effort, "window": policy["window"].get(model, "default"),
                     "basis": "measured" if risky else "provisional"})
    if not same:
        sessions.append({"session": "Media", "model": media[0], "effort": "low",
                         "window": policy["window"].get(media[0], "default"), "basis": "measured"})
    sessions += [{**row, "basis": row.get("basis", "provisional")} for row in policy["pinned_sessions"]]

    def win(w):
        return f"{w // 1000}k" if isinstance(w, int) else w

    table = ("| Session | Model | Effort | Auto-compact window |\n|---|---|---|---|\n"
             + "\n".join(f"| {s['session']} | {s.get('label') or nice(s['model'])} | {s['effort']} | "
                         f"{win(s['window'])} |" for s in sessions))
    text = (HERE / "prompt" / "way-of-working.template.md").read_text()
    for k, v in {"DATE": date.today().isoformat(), "SESSION_TABLE": table,
                 "MEDIAKIT": "python3 ~/.claude/tools/mediakit.py",
                 "STATE_DIR": policy["state_dir"], "STATE_MAX_LINES": str(policy["state_max_lines"]),
                 "DELEGATION_RULE": policy["delegation_rule"]}.items():
        text = text.replace("{{" + k + "}}", v)
    assert "{{" not in text, "unfilled placeholder in the instructions"
    (out / "system-prompt.md").write_text(text)
    (out / "CLAUDE.md").write_text(BEGIN + "\n" + text.rstrip() + "\n" + END + "\n")

    b = policy["builder"]
    (out / "agents" / "builder.md").write_text(
        "---\nname: builder\ndescription: " + b["description"] + f"\nmodel: {work}\neffort: low\n"
        "tools: Read, Write, Edit, Glob, Grep, Bash\n---\n\n" + b["prompt"] + "\n")
    for tool in ("mediakit.py", "state_hook.py", "register_hook.py"):
        shutil.copy(HERE / "tools" / tool, out / "tools" / tool)
    (out / "sessions.json").write_text(json.dumps(sessions, indent=2))
    # For the test harness: lets compare_models.py run this setup as a contestant.
    (out / "routed.json").write_text(json.dumps({"main_model": work, "main_effort": "low"}))
    (out / "agents.json").write_text(json.dumps({"builder": {
        "description": b["description"], "prompt": b["prompt"], "model": work, "effort": "low",
        "tools": ["Read", "Write", "Edit", "Glob", "Grep", "Bash"]}}, indent=2))

    def start(s):
        w = f" --autocompact {s['window']}" if isinstance(s["window"], int) else ""
        return (f"| {s['session']} | `claude --model {s['model']} --effort {s['effort']}{w}` | "
                f"{s['basis']} |")

    ev = evidence(pool)
    playbook = (HERE / "prompt" / "playbook.template.md").read_text()
    for k, v in {"DATE": date.today().isoformat(),
                 "START_TABLE": "| Session | Start it with | Basis |\n|---|---|---|\n"
                                + "\n".join(start(s) for s in sessions),
                 "ROLEPLAY_RULES": policy["roleplay_starting_text"].strip(),
                 "EVIDENCE": "\n".join(f"- **{p}:** {t}" for p, t in ev),
                 "STATE_DIR": policy["state_dir"]}.items():
        playbook = playbook.replace("{{" + k + "}}", v)
    assert "{{" not in playbook, "unfilled placeholder in the playbook"
    (out / "PLAYBOOK.md").write_text(playbook)
    print(f"Rendered into {out}: instructions {len(text.split())} words, {len(sessions)} session "
          f"rows, {len(ev)} evidence lines")


if __name__ == "__main__":
    main()
