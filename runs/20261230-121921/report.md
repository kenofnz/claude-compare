# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 589 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1421 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1419 |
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

| model | build | accuracy | architecture accuracy | architecture overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/2 | 50% | 4.0 | 3.8 | 49323 | 33189 | $0.360 | 76.4 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 7.8 | 6.8 | 55745 | 38957 | $0.038 | 45.8 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 4.8 | 4.8 | 31292 | 17400 | $0.732 | 91.3 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 6.5 | 5.8 | 33283 | 17669 | $0.496 | 64.5 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 8.5 | 6.2 | 23676 | 3476 | $0.302 | 33.9 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 6.5 | 5.5 | 25384 | 13435 | $0.995 | 89.2 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 7.0 | 6.8 | 23543 | 7141 | $0.953 | 58.4 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 7.5 | 6.5 | 27504 | 11902 | $1.020 | 63.7 | 0 |
| claude-opus-5 | 2/2 | 100% | 7.8 | 6.2 | 26661 | 6114 | $0.968 | 64.4 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 8.0 | 6.5 | 26005 | 7669 | $0.650 | 47.6 | 0 |
| claude-fable-5 | 2/2 | 100% | 7.2 | 7.0 | 21167 | 4283 | $1.582 | 51.1 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 7.5 | 6.5 | 18147 | 1684 | $1.148 | 47.5 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 8.8 | 7.0 | 31708 | 15043 | $1.578 | 60.6 | 0 |

## Mean output tokens per call, by category

| model | architecture | build |
|---|---:|---:|
| claude-haiku-4-5 | 3015 | 18632 |
| claude-haiku-5-5 | 5378 | 17116 |
| claude-sonnet-4-6 | 1339 | 12968 |
| claude-sonnet-5 | 2186 | 12269 |
| claude-sonnet-5-5 | 2554 | 6729 |
| claude-opus-4-6 | 1266 | 10160 |
| claude-opus-4-7 | 1762 | 8248 |
| claude-opus-4-8 | 1803 | 10146 |
| claude-opus-5 | 2131 | 9068 |
| claude-opus-5-5 | 3050 | 6903 |
| claude-fable-5 | 1995 | 6594 |
| claude-fable-5-1 | 2066 | 4942 |
| claude-fable-5-2 | 3590 | 8674 |

## Failures

- claude-haiku-4-5 build/ledger: PASSED 17/18 | t_rebuild_from_store: AssertionError()
