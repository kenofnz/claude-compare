# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 1/2 | 50% | 17569 | 3240 | $2.081 | 179.9 | 0 |

## Mean output tokens per call, by category

| model | ceil_app |
|---|---:|
| claude-opus-5-5 | 8784 |

## Failures

- claude-opus-5-5 ceil_app/bughunt_14c: PASSED 14/15 | 1 planted bugs not fixed: invoicing.py:329
