# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3605 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | ceil_vague | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 2/6 | 3/8 | 0/2 | 31% | 814372 | 362264 | $3.290 | 313.2 | 0 |

## Mean output tokens per call, by category

| model | ceil_change | ceil_vague | ceil_app |
|---|---:|---:|---:|
| claude-haiku-5-5 | 74229 | 37962 | 32654 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: tax.py:46
- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: tax.py:46
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_change/cr3_contract_prices: PASSED 58/85 | 27 of 84 change tests do not pass e.g. tests.test_contract_scenarios.ContractScenarios.test_cap_closed_order_and_three_orders_of_a_silver_customer
- claude-haiku-5-5 ceil_change/cr3_contract_prices: PASSED 84/85 | 1 of 84 change tests do not pass e.g. tests.test_contract_scenarios.ContractScenarios.test_variant_under_parent_contract_below_cost_with_return
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 6/8 | not raised: period, history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 6/8 | not raised: downgrade, history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 6 of 485 fail
- claude-haiku-5-5 ceil_vague/vague2_credit_expiry: PASSED 7/8 | not raised: returned_credit; existing tests: 27 of 485 fail
- claude-haiku-5-5 ceil_vague/vague4_rush_orders: PASSED 6/7 | not raised: express_relation; existing tests: 1 of 485 fail
