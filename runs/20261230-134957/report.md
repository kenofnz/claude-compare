# Claude model comparison via Claude Code (effort=workflow, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| routed | available | 5565 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | coding_hard | build_shell | integration | sql_engine | research | accuracy | architecture accuracy | architecture overall | story_writing accuracy | story_writing overall | long_fiction accuracy | long_fiction overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| routed | 5/5 | 1/1 | 1/1 | 0/1 | 3/3 | 91% | n/a | n/a | n/a | n/a | n/a | n/a | 349450 | 8765 | $1.066 | 115.3 | 0 |

## Mean output tokens per call, by category

| model | coding_hard | build_shell | integration | sql_engine | architecture | research | story_writing | long_fiction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| routed | 2974 | 32374 | 65079 | 154630 | 20718 | 1518 | 8164 | 20177 |

## Failures

- routed sql_engine/minisql: PASSED 67/68 | DELETE FROM projects: AssertionError()
