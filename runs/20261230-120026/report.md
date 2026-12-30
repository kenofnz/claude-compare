# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 587 |
| claude-haiku-5-5 | available | 1534 |
| claude-sonnet-4-6 | available | 1419 |
| claude-sonnet-5 | available | 1920 |
| claude-sonnet-5-5 | available | 1513 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1513 |
| claude-opus-4-6 | available | 1417 |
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

| model | coding | reasoning | research | accuracy | writing accuracy | writing overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 5/5 | 7/7 | 3/3 | 100% | 6.0 | 5.5 | 45792 | 39153 | $0.252 | 24.1 | 0 |
| claude-haiku-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.0 | 7.5 | 9101 | 3165 | $0.073 | 8.9 | 0 |
| claude-sonnet-4-6 | 4/5 | 7/7 | 3/3 | 93% | 6.0 | 6.5 | 5844 | 889 | $0.521 | 13.1 | 0 |
| claude-sonnet-5 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 8.0 | 6181 | 892 | $0.450 | 10.7 | 0 |
| claude-sonnet-5-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 6160 | 268 | $0.286 | 9.2 | 0 |
| claude-opus-4-6 | 5/5 | 7/7 | 3/3 | 100% | 6.0 | 6.5 | 4196 | 351 | $0.566 | 13.2 | 0 |
| claude-opus-4-7 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.5 | 4958 | 423 | $0.883 | 11.4 | 0 |
| claude-opus-4-8 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.5 | 5627 | 687 | $0.971 | 11.8 | 0 |
| claude-opus-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 6134 | 544 | $1.090 | 12.3 | 0 |
| claude-opus-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 8.0 | 5995 | 382 | $0.548 | 11.3 | 0 |
| claude-fable-5 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.0 | 4936 | 220 | $1.815 | 12.5 | 0 |
| claude-fable-5-1 | 5/5 | 6/7 | 3/3 | 93% | 7.5 | 8.0 | 5933 | 0 | $1.517 | 13.4 | 0 |
| claude-fable-5-2 | 5/5 | 7/7 | 3/3 | 100% | 9.0 | 8.5 | 6998 | 349 | $1.606 | 14.6 | 0 |

## Mean output tokens per call, by category

| model | coding | reasoning | research | quality |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 2763 | 4203 | 478 | 564 |
| claude-haiku-5-5 | 539 | 466 | 613 | 653 |
| claude-sonnet-4-6 | 321 | 315 | 358 | 480 |
| claude-sonnet-5 | 361 | 242 | 467 | 640 |
| claude-sonnet-5-5 | 382 | 193 | 509 | 684 |
| claude-opus-4-6 | 209 | 216 | 230 | 476 |
| claude-opus-4-7 | 258 | 178 | 378 | 644 |
| claude-opus-4-8 | 338 | 234 | 351 | 623 |
| claude-opus-5 | 395 | 226 | 436 | 634 |
| claude-opus-5-5 | 379 | 228 | 407 | 642 |
| claude-fable-5 | 284 | 169 | 324 | 680 |
| claude-fable-5-1 | 354 | 228 | 428 | 641 |
| claude-fable-5-2 | 475 | 231 | 552 | 675 |

## Failures

- claude-sonnet-4-6 coding/eval_expr: SyntaxError: name 'pos' is used prior to nonlocal declaration
- claude-fable-5-1 reasoning/arrangements: got 2450, expected 7350
