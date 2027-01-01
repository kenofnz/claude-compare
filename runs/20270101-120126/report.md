# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1569 |
| claude-opus-5-5 | available | 1543 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow_long | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 0/1 | 0% | 319176 | 85154 | $2.047 | 1097.3 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 312616 | 18289 | $6.637 | 1266.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow_long |
|---|---:|
| claude-haiku-5-5 | 319176 |
| claude-opus-5-5 | 312616 |

## Failures

- claude-haiku-5-5 ceil_follow_long/six_changes: PASSED 467/468 | cr2 (own): 83/84
