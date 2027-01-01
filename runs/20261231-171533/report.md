# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1534 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/6 | 50% | 461610 | 231022 | $2.314 | 422.6 | 0 |

## Mean output tokens per call, by category

| model | ceil_change |
|---|---:|
| claude-haiku-5-5 | 76935 |

## Failures

- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 3 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_change/cr3_contract_prices: PASSED 58/85 | 27 of 84 change tests do not pass e.g. tests.test_contract_scenarios.ContractScenarios.test_cap_closed_order_and_three_orders_of_a_silver_customer
