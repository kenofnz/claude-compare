# Claude model comparison via Claude Code (effort=workflow, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| routed | available | 5672 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | coding_hard | build_shell | integration | sql_engine | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| routed | 10/10 | 2/2 | 2/2 | 2/2 | 100% | 568703 | 824 | $2.620 | 182.5 | 0 |

## Mean output tokens per call, by category

| model | coding_hard | build_shell | integration | sql_engine |
|---|---:|---:|---:|---:|
| routed | 604 | 34922 | 59054 | 187355 |

## Failures

None.
