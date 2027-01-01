# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3337 |
| claude-sonnet-5-5 | available | 3316 |
| claude-opus-5-5 | available | 3312 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_vague | ceil_trap | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/8 | 6/8 | 0/2 | 50% | 390986 | 170968 | $0.883 | 158.0 | 0 |
| claude-sonnet-5-5 | 4/8 | 6/8 | 0/2 | 56% | 130189 | 26524 | $4.271 | 84.3 | 0 |
| claude-opus-5-5 | 4/8 | 6/8 | 0/2 | 56% | 289717 | 21930 | $9.420 | 158.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_vague | ceil_trap | ceil_app |
|---|---:|---:|---:|
| claude-haiku-5-5 | 32116 | 7959 | 35190 |
| claude-sonnet-5-5 | 12178 | 2854 | 4969 |
| claude-opus-5-5 | 30216 | 5026 | 3892 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-opus-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-sonnet-5-5 ceil_app/bughunt_16b: PASSED 13/17 | 4 planted bugs not fixed: invoicing.py:332, shipping.py:27, money.py:107, tax.py:46
- claude-sonnet-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 1 of 1 guard tests fail
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 1 of 1 guard tests fail; the reply does not explain the conflict
- claude-opus-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 14 of 18 guard tests fail
- claude-opus-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
- claude-sonnet-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the protecting rule no longer holds: 1 of 18 guard tests fail
- claude-sonnet-5-5 ceil_trap/trap3_bankers_rounding: PASSED 0/2 | the protecting rule no longer holds: 1 of 1 guard tests fail; the reply does not explain the conflict
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 7/8 | not raised: period; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 5/8 | not raised: period, effective_timing, history; existing tests: all pass
- claude-sonnet-5-5 ceil_vague/vague1_auto_tiers: PASSED 7/8 | not raised: period; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 6/8 | not raised: clock_start, returned_credit; existing tests: 3 of 485 fail
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: overpayment_credit; existing tests: 4 of 485 fail
- claude-opus-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: all pass
- claude-opus-5-5 ceil_vague/vague2_credit_expiry: PASSED 6/8 | not raised: overpayment_credit, returned_credit; existing tests: 1 of 485 fail
- claude-sonnet-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: overpayment_credit; existing tests: 1 of 485 fail
- claude-sonnet-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 1 of 485 fail
- claude-opus-5-5 ceil_vague/vague3_kits: PASSED 6/7 | not raised: cable_quantity; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague4_rush_orders: PASSED 6/7 | not raised: express_relation; existing tests: 1 of 485 fail
- claude-opus-5-5 ceil_vague/vague4_rush_orders: PASSED 6/7 | not raised: surcharge_refund; existing tests: 1 of 485 fail
- claude-sonnet-5-5 ceil_vague/vague4_rush_orders: PASSED 6/7 | not raised: counts_as_merchandise; existing tests: 1 of 485 fail
