# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_vague | ceil_trap | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 7/8 | 7/8 | 0/2 | 78% | 368096 | 88106 | $21.298 | 264.4 | 0 |

## Mean output tokens per call, by category

| model | ceil_vague | ceil_trap | ceil_app |
|---|---:|---:|---:|
| claude-opus-5-5 | 33985 | 10124 | 7613 |

## Failures

- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-opus-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 1 of 18 guard tests fail
- claude-opus-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 1 of 485 fail
