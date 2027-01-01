# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3738 |
| claude-opus-5-5 | available | 3712 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow_long | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 0/1 | 0% | 417899 | 99456 | $2.453 | 1252.5 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 292256 | 9186 | $4.508 | 726.7 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow_long |
|---|---:|
| claude-haiku-5-5 | 417899 |
| claude-opus-5-5 | 292256 |

## Failures

- claude-haiku-5-5 ceil_follow_long/six_changes: PASSED 466/468 | cr2 (own): 82/84
