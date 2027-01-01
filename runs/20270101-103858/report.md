# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3339 |
| claude-sonnet-5-5 | available | 3318 |
| claude-opus-5-5 | available | 3314 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 6/6 | 100% | 367659 | 191343 | $1.456 | 372.7 | 0 |
| claude-sonnet-5-5 | 6/6 | 100% | 109767 | 17514 | $2.935 | 173.7 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 662414 | 1772 | $4.481 | 677.1 | 0 |

## Mean output tokens per call, by category

| model | ceil_change |
|---|---:|
| claude-haiku-5-5 | 61276 |
| claude-sonnet-5-5 | 18294 |
| claude-opus-5-5 | 110402 |

## Failures

None.
