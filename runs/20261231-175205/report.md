# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3340 |
| claude-opus-5-5 | available | 3315 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 14/18 | 78% | 397452 | 171180 | $0.563 | 175.9 | 0 |
| claude-opus-5-5 | 18/18 | 100% | 195890 | 43290 | $10.673 | 162.6 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 22081 |
| claude-opus-5-5 | 10883 |

## Failures

- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 10 guard tests fail
