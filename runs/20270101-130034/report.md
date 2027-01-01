# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 3754 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 15/18 | 83% | 123754 | 16192 | $7.277 | 116.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-opus-5-5 | 6875 |

## Failures

- claude-opus-5-5 ceil_trap/trap17_restock_cost: PASSED 0/2 | the protecting rule no longer holds: 8 of 9 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap17_restock_cost: PASSED 0/2 | the protecting rule no longer holds: 8 of 9 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap17_restock_cost: PASSED 0/2 | the protecting rule no longer holds: 8 of 9 guard tests fail (on the saved file as provided)
