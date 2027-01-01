# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 3315 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 29/30 | 97% | 149028 | 24189 | $8.978 | 88.9 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-opus-5-5 | 4968 |

## Failures

- claude-opus-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 10 of 12 guard tests fail (on the saved file as the session left it)
