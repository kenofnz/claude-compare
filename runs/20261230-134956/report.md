# Claude model comparison via Claude Code (effort=workflow, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| routed | available | 5625 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | coding_hard | build_shell | integration | sql_engine | research | accuracy | architecture accuracy | architecture overall | story_writing accuracy | story_writing overall | long_fiction accuracy | long_fiction overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| routed | 5/5 | 1/1 | 1/1 | 1/1 | 3/3 | 100% | n/a | n/a | n/a | n/a | n/a | n/a | 259040 | 45981 | $0.677 | 81.4 | 0 |

## Mean output tokens per call, by category

| model | coding_hard | build_shell | integration | sql_engine | architecture | research | story_writing | long_fiction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| routed | 646 | 14163 | 48192 | 145712 | 8382 | 598 | 3753 | 21677 |

## Failures

None.
