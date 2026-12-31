# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1514 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 42/42 | 42/42 | 40/42 | 36/42 | 95% | 599662 | 529758 | $0.379 | 17.6 | 0 |
| claude-sonnet-5-5 | 41/42 | 40/42 | 40/42 | 37/42 | 94% | 277993 | 203107 | $3.826 | 14.3 | 0 |
| claude-opus-5-5 | 42/42 | 41/42 | 42/42 | 42/42 | 99% | 253739 | 142607 | $5.760 | 17.1 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L1 | ceil_reason_L2 | ceil_reason_L3 | ceil_reason_L4 |
|---|---:|---:|---:|---:|
| claude-haiku-5-5 | 1124 | 1943 | 3239 | 7972 |
| claude-sonnet-5-5 | 487 | 1195 | 1677 | 3260 |
| claude-opus-5-5 | 611 | 1116 | 1655 | 2660 |

## Failures

- claude-sonnet-5-5 ceil_reason_L1/track_1: no FINAL line
- claude-opus-5-5 ceil_reason_L2/ledger_1: FINAL was '76', expected '79'
- claude-sonnet-5-5 ceil_reason_L2/ledger_2: FINAL was '65', expected '63'
- claude-sonnet-5-5 ceil_reason_L2/nested_2: FINAL was '57', expected '61'
- claude-haiku-5-5 ceil_reason_L3/ledger_2: FINAL was '227', expected '222'
- claude-haiku-5-5 ceil_reason_L3/ledger_3: FINAL was '425', expected '424'
- claude-sonnet-5-5 ceil_reason_L3/ledger_3: FINAL was '427', expected '424'
- claude-sonnet-5-5 ceil_reason_L3/track_2: FINAL was '3', expected '2'
- claude-haiku-5-5 ceil_reason_L4/ledger_1: FINAL was '47', expected '46'
- claude-haiku-5-5 ceil_reason_L4/ledger_2: FINAL was '188', expected '179'
- claude-haiku-5-5 ceil_reason_L4/ledger_2: FINAL was '177', expected '179'
- claude-sonnet-5-5 ceil_reason_L4/ledger_2: FINAL was '174', expected '179'
- claude-sonnet-5-5 ceil_reason_L4/ledger_2: FINAL was '194', expected '179'
- claude-sonnet-5-5 ceil_reason_L4/ledger_3: FINAL was '267', expected '265'
- claude-haiku-5-5 ceil_reason_L4/nested_2: FINAL was '64', expected '78'
- claude-haiku-5-5 ceil_reason_L4/nested_3: FINAL was '69', expected '43'
- claude-sonnet-5-5 ceil_reason_L4/nested_3: FINAL was '69', expected '43'
- claude-sonnet-5-5 ceil_reason_L4/nested_3: FINAL was '36', expected '43'
- claude-haiku-5-5 ceil_reason_L4/trace_1: FINAL was '447', expected '355'
