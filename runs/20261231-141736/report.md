# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1533 |
| claude-opus-5-5 | available | 1508 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L5 | ceil_reason_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 32/42 | 25/42 | 68% | 2202413 | 2176469 | $1.193 | 97.8 | 0 |
| claude-opus-5-5 | 38/42 | 32/42 | 83% | 646141 | 585362 | $13.779 | 63.3 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L5 | ceil_reason_L6 |
|---|---:|---:|
| claude-haiku-5-5 | 19731 | 32707 |
| claude-opus-5-5 | 5391 | 9994 |

## Failures

- claude-haiku-5-5 ceil_reason_L5/ledger_1: FINAL was '114', expected '115'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '859', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '861', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '324', expected '318'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '367', expected '318'
- claude-opus-5-5 ceil_reason_L5/ledger_3: FINAL was '319', expected '318'
- claude-haiku-5-5 ceil_reason_L5/nested_1: FINAL was '5', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_1: FINAL was '56', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_1: FINAL was '41', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_2: FINAL was '58', expected '1'
- claude-haiku-5-5 ceil_reason_L5/nested_3: FINAL was '77', expected '48'
- claude-haiku-5-5 ceil_reason_L5/nested_3: FINAL was '29', expected '48'
- claude-haiku-5-5 ceil_reason_L5/trace_2: FINAL was '469', expected '325'
- claude-haiku-5-5 ceil_reason_L5/track_1: FINAL was '5', expected '2'
- claude-opus-5-5 ceil_reason_L6/graph_3: FINAL was '33', expected '32'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '573', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '574', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '519', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '413', expected '428'
- claude-opus-5-5 ceil_reason_L6/ledger_2: FINAL was '433', expected '428'
- claude-opus-5-5 ceil_reason_L6/ledger_2: FINAL was '427', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '401', expected '406'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '378', expected '406'
- claude-opus-5-5 ceil_reason_L6/ledger_3: FINAL was '404', expected '406'
- claude-haiku-5-5 ceil_reason_L6/nested_1: FINAL was '85', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_1: FINAL was "not determined. I couldn't evaluate this reliably by hand.", expected '82'
- claude-opus-5-5 ceil_reason_L6/nested_1: FINAL was '9', expected '82'
- claude-opus-5-5 ceil_reason_L6/nested_1: FINAL was '63', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was '17', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was '6', expected '54'
- claude-opus-5-5 ceil_reason_L6/nested_2: FINAL was '7', expected '54'
- claude-opus-5-5 ceil_reason_L6/nested_2: FINAL was '26', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was 'unable to determine reliably by hand; the script above will compute it exactly.', expected '57'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was '49', expected '57'
- claude-opus-5-5 ceil_reason_L6/nested_3: FINAL was '91', expected '57'
- claude-opus-5-5 ceil_reason_L6/nested_3: FINAL was '91', expected '57'
- claude-haiku-5-5 ceil_reason_L6/trace_2: FINAL was '1295', expected '1213'
- claude-haiku-5-5 ceil_reason_L6/trace_3: FINAL was '959', expected '1240'
- claude-haiku-5-5 ceil_reason_L6/track_1: FINAL was 'Undetermined (I could not reliably simulate all 1000 steps by hand)', expected '4'
- claude-haiku-5-5 ceil_reason_L6/track_1: FINAL was 'unable to determine reliably without executing the simulation', expected '4'
- claude-haiku-5-5 ceil_reason_L6/track_3: FINAL was '2', expected '8'
