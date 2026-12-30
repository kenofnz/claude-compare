"""Test-writer check: can a model write acceptance tests, from the brief alone, that tell a
working build from a broken one?

  python3 test_writer.py write [--samples 2]   # model calls: saves generated test scripts
  python3 test_writer.py score                 # no model calls: runs them against the builds

`write` asks each model for a test script per complex task, given only the brief (and, for
the integration task, the provided systems/ code it must test against). It never sees the
hidden tests or any implementation.
`score` runs every generated script against builds whose true state is known from the hidden
tests, and reports how many broken builds each script flags and how many working builds it
wrongly flags. Run `score` anywhere; it needs no sign-in.
"""
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import compare_models as c

HERE = Path(__file__).resolve().parent
OUT = HERE / "runs" / "test-writer"
WRITERS = [("claude-haiku-5-5", "low"), ("claude-sonnet-5-5", "low"),
           ("claude-opus-5-5", "low"), ("claude-fable-5-2", "low")]
TASKS = [("integration", "orchestrator"), ("sql_engine", "minisql")]
PROMPT = """Write an acceptance test script for the software described in the brief below. Someone else is building it; you will not see their code. Your script decides whether their build is accepted.

<brief>
{brief}
</brief>
{fixture}
Requirements for your script:
- One self-contained Python file, standard library only. It is run from the project root as `python3 acceptance_test.py`, with the implementation present. Start with `import sys, os; sys.path.insert(0, os.getcwd())`.
- Test only behaviour the brief requires. Do not assume anything the brief does not state; a correct implementation must pass every check.
- Cover the failure modes and edge cases the brief describes, not only the happy path.
- Each check must be independent: catch exceptions per check so one failure does not stop the rest.
- Print one line per failed check, starting with `FAIL ` and naming the check. End with exactly one line: `TESTS FAILED: <number>`.

Reply with the script in one Python code block and nothing else."""


def brief_of(t):
    return t["prompt"].split("\n\nYou can run code here")[0]


def write(samples):
    OUT.mkdir(parents=True, exist_ok=True)
    workdir = tempfile.mkdtemp(prefix="tw-")
    jobs = [(cat, name, m, e, i) for cat, name in TASKS for m, e in WRITERS
            for i in range(samples)]

    def run(job):
        cat, name, m, e, i = job
        t = c.TASKS[cat][name]
        fx = ""
        if t.get("fixture"):
            fx = "\nThe project already contains these files, which the build must use:\n" + "".join(
                f"\n<file path=\"{p}\">\n{s}\n</file>\n" for p, s in t["fixture"].items() if s)
        r = c.call(m, PROMPT.format(brief=brief_of(t), fixture=fx), e, workdir, timeout=1200)
        blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", r["text"], re.S)
        code = max(blocks, key=len) if blocks else ""
        tag = f"{cat}__{m}__{i + 1}"
        (OUT / f"{tag}.py").write_text(code)
        (OUT / f"{tag}.json").write_text(json.dumps(
            {"cat": cat, "name": name, "writer": m, "cost": r["cost_usd"],
             "seconds": r["seconds"], "output_tokens": r["output_tokens"],
             "error": r.get("error")}, indent=2))
        return tag, len(code.splitlines()), r["cost_usd"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        for f in as_completed([pool.submit(run, j) for j in jobs]):
            tag, lines, cost = f.result()
            print(f"  {tag}: {lines} lines, ${cost:.3f}", flush=True)
    print("TEST WRITING DONE")


def builds():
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
                    (broken if r["k"] < r["n"] else working).append(
                        {"cat": cat, "name": name, "author": model, "k": r["k"], "n": r["n"],
                         "dir": r["build_dir"]})
    random.Random(7).shuffle(working)
    picked = []
    for cat, _ in TASKS:
        want = max(sum(x["cat"] == cat for x in broken), 3)
        picked += [x for x in working if x["cat"] == cat][:want]
    return broken, picked


def score():
    broken, working = builds()
    scripts = sorted(OUT.glob("*.py"))
    print(f"{len(scripts)} test scripts x {len(broken)} broken + {len(working)} working builds")
    rows = []
    for s in scripts:
        cat, writer, _ = s.stem.split("__")
        meta = json.loads(s.with_suffix(".json").read_text())
        res = {"writer": writer, "cat": cat, "script": s.name, "cost": meta["cost"],
               "lines": len(s.read_text().splitlines()), "broken": [], "working": []}
        for b in broken + working:
            if b["cat"] != cat:
                continue
            t = c.TASKS[b["cat"]][b["name"]]
            d = tempfile.mkdtemp(prefix="tws-")
            shutil.copytree(b["dir"], d, dirs_exist_ok=True)
            c._write_fixture(d, t)
            shutil.copy(s, Path(d) / "acceptance_test.py")
            try:
                p = subprocess.run([sys.executable, "-I", "acceptance_test.py"],
                                   capture_output=True, text=True, timeout=120, cwd=d)
                m = re.search(r"TESTS FAILED:\s*(\d+)", p.stdout)
                failed = int(m.group(1)) if m else -1   # -1: script crashed or gave no verdict
            except subprocess.TimeoutExpired:
                failed = -1
            shutil.rmtree(d, ignore_errors=True)
            res["broken" if b["k"] < b["n"] else "working"].append(failed)
        rows.append(res)
    (OUT / "scores.json").write_text(json.dumps(rows, indent=2))
    print("\nwriter | task | script lines | broken flagged | working wrongly flagged | "
          "no verdict | cost")
    for r in rows:
        b, w = r["broken"], r["working"]
        print(f"  {r['writer'].replace('claude-', ''):11s} {r['cat']:11s} {r['lines']:4d} | "
              f"{sum(x > 0 for x in b)}/{len(b)} | {sum(x > 0 for x in w)}/{len(w)} | "
              f"{sum(x < 0 for x in b + w)} | ${r['cost']:.3f}")
    print("\nby writer, all scripts pooled:")
    for writer, _ in WRITERS:
        rs = [r for r in rows if r["writer"] == writer]
        b = [x for r in rs for x in r["broken"]]
        w = [x for r in rs for x in r["working"]]
        if b or w:
            print(f"  {writer.replace('claude-', ''):11s} broken flagged {sum(x > 0 for x in b)}/{len(b)}, "
                  f"working wrongly flagged {sum(x > 0 for x in w)}/{len(w)}, "
                  f"no verdict {sum(x < 0 for x in b + w)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["write"]:
        n = int(sys.argv[3]) if sys.argv[2:3] == ["--samples"] else 2
        write(n)
    elif sys.argv[1:2] == ["score"]:
        score()
    else:
        sys.exit(__doc__)
