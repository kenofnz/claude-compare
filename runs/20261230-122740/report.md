# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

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

| model | long_context | accuracy | long_context_writing accuracy | long_context_writing overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/1 | 100% | 3.0 | 4.0 | 5871 | 4676 | $0.792 | 36.5 | 0 |
| claude-haiku-5-5 | 1/1 | 100% | 6.0 | 6.0 | 2954 | 1336 | $0.487 | 14.1 | 0 |
| claude-sonnet-4-6 | 1/1 | 100% | 6.0 | 5.0 | 1603 | 405 | $1.949 | 26.0 | 0 |
| claude-sonnet-5 | 0/1 | 0% | 7.0 | 7.0 | 1462 | 0 | $1.722 | 17.9 | 0 |
| claude-sonnet-5-5 | 1/1 | 100% | 9.0 | 8.0 | 1638 | 0 | $1.814 | 13.6 | 0 |
| claude-opus-4-6 | 1/1 | 100% | 6.0 | 6.0 | 1423 | 19 | $3.119 | 27.2 | 0 |
| claude-opus-4-7 | 1/1 | 100% | 9.0 | 7.0 | 1451 | 0 | $4.211 | 20.9 | 0 |
| claude-opus-4-8 | 1/1 | 100% | 6.0 | 6.0 | 1743 | 310 | $4.024 | 21.5 | 0 |
| claude-opus-5 | 1/1 | 100% | 6.0 | 6.0 | 1580 | 0 | $4.020 | 21.7 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 4.0 | 5.0 | 1719 | 144 | $3.349 | 16.7 | 0 |
| claude-fable-5 | 1/1 | 100% | 6.0 | 6.0 | 1604 | 0 | $7.948 | 25.3 | 0 |
| claude-fable-5-1 | 1/1 | 100% | 8.0 | 8.0 | 1833 | 205 | $8.053 | 24.2 | 0 |
| claude-fable-5-2 | 1/1 | 100% | 9.0 | 8.0 | 2660 | 1111 | $6.362 | 24.8 | 0 |

## Mean output tokens per call, by category

| model | long_context | long_context_writing |
|---|---:|---:|
| claude-haiku-4-5 | 4159 | 1712 |
| claude-haiku-5-5 | 1032 | 1922 |
| claude-sonnet-4-6 | 245 | 1358 |
| claude-sonnet-5 | 171 | 1291 |
| claude-sonnet-5-5 | 172 | 1466 |
| claude-opus-4-6 | 103 | 1320 |
| claude-opus-4-7 | 140 | 1311 |
| claude-opus-4-8 | 142 | 1601 |
| claude-opus-5 | 142 | 1438 |
| claude-opus-5-5 | 143 | 1576 |
| claude-fable-5 | 148 | 1456 |
| claude-fable-5-1 | 153 | 1680 |
| claude-fable-5-2 | 181 | 2479 |

## Failures

- claude-sonnet-5 long_context/recall: q3='three (fourteen paid, eleven received)'
