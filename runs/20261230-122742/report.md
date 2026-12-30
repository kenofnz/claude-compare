# Claude model comparison via Claude Code (effort=high, 1 run(s) per prompt)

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

| model | long_context | accuracy | long_context_writing accuracy | long_context_writing overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/1 | 100% | 4.0 | 4.0 | 10739 | 9462 | $0.910 | 67.7 | 0 |
| claude-haiku-5-5 | 1/1 | 100% | 3.0 | 4.0 | 6181 | 4454 | $0.316 | 21.1 | 0 |
| claude-sonnet-4-6 | 1/1 | 100% | 3.0 | 4.0 | 7394 | 6234 | $2.129 | 73.9 | 0 |
| claude-sonnet-5 | 1/1 | 100% | 8.0 | 6.0 | 2427 | 1019 | $1.825 | 23.5 | 0 |
| claude-sonnet-5-5 | 0/1 | 0% | 7.0 | 7.0 | 3119 | 1581 | $0.353 | 19.4 | 0 |
| claude-opus-4-6 | 1/1 | 100% | 8.0 | 7.0 | 2328 | 948 | $3.235 | 38.5 | 0 |
| claude-opus-4-7 | 1/1 | 100% | 6.0 | 6.0 | 1619 | 0 | $4.122 | 21.6 | 0 |
| claude-opus-4-8 | 1/1 | 100% | 6.0 | 6.0 | 4113 | 2621 | $4.270 | 34.9 | 0 |
| claude-opus-5 | 1/1 | 100% | 8.0 | 8.0 | 1720 | 118 | $4.117 | 23.5 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 8.0 | 8.0 | 3286 | 1656 | $0.428 | 25.9 | 0 |
| claude-fable-5 | 1/1 | 100% | 8.0 | 8.0 | 3701 | 2197 | $8.146 | 37.3 | 0 |
| claude-fable-5-1 | 1/1 | 100% | 6.0 | 6.0 | 2785 | 1047 | $0.532 | 30.3 | 0 |
| claude-fable-5-2 | 1/1 | 100% | 9.0 | 8.0 | 5121 | 3559 | $0.574 | 35.8 | 0 |

## Mean output tokens per call, by category

| model | long_context | long_context_writing |
|---|---:|---:|
| claude-haiku-4-5 | 8052 | 2687 |
| claude-haiku-5-5 | 1495 | 4686 |
| claude-sonnet-4-6 | 811 | 6583 |
| claude-sonnet-5 | 145 | 2282 |
| claude-sonnet-5-5 | 344 | 2775 |
| claude-opus-4-6 | 315 | 2013 |
| claude-opus-4-7 | 141 | 1478 |
| claude-opus-4-8 | 139 | 3974 |
| claude-opus-5 | 262 | 1458 |
| claude-opus-5-5 | 359 | 2927 |
| claude-fable-5 | 323 | 3378 |
| claude-fable-5-1 | 353 | 2432 |
| claude-fable-5-2 | 425 | 4696 |

## Failures

- claude-sonnet-5-5 long_context/recall: q6="they are siblings; quill is maren's brother"
