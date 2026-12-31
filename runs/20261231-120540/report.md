# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1536 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 42/42 | 41/42 | 41/42 | 39/42 | 97% | 947855 | 867203 | $0.574 | 24.7 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 1320 | 2511 | 5166 | 13571 |

## Failures

- claude-haiku-5-5 ceil_reason_L2/ledger_3: FINAL was '245', expected '263'
- claude-haiku-5-5 ceil_reason_L3/ledger_3: FINAL was '420', expected '424'
- claude-haiku-5-5 ceil_reason_L4/ledger_2: FINAL was '180', expected '179'
- claude-haiku-5-5 ceil_reason_L4/nested_3: FINAL was '70', expected '43'
- claude-haiku-5-5 ceil_reason_L4/trace_2: FINAL was '510', expected '490'
