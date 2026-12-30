"""Adversarial review test: can a reviewer tell a broken build from a working one by reading it?

  python3 review_detect.py [--workers 8]

Uses complex builds already in runs/ whose true state is known from the hidden tests: every
build that failed some checks, and an equal number that passed all of them. Each reviewer
model reads the brief and the code (never the hidden tests), tries to break it, and gives a
verdict. Scored against the truth:
  caught        share of broken builds the reviewer rejected
  false alarms  share of working builds the reviewer wrongly rejected

Output: runs/<timestamp>-review/review.json and a table per reviewer.
"""
import argparse
import json
import random
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import compare_models as c

HERE = Path(__file__).resolve().parent
REVIEWERS = [("claude-haiku-5-5", "low"), ("claude-sonnet-5-5", "low"),
             ("claude-opus-5-5", "low"), ("claude-fable-5-2", "low")]
PROMPT = """You are an adversarial code reviewer. Your job is to find out whether this implementation is correct against its brief, by trying to break it. You cannot run it.

<brief>
{brief}
</brief>

<implementation>
{code}
</implementation>

Trace the code against the brief's requirements and its edge cases. For each defect you find, give the exact input or scenario that triggers it, what the code does, and what the brief requires. Report only defects you can demonstrate from the code; do not list style points or speculation.

End with exactly one of these lines:
VERDICT: PASS   (you found no defect that would make it behave incorrectly)
VERDICT: FAIL   (you found at least one demonstrable defect)"""


def read_code(build_dir, t):
    skip = set(t.get("fixture") or {})
    parts = []
    for p in sorted(Path(build_dir).rglob("*.py")):
        rel = str(p.relative_to(build_dir))
        if rel in skip or rel.startswith("_") or "test" in rel.lower():
            continue
        parts.append(f"# ===== {rel} =====\n{p.read_text(errors='ignore')}")
    return "\n\n".join(parts)[:120000]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    broken, working = [], []
    for f in sorted((HERE / "runs").glob("*/results.json")):
        d = json.loads(f.read_text())
        if d.get("effort") not in ("low", "medium", "high"):
            continue
        for key, rs in d.get("tasks", {}).items():
            cat, name, model = key.split("/")
            t = c.TASKS.get(cat, {}).get(name)
            if not t or not t.get("partial"):
                continue
            for r in rs:
                if r.get("n") and Path(r.get("build_dir", "/nope")).is_dir():
                    case = {"cat": cat, "name": name, "author": model, "effort": d["effort"],
                            "k": r["k"], "n": r["n"], "dir": r["build_dir"],
                            "broken": r["k"] < r["n"]}
                    (broken if case["broken"] else working).append(case)
    random.Random(7).shuffle(working)
    # balance working builds across the two tasks, same count as broken
    picked = []
    for cat in ("integration", "sql_engine"):
        want = sum(x["cat"] == cat for x in broken) or 2
        picked += [x for x in working if x["cat"] == cat][:want]
    cases = broken + picked
    print(f"{len(broken)} broken and {len(picked)} working builds x {len(REVIEWERS)} reviewers",
          flush=True)
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-review")
    outdir.mkdir(parents=True)
    workdir = tempfile.mkdtemp(prefix="review-")

    def run(job):
        case, (model, effort) = job
        t = c.TASKS[case["cat"]][case["name"]]
        brief = t["prompt"].split("\n\nYou can run code here")[0]
        r = c.call(model, PROMPT.format(brief=brief, code=read_code(case["dir"], t)),
                   effort, workdir, timeout=1200)
        m = re.findall(r"VERDICT:\s*(PASS|FAIL)", r["text"])
        return {**case, "reviewer": model, "verdict": m[-1] if m else None,
                "cost": r["cost_usd"], "seconds": r["seconds"], "review": r["text"],
                "error": r.get("error")}

    jobs = [(x, rv) for x in cases for rv in REVIEWERS]
    out = []
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(run, j) for j in jobs]):
            out.append(f.result())
            if len(out) % 10 == 0 or len(out) == len(jobs):
                print(f"  [{len(out)}/{len(jobs)}]", flush=True)
                (outdir / "review.json").write_text(json.dumps(out, indent=2))

    print("\nreviewer | broken caught | working wrongly rejected | no verdict | mean cost | mean secs")
    for model, _ in REVIEWERS:
        rs = [x for x in out if x["reviewer"] == model]
        b = [x for x in rs if x["broken"] and x["verdict"]]
        w = [x for x in rs if not x["broken"] and x["verdict"]]
        none = sum(x["verdict"] is None for x in rs)
        print(f"  {model.replace('claude-', ''):11s} | {sum(x['verdict'] == 'FAIL' for x in b)}/{len(b)} | "
              f"{sum(x['verdict'] == 'FAIL' for x in w)}/{len(w)} | {none} | "
              f"${sum(x['cost'] for x in rs) / max(len(rs), 1):.3f} | "
              f"{sum(x['seconds'] for x in rs) / max(len(rs), 1):.0f}")
    near = [x for x in out if x["broken"] and x["k"] >= x["n"] - 2 and x["verdict"]]
    far = [x for x in out if x["broken"] and x["k"] < x["n"] - 2 and x["verdict"]]
    print(f"\nnear misses caught: {sum(x['verdict'] == 'FAIL' for x in near)}/{len(near)}; "
          f"bad misses caught: {sum(x['verdict'] == 'FAIL' for x in far)}/{len(far)}")
    same = [x for x in out if x["broken"] and x["verdict"] and x["reviewer"] == x["author"]]
    print(f"same-model reviews of broken builds: {len(same)} (none expected: authors of the "
          "broken builds are not among the reviewers)")
    print(f"\nSaved {outdir / 'review.json'}")
    print("REVIEW TEST DONE")


if __name__ == "__main__":
    main()
