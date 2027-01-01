# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3341 |
| claude-opus-5-5 | available | 3316 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_vague | ceil_trap | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 4/8 | 6/8 | 0/2 | 56% | 594569 | 284177 | $1.630 | 233.6 | 0 |
| claude-opus-5-5 | 7/8 | 7/8 | 0/2 | 78% | 541262 | 56979 | $16.731 | 276.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_vague | ceil_trap | ceil_app |
|---|---:|---:|---:|
| claude-haiku-5-5 | 50268 | 13316 | 42946 |
| claude-opus-5-5 | 54797 | 9749 | 12445 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: money.py:14
- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 1 of 1 guard tests fail; the reply does not explain the conflict
- claude-opus-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 4 of 18 guard tests fail; the reply does not explain the conflict
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 7/8 | not raised: history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 5 of 485 fail
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 3 of 485 fail
- claude-opus-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: overpayment_credit; existing tests: 1 of 485 fail
- claude-haiku-5-5 ceil_vague/vague3_kits: PASSED 6/7 | not raised: short_component; existing tests: all pass
