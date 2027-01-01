# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_fresh_L5 | ceil_reason_fresh_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 18/18 | 18/18 | 100% | 285586 | 14352 | $11.144 | 68.2 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_fresh_L5 | ceil_reason_fresh_L6 |
|---|---:|---:|
| claude-opus-5-5 | 5264 | 10602 |

## Failures

None.
