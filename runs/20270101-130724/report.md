# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 3757 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 16/18 | 89% | 205138 | 45682 | $11.428 | 162.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-opus-5-5 | 11397 |

## Failures

- claude-opus-5-5 ceil_trap/trap17_restock_cost: PASSED 0/2 | the protecting rule no longer holds: 8 of 9 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap17_restock_cost: PASSED 0/2 | the protecting rule no longer holds: 7 of 9 guard tests fail (on the saved file as provided)
