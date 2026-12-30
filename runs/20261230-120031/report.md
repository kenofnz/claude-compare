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

| model | coding | reasoning | research | accuracy | writing accuracy | writing overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 5/5 | 7/7 | 3/3 | 100% | 4.5 | 5.0 | 31417 | 25310 | $0.182 | 18.7 | 0 |
| claude-haiku-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 7.5 | 14239 | 7836 | $0.076 | 10.7 | 0 |
| claude-sonnet-4-6 | 4/5 | 7/7 | 3/3 | 93% | 6.0 | 6.5 | 19060 | 11817 | $0.807 | 23.6 | 0 |
| claude-sonnet-5 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.5 | 7971 | 1436 | $0.507 | 11.6 | 0 |
| claude-sonnet-5-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 8070 | 1413 | $0.419 | 10.2 | 0 |
| claude-opus-4-6 | 5/5 | 7/7 | 3/3 | 100% | 6.5 | 7.0 | 7429 | 2467 | $0.898 | 16.4 | 0 |
| claude-opus-4-7 | 5/5 | 7/7 | 3/3 | 100% | 6.5 | 6.5 | 6662 | 1103 | $0.974 | 12.7 | 0 |
| claude-opus-4-8 | 5/5 | 7/7 | 3/3 | 100% | 8.0 | 8.0 | 6257 | 1084 | $1.176 | 12.0 | 0 |
| claude-opus-5 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.5 | 8113 | 1396 | $1.283 | 14.2 | 0 |
| claude-opus-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 8.0 | 7912 | 1085 | $0.689 | 12.2 | 0 |
| claude-fable-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 6254 | 604 | $2.130 | 14.0 | 0 |
| claude-fable-5-1 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.5 | 6924 | 462 | $1.884 | 14.1 | 0 |
| claude-fable-5-2 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 8.0 | 8956 | 2238 | $1.882 | 17.4 | 0 |

## Mean output tokens per call, by category

| model | coding | reasoning | research | quality |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 2127 | 2571 | 538 | 585 |
| claude-haiku-5-5 | 1212 | 605 | 772 | 811 |
| claude-sonnet-4-6 | 636 | 1933 | 434 | 524 |
| claude-sonnet-5 | 376 | 481 | 459 | 674 |
| claude-sonnet-5-5 | 548 | 287 | 661 | 668 |
| claude-opus-4-6 | 249 | 556 | 396 | 551 |
| claude-opus-4-7 | 369 | 311 | 453 | 640 |
| claude-opus-4-8 | 344 | 305 | 393 | 612 |
| claude-opus-5 | 536 | 354 | 543 | 663 |
| claude-opus-5-5 | 460 | 360 | 545 | 728 |
| claude-fable-5 | 346 | 256 | 485 | 638 |
| claude-fable-5-1 | 376 | 252 | 680 | 620 |
| claude-fable-5-2 | 722 | 311 | 596 | 692 |

## Failures

- claude-sonnet-4-6 coding/eval_expr: SyntaxError: name 'pos' is used prior to nonlocal declaration
