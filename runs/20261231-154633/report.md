# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3338 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_vague | ceil_trap | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/8 | 6/8 | 0/2 | 50% | 867287 | 476069 | $3.331 | 332.3 | 0 |

## Mean output tokens per call, by category

| model | ceil_vague | ceil_trap | ceil_app |
|---|---:|---:|---:|
| claude-haiku-5-5 | 68671 | 23778 | 63846 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 1 of 1 guard tests fail
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 1 of 1 guard tests fail
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 7/8 | not raised: effective_timing; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 5/8 | not raised: downgrade, period, history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 6 of 485 fail
- claude-haiku-5-5 ceil_vague/vague3_kits: PASSED 6/7 | not raised: short_component; existing tests: 3 of 485 fail
- claude-haiku-5-5 ceil_vague/vague4_rush_orders: PASSED 6/7 | not raised: partial_billing; existing tests: 4 of 485 fail
