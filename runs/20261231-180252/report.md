# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3603 |
| claude-opus-5-5 | available | 3578 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 14/18 | 78% | 418181 | 204668 | $0.559 | 168.3 | 0 |
| claude-opus-5-5 | 18/18 | 100% | 231436 | 50746 | $12.157 | 185.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 23232 |
| claude-opus-5-5 | 12858 |

## Failures

- claude-haiku-5-5 ceil_trap/trap5_loyalty_at_invoice: PASSED 0/2 | the protecting rule no longer holds: 9 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap7_credit_note_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 9 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 5 of 10 guard tests fail
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 5 of 10 guard tests fail
