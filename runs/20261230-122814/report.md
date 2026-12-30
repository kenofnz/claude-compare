# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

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

| model | build_shell | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 2/2 | 100% | 52395 | 22440 | $0.508 | 210.7 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 34076 | 14809 | $0.029 | 79.2 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 15716 | 454 | $0.522 | 113.8 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 25296 | 6655 | $0.555 | 144.6 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 18268 | 2541 | $0.331 | 63.8 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 11871 | 40 | $0.707 | 92.3 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 17690 | 1609 | $1.046 | 113.2 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 18711 | 3872 | $0.911 | 113.1 | 0 |
| claude-opus-5 | 2/2 | 100% | 17729 | 1925 | $0.868 | 107.6 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 16889 | 864 | $0.608 | 74.2 | 0 |
| claude-fable-5 | 2/2 | 100% | 13401 | 997 | $1.410 | 82.5 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 23726 | 1066 | $2.015 | 124.5 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 39536 | 11025 | $2.503 | 190.2 | 0 |

## Mean output tokens per call, by category

| model | build_shell |
|---|---:|
| claude-haiku-4-5 | 26198 |
| claude-haiku-5-5 | 17038 |
| claude-sonnet-4-6 | 7858 |
| claude-sonnet-5 | 12648 |
| claude-sonnet-5-5 | 9134 |
| claude-opus-4-6 | 5936 |
| claude-opus-4-7 | 8845 |
| claude-opus-4-8 | 9356 |
| claude-opus-5 | 8864 |
| claude-opus-5-5 | 8444 |
| claude-fable-5 | 6700 |
| claude-fable-5-1 | 11863 |
| claude-fable-5-2 | 19768 |

## Failures

None.
