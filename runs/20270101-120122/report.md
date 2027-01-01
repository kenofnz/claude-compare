# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1570 |
| claude-sonnet-5-5 | available | 1550 |
| claude-opus-5-5 | available | 1544 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow_long | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 0/1 | 0% | 418286 | 49758 | $1.803 | 1079.3 | 0 |
| claude-sonnet-5-5 | 1/1 | 100% | 226975 | 19921 | $2.689 | 642.7 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 309566 | 511 | $4.832 | 807.6 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow_long |
|---|---:|
| claude-haiku-5-5 | 418286 |
| claude-sonnet-5-5 | 226975 |
| claude-opus-5-5 | 309566 |

## Failures

- claude-haiku-5-5 ceil_follow_long/six_changes: PASSED 466/468 | cr2 (own): 82/84
