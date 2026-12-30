# Claude model comparison via Claude Code (effort=high, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 590 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1422 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1420 |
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
| claude-haiku-4-5 | 0/1 | 0/1 | 0% | 108885 | 19974 | $1.924 | 494.3 | 0 |
| claude-haiku-5-5 | 1/1 | 1/1 | 100% | 415593 | 278462 | $2.083 | 1104.1 | 0 |
| claude-sonnet-4-6 | 1/1 | 0/1 | 50% | 168495 | 141555 | $3.339 | 1277.6 | 1 |
| claude-sonnet-5 | 1/1 | 1/1 | 100% | 135977 | 64255 | $3.805 | 845.3 | 0 |
| claude-sonnet-5-5 | 1/1 | 1/1 | 100% | 286500 | 156392 | $5.985 | 1108.5 | 0 |
| claude-opus-4-6 | 1/1 | 1/1 | 100% | 83632 | 26537 | $4.782 | 677.8 | 0 |
| claude-opus-4-7 | 1/1 | 1/1 | 100% | 70485 | 18943 | $3.691 | 443.6 | 0 |
| claude-opus-4-8 | 1/1 | 0/1 | 50% | 125393 | 55148 | $8.229 | 828.6 | 0 |
| claude-opus-5 | 1/1 | 0/1 | 50% | 49857 | 17956 | $3.050 | 1558.2 | 1 |
| claude-opus-5-5 | 1/1 | 0/1 | 50% | 255091 | 116488 | $11.307 | 1327.9 | 0 |
| claude-fable-5 | 1/1 | 0/1 | 50% | 29496 | 12430 | $3.053 | 1396.3 | 1 |
| claude-fable-5-1 | 1/1 | 0/1 | 50% | 38090 | 12827 | $3.155 | 1455.3 | 1 |
| claude-fable-5-2 | 1/1 | 0/1 | 50% | 86620 | 43118 | $5.531 | 1732.1 | 1 |

## Mean output tokens per call, by category

| model | integration | sql_engine |
|---|---:|---:|
| claude-haiku-4-5 | 37969 | 70916 |
| claude-haiku-5-5 | 115791 | 299802 |
| claude-sonnet-4-6 | 40495 | 128000 |
| claude-sonnet-5 | 40010 | 95967 |
| claude-sonnet-5-5 | 22684 | 263816 |
| claude-opus-4-6 | 37541 | 46091 |
| claude-opus-4-7 | 23919 | 46566 |
| claude-opus-4-8 | 20393 | 105000 |
| claude-opus-5 | 49857 | 0 |
| claude-opus-5-5 | 32151 | 222940 |
| claude-fable-5 | 29496 | 0 |
| claude-fable-5-1 | 38090 | 0 |
| claude-fable-5-2 | 86620 | 0 |

## Failures

- claude-haiku-4-5 integration/orchestrator: PASSED 15/18 | t11_duplicate_seen_by_a_new_instance: AssertionError("expected 1 event for o1, got [{'type': 'OrderFulfilled; t14_refund_retries_when_unavailable: AssertionError(); t18_reconcile: AssertionError({'fulfilled': 0, 'failed': {}, 'revenue_cents': 0})
- claude-fable-5 sql_engine/minisql: timeout after 2400s
- claude-fable-5-1 sql_engine/minisql: timeout after 2400s
- claude-fable-5-2 sql_engine/minisql: timeout after 2400s
- claude-haiku-4-5 sql_engine/minisql: PASSED 45/68 | SELECT * FROM departments ORDER BY id DESC: AssertionError("got [(4.0, 'Research', NULL), (3.0, 'Support', 150000.0), (2.0, 'Sales', 4; SELECT 1 + NULL, NULL = NULL, NULL IS NULL, 'a' || NULL, 'a': AssertionError("got [(NULL, NULL, True, NULL, 'ab')] want [(None, None, 1.0, None, 'ab')]"; SELECT ABS(-5), ABS(2.5), ABS(NULL): AssertionError('got [(5.0, 2.5, NULL)] want [(5.0, 2.5, None)]'); SELECT name, CASE WHEN dept_id = 1 THEN 'eng' END FROM emplo: AssertionError("got [('Ada', 'eng'), ('Brook', 'eng'), ('Chen', 'eng')] want [('Ada', 'eng; SELECT COUNT(*), SUM(salary), AVG(sala
- claude-opus-4-8 sql_engine/minisql: PASSED 67/68 | DELETE FROM projects: AssertionError()
- claude-opus-5 sql_engine/minisql: timeout after 2400s
- claude-opus-5-5 sql_engine/minisql: forbidden module used in minisql/values.py
- claude-sonnet-4-6 sql_engine/minisql: API Error: Claude's response exceeded the 32000 output token maximum. To configure this behavior, set the CLAUDE_CODE_MAX_OUTPUT_TOKENS environment variable.
