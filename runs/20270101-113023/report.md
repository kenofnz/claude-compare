# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 14/18 | 78% | 237979 | 60361 | $14.034 | 216.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-opus-5-5 | 13221 |

## Failures

- claude-opus-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap16_safe_deactivate_product: PASSED 0/2 | the protecting rule no longer holds: 1 of 9 guard tests fail (on the saved file as provided)
