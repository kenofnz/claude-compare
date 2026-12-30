"""Retry curve: how often does a model recover a failed build when shown the failing checks?

  python3 retry_curve.py [--max-retries 3] [--workers 6]

Takes every complex build already in runs/ that failed some hidden checks and whose folder
is still on disk. For each, the same model at the same effort is given the failing checks
and asked to fix them, up to --max-retries times. After each retry the checks run again.
Recorded per retry: checks passed, cost and time. No first attempts are re-run.

Output: runs/<timestamp>-retry/retry.json, and a table of recovery rate by retry number.
From this, the point at which retrying stops being worth it follows:
    retry while  cost_of_retry  <  chance_this_retry_succeeds  x  cost_of_escalating
"""
import argparse
import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import compare_models as c
import strategies as st

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-retries", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    cases = []
    for f in sorted((HERE / "runs").glob("*/results.json")):
        d = json.loads(f.read_text())
        if d.get("effort") not in ("low", "medium", "high"):
            continue
        for key, rs in d.get("tasks", {}).items():
            cat, name, model = key.split("/")
            t = c.TASKS.get(cat, {}).get(name)
            if not t or not t.get("partial") or model == c.ROUTED_NAME:
                continue
            for r in rs:
                if r.get("n") and r["k"] < r["n"] and Path(r.get("build_dir", "/nope")).is_dir():
                    cases.append({"cat": cat, "name": name, "model": model,
                                  "effort": d["effort"], "first_k": r["k"], "n": r["n"],
                                  "first_cost": r["cost_usd"], "first_seconds": r["seconds"],
                                  "src": r["build_dir"]})
    print(f"{len(cases)} failed builds to retry, up to {a.max_retries} times each", flush=True)
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-retry")
    outdir.mkdir(parents=True)

    def run(case):
        t = c.TASKS[case["cat"]][case["name"]]
        d = tempfile.mkdtemp(prefix="retry-")
        shutil.copytree(case["src"], d, dirs_exist_ok=True)
        k, n, fails = st.checks(d, t, visible=False)
        case["start_k"] = k
        case["retries"] = []
        for i in range(a.max_retries):
            if n and k == n:
                break
            r = st.session(case["model"], case["effort"], st.fix_prompt(t, fails), d, t)
            k, n, fails = st.checks(d, t, visible=False)
            case["retries"].append({"k": k, "n": n, "cost": r["cost_usd"],
                                    "seconds": r["seconds"], "stop": r["stop_reason"],
                                    "output_tokens": r["output_tokens"]})
        return case

    done = []
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(run, x) for x in cases]):
            x = f.result()
            done.append(x)
            trail = " -> ".join([f"{x['start_k']}"] + [str(r["k"]) for r in x["retries"]])
            print(f"  [{len(done)}/{len(cases)}] {x['cat']} {x['model']} {x['effort']}: "
                  f"{trail} of {x['n']}", flush=True)
            (outdir / "retry.json").write_text(json.dumps(done, indent=2))

    print("\nretry | still failing before | recovered | rate | mean cost | vs first attempt")
    for i in range(a.max_retries):
        tried = [x for x in done if len(x["retries"]) > i]
        if not tried:
            break
        ok = sum(x["retries"][i]["k"] == x["n"] for x in tried)
        cost = sum(x["retries"][i]["cost"] for x in tried) / len(tried)
        first = sum(x["first_cost"] for x in tried) / len(tried)
        print(f"  {i + 1}   | {len(tried):3d} | {ok:3d} | {ok / len(tried) * 100:3.0f}% | "
              f"${cost:.3f} | {cost / first * 100:.0f}% of a first attempt")
    print(f"\nSaved {outdir / 'retry.json'}")
    print("RETRY CURVE DONE")


if __name__ == "__main__":
    main()
