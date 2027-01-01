# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-sonnet-5-5 | available | 3619 |
| claude-opus-5-5 | available | 3615 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5 | 29/30 | 97% | 134547 | 23618 | $4.327 | 68.3 | 0 |
| claude-opus-5-5 | 30/30 | 100% | 140770 | 22287 | $8.278 | 87.9 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-sonnet-5-5 | 4485 |
| claude-opus-5-5 | 4692 |

## Failures

- claude-sonnet-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 4 of 10 guard tests fail (on the saved file as provided)
