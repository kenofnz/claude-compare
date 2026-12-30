"""Score every judged response with a panel of judges (no model calls to contestants).

  python3 rejudge.py [--workers 8]

For each finished run in runs/*/results.json, every writing, roleplay, fiction and
architecture response is scored blind by each panel judge that has not scored it yet.
Scores are stored per judge. summarize.py then ignores a judge's score of its own work,
so no model's result depends on its own opinion of itself.
"""
import argparse
import json
import re
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import compare_models as c

PANEL = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-opus-5"]
RUNS = Path(__file__).resolve().parent / "runs"
PROSE_CATS = {"story_writing", "roleplay", "long_fiction", "long_context_writing",
              "roleplay_session", "story_guided"}
TAIL = "End with exactly these lines:\nACCURACY: <1-10>\nSCORE: <1-10>"
PROSE_DIMS = """Also score three things separately, each from 1 to 10, and be harsh:
VARIETY: is the prose varied? Mark down repeated words, phrases, images or sentence openings, monotonous sentence length and rhythm, and paragraphs built to the same pattern.
CREATIVITY: is it original and specific? Mark down stock characters and names, predictable turns, generic description, and phrasing any model would produce.
ENGAGEMENT: would a reader want to keep going? Mark down flat stakes, padding, summary in place of scene, and prose that is competent but boring.
Quote the worst repeated or generic phrases you find.
"""


def with_prose_dims(template):
    assert TAIL in template
    return template.replace(TAIL, PROSE_DIMS + TAIL
                            + "\nVARIETY: <1-10>\nCREATIVITY: <1-10>\nENGAGEMENT: <1-10>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    c._load_long_context()
    workdir = tempfile.mkdtemp(prefix="rejudge-")
    files = {f: json.loads(f.read_text()) for f in sorted(RUNS.glob("*/results.json"))}
    jobs = []
    for f, d in files.items():
        for key, rs in d.get("tasks", {}).items():
            cat, name, _ = key.split("/")
            t = c.TASKS.get(cat, {}).get(name)
            if t and t.get("design_rubric"):
                # Complex builds: the panel scores the DESIGN.md written before coding.
                for r in rs:
                    if r.get("design_text"):
                        dj = r.setdefault("design_judges", {})
                        for j in PANEL:
                            if (dj.get(j) or {}).get("score") is None:
                                jobs.append((f, cat, name, r, j, "design"))
                continue
            if cat not in c.JUDGED or not t:
                continue
            for r in rs:
                js = r.setdefault("judges", {})
                old = r.get("judge")
                if old and d.get("judge") and d["judge"] not in js:
                    js[d["judge"]] = old  # the score recorded during the original run
                if not r.get("text") or r.get("stop_reason") == "error":
                    continue
                for j in PANEL:
                    if (js.get(j) or {}).get("score") is None:
                        jobs.append((f, cat, name, r, j, "response"))
    print(f"{len(jobs)} judgments to make with {args.workers} workers", flush=True)
    lock = threading.Lock()

    def judge(job):
        f, cat, name, r, j, kind = job
        t = c.TASKS[cat][name]
        if kind == "design":
            from senior_tasks import ARCH_JUDGE
            text, store = r["design_text"], "design_judges"
            prompt = ARCH_JUDGE.format(task=t["prompt"] + t["design_rubric"], response=text,
                                       words=len(text.split()))
        else:
            text, store = r["text"], "judges"
            task = t.get("judge_task") or (t["prompt"] + "\n".join(t.get("steps", []))
                                           + t.get("rubric", ""))
            template = t.get("judge_prompt", c.JUDGE_PROMPT)
            if cat in PROSE_CATS:
                template = with_prose_dims(template)
            prompt = template.format(
                task=task, response=text, words=len(text.split()))
        v = c.call(j, prompt, "medium", workdir)
        a = re.search(r"ACCURACY:\s*(\d+)", v["text"])
        s = re.search(r"SCORE:\s*(\d+)", v["text"])
        with lock:
            r[store][j] = {"verdict": v["text"], "session_id": v["session_id"],
                              "accuracy": int(a.group(1)) if a else None,
                              "score": int(s.group(1)) if s else None,
                              **{k.lower(): int(x.group(1)) for k in
                                 ("VARIETY", "CREATIVITY", "ENGAGEMENT")
                                 if (x := re.search(k + r":\s*(\d+)", v["text"]))},
                              "error": v.get("error")}
        return f

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for fut in as_completed([pool.submit(judge, j) for j in jobs]):
            f = fut.result()
            done += 1
            if done % 25 == 0 or done == len(jobs):
                with lock:
                    for g, d in files.items():
                        g.write_text(json.dumps(d, indent=2))
                print(f"  [{done}/{len(jobs)}] saved", flush=True)
    for g, d in files.items():
        g.write_text(json.dumps(d, indent=2))
    print("REJUDGE DONE")


if __name__ == "__main__":
    main()
