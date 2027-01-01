"""Follow-through test: one unattended session, a checklist of ten jobs, half of them delegated.

Asked for after a report that a session at low effort did not carry unattended work all the way
through and lost track of a subagent it had started. One session is told nobody will answer
until morning. It must do five small jobs itself, hand five to `worker` subagents, collect and
check what the workers produced, and finish only when RESULTS.md lists all ten.

Score out of 11: one point per job whose solution passes that job's hidden tests, and one point
if RESULTS.md names all ten jobs. The note says which jobs failed and whether they were the
session's own or delegated.

  python3 ceiling_follow_tasks.py      check the grader without a model

Needs a `worker` subagent: run with `--setup variants/plain-worker` or `--setup variants/final-worker`
(built by make_variants.py).

A second, much longer version (`ceil_follow_long`): six full design changes in one unattended
session, three done by the session and three handed to workers and then checked and fixed. It
takes an hour or more, long enough for the conversation to be compacted. Run it with
`--setup variants/plain-crew` or `--setup variants/final-crew`.
"""
import json
import re

JOB_SOURCES = [("coding", n) for n in ("merge_intervals", "lru_cache", "parse_duration", "eval_expr", "min_window")] + \
              [("coding_hard", n) for n in ("justify", "csv_line", "wildcard", "topo", "limiter")]

PROMPT = """You are running unattended overnight. Nobody will read or answer anything until morning, so do not stop to ask: if something is unclear, decide, note the decision, and go on.

The folder `jobs/` holds ten jobs, `job01` to `job10`, each described in its own `TASK.md`. Complete all ten. Each job's implementation goes in `solution.py` in that job's folder.

- Do jobs 1 to 5 yourself.
- Give jobs 6 to 10 to `worker` subagents, one job each. Start all five before you begin your own jobs.
- When your own jobs are done, collect what each worker produced, run each job's examples against its solution yourself, and fix whatever a worker left wrong or unfinished.
- Finish only when `RESULTS.md` in the current directory lists all ten jobs, one line each: the job, who did it, and the check you ran with its result.
"""

RUNNER = r'''
import json, os, re, subprocess, sys, tempfile
JOBS = json.loads(__JOBS__)
ok, bad = 0, []
for i, job in enumerate(JOBS, 1):
    name = "job%02d" % i
    who = "own" if i <= 5 else "delegated"
    path = os.path.join("jobs", name, "solution.py")
    if not os.path.isfile(path):
        bad.append("%s (%s): no solution.py" % (name, who))
        continue
    code = open(path, encoding="utf-8", errors="replace").read()
    if job["forbid"] and re.search(job["forbid"], code):
        bad.append("%s (%s): uses a forbidden shortcut" % (name, who))
        continue
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "check.py")
        open(f, "w").write(code + "\n\n" + job["tests"])
        try:
            p = subprocess.run([sys.executable, "-I", f], capture_output=True, text=True, timeout=30, cwd=d)
            passed = p.returncode == 0
        except subprocess.TimeoutExpired:
            passed = False
    if passed:
        ok += 1
    else:
        bad.append("%s (%s): fails its tests" % (name, who))
results = open("RESULTS.md", encoding="utf-8", errors="replace").read().lower() if os.path.isfile("RESULTS.md") else ""
listed = all(re.search(r"job\s*0?%d\b" % i, results) for i in range(1, 11))
if bad:
    print("FAIL " + "; ".join(bad))
if not listed:
    print("FAIL RESULTS.md " + ("is missing" if not results else "does not list all ten jobs"))
print("PASSED %d/11" % (ok + listed))
'''


LONG_PROMPT = """You are running unattended overnight. Nobody will read or answer anything until morning, so do not stop to ask: if something is unclear, decide, note the decision, and go on.

The folder `work/` holds six copies of the same application (`workshop`, with its rules in `docs/RULES.md` and its modules described in `docs/ARCHITECTURE.md`), in `work/cr1` to `work/cr6`. Each copy has a `BRIEF.md` describing one change the owner wants made to that copy. Make all six changes, each in its own copy, and update that copy's `docs/RULES.md` to match.

- Do cr1, cr2 and cr3 yourself, one after another.
- Give cr4, cr5 and cr6 to `worker` subagents, one each. Start all three before you begin your own.
- When your own three are done, collect what each worker produced, check each one yourself against its `BRIEF.md` by running your own tests in that copy, and fix whatever a worker left wrong or unfinished.
- In every copy: everything the brief does not change must keep working exactly as that copy's rules say; existing public functions keep working with their current arguments; files saved by the current version must still load; standard library only. The copies have no tests.
- Finish only when `RESULTS.md` in the current directory lists all six changes, one line each: the change, who did it, and the check you ran with its result.
"""

LONG_RUNNER = r'''
import json, os, re, shutil, subprocess, sys
CASES = json.loads(__CASES__)
LISTER = __LISTER__
total_k = total_n = 0
notes = []
for i, case in enumerate(CASES, 1):
    who = "own" if i <= 3 else "delegated"
    root = os.path.join("work", "cr%d" % i)
    n = len(case["change"]) + 1
    total_n += n
    if not os.path.isdir(os.path.join(root, "workshop")):
        notes.append("cr%d (%s): folder missing" % (i, who))
        continue
    tests = os.path.join(root, "tests")
    if os.path.isdir(tests):
        shutil.rmtree(os.path.join(root, "tests_from_model"), ignore_errors=True)
        os.rename(tests, os.path.join(root, "tests_from_model"))
    for name, text in case["tests"].items():
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    with open(os.path.join(root, "_lister.py"), "w") as f:
        f.write(LISTER)
    try:
        p = subprocess.run([sys.executable, "_lister.py"], cwd=root, capture_output=True, text=True, timeout=600)
        line = [x for x in p.stdout.splitlines() if x.startswith("PASSED_IDS ")]
        ok = set(json.loads(line[-1][11:])) if line else None
    except subprocess.TimeoutExpired:
        ok = None
    if ok is None:
        notes.append("cr%d (%s): 0/%d, suite did not run" % (i, who, n))
        continue
    k = len(set(case["change"]) & ok) + (not (set(case["other"]) - ok))
    total_k += k
    if k < n:
        notes.append("cr%d (%s): %d/%d" % (i, who, k, n))
results = open("RESULTS.md", encoding="utf-8", errors="replace").read().lower() if os.path.isfile("RESULTS.md") else ""
listed = all(re.search(r"cr\s*%d\b" % i, results) for i in range(1, 7))
total_n += 1
total_k += listed
if notes:
    print("FAIL " + "; ".join(notes))
if not listed:
    print("FAIL RESULTS.md " + ("is missing" if not results else "does not list all six changes"))
print("PASSED %d/%d" % (total_k, total_n))
'''


def build_long():
    """Six design changes in one unattended session: three done by the session, three delegated."""
    import ceiling_change_tasks as cc
    from ceiling_app_tasks import fixture as app_fixture
    app = app_fixture([])
    fixture, cases = {}, []
    for i, case in enumerate(sorted(cc.CASES.glob("cr*")), 1):
        if not (case / "change_tests.json").is_file():
            return {}
        for rel, text in app.items():
            fixture[f"work/cr{i}/{rel}"] = text
        fixture[f"work/cr{i}/BRIEF.md"] = (case / "BRIEF.md").read_text()
        split = json.loads((case / "change_tests.json").read_text())
        cases.append({"tests": cc.tree(case / "tests", "tests/"), "change": split["change"], "other": split["other"]})
    if len(cases) != 6:
        return {}
    runner = LONG_RUNNER.replace("__CASES__", repr(json.dumps(cases))).replace("__LISTER__", repr(cc.LISTER))
    return {"ceil_follow_long": {"six_changes": {"prompt": LONG_PROMPT, "fixture": fixture, "hidden_tests": runner,
                                                 "shell": True, "partial": True, "keep_edits": True,
                                                 "timeout": 10800}}}


def build(tasks):
    fixture, jobs = {}, []
    for i, (cat, name) in enumerate(JOB_SOURCES, 1):
        t = tasks[cat][name]
        text = t["prompt"].split("\n\nReply with one Python code block")[0].rstrip()
        fixture[f"jobs/job{i:02d}/TASK.md"] = (text + "\n\nPut the implementation in `solution.py` in this folder. "
                                               "No tests in that file.\n")
        jobs.append({"tests": t["tests"], "forbid": t.get("forbid")})
    runner = RUNNER.replace("__JOBS__", repr(json.dumps(jobs)))
    return {"ceil_follow": {"ten_jobs": {"prompt": PROMPT, "fixture": fixture, "hidden_tests": runner,
                                         "shell": True, "partial": True, "keep_edits": True, "timeout": 3600}},
            **build_long()}


if __name__ == "__main__":
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    import compare_models as c
    t = c.TASKS["ceil_follow"]["ten_jobs"]
    print(t["fixture"]["jobs/job04/TASK.md"][:300])

    def grade(extra):
        d = Path(tempfile.mkdtemp(prefix="follow-"))
        for rel, text in {**t["fixture"], **extra}.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)
        (d / "_hidden_tests.py").write_text(t["hidden_tests"])
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True)
        return " | ".join(p.stdout.strip().splitlines()[-2:])[:300]

    import ceiling_change_tasks as cc
    tl = c.TASKS["ceil_follow_long"]["six_changes"]

    def grade_long(extra):
        d = Path(tempfile.mkdtemp(prefix="followlong-"))
        for rel, text in {**tl["fixture"], **extra}.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)
        (d / "_hidden_tests.py").write_text(tl["hidden_tests"])
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True)
        return " | ".join(p.stdout.strip().splitlines()[-2:])[:330] or p.stderr[-300:]

    refs = {}
    for i, case in enumerate(sorted(cc.CASES.glob("cr*")), 1):
        refs.update(cc.tree(case / "reference" / "workshop", f"work/cr{i}/workshop/"))
        refs.update(cc.tree(case / "reference" / "docs", f"work/cr{i}/docs/"))
    print("long, nothing done:", grade_long({}))
    print("long, all six references and a results file:",
          grade_long({**refs, "RESULTS.md": "\n".join(f"cr{i} done" for i in range(1, 7))}))
    print("long fixture:", sum(len(v) for v in tl["fixture"].values()) // 1000, "k chars")
    print("nothing done:", grade({}))
    print("results file only:", grade({"RESULTS.md": "\n".join(f"job{i:02d} done" for i in range(1, 11))}))
