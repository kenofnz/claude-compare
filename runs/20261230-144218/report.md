# Claude model comparison via Claude Code (effort=workflow, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| routed | available | 5676 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | coding_hard | build_shell | integration | sql_engine | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| routed | 10/10 | 2/2 | 2/2 | 1/2 | 94% | 434468 | 2167 | $1.554 | 129.0 | 0 |

## Mean output tokens per call, by category

| model | coding_hard | build_shell | integration | sql_engine |
|---|---:|---:|---:|---:|
| routed | 290 | 35500 | 34800 | 145484 |

## Failures

- routed sql_engine/minisql: forbidden module used in minisql/__init__.py
