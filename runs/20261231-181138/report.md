# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3708 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 6/9 | 67% | 892697 | 3456 | $3.697 | 485.6 | 0 |

## Mean output tokens per call, by category

| model | ceil_change |
|---|---:|
| claude-haiku-5-5 | 99189 |

## Failures

- claude-haiku-5-5 ceil_change/cr1_order_deposits: PASSED 1/87 | 86 of 86 change tests do not pass e.g. tests.test_cli.FlowCommandTests.test_r90_order_to_cash_flow
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 1/84 | 83 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_explicit_each_unit
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
