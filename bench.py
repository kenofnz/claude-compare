"""Run the whole comparison for a set of models, then judge, summarise and chart.

  python3 bench.py --models claude-opus-5-5 claude-haiku-5-5
  python3 bench.py --models <new-model-id>            # add a new model to existing results
  python3 bench.py --models <id> --suite core         # skip the easy baseline categories
  python3 bench.py --report-only                      # rebuild tables and charts, no model calls

Results accumulate under runs/: a new model is added alongside those already measured, so
you do not need to re-run old models. Run it from a normal terminal (it calls `claude -p`
and uses your Claude Code sign-in).

Suites (each category runs at every effort level given):
  core      what separates models: hard coding, integration build, SQL engine build,
            design and review, fiction writing, roleplay, three-chapter fiction, and the
            100,000-word manuscript recall and continuation
  baseline  easy checks that most models pass: basic coding, reasoning, research,
            technical writing, short-story recall, simple build
  all       both (default)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
# (categories, attempts per task). Categories in one group share an attempt count.
CORE = [
    (["coding_hard", "story_writing", "roleplay", "long_fiction"], 3),
    (["architecture"], 2),
    (["integration", "sql_engine"], 1),
    (["long_context", "long_context_writing"], 1),
]
BASELINE = [
    (["coding", "reasoning", "research", "quality", "story_reading"], 1),
    (["build_shell"], 2),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", help="model IDs to test")
    ap.add_argument("--efforts", nargs="+", default=["low", "medium", "high"])
    ap.add_argument("--suite", choices=["core", "baseline", "all"], default="all")
    ap.add_argument("--workers", type=int, default=4, help="parallel calls per process")
    ap.add_argument("--judge-workers", type=int, default=12)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    if not args.report_only and not args.models:
        ap.error("--models is required unless --report-only is given")
    (HERE / "logs").mkdir(exist_ok=True)

    if not args.report_only:
        groups = {"core": CORE, "baseline": BASELINE, "all": CORE + BASELINE}[args.suite]
        if not (HERE / "manuscript.md").exists():
            print("manuscript.md is missing; generating it (one-off, about 140 calls)...")
            subprocess.run([sys.executable, "long_context.py", "generate"], cwd=HERE, check=True)
        procs = []
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for effort in args.efforts:
            for i, (cats, runs) in enumerate(groups):
                log = HERE / "logs" / f"bench-{stamp}-{effort}-{i}.log"
                cmd = [sys.executable, "compare_models.py", "--models", *args.models,
                       "--effort", effort, "--runs", str(runs), "--workers", str(args.workers),
                       "--judge", "none", "--only", *cats]
                procs.append((subprocess.Popen(cmd, cwd=HERE, stdout=log.open("w"),
                                               stderr=subprocess.STDOUT), effort, cats, log))
                time.sleep(1.5)  # run folders are named by the second
        print(f"Started {len(procs)} runs for {len(args.models)} model(s); logs in logs/")
        failed = 0
        for p, effort, cats, log in procs:
            code = p.wait()
            status = "done" if code == 0 else f"FAILED (exit {code}); see {log.name}"
            failed += code != 0
            print(f"  {effort:6s} {', '.join(cats)}: {status}", flush=True)
        if failed:
            print(f"{failed} run(s) failed. Their finished calls are saved; fix and re-run "
                  "only those categories with compare_models.py --only ...")
        print("\nJudging written work with the panel...")
        subprocess.run([sys.executable, "rejudge.py", "--workers", str(args.judge_workers)],
                       cwd=HERE)

    for script in ("summarize.py", "prose_metrics.py", "make_charts.py"):
        out = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True)
        if out.returncode:
            print(f"{script} failed:\n{out.stderr[-600:]}")
        elif script == "prose_metrics.py":
            (HERE / "runs" / "prose_metrics.md").write_text(out.stdout)
    print("\nDone. Read runs/summary.md (tables), runs/prose_metrics.md (repetition checks) "
          "and charts.html.")


if __name__ == "__main__":
    main()
