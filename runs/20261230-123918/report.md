# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 588 |
| claude-haiku-5-5 | available | 1534 |
| claude-sonnet-4-6 | available | 1420 |
| claude-sonnet-5 | available | 1920 |
| claude-sonnet-5-5 | available | 1513 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1513 |
| claude-opus-4-6 | available | 1418 |
| claude-opus-4-7 | available | 1914 |
| claude-opus-4-8 | available | 1531 |
| claude-opus-5 | available | 1527 |
| claude-opus-5-5 | available | 1509 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1513 |
| claude-fable-5 | available | 1527 |
| claude-fable-5-1 | available | 1532 |
| claude-fable-5-2 | available | 1509 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | integration | sql_engine | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 0/1 | 0/1 | 0% | 99425 | 20214 | $1.598 | 451.7 | 0 |
| claude-haiku-5-5 | 1/1 | 1/1 | 100% | 245021 | 158321 | $0.917 | 630.9 | 0 |
| claude-sonnet-4-6 | 1/1 | 0/1 | 50% | 44490 | 3761 | $1.523 | 340.5 | 0 |
| claude-sonnet-5 | 1/1 | 0/1 | 50% | 46867 | 7140 | $1.170 | 294.6 | 0 |
| claude-sonnet-5-5 | 1/1 | 1/1 | 100% | 60138 | 24561 | $0.963 | 218.4 | 0 |
| claude-opus-4-6 | 0/1 | 0/1 | 0% | 33755 | 84 | $1.543 | 241.1 | 0 |
| claude-opus-4-7 | 1/1 | 1/1 | 100% | 44199 | 7115 | $2.179 | 273.6 | 0 |
| claude-opus-4-8 | 1/1 | 1/1 | 100% | 50613 | 14491 | $2.195 | 306.7 | 0 |
| claude-opus-5 | 1/1 | 1/1 | 100% | 58854 | 7180 | $3.251 | 402.9 | 0 |
| claude-opus-5-5 | 1/1 | 1/1 | 100% | 54559 | 16984 | $1.806 | 273.8 | 0 |
| claude-fable-5 | 1/1 | 1/1 | 100% | 46448 | 9503 | $4.466 | 292.2 | 0 |
| claude-fable-5-1 | 1/1 | 1/1 | 100% | 60227 | 4894 | $4.884 | 365.7 | 0 |
| claude-fable-5-2 | 1/1 | 1/1 | 100% | 176068 | 80381 | $12.516 | 1054.4 | 0 |

## Mean output tokens per call, by category

| model | integration | sql_engine |
|---|---:|---:|
| claude-haiku-4-5 | 36395 | 63030 |
| claude-haiku-5-5 | 53283 | 191738 |
| claude-sonnet-4-6 | 10870 | 33620 |
| claude-sonnet-5 | 15067 | 31800 |
| claude-sonnet-5-5 | 13018 | 47120 |
| claude-opus-4-6 | 7138 | 26617 |
| claude-opus-4-7 | 11700 | 32499 |
| claude-opus-4-8 | 17059 | 33554 |
| claude-opus-5 | 11292 | 47562 |
| claude-opus-5-5 | 11690 | 42869 |
| claude-fable-5 | 11089 | 35359 |
| claude-fable-5-1 | 19607 | 40620 |
| claude-fable-5-2 | 19582 | 156486 |

## Failures

- claude-haiku-4-5 integration/orchestrator: PASSED 14/18 | t05_out_of_stock: AssertionError(); t11_duplicate_seen_by_a_new_instance: AssertionError("expected 1 event for o1, got [{'type': 'OrderFulfilled; t16_warehouse_timeout: AssertionError(); t18_reconcile: AssertionError({'fulfilled': 0, 'failed': {}, 'revenue_cents': 0})
- claude-opus-4-6 integration/orchestrator: PASSED 16/18 | t11_duplicate_seen_by_a_new_instance: AssertionError("expected 1 event for o1, got [{'type': 'OrderFulfilled; t18_reconcile: AssertionError({'fulfilled': 0, 'failed': {}, 'revenue_cents': 0})
- claude-haiku-4-5 sql_engine/minisql: PASSED 56/68 | SELECT name FROM employees WHERE name LIKE 'H%' ORDER BY id: AssertionError("got [] want [('hana',)]"); SELECT name FROM employees WHERE name NOT LIKE '%e%' ORDER B: AssertionError("got [('Ada',), ('Brook',), ('Dara',)] want [('Ada',), ('Brook',), ('Dara',; SELECT dept_id, AVG(salary) AS avg_sal FROM employees GROUP : AssertionError('got [(1.0, 155000.0), (2.0, 82500.25), (3.0, 52000.0)] want [(1.0, 155000.; SELECT DISTINCT dept_id FROM employees ORDER BY dept_id: AssertionError('got [(1.0,), (2.0,), (3.0,)] want [(None,), (1.0,), (2.0,)]'); SELECT DISTINCT dept_id, manager_id F
- claude-opus-4-6 sql_engine/minisql: PASSED 67/68 | SELECT d.name, COUNT(e.id) FROM departments d LEFT JOIN empl: AssertionError("got [('Engineering', 3.0), ('Sales', 2.0), ('Support', 2.0)] want [('Engin
- claude-sonnet-4-6 sql_engine/minisql: PASSED 67/68 | SELECT d.name, COUNT(e.id) FROM departments d LEFT JOIN empl: AssertionError("got [('Engineering', 3.0), ('Sales', 2.0), ('Support', 2.0)] want [('Engin
- claude-sonnet-5 sql_engine/minisql: PASSED 57/68 | SELECT e.name, d.name FROM employees e JOIN departments d ON: SQLError('no such table: e'); SELECT e.name, d.name FROM employees e LEFT JOIN departments: SQLError('no such table: e'); SELECT d.name, COUNT(e.id) FROM departments d LEFT JOIN empl: SQLError('no such table: e'); SELECT d.name, SUM(e.salary) AS total FROM departments d INN: SQLError('no such table: e'); SELECT e.name, m.name FROM employees e LEFT JOIN employees m: SQLError('no such table: e'); SELECT e.name, m.name FROM employees e JOIN employees m ON e: SQLError('no such table: e'); SELECT d.name, p.name, e.name FRO
