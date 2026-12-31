"""Re-grade saved ceiling attempts with the current graders, from the folders the models worked in.

  python3 ceiling_regrade.py [category ...]      e.g. ceil_trap ceil_vague

Used when a grader is corrected after runs were made. Only attempts whose work folder still
exists on this machine can be re-graded; the old score is kept as `score_before_regrade`.
"""
import glob
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import compare_models as c

HERE = Path(__file__).resolve().parent


def grade(build_dir, t):
    d = Path(tempfile.mkdtemp(prefix="regrade-")) / "w"
    shutil.copytree(build_dir, d, ignore=shutil.ignore_patterns("__pycache__", "guard_tests", "_hidden_tests.py"))
    (d / "_hidden_tests.py").write_text(t["hidden_tests"])
    p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True, timeout=900)
    m = re.search(r"PASSED (\d+)/(\d+)", p.stdout)
    fails = "; ".join(x[5:] for x in p.stdout.splitlines() if x.startswith("FAIL "))
    if not m:
        return 0, 0, "tests crashed: " + (p.stderr.strip().splitlines() or ["?"])[-1][:200]
    return int(m.group(1)), int(m.group(2)), (m.group(0) + (" | " + fails if fails else ""))[:600]


def main():
    cats = sys.argv[1:] or ["ceil_trap", "ceil_vague"]
    for f in sorted(glob.glob(str(HERE / "runs" / "*" / "results.json"))):
        R = json.loads(Path(f).read_text())
        if not isinstance(R, dict) or "tasks" not in R:
            continue
        changed = same = missing = 0
        for key, runs in R["tasks"].items():
            cat, name, _ = key.split("/")
            if cat not in cats or name not in c.TASKS.get(cat, {}):
                continue
            for r in runs:
                bd = r.get("build_dir")
                if not bd or not Path(bd).is_dir():
                    missing += 1
                    continue
                k, n, note = grade(bd, c.TASKS[cat][name])
                if (k, n) != (r.get("k"), r.get("n")):
                    r.setdefault("score_before_regrade", f"{r.get('k')}/{r.get('n')}")
                    changed += 1
                else:
                    same += 1
                r["k"], r["n"], r["passed"], r["note"] = k, n, bool(n) and k == n, note
        if changed or same or missing:
            Path(f).write_text(json.dumps(R, indent=2))
            print(f"{Path(f).parent.name}: {changed} scores changed, {same} unchanged, {missing} without a work folder")


if __name__ == "__main__":
    main()
