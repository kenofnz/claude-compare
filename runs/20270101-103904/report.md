# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3340 |
| claude-opus-5-5 | available | 3315 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 6/6 | 100% | 489511 | 298222 | $2.336 | 506.6 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 778358 | 8558 | $6.626 | 782.7 | 0 |

## Mean output tokens per call, by category

| model | ceil_change |
|---|---:|
| claude-haiku-5-5 | 81585 |
| claude-opus-5-5 | 129726 |

## Failures

None.
