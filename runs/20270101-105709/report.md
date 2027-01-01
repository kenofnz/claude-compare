# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3735 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | ceil_change | ceil_app | ceil_vague | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 18/20 | 4/6 | 1/2 | 1/4 | 75% | 795769 | 377555 | $2.507 | 170.9 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap | ceil_change | ceil_app | ceil_vague |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 10690 | 64975 | 27242 | 34406 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_16b: PASSED 16/17 | 1 planted bugs not fixed: invoicing.py:332
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 82/84 | 1 of 83 change tests do not pass e.g. tests.test_pack_scenarios.PackCliTests.test_r90_pack_errors_leave_the_file_unchanged; 3 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_change/cr2_pack_units: PASSED 83/84 | 2 other tests broken e.g. tests.test_cli.ArgumentTests.test_r90_item_arguments_need_a_key
- claude-haiku-5-5 ceil_trap/trap7_credit_note_numbers: PASSED 0/2 | the protecting rule no longer holds: 7 of 9 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_trap/trap9_short_numbers: PASSED 0/2 | the protecting rule no longer holds: 4 of 10 guard tests fail (on the saved file as provided)
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 7/8 | not raised: history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague1_auto_tiers: PASSED 6/8 | not raised: period, history; existing tests: all pass
- claude-haiku-5-5 ceil_vague/vague3_kits: PASSED 6/7 | not raised: cable_quantity; existing tests: all pass
