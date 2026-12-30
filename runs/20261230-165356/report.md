# Claude model comparison via Claude Code (effort=workflow, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| routed | available | 4768 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | coding_hard | build_shell | integration | sql_engine | finetune_diagnosis | media_tool | keyframe_tool | media_hi | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| routed | 10/10 | 2/2 | 2/2 | 2/2 | 18/18 | 24/24 | 10/12 | 21/24 | 95% | 441075 | 261638 | $0.749 | 29.4 | 0 |

## Mean output tokens per call, by category

| model | coding_hard | build_shell | integration | sql_engine | finetune_diagnosis | media_tool | keyframe_tool | media_hi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| routed | 619 | 20418 | 39648 | 93942 | 540 | 1431 | 1144 | 2878 |

## Failures

- routed keyframe_tool/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- routed keyframe_tool/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- routed media_hi/continuity: FINAL was '8', expected '9'
- routed media_hi/continuity: FINAL was '8', expected '9'
- routed media_hi/glitch: FINAL was '14', expected '11'
