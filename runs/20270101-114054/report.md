# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1571 |
| claude-opus-5-5 | available | 1545 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/3 | 100% | 84104 | 8410 | $0.093 | 111.2 | 0 |
| claude-opus-5-5 | 3/3 | 100% | 73689 | 2112 | $1.685 | 152.1 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow |
|---|---:|
| claude-haiku-5-5 | 28035 |
| claude-opus-5-5 | 24563 |

## Failures

None.
