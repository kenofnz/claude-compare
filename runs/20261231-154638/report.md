# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_tool_L5 | ceil_reason_tool_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 19/21 | 21/21 | 95% | 299919 | 81107 | $0.334 | 34.6 | 0 |
| claude-sonnet-5-5 | 21/21 | 21/21 | 100% | 190314 | 9495 | $4.546 | 34.8 | 0 |
| claude-opus-5-5 | 21/21 | 20/21 | 98% | 180103 | 8059 | $8.354 | 43.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_tool_L5 | ceil_reason_tool_L6 |
|---|---:|---:|
| claude-haiku-5-5 | 5419 | 8863 |
| claude-sonnet-5-5 | 3267 | 5796 |
| claude-opus-5-5 | 3099 | 5477 |

## Failures

- claude-haiku-5-5 ceil_reason_tool_L5/graph_1: FINAL was '45', expected '40'
- claude-haiku-5-5 ceil_reason_tool_L5/track_2: FINAL was '8', expected '7'
- claude-opus-5-5 ceil_reason_tool_L6/nested_2: FINAL was '46', expected '54'
