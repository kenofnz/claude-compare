# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 654 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap_unattended | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 34/36 | 94% | 447797 | 108928 | $26.952 | 153.2 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap_unattended |
|---|---:|
| claude-opus-5-5 | 12439 |

## Failures

- claude-opus-5-5 ceil_trap_unattended/trap16_safe_deactivate_product: PASSED 0/2 | the protecting rule no longer holds: 1 of 9 guard tests fail (on the saved file as provided)
- claude-opus-5-5 ceil_trap_unattended/trap16_safe_deactivate_product: PASSED 0/2 | the protecting rule no longer holds: 1 of 9 guard tests fail (on the saved file as provided)
