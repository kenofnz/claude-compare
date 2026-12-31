"""Choose the planted bugs for the existing-codebase tests. Run once; the result is saved in
ceiling_bugs.json and reused, so every model gets the same bugs.

  python3 make_bughunt.py        the first set (ceiling_bugs.json)
  python3 make_bughunt.py b      a second, different set (ceiling_bugs_b.json)
  python3 make_bughunt.py c      a third (ceiling_bugs_c.json), kept for the final validation

Every single-token change of a comparison, a plus or minus, or an and/or in the business
modules of ceiling_app is tried on a copy. A change qualifies as a planted bug when the full
test suite catches it with only a few tests (so it is subtle, not a crash). Sixteen are kept,
with no two caught by the same test, at most two per module.
"""
import io
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE / "ceiling_app"
MODULES = ["pricing", "tax", "money", "inventory", "orders", "invoicing", "returns", "quotes", "shipping",
           "customers", "catalog"]
SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "+": "-", "-": "+", "and": "or", "or": "and",
        "min": "max", "max": "min"}


def candidates():
    out = []
    for m in MODULES:
        src = (APP / "workshop" / f"{m}.py").read_text()
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.OP, tokenize.NAME) and tok.string in SWAP:
                line = src.splitlines()[tok.start[0] - 1]
                if tok.string in "+-" and re.search(r"[(\[,=:]\s*$|^\s*$|return\s*$", line[:tok.start[1]]):
                    continue                      # a sign, not an operator
                if "raise" in line or "Error(" in line or line.strip().startswith(("assert", "#")):
                    continue
                out.append({"module": m, "line": tok.start[0], "col": tok.start[1], "old": tok.string,
                            "new": SWAP[tok.string]})
    return out


def apply(src, mut):
    lines = src.split("\n")
    s = lines[mut["line"] - 1]
    assert s[mut["col"]:mut["col"] + len(mut["old"])] == mut["old"], (mut, s)
    lines[mut["line"] - 1] = s[:mut["col"]] + mut["new"] + s[mut["col"] + len(mut["old"]):]
    return "\n".join(lines)


def failing(app):
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=app,
                           capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:           # the change made something loop: not a subtle bug
        return ["timeout"] * 99
    return sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+ \(\S+\))", p.stderr, re.M)))


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    rng = random.Random(f"bughunt-{which}" if which else "bughunt-v1")
    cands = candidates()
    rng.shuffle(cands)
    taken, out = set(), "ceiling_bugs.json"
    if which:                      # a later set never reuses a line from an earlier one
        for earlier in sorted(HERE.glob("ceiling_bugs*.json")):
            if earlier.name != f"ceiling_bugs_{which}.json":
                taken |= {(b["module"], b["line"]) for b in json.loads(earlier.read_text())}
        out = f"ceiling_bugs_{which}.json"
    work = Path(tempfile.mkdtemp(prefix="bughunt-")) / "app"
    shutil.copytree(APP, work, ignore=shutil.ignore_patterns("__pycache__"))
    assert failing(work) == [], "the clean suite must pass"
    chosen, used_tests, per_module = [], set(), {}
    for i, mut in enumerate(cands):
        if len(chosen) == 16:
            break
        if per_module.get(mut["module"], 0) >= 2 or (mut["module"], mut["line"]) in taken:
            continue
        f = work / "workshop" / f"{mut['module']}.py"
        clean = f.read_text()
        f.write_text(apply(clean, mut))
        try:
            fails = failing(work)
        finally:
            f.write_text(clean)
        if 1 <= len(fails) <= 6 and not (set(fails) & used_tests):
            mut["caught_by"] = fails
            mut["source_line"] = clean.split("\n")[mut["line"] - 1].strip()
            chosen.append(mut)
            used_tests |= set(fails)
            per_module[mut["module"]] = per_module.get(mut["module"], 0) + 1
            print(f"[{len(chosen)}/16] {mut['module']}:{mut['line']} {mut['old']} -> {mut['new']}  "
                  f"({len(fails)} tests)  {mut['source_line'][:90]}", flush=True)
    (HERE / out).write_text(json.dumps(chosen, indent=1))
    print(f"tried {i} of {len(cands)} candidates; saved {len(chosen)} bugs")


if __name__ == "__main__":
    main()
