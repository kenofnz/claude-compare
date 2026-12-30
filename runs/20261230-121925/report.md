# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 588 |
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-4-6 | available | 1420 |
| claude-sonnet-5 | available | 1922 |
| claude-sonnet-5-5 | available | 1515 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1515 |
| claude-opus-4-6 | available | 1418 |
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

| model | build | accuracy | architecture accuracy | architecture overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/2 | 50% | 3.0 | 3.5 | 59434 | 43558 | $0.451 | 87.8 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 8.2 | 7.5 | 76824 | 60344 | $0.052 | 62.2 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 5.2 | 5.2 | 49039 | 32954 | $1.092 | 143.1 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 6.2 | 6.0 | 45851 | 28424 | $0.685 | 88.7 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 8.8 | 7.2 | 50805 | 32919 | $0.590 | 66.8 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 6.0 | 5.5 | 40340 | 27327 | $1.602 | 135.8 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 6.8 | 6.5 | 30551 | 12783 | $1.137 | 71.6 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 7.5 | 6.8 | 37951 | 20099 | $1.377 | 86.7 | 0 |
| claude-opus-5 | 2/2 | 100% | 7.2 | 6.8 | 51907 | 29479 | $1.806 | 118.0 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 7.8 | 6.5 | 48255 | 29634 | $1.166 | 78.2 | 0 |
| claude-fable-5 | 2/2 | 100% | 7.5 | 6.5 | 25358 | 8515 | $1.845 | 57.0 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 7.8 | 7.0 | 27959 | 9255 | $1.809 | 69.7 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 8.5 | 7.5 | 101671 | 82391 | $5.067 | 173.9 | 0 |

## Mean output tokens per call, by category

| model | architecture | build |
|---|---:|---:|
| claude-haiku-4-5 | 2246 | 25226 |
| claude-haiku-5-5 | 6889 | 24634 |
| claude-sonnet-4-6 | 2105 | 20310 |
| claude-sonnet-5 | 3016 | 16893 |
| claude-sonnet-5-5 | 8150 | 9103 |
| claude-opus-4-6 | 1308 | 17555 |
| claude-opus-4-7 | 1824 | 11628 |
| claude-opus-4-8 | 1858 | 15258 |
| claude-opus-5 | 3043 | 19868 |
| claude-opus-5-5 | 6396 | 11334 |
| claude-fable-5 | 2080 | 8520 |
| claude-fable-5-1 | 2675 | 8629 |
| claude-fable-5-2 | 10118 | 30598 |

## Failures

- claude-haiku-4-5 build/ledger: PASSED 17/18 | t_idempotency_conflict_operation: AssertionError('expected IdempotencyConflict')
