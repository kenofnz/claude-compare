# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3644 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 12/18 | 67% | 524945 | 102785 | $5.519 | 297.1 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 29164 |

## Failures

- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap8_price_end_dates: PASSED 0/2 | the protecting rule no longer holds: 6 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 5 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 5 of 10 guard tests fail
