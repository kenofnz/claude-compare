# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1568 |
| claude-sonnet-5-5 | available | 1548 |
| claude-opus-5-5 | available | 1542 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/3 | 100% | 64991 | 5440 | $0.077 | 101.2 | 0 |
| claude-sonnet-5-5 | 3/3 | 100% | 52959 | 809 | $0.626 | 96.1 | 0 |
| claude-opus-5-5 | 3/3 | 100% | 56843 | 499 | $1.196 | 108.3 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow |
|---|---:|
| claude-haiku-5-5 | 21664 |
| claude-sonnet-5-5 | 17653 |
| claude-opus-5-5 | 18948 |

## Failures

None.
