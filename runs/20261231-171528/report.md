# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3340 |
| claude-opus-5-5 | available | 3315 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 4/6 | 67% | 484967 | 231001 | $2.158 | 422.2 | 0 |
| claude-opus-5-5 | 4/6 | 67% | 775500 | 4627 | $6.524 | 703.9 | 0 |

## Mean output tokens per call, by category

| model | ceil_change |
|---|---:|
| claude-haiku-5-5 | 80828 |
| claude-opus-5-5 | 129250 |

## Failures

- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 3 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-opus-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-opus-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged
