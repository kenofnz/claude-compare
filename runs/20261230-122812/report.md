# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 589 |
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-4-6 | available | 1421 |
| claude-sonnet-5 | available | 1922 |
| claude-sonnet-5-5 | available | 1515 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1515 |
| claude-opus-4-6 | available | 1419 |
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
| claude-haiku-4-5 | 2/2 | 100% | 53877 | 23770 | $0.557 | 221.4 | 0 |
| claude-haiku-5-5 | 2/2 | 100% | 47369 | 25129 | $0.041 | 111.2 | 0 |
| claude-sonnet-4-6 | 2/2 | 100% | 43684 | 19658 | $1.208 | 317.7 | 0 |
| claude-sonnet-5 | 2/2 | 100% | 31720 | 10954 | $0.656 | 171.7 | 0 |
| claude-sonnet-5-5 | 2/2 | 100% | 19893 | 2675 | $0.328 | 67.1 | 0 |
| claude-opus-4-6 | 2/2 | 100% | 16602 | 42 | $0.930 | 124.6 | 0 |
| claude-opus-4-7 | 2/2 | 100% | 20187 | 2504 | $1.090 | 128.1 | 0 |
| claude-opus-4-8 | 2/2 | 100% | 27592 | 10179 | $1.278 | 163.6 | 0 |
| claude-opus-5 | 2/2 | 100% | 25272 | 3516 | $1.156 | 149.8 | 0 |
| claude-opus-5-5 | 2/2 | 100% | 25569 | 4160 | $0.822 | 114.6 | 0 |
| claude-fable-5 | 2/2 | 100% | 19983 | 2233 | $1.922 | 118.6 | 0 |
| claude-fable-5-1 | 2/2 | 100% | 27196 | 1631 | $2.151 | 146.2 | 0 |
| claude-fable-5-2 | 2/2 | 100% | 45769 | 14145 | $2.730 | 216.2 | 0 |

## Mean output tokens per call, by category

| model | build_shell |
|---|---:|
| claude-haiku-4-5 | 26938 |
| claude-haiku-5-5 | 23684 |
| claude-sonnet-4-6 | 21842 |
| claude-sonnet-5 | 15860 |
| claude-sonnet-5-5 | 9946 |
| claude-opus-4-6 | 8301 |
| claude-opus-4-7 | 10094 |
| claude-opus-4-8 | 13796 |
| claude-opus-5 | 12636 |
| claude-opus-5-5 | 12784 |
| claude-fable-5 | 9992 |
| claude-fable-5-1 | 13598 |
| claude-fable-5-2 | 22884 |

## Failures

None.
