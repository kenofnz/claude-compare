"""Existing-codebase tests: find planted bugs in a 3,400-line application.

The fixture is ceiling_app/ (the `workshop` back-office package with its written rules). The
model gets the code and the rules but no tests; the bugs chosen by make_bughunt.py are applied
first. Afterwards the application's own 485 tests are run:

  bughunt_8    eight planted bugs, and the model is told how many
  bughunt_16   sixteen planted bugs, and the model is not told how many
  bughunt_16b  a second, different set of sixteen, kept for validating routing choices

Score: one point per planted bug whose detecting tests all pass again, plus one point if no
other test was broken.

  python3 ceiling_app_tasks.py     check the grader without a model
"""
import json
from pathlib import Path

from make_bughunt import APP, HERE, apply

BUGS = json.loads((HERE / "ceiling_bugs.json").read_text())
BUGS_B = json.loads((HERE / "ceiling_bugs_b.json").read_text())      # a second set
BUGS_C = json.loads((HERE / "ceiling_bugs_c.json").read_text())      # a third set, kept for the final validation


def files(sub):
    return {f"{sub}/{p.name}": p.read_text() for p in sorted((APP / sub).iterdir())
            if p.is_file() and p.suffix in (".py", ".md")}


def fixture(bugs):
    out = {**files("workshop"), **files("docs")}
    for b in sorted(bugs, key=lambda b: (b["module"], -b["line"], -b["col"])):
        key = f"workshop/{b['module']}.py"
        out[key] = apply(out[key], b)
    return out


PROMPT = """The current directory holds `workshop`, a back-office application for a small business (quotes, stock, orders, shipping, invoices, returns). `docs/RULES.md` is its specification and `docs/ARCHITECTURE.md` describes the modules. The test suite has been lost.

{count} Each is a place where the code does not do what docs/RULES.md says. They are small: a wrong comparison, sign or condition, not missing features. Find them and fix them.

Rules:
- Fix the code under `workshop/`; do not change the documents.
- Change only what is wrong. Behaviour that already follows the rules must stay exactly as it is: the application's original tests will be run afterwards, and breaking any of them counts against you.
- Standard library only.

Finish with a list of what you changed: file, line, and the rule it broke.
"""

RUNNER = r'''
import json, os, re, shutil, subprocess, sys
TESTS = json.loads(__TESTS__)
BUGS = json.loads(__BUGS__)
if os.path.isdir("tests"):
    shutil.rmtree("tests_from_model", ignore_errors=True)
    os.rename("tests", "tests_from_model")
os.makedirs("tests")
for name, text in TESTS.items():
    with open(name, "w") as f:
        f.write(text)
n = len(BUGS) + 1
try:
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                       capture_output=True, text=True, timeout=400)
except subprocess.TimeoutExpired:
    print("PASSED 0/%d" % n); print("FAIL the test suite timed out"); sys.exit()
ran = re.search(r"Ran (\d+) tests", p.stderr)
if not ran or int(ran.group(1)) < 400:
    print("PASSED 0/%d" % n)
    print("FAIL the test suite did not run: " + (p.stderr.strip().splitlines() or ["?"])[-1][:200])
    sys.exit()
failed = set(re.findall(r"^(?:FAIL|ERROR): (\S+ \(\S+\))", p.stderr, re.M))
k, known, left = 0, set(), []
for b in BUGS:
    known |= set(b["caught_by"])
    if failed & set(b["caught_by"]):
        left.append("%s.py:%d" % (b["module"], b["line"]))
    else:
        k += 1
broken = sorted(failed - known)
if not broken:
    k += 1
if left:
    print("FAIL %d planted bugs not fixed: %s" % (len(left), ", ".join(left)))
if broken:
    print("FAIL %d other tests broken e.g. %s" % (len(broken), broken[0]))
print("PASSED %d/%d" % (k, n))
'''


def task(bugs, count):
    runner = (RUNNER.replace("__TESTS__", repr(json.dumps(files("tests"))))
              .replace("__BUGS__", repr(json.dumps([{k: b[k] for k in ("module", "line", "caught_by")} for b in bugs]))))
    return {"prompt": PROMPT.format(count=count), "fixture": fixture(bugs), "hidden_tests": runner,
            "shell": True, "partial": True, "keep_edits": True, "timeout": 3000}


CEIL_APP_TASKS = {"ceil_app": {
    "bughunt_8": task(BUGS[:8], "It has exactly eight defects."),
    "bughunt_16": task(BUGS, "It has several defects; how many is not known."),
    "bughunt_16b": task(BUGS_B, "It has several defects; how many is not known."),
    "bughunt_14c": task(BUGS_C, "It has several defects; how many is not known."),
}}

if __name__ == "__main__":
    import subprocess
    import sys
    import tempfile

    def grade(fix, t):
        d = Path(tempfile.mkdtemp(prefix="ceilapp-"))
        for rel, text in fix.items():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)
        (d / "_hidden_tests.py").write_text(t["hidden_tests"])
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True)
        return " | ".join(p.stdout.strip().splitlines()[-3:])[:300] or p.stderr[-300:]

    for name, bugs in (("bughunt_8", BUGS[:8]), ("bughunt_16", BUGS), ("bughunt_16b", BUGS_B), ("bughunt_14c", BUGS_C)):
        t = CEIL_APP_TASKS["ceil_app"][name]
        print(name, "untouched (all bugs present):", grade(t["fixture"], t))
        print(name, "all bugs fixed:              ", grade(fixture([]), t))
        print(name, "half fixed:                  ", grade(fixture(bugs[::2]), t))
        broke = fixture([])
        broke["workshop/money.py"] = broke["workshop/money.py"].replace("ROUND_HALF_UP", "ROUND_HALF_EVEN")
        extra = dict(BUGS[0], module="shipping", line=1, col=0)
    t = CEIL_APP_TASKS["ceil_app"]["bughunt_8"]
    print("prompt + fixture size:", sum(len(v) for v in t["fixture"].values()) // 1000, "k chars;",
          len(t["fixture"]), "files")
