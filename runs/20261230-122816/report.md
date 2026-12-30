# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 590 |
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-4-6 | available | 1422 |
| claude-sonnet-5 | available | 1922 |
| claude-sonnet-5-5 | available | 1515 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1515 |
| claude-opus-4-6 | available | 1420 |
| claude-opus-4-7 | available | 1916 |
| claude-opus-4-8 | available | 1533 |
| claude-opus-5 | available | 1529 |
| claude-opus-5-5 | available | 1511 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1515 |
| claude-fable-5 | available | 1529 |
| claude-fable-5-1 | available | 1534 |
| claude-fable-5-2 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | build_shell | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/2 | 50% | 74241 | 34238 | $0.751 | 296.5 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 67582 | 41063 | $0.056 | 152.3 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 80588 | 47933 | $2.087 | 548.8 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 41697 | 17053 | $0.898 | 231.6 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 34754 | 8166 | $0.543 | 109.7 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 21371 | 101 | $1.124 | 159.8 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 35769 | 11298 | $1.684 | 209.3 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 31524 | 13726 | $1.422 | 191.0 | 0 |
| claude-opus-5 | 2/2 | 100% | 67757 | 14271 | $3.435 | 449.7 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 28111 | 7484 | $0.905 | 131.6 | 0 |
| claude-fable-5 | 2/2 | 100% | 26894 | 5103 | $2.577 | 159.9 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 23125 | 2433 | $1.854 | 128.1 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 124034 | 72471 | $7.522 | 690.0 | 0 |

## Mean output tokens per call, by category

| model | build_shell |
|---|---:|
| claude-haiku-4-5 | 37120 |
| claude-haiku-5-5 | 33791 |
| claude-sonnet-4-6 | 40294 |
| claude-sonnet-5 | 20848 |
| claude-sonnet-5-5 | 17377 |
| claude-opus-4-6 | 10686 |
| claude-opus-4-7 | 17884 |
| claude-opus-4-8 | 15762 |
| claude-opus-5 | 33878 |
| claude-opus-5-5 | 14056 |
| claude-fable-5 | 13447 |
| claude-fable-5-1 | 11562 |
| claude-fable-5-2 | 62017 |

## Failures

- claude-haiku-4-5 build_shell/ledger: PASSED 17/18 | t_rebuild_from_store: AssertionError()
