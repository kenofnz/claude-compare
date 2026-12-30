# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 589 |
| claude-haiku-5-5 | available | 1534 |
| claude-sonnet-4-6 | available | 1421 |
| claude-sonnet-5 | available | 1920 |
| claude-sonnet-5-5 | available | 1513 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1513 |
| claude-opus-4-6 | available | 1419 |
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

| model | build | accuracy | architecture accuracy | architecture overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 2/2 | 100% | 4.0 | 4.0 | 48344 | 32532 | $0.351 | 75.4 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 7.8 | 7.0 | 33352 | 17358 | $0.025 | 30.2 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 4.2 | 4.8 | 29451 | 16132 | $0.690 | 90.8 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 6.2 | 5.5 | 23168 | 8770 | $0.362 | 48.5 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 8.8 | 6.5 | 24610 | 2656 | $0.357 | 33.7 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 6.5 | 6.0 | 10551 | 76 | $0.482 | 43.0 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 7.0 | 6.5 | 22388 | 7594 | $0.853 | 55.1 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 7.0 | 6.5 | 22347 | 6567 | $0.843 | 55.0 | 0 |
| claude-opus-5 | 2/2 | 100% | 6.8 | 6.0 | 18680 | 1941 | $0.689 | 48.1 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 8.2 | 6.5 | 17808 | 2690 | $0.493 | 33.9 | 0 |
| claude-fable-5 | 2/2 | 100% | 7.5 | 7.0 | 14961 | 791 | $1.209 | 38.9 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 7.2 | 6.5 | 17928 | 1447 | $1.293 | 47.5 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 8.2 | 7.0 | 36298 | 20105 | $1.938 | 69.5 | 0 |

## Mean output tokens per call, by category

| model | architecture | build |
|---|---:|---:|
| claude-haiku-4-5 | 2868 | 18435 |
| claude-haiku-5-5 | 3401 | 9874 |
| claude-sonnet-4-6 | 1291 | 12143 |
| claude-sonnet-5 | 1858 | 7868 |
| claude-sonnet-5-5 | 2501 | 7303 |
| claude-opus-4-6 | 1129 | 3017 |
| claude-opus-4-7 | 1847 | 7500 |
| claude-opus-4-8 | 1811 | 7551 |
| claude-opus-5 | 2244 | 4851 |
| claude-opus-5-5 | 2527 | 3850 |
| claude-fable-5 | 1947 | 3587 |
| claude-fable-5-1 | 2031 | 4902 |
| claude-fable-5-2 | 3808 | 10532 |

## Failures

None.
