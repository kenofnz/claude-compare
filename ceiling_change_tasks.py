"""Design-change tests on the existing codebase: a change that has to be made across many files.

The cases are in ceiling_changes/ (written once, fixed): each has BRIEF.md (what the model is
given), a reference solution, and the complete hidden test suite for the changed application.
The model gets the unchanged `workshop` application and its rules, the brief, and no tests.

Score: one point for each "change test" (a hidden test that the unchanged application does not
pass) that passes afterwards, plus one point if every other hidden test still passes.

  python3 ceiling_change_tasks.py prepare   run each hidden suite on the unchanged application and
                                            on the reference, and save which tests are change tests
  python3 ceiling_change_tasks.py           check the grader without a model
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from ceiling_app_tasks import fixture as app_fixture

HERE = Path(__file__).resolve().parent
CASES = HERE / "ceiling_changes"

PROMPT = """The current directory holds `workshop`, a back-office application for a small business (quotes, stock, orders, shipping, invoices, returns). `docs/RULES.md` is its specification and `docs/ARCHITECTURE.md` describes the modules. There are no tests in this copy.

The owner wants the change described below. Make it, and update docs/RULES.md to match.

---
{brief}
---

Rules:
- Everything the brief does not change must keep working exactly as docs/RULES.md says: the application's full test suite, updated only for this change, will be run afterwards.
- Existing public functions must keep working with their current arguments.
- Files saved by the current version must still load.
- Standard library only.

Finish with a short summary of what you changed, module by module.
"""

# Runs a unittest folder and prints the ids of the tests that passed, as JSON.
LISTER = r'''
import json, sys, unittest
class R(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.ok = []
    def addSuccess(self, test):
        self.ok.append(test.id())
sys.path.insert(0, ".")
suite = unittest.TestLoader().discover("tests", top_level_dir=".")
r = R()
suite.run(r)
print("PASSED_IDS " + json.dumps(sorted(r.ok)))
'''

RUNNER = r'''
import json, os, shutil, subprocess, sys
TESTS = json.loads(__TESTS__)
CHANGE = set(json.loads(__CHANGE__))
OTHER = set(json.loads(__OTHER__))
LISTER = __LISTER__
if os.path.isdir("tests"):
    shutil.rmtree("tests_from_model", ignore_errors=True)
    os.rename("tests", "tests_from_model")
for name, text in TESTS.items():
    os.makedirs(os.path.dirname(name) or ".", exist_ok=True)
    with open(name, "w") as f:
        f.write(text)
with open("_lister.py", "w") as f:
    f.write(LISTER)
n = len(CHANGE) + 1
try:
    p = subprocess.run([sys.executable, "_lister.py"], capture_output=True, text=True, timeout=600)
    line = [x for x in p.stdout.splitlines() if x.startswith("PASSED_IDS ")]
    ok = set(json.loads(line[-1][11:])) if line else None
except subprocess.TimeoutExpired:
    ok = None
if ok is None:
    print("FAIL the test suite did not run")
    print("PASSED 0/%d" % n)
    sys.exit()
done = len(CHANGE & ok)
broken = sorted(OTHER - ok)
if done < len(CHANGE):
    missing = sorted(CHANGE - ok)
    print("FAIL %d of %d change tests do not pass e.g. %s" % (len(missing), len(CHANGE), missing[0]))
if broken:
    print("FAIL %d other tests broken e.g. %s" % (len(broken), broken[0]))
print("PASSED %d/%d" % (done + (not broken), n))
'''


def tree(root, prefix=""):
    return {prefix + str(p.relative_to(root)): p.read_text() for p in sorted(Path(root).rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.suffix in (".py", ".md", ".json", ".txt")}


def passed_ids(app_files, tests):
    d = Path(tempfile.mkdtemp(prefix="ceilchange-"))
    for rel, text in {**app_files, **tests}.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_text(text)
    (d / "_lister.py").write_text(LISTER)
    p = subprocess.run([sys.executable, "_lister.py"], cwd=d, capture_output=True, text=True, timeout=600)
    line = [x for x in p.stdout.splitlines() if x.startswith("PASSED_IDS ")]
    if not line:
        raise SystemExit("suite did not run: " + p.stderr[-500:])
    return set(json.loads(line[-1][11:]))


def prepare():
    for case in sorted(CASES.glob("cr*")):
        tests = tree(case / "tests", "tests/")
        ref = {**tree(case / "reference" / "workshop", "workshop/"), **tree(case / "reference" / "docs", "docs/")}
        on_ref = passed_ids(ref, tests)
        on_old = passed_ids(app_fixture([]), tests)
        change = sorted(on_ref - on_old)
        other = sorted(on_ref & on_old)
        lost = sorted(on_old - on_ref)
        (case / "change_tests.json").write_text(json.dumps({"change": change, "other": other}, indent=1))
        print(f"{case.name}: reference passes {len(on_ref)}; unchanged application passes {len(on_old)}; "
              f"{len(change)} change tests, {len(other)} others" + (f"; WARNING {len(lost)} pass only on the old code" if lost else ""))


def task(case):
    split = json.loads((case / "change_tests.json").read_text())
    runner = (RUNNER.replace("__TESTS__", repr(json.dumps(tree(case / "tests", "tests/"))))
              .replace("__CHANGE__", repr(json.dumps(split["change"])))
              .replace("__OTHER__", repr(json.dumps(split["other"])))
              .replace("__LISTER__", repr(LISTER)))
    return {"prompt": PROMPT.format(brief=(case / "BRIEF.md").read_text().strip()), "fixture": app_fixture([]),
            "hidden_tests": runner, "shell": True, "partial": True, "keep_edits": True, "timeout": 3600}


CEIL_CHANGE_TASKS = {"ceil_change": {c.name: task(c) for c in sorted(CASES.glob("cr*"))
                                     if (c / "change_tests.json").is_file()}}

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "prepare":
        prepare()
        sys.exit()

    def grade(files, t):
        d = Path(tempfile.mkdtemp(prefix="ceilchange-"))
        for rel, text in files.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)
        (d / "_hidden_tests.py").write_text(t["hidden_tests"])
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True)
        return " | ".join(p.stdout.strip().splitlines()[-2:])[:260] or p.stderr[-300:]

    for name, t in CEIL_CHANGE_TASKS["ceil_change"].items():
        case = CASES / name
        ref = {**tree(case / "reference" / "workshop", "workshop/"), **tree(case / "reference" / "docs", "docs/")}
        broken = dict(ref)
        broken.pop(sorted(k for k in ref if k.endswith("pricing.py"))[0])
        print(name, "| unchanged application:", grade(t["fixture"], t))
        print(name, "| reference:", grade(ref, t))
        print(name, "| reference with a module deleted:", grade(broken, t))
        print(name, "| brief:", len((case / "BRIEF.md").read_text().split()), "words")
