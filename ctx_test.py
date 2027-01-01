"""Context window test: a long staged build inside ONE continuing session.

  python3 ctx_test.py probe          # check that a session can be resumed and remembers
  python3 ctx_test.py run [--runs 2] [--workers 10]

A SQL engine is built over seven stages. Each stage is a new message to the same session
(throwaway sessions created by this script; no existing session is touched). Conditions:
  window   the auto-compact window: 100k, 200k, 350k or 400k tokens
  notes    whether the session is told to keep a PROGRESS.md file up to date
After every stage the full hidden test suite runs (the session never sees it), so the
results show progress per stage and any check that passed earlier and fails at the end.

Recorded per chain: total cost, cost and time per stage, checks passed after each stage,
regressions, and how many times the session compacted its history.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import compare_models as c
import complex_tasks as ct
import strategies as st

HERE = Path(__file__).resolve().parent
MODELS = [("claude-haiku-5-5", "low"), ("claude-sonnet-5-5", "low")]
CONDITIONS = [(100000, False), (200000, False), (350000, False), (400000, False),
              (100000, True), (200000, True), (400000, True)]

INTRO = """We are building `minisql`, a small SQL engine in pure Python, in the current directory, as a package `minisql`. Standard library only; the package must never import or use the `sqlite3` module (you may use `sqlite3` in your own test scripts to check what SQLite returns).

    from minisql import Database, SQLError
    db = Database()
    db.execute(sql) -> list of tuples   # rows for SELECT; [] for every other statement

Any invalid statement (syntax error, unknown table or column) raises `SQLError`. Keywords and function names are case-insensitive; table and column names are lower-case identifiers. For every statement, results must equal what SQLite returns.

This will be built in stages over this conversation. Design it so later stages can extend it without rewrites, and keep everything from earlier stages working. In each stage, write tests for the new features, run the whole test suite, and finish with a one-paragraph summary.
{notes}
"""
NOTES = """
Keep a file `PROGRESS.md` in the project root and update it at the end of every stage: the module layout, the design decisions made and why, what is implemented, and known gaps. If you are ever unsure what was decided earlier, read it before changing code.
"""
STAGES = [
    "Stage 1. `CREATE TABLE t (col TYPE, ...)` with types INTEGER, REAL, TEXT. `INSERT INTO t VALUES (...), (...)` and `INSERT INTO t (cols) VALUES (...)`; columns not listed are NULL. `SELECT cols | * FROM t [WHERE cond] [ORDER BY col [ASC|DESC], ...] [LIMIT n [OFFSET m]]`. Literals: integers, decimals, single-quoted strings (`''` is a quote), NULL. Comparisons `= != <> < <= > >=`, `AND`, `OR`, `NOT`, parentheses. In ORDER BY, NULLs come first ascending and last descending; text compares by code point.",
    "Stage 2. Expressions anywhere a value is allowed, including `SELECT` with no `FROM`: arithmetic `+ - * / %` with unary minus (integer divided by integer truncates toward zero; REAL if either side is REAL); `||` concatenation; `IS NULL`, `IS NOT NULL`, `[NOT] IN (list)`, `[NOT] BETWEEN a AND b`, `[NOT] LIKE pattern` (`%` any run, `_` one character, case-insensitive for ASCII letters). Functions `COALESCE`, `UPPER`, `LOWER`, `LENGTH`, `ABS`. Column aliases with `AS`; ORDER BY may use an expression or an output alias. NULL rules as in SQLite: arithmetic, comparison, `||`, LIKE or a function other than COALESCE with a NULL operand gives NULL; AND and OR use three-valued logic; WHERE keeps a row only when the condition is true.",
    "Stage 3. Aggregates `COUNT(*)`, `COUNT(x)`, `COUNT(DISTINCT x)`, `SUM`, `AVG`, `MIN`, `MAX`; `GROUP BY` one or more expressions; `HAVING`; `SELECT DISTINCT`; aggregates allowed in ORDER BY and HAVING. Aggregates skip NULLs; over no rows COUNT is 0 and the others are NULL; AVG is always REAL; SUM of integers is an integer. GROUP BY and DISTINCT treat NULLs as equal.",
    "Stage 4. Joins: `FROM t [alias] [[INNER] JOIN u [alias] ON cond | LEFT JOIN u [alias] ON cond]...`, any number of joins, including a table joined to itself. Column references may be qualified by table name or alias; `alias.*` is allowed in the select list. ON keeps a row only when the condition is true; LEFT JOIN pads with NULLs.",
    "Stage 5. `CASE WHEN cond THEN x [WHEN ...] [ELSE y] END`. A scalar subquery `(SELECT ...)` returning one value, not correlated with the outer query, anywhere an expression is allowed. `[NOT] IN (SELECT one column ...)`. `UPDATE t SET col = expr, ... [WHERE cond]` and `DELETE FROM t [WHERE cond]`.",
    "Stage 6. `SELECT ... UNION SELECT ...` and `UNION ALL`, with an optional ORDER BY applying to the whole result. Functions `SUBSTR(x, start[, length])`, `TRIM(x)`, `REPLACE(x, from, to)`, `IFNULL(x, y)`, `NULLIF(x, y)`. `INSERT INTO t SELECT ...`. `DROP TABLE t`.",
    "Stage 7. Correlated subqueries: a subquery, scalar or in `[NOT] IN`, may refer to columns of the outer query's tables. `[NOT] EXISTS (SELECT ...)`. This touches how names are resolved, so check that everything from earlier stages still passes.",
]

EXTRA_QUERIES = [
    "SELECT name FROM employees WHERE dept_id = 1 UNION SELECT name FROM employees WHERE salary > 100000 ORDER BY name",
    "SELECT dept_id FROM employees UNION ALL SELECT dept_id FROM projects ORDER BY dept_id",
    "SELECT id, name FROM departments UNION SELECT id, name FROM projects ORDER BY id, name",
    "SELECT name, SUBSTR(name, 1, 3), SUBSTR(name, 2) FROM employees ORDER BY id",
    "SELECT TRIM('  ab  '), REPLACE('banana', 'an', 'AN'), IFNULL(NULL, 5), IFNULL(3, 5), NULLIF(4, 4), NULLIF(4, 5)",
    "SELECT name, IFNULL(salary, -1) FROM employees ORDER BY id",
    "SELECT name FROM employees e WHERE salary > (SELECT AVG(salary) FROM employees x WHERE x.dept_id = e.dept_id) ORDER BY id",
    "SELECT name FROM departments d WHERE EXISTS (SELECT 1 FROM employees e WHERE e.dept_id = d.id) ORDER BY id",
    "SELECT name FROM departments d WHERE NOT EXISTS (SELECT 1 FROM projects p WHERE p.dept_id = d.id) ORDER BY id",
    "SELECT e.name, (SELECT COUNT(*) FROM projects p WHERE p.dept_id = e.dept_id) FROM employees e ORDER BY e.id",
    "SELECT d.name, (SELECT MAX(salary) FROM employees e WHERE e.dept_id = d.id) FROM departments d ORDER BY d.id",
    "SELECT name FROM employees e WHERE EXISTS (SELECT 1 FROM employees m WHERE m.manager_id = e.id) ORDER BY id",
]
EXTRA_MUTATIONS = [
    ("INSERT INTO projects SELECT id + 100, name, dept_id, 1 FROM projects WHERE hours IS NOT NULL",
     "SELECT id, name, hours FROM projects ORDER BY id"),
    ("DROP TABLE projects", "SELECT COUNT(*) FROM departments"),
]


SYSTEM_PROMPT = c.SYSTEM

def build_tests():
    src = ct.SQL_TESTS
    q = ct.SQL_QUERIES + EXTRA_QUERIES
    m = ct.SQL_MUTATIONS + EXTRA_MUTATIONS
    src, a = re.subn(r"^QUERIES = .*$", lambda _: "QUERIES = " + repr(q), src, count=1, flags=re.M)
    src, b = re.subn(r"^MUTATIONS = .*$", lambda _: "MUTATIONS = " + repr(m), src, count=1, flags=re.M)
    assert a == 1 and b == 1
    return src


TASK = {"hidden_tests": build_tests(), "forbid_source": r"(?m)^\s*(import|from)\s+sqlite3\b", "forbid_in": "minisql"}
# Check ids as the hidden tests print them: the first 60 characters of each statement.
ALL_CHECKS = ({q[:60] for q in ct.SQL_QUERIES + EXTRA_QUERIES}
              | {m[0][:60] for m in ct.SQL_MUTATIONS + EXTRA_MUTATIONS}
              | {q[:60] for q in ct.SQL_ERRORS})


def turn(model, effort, prompt, d, sid, first, window, timeout=2400):
    cmd = [c.CLAUDE, "-p", "--model", model, "--effort", effort, "--output-format", "json",
           "--system-prompt", SYSTEM_PROMPT, "--strict-mcp-config", "--disable-slash-commands", *c.ISOLATE,
           "--settings", c.SANDBOX_SETTINGS, "--autocompact", str(window),
           "--tools", c.SHELL_TOOLS, "--permission-mode", "acceptEdits",
           *(["--session-id", sid] if first else ["--resume", sid]),
           "--allowedTools", *c.SHELL_TOOLS.split(",")]
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout,
                           cwd=d)
    except subprocess.TimeoutExpired:
        return {"error": f"timeout after {timeout}s", "cost": 0.0, "seconds": timeout,
                "output_tokens": 0, "input_tokens": 0, "requests": 0, "text": ""}
    secs = round(time.monotonic() - t0, 1)
    try:
        data = json.loads(p.stdout)
        if isinstance(data, list):
            data = next(x for x in reversed(data) if x.get("type") == "result")
    except (json.JSONDecodeError, StopIteration):
        return {"error": (p.stderr.strip() or p.stdout.strip())[:300], "cost": 0.0,
                "seconds": secs, "output_tokens": 0, "input_tokens": 0, "requests": 0,
                "text": ""}
    u = data.get("usage") or {}
    out = {"cost": data.get("total_cost_usd") or 0.0, "seconds": secs,
           "output_tokens": u.get("output_tokens") or 0,
           "input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                           + (u.get("cache_creation_input_tokens") or 0),
           "cache_read": u.get("cache_read_input_tokens") or 0,
           "requests": data.get("num_turns") or 0, "text": data.get("result") or "",
           "served_by": c.served_models(data)}
    if data.get("is_error"):
        out["error"] = out["text"][:300]
    return out


def compactions(sid):
    n = 0
    for f in (Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"):
        for line in f.read_text(errors="ignore").splitlines():
            if '"compact_boundary"' in line or '"isCompactSummary":true' in line.replace(" ", ""):
                n += 1
    return n



def own_cost(r, seen):
    """`claude -p --resume` reports the session's running total as total_cost_usd, not the
    cost of the message just sent. Turn it into this message's own cost. `seen` is a
    one-item list holding the running total so far for that session."""
    total = r.get("cost") or 0.0
    r["session_total"] = total
    r["cost"] = max(0.0, total - seen[0]) if total else 0.0
    if total:
        seen[0] = total
    return r

def chain(model, effort, window, notes, run):
    d = tempfile.mkdtemp(prefix="ctx-")
    sid = str(uuid.uuid4())
    rec = {"model": model, "effort": effort, "window": window, "notes": notes, "run": run,
           "setup": SYSTEM_PROMPT != c.SYSTEM,
           "session_id": sid, "dir": d, "stages": []}
    seen = [0.0]
    for i, stage in enumerate(STAGES):
        prompt = (INTRO.format(notes=NOTES if notes else "") + "\n" + stage) if i == 0 else stage
        r = own_cost(turn(model, effort, prompt, d, sid, i == 0, window), seen)
        k, n, fails = st.checks(d, TASK, visible=False)
        failed = {f.split(": ")[0] for f in fails}
        r.pop("text", None)
        r.update(stage=i + 1, k=k, n=n, failed=sorted(failed))
        rec["stages"].append(r)
        if r.get("error"):
            break
    # A regression is a check that passed after some earlier stage and fails at the end.
    final_failed = set(rec["stages"][-1]["failed"])
    passed_before = set()
    for s in rec["stages"][:-1]:
        if s["n"]:
            passed_before |= ALL_CHECKS - set(s["failed"])
    rec["regressions"] = sorted(final_failed & passed_before)
    rec["compactions"] = compactions(sid)
    rec["cost"] = sum(s["cost"] for s in rec["stages"])
    rec["seconds"] = sum(s["seconds"] for s in rec["stages"])
    rec["final_k"], rec["final_n"] = rec["stages"][-1]["k"], rec["stages"][-1]["n"]
    rec["has_notes_file"] = (Path(d) / "PROGRESS.md").is_file()
    return rec


def probe():
    d = tempfile.mkdtemp(prefix="ctx-probe-")
    sid = str(uuid.uuid4())
    seen = [0.0]
    a = turn("claude-haiku-5-5", "low", "Remember this code word: HERON-42. Reply with just OK.",
             d, sid, True, 100000, 300)
    b = turn("claude-haiku-5-5", "low", "What was the code word? Reply with just the word.",
             d, sid, False, 100000, 300)
    print("first turn:", a.get("error") or a["text"][:80])
    print("second turn:", b.get("error") or b["text"][:80])
    c3 = turn("claude-haiku-5-5", "low", "Reply with just OK.", d, sid, False, 100000, 300)
    print("running total reported per turn:", a.get("cost"), b.get("cost"), c3.get("cost"),
          "| output tokens:", a.get("output_tokens"), b.get("output_tokens"), c3.get("output_tokens"))
    print("transcript found:", bool(list((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"))))
    print("PROBE", "PASSED" if "HERON-42" in (b.get("text") or "") else "FAILED")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["probe", "run"])
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--setup", action="store_true", help="give sessions the rendered instructions")
    ap.add_argument("--models", nargs="+", help="model ids, each run at low effort")
    ap.add_argument("--windows", nargs="+", type=int, help="auto-compact windows in tokens")
    a = ap.parse_args()
    if a.mode == "probe":
        return probe()
    outdir = HERE / "runs" / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-context")
    outdir.mkdir(parents=True)
    if a.setup:
        global SYSTEM_PROMPT
        SYSTEM_PROMPT = (HERE / "dist" / "system-prompt.md").read_text()
    models = [(m, a.effort) for m in a.models] if a.models else MODELS
    conditions = [(w, False) for w in a.windows] if a.windows else CONDITIONS
    jobs = [(m, e, w, n, i) for m, e in models for w, n in conditions for i in range(a.runs)]
    print(f"{len(jobs)} chains of {len(STAGES)} stages, {a.workers} at a time", flush=True)
    done = []
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        for f in as_completed([pool.submit(chain, *j) for j in jobs]):
            r = f.result()
            done.append(r)
            trail = " ".join(str(s["k"]) for s in r["stages"])
            print(f"  [{len(done)}/{len(jobs)}] {r['model'].replace('claude-', '')} "
                  f"window={r['window'] // 1000}k notes={'yes' if r['notes'] else 'no'}: "
                  f"${r['cost']:.2f} {r['seconds'] / 60:.0f}min checks {trail} of {r['final_n']} "
                  f"compactions={r['compactions']} regressions={len(r['regressions'])}", flush=True)
            (outdir / "context.json").write_text(json.dumps(done, indent=2))
    print(f"\nSaved {outdir / 'context.json'}")
    print("CONTEXT TEST DONE")


if __name__ == "__main__":
    main()
