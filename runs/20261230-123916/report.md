# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 587 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1419 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1417 |
| claude-opus-4-7 | available | 1915 |
| claude-opus-4-8 | available | 1532 |
| claude-opus-5 | available | 1528 |
| claude-opus-5-5 | available | 1510 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1514 |
| claude-fable-5 | available | 1528 |
| claude-fable-5-1 | available | 1533 |
| claude-fable-5-2 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | integration | sql_engine | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 0/1 | 0/1 | 0% | 112517 | 20471 | $1.706 | 484.1 | 0 |
| claude-haiku-5-5 | 1/1 | 1/1 | 100% | 431649 | 278498 | $2.125 | 1116.7 | 0 |
| claude-sonnet-4-6 | 1/1 | 0/1 | 50% | 90770 | 41814 | $2.489 | 676.8 | 0 |
| claude-sonnet-5 | 1/1 | 0/1 | 50% | 67765 | 18916 | $1.564 | 407.5 | 0 |
| claude-sonnet-5-5 | 1/1 | 1/1 | 100% | 129816 | 59644 | $2.342 | 525.5 | 0 |
| claude-opus-4-6 | 1/1 | 1/1 | 100% | 55844 | 11902 | $2.908 | 444.9 | 0 |
| claude-opus-4-7 | 1/1 | 1/1 | 100% | 58099 | 13115 | $2.896 | 354.1 | 0 |
| claude-opus-4-8 | 1/1 | 1/1 | 100% | 65895 | 22123 | $3.166 | 417.8 | 0 |
| claude-opus-5 | 1/1 | 1/1 | 100% | 167884 | 61841 | $14.029 | 1271.9 | 0 |
| claude-opus-5-5 | 1/1 | 1/1 | 100% | 127996 | 53423 | $4.668 | 715.5 | 0 |
| claude-fable-5 | 1/1 | 0/1 | 50% | 18333 | 6342 | $1.730 | 1316.6 | 1 |
| claude-fable-5-1 | 1/1 | 1/1 | 100% | 110306 | 29617 | $9.559 | 795.1 | 0 |
| claude-fable-5-2 | 1/1 | 1/1 | 100% | 220601 | 101388 | $15.601 | 1364.6 | 0 |

## Mean output tokens per call, by category

| model | integration | sql_engine |
|---|---:|---:|
| claude-haiku-4-5 | 51954 | 60563 |
| claude-haiku-5-5 | 81300 | 350349 |
| claude-sonnet-4-6 | 18085 | 72685 |
| claude-sonnet-5 | 21989 | 45776 |
| claude-sonnet-5-5 | 18571 | 111245 |
| claude-opus-4-6 | 23930 | 31914 |
| claude-opus-4-7 | 14060 | 44039 |
| claude-opus-4-8 | 23359 | 42536 |
| claude-opus-5 | 25598 | 142286 |
| claude-opus-5-5 | 20188 | 107808 |
| claude-fable-5 | 18333 | 0 |
| claude-fable-5-1 | 30706 | 79600 |
| claude-fable-5-2 | 30458 | 190143 |

## Failures

- claude-haiku-4-5 integration/orchestrator: PASSED 15/18 | t11_duplicate_seen_by_a_new_instance: AssertionError("expected 1 event for o1, got [{'type': 'OrderFulfilled; t14_refund_retries_when_unavailable: AssertionError(); t18_reconcile: AssertionError({'fulfilled': 0, 'failed': {}, 'revenue_cents': 0})
- claude-fable-5 sql_engine/minisql: timeout after 2400s
- claude-haiku-4-5 sql_engine/minisql: PASSED 62/68 | SELECT COUNT(*), SUM(salary), AVG(salary), MAX(salary) FROM : AssertionError('got [] want [(0.0, None, None, None)]'); SELECT dept_id, AVG(salary) AS avg_sal FROM employees GROUP : SQLError("Column 'avg_sal' not found"); SELECT d.name, SUM(e.salary) AS total FROM departments d INN: SQLError("Column 'total' not found"); SELECT e.* FROM employees e JOIN departments d ON e.dept_id : SQLError('Expected TokenType.IDENT, got TokenType.STAR'); SELECT dept_id, COUNT(*) AS n, SUM(CASE WHEN salary > 100000: SQLError("Column 'n' not found"); DELETE FROM projects: AssertionError()
- claude-sonnet-4-6 sql_engine/minisql: PASSED 45/68 | SELECT * FROM departments ORDER BY id DESC: AssertionError("got [(4.0, 'Research', NULL), (3.0, 'Support', 150000.0), (2.0, 'Sales', 4; SELECT 1 + NULL, NULL = NULL, NULL IS NULL, 'a' || NULL, 'a': AssertionError("got [(NULL, NULL, 1.0, NULL, 'ab')] want [(None, None, 1.0, None, 'ab')]"); SELECT ABS(-5), ABS(2.5), ABS(NULL): AssertionError('got [(5.0, 2.5, NULL)] want [(5.0, 2.5, None)]'); SELECT name, CASE WHEN dept_id = 1 THEN 'eng' END FROM emplo: AssertionError("got [('Ada', 'eng'), ('Brook', 'eng'), ('Chen', 'eng')] want [('Ada', 'eng; SELECT COUNT(*), SUM(salary), AVG(sala
- claude-sonnet-5 sql_engine/minisql: PASSED 67/68 | DELETE FROM projects: AssertionError()
