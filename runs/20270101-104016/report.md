# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_quiet_L5 | ceil_reason_quiet_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 18/18 | 18/18 | 100% | 389830 | 117413 | $0.394 | 48.3 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_quiet_L5 | ceil_reason_quiet_L6 |
|---|---:|---:|
| claude-haiku-5-5 | 8341 | 13316 |

## Failures

None.
