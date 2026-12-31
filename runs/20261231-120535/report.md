# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1536 |
| claude-opus-5-5 | available | 1511 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1515 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 42/42 | 42/42 | 41/42 | 35/42 | 95% | 696569 | 625941 | $0.417 | 19.5 | 0 |
| claude-opus-5-5 | 42/42 | 42/42 | 40/42 | 40/42 | 98% | 308878 | 191276 | $8.511 | 19.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 1126 | 2112 | 3530 | 9818 |
| claude-opus-5-5 | 712 | 1259 | 2051 | 3332 |

## Failures

- claude-haiku-5-5 ceil_reason_L3/nested_1: FINAL was '31', expected '33'
- claude-opus-5-5 ceil_reason_L3/schedule_2: FINAL was '32', expected '31'
- claude-opus-5-5 ceil_reason_L3/schedule_2: FINAL was '32', expected '31'
- claude-haiku-5-5 ceil_reason_L4/ledger_1: FINAL was '45', expected '46'
- claude-haiku-5-5 ceil_reason_L4/ledger_2: FINAL was '185', expected '179'
- claude-opus-5-5 ceil_reason_L4/ledger_2: FINAL was '190', expected '179'
- claude-opus-5-5 ceil_reason_L4/ledger_2: FINAL was '182', expected '179'
- claude-haiku-5-5 ceil_reason_L4/nested_2: FINAL was '50', expected '78'
- claude-haiku-5-5 ceil_reason_L4/trace_1: FINAL was '333', expected '355'
- claude-haiku-5-5 ceil_reason_L4/trace_3: FINAL was '399', expected '317'
- claude-haiku-5-5 ceil_reason_L4/trace_3: FINAL was '399', expected '317'
- claude-haiku-5-5 ceil_reason_L4/track_1: FINAL was '2', expected '5'
