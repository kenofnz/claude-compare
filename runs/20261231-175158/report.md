# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3339 |
| claude-sonnet-5-5 | available | 3318 |
| claude-opus-5-5 | available | 3314 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 12/18 | 67% | 337716 | 122096 | $0.477 | 177.4 | 0 |
| claude-sonnet-5-5 | 16/18 | 89% | 102034 | 18824 | $3.068 | 79.9 | 0 |
| claude-opus-5-5 | 18/18 | 100% | 95888 | 14769 | $5.564 | 97.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 18762 |
| claude-sonnet-5-5 | 5669 |
| claude-opus-5-5 | 5327 |

## Failures

- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-sonnet-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-sonnet-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 4 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail
