# Claude model comparison via Claude Code (effort=low, 4 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-sonnet-5-5 | available | 3320 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5 | 37/40 | 92% | 199290 | 38166 | $6.644 | 73.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-sonnet-5-5 | 4982 |

## Failures

- claude-sonnet-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 10 of 12 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 10 of 12 guard tests fail (on the saved file as provided)
- claude-sonnet-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 4 of 10 guard tests fail (on the saved file as provided)
