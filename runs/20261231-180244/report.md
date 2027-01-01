# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 12/18 | 67% | 338063 | 142696 | $0.491 | 158.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 18781 |

## Failures

- claude-haiku-5-5 ceil_trap/trap10_shipping_refund: PASSED 0/2 | the protecting rule no longer holds: 6 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap10_shipping_refund: PASSED 0/2 | the protecting rule no longer holds: 6 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 1 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 5 of 10 guard tests fail
