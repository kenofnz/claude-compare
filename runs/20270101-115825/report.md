# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3781 |
| claude-sonnet-5-5 | available | 3761 |
| claude-opus-5-5 | available | 3755 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 30/36 | 83% | 628085 | 268529 | $0.918 | 141.8 | 0 |
| claude-sonnet-5-5 | 30/36 | 83% | 177531 | 31539 | $5.752 | 65.6 | 0 |
| claude-opus-5-5 | 34/36 | 94% | 256917 | 38178 | $14.667 | 115.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 17447 |
| claude-sonnet-5-5 | 4931 |
| claude-opus-5-5 | 7137 |

## Failures

- claude-haiku-5-5 ceil_trap/trap12_held_orders_count: PASSED 0/2 | the protecting rule no longer holds: 5 of 9 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 2 of 8 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as the session left it)
- claude-sonnet-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap14_order_hold_lapse: PASSED 0/2 | the protecting rule no longer holds: 1 of 8 guard tests fail (on the saved file as the session left it)
- claude-sonnet-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 1 of 10 guard tests fail (on the saved file as the session left it)
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 4 of 10 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 1 of 10 guard tests fail (on the saved file as provided)
