# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3739 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_app | ceil_change | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 0/2 | 5/6 | 62% | 468419 | 264598 | $1.898 | 360.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_app | ceil_change |
|---|---:|---:|
| claude-haiku-5-5 | 37754 | 65485 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_14c: PASSED 13/15 | 2 planted bugs not fixed: invoicing.py:329, inventory.py:74
- claude-haiku-5-5 ceil_app/bughunt_14c: PASSED 14/15 | 1 planted bugs not fixed: invoicing.py:329
- claude-haiku-5-5 ceil_change/cr5_backorder_substitution: PASSED 59/67 | 8 of 66 change tests do not pass e.g. tests.test_substitution.ReportTests.test_r93_row_follows_the_line_through_shipping
