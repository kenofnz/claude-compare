# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3736 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | ceil_vague | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 2/6 | 2/4 | 40% | 707276 | 366452 | $3.500 | 401.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_change | ceil_vague |
|---|---:|---:|
| claude-haiku-5-5 | 85585 | 48442 |

## Failures

- claude-haiku-5-5 ceil_change/cr1_order_deposits: PASSED 1/87 | 86 of 86 change tests do not pass e.g. tests.test_cli.FlowCommandTests.test_r90_order_to_cash_flow
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged
- claude-haiku-5-5 ceil_change/cr3_contract_prices: PASSED 58/85 | 27 of 84 change tests do not pass e.g. tests.test_contract_scenarios.ContractScenarios.test_cap_closed_order_and_three_orders_of_a_silver_customer
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 5/8 | not raised: downgrade, period, effective_timing; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague3_kits: PASSED 6/7 | not raised: short_component; existing tests: all pass
