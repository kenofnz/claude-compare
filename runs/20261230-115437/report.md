# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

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
| claude-haiku-4-5 | 5/5 | 7/7 | 3/3 | 100% | 5.5 | 6.0 | 46798 | 40299 | $0.257 | 24.0 | 0 |
| claude-haiku-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.0 | 7.0 | 10472 | 4449 | $0.078 | 9.2 | 0 |
| claude-sonnet-4-6 | 5/5 | 7/7 | 3/3 | 100% | 5.5 | 6.0 | 7680 | 1964 | $0.625 | 15.1 | 0 |
| claude-sonnet-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 6.5 | 7537 | 1616 | $0.490 | 11.3 | 0 |
| claude-sonnet-5-5 | 5/5 | 7/7 | 3/3 | 100% | 8.0 | 7.5 | 6965 | 700 | $0.422 | 9.4 | 0 |
| claude-opus-4-6 | 5/5 | 7/7 | 3/3 | 100% | 5.5 | 6.0 | 6393 | 1656 | $0.752 | 15.2 | 0 |
| claude-opus-4-7 | 5/5 | 7/7 | 3/3 | 100% | 6.5 | 7.0 | 5473 | 743 | $0.944 | 11.7 | 0 |
| claude-opus-4-8 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 5805 | 779 | $0.998 | 11.0 | 0 |
| claude-opus-5 | 5/5 | 7/7 | 3/3 | 100% | 7.0 | 7.0 | 6940 | 826 | $1.320 | 12.6 | 0 |
| claude-opus-5-5 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 7257 | 759 | $0.862 | 11.7 | 0 |
| claude-fable-5 | 5/5 | 6/7 | 3/3 | 93% | 8.0 | 7.5 | 5643 | 296 | $2.068 | 12.7 | 0 |
| claude-fable-5-1 | 5/5 | 7/7 | 3/3 | 100% | 7.5 | 7.5 | 6288 | 29 | $2.273 | 13.9 | 0 |
| claude-fable-5-2 | 5/5 | 7/7 | 3/3 | 100% | 8.5 | 8.0 | 7414 | 856 | $2.041 | 15.8 | 0 |

## Mean output tokens per call, by category

| model | coding | reasoning | research | quality |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 2487 | 4525 | 517 | 570 |
| claude-haiku-5-5 | 742 | 517 | 656 | 586 |
| claude-sonnet-4-6 | 291 | 547 | 446 | 529 |
| claude-sonnet-5 | 375 | 429 | 446 | 662 |
| claude-sonnet-5-5 | 438 | 239 | 604 | 646 |
| claude-opus-4-6 | 225 | 462 | 348 | 494 |
| claude-opus-4-7 | 269 | 229 | 393 | 674 |
| claude-opus-4-8 | 334 | 248 | 378 | 633 |
| claude-opus-5 | 416 | 292 | 526 | 619 |
| claude-opus-5-5 | 423 | 323 | 485 | 712 |
| claude-fable-5 | 335 | 198 | 414 | 671 |
| claude-fable-5-1 | 398 | 192 | 536 | 672 |
| claude-fable-5-2 | 507 | 276 | 535 | 670 |

## Failures

- claude-fable-5 reasoning/arrangements: got 2450, expected 7350
