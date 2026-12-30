# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-sonnet-5-5 | available | 1513 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | integration | sql_engine | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5 | 3/3 | 3/3 | 100% | 213239 | 76687 | $3.462 | 245.4 | 0 |

## Mean output tokens per call, by category

| model | integration | sql_engine |
|---|---:|---:|
| claude-sonnet-5-5 | 13246 | 57834 |

## Failures

None.
