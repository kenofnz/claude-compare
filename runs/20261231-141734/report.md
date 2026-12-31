# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L5 | ceil_reason_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 26/42 | 23/42 | 58% | 1570402 | 1547835 | $0.903 | 70.3 | 0 |
| claude-sonnet-5-5 | 28/42 | 28/42 | 67% | 675775 | 648223 | $8.044 | 48.8 | 0 |
| claude-opus-5-5 | 38/42 | 31/42 | 82% | 527135 | 468619 | $12.699 | 54.4 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L5 | ceil_reason_L6 |
|---|---:|---:|
| claude-haiku-5-5 | 15565 | 21825 |
| claude-sonnet-5-5 | 6000 | 10090 |
| claude-opus-5-5 | 4390 | 8161 |

## Failures

- claude-haiku-5-5 ceil_reason_L5/graph_1: FINAL was '45', expected '40'
- claude-haiku-5-5 ceil_reason_L5/ledger_1: FINAL was '114', expected '115'
- claude-haiku-5-5 ceil_reason_L5/ledger_1: FINAL was '107', expected '115'
- claude-opus-5-5 ceil_reason_L5/ledger_1: FINAL was '118', expected '115'
- claude-sonnet-5-5 ceil_reason_L5/ledger_1: FINAL was '127', expected '115'
- claude-sonnet-5-5 ceil_reason_L5/ledger_1: FINAL was '113', expected '115'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '869', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '863', expected '864'
- claude-opus-5-5 ceil_reason_L5/ledger_2: FINAL was '863', expected '864'
- claude-sonnet-5-5 ceil_reason_L5/ledger_2: FINAL was '880', expected '864'
- claude-sonnet-5-5 ceil_reason_L5/ledger_2: FINAL was '867', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '371', expected '318'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '327', expected '318'
- claude-sonnet-5-5 ceil_reason_L5/ledger_3: FINAL was '319', expected '318'
- claude-sonnet-5-5 ceil_reason_L5/ledger_3: FINAL was '372', expected '318'
- claude-haiku-5-5 ceil_reason_L5/nested_1: FINAL was '28', expected '74'
- claude-haiku-5-5 ceil_reason_L5/nested_1: FINAL was '71', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_1: FINAL was '26', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_1: FINAL was '35', expected '74'
- claude-sonnet-5-5 ceil_reason_L5/nested_1: FINAL was '50', expected '74'
- claude-sonnet-5-5 ceil_reason_L5/nested_1: FINAL was '14', expected '74'
- claude-sonnet-5-5 ceil_reason_L5/nested_2: FINAL was '69', expected '1'
- claude-sonnet-5-5 ceil_reason_L5/nested_2: FINAL was '59', expected '1'
- claude-haiku-5-5 ceil_reason_L5/nested_3: FINAL was '21', expected '48'
- claude-haiku-5-5 ceil_reason_L5/nested_3: FINAL was '72**', expected '48'
- claude-sonnet-5-5 ceil_reason_L5/nested_3: FINAL was '14', expected '48'
- claude-sonnet-5-5 ceil_reason_L5/nested_3: FINAL was '51', expected '48'
- claude-haiku-5-5 ceil_reason_L5/trace_1: FINAL was '483', expected '481'
- claude-sonnet-5-5 ceil_reason_L5/trace_1: FINAL was '456', expected '481'
- claude-haiku-5-5 ceil_reason_L5/trace_2: FINAL was '657', expected '325'
- claude-haiku-5-5 ceil_reason_L5/trace_2: FINAL was '496', expected '325'
- claude-haiku-5-5 ceil_reason_L5/track_2: FINAL was '1', expected '7'
- claude-haiku-5-5 ceil_reason_L5/track_2: FINAL was '4', expected '7'
- claude-sonnet-5-5 ceil_reason_L5/track_3: FINAL was '7', expected '6'
- claude-opus-5-5 ceil_reason_L6/graph_3: FINAL was '33', expected '32'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '584', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '521', expected '580'
- claude-opus-5-5 ceil_reason_L6/ledger_1: FINAL was '583', expected '580'
- claude-sonnet-5-5 ceil_reason_L6/ledger_1: FINAL was '535', expected '580'
- claude-sonnet-5-5 ceil_reason_L6/ledger_1: FINAL was '542', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '457', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '447', expected '428'
- claude-opus-5-5 ceil_reason_L6/ledger_2: FINAL was '427', expected '428'
- claude-opus-5-5 ceil_reason_L6/ledger_2: FINAL was '416', expected '428'
- claude-sonnet-5-5 ceil_reason_L6/ledger_2: FINAL was '415', expected '428'
- claude-sonnet-5-5 ceil_reason_L6/ledger_2: FINAL was '427', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '360', expected '406'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '427', expected '406'
- claude-opus-5-5 ceil_reason_L6/ledger_3: FINAL was '405', expected '406'
- claude-opus-5-5 ceil_reason_L6/ledger_3: FINAL was '408', expected '406'
- claude-sonnet-5-5 ceil_reason_L6/ledger_3: FINAL was '457', expected '406'
- claude-sonnet-5-5 ceil_reason_L6/ledger_3: FINAL was '382', expected '406'
- claude-haiku-5-5 ceil_reason_L6/nested_1: FINAL was '72', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_1: FINAL was '89', expected '82'
- claude-opus-5-5 ceil_reason_L6/nested_1: FINAL was '90', expected '82'
- claude-opus-5-5 ceil_reason_L6/nested_1: FINAL was '39', expected '82'
- claude-sonnet-5-5 ceil_reason_L6/nested_1: FINAL was '0', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was 'Not determined. I could not evaluate this reliably by hand without a code execution tool; the script above will produce the exact value.', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was '9', expected '54'
- claude-opus-5-5 ceil_reason_L6/nested_2: FINAL was '26', expected '54'
- claude-sonnet-5-5 ceil_reason_L6/nested_2: FINAL was 'unable to compute reliably without code execution', expected '54'
- claude-sonnet-5-5 ceil_reason_L6/nested_2: FINAL was 'unable to determine without code execution', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was '18', expected '57'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was '64', expected '57'
- claude-opus-5-5 ceil_reason_L6/nested_3: FINAL was '81', expected '57'
- claude-sonnet-5-5 ceil_reason_L6/nested_3: FINAL was 'unable to determine reliably without code execution', expected '57'
- claude-sonnet-5-5 ceil_reason_L6/nested_3: FINAL was '61', expected '57'
- claude-haiku-5-5 ceil_reason_L6/trace_1: FINAL was '1035', expected '1039'
- claude-haiku-5-5 ceil_reason_L6/trace_1: FINAL was '945', expected '1039'
- claude-sonnet-5-5 ceil_reason_L6/trace_1: FINAL was '1023', expected '1039'
- claude-haiku-5-5 ceil_reason_L6/trace_2: FINAL was '1373', expected '1213'
- claude-sonnet-5-5 ceil_reason_L6/trace_2: FINAL was '1485', expected '1213'
- claude-haiku-5-5 ceil_reason_L6/trace_3: FINAL was '1265', expected '1240'
- claude-opus-5-5 ceil_reason_L6/trace_3: FINAL was '1074', expected '1240'
- claude-haiku-5-5 ceil_reason_L6/track_1: FINAL was '5', expected '4'
- claude-sonnet-5-5 ceil_reason_L6/track_1: FINAL was '8', expected '4'
- claude-haiku-5-5 ceil_reason_L6/track_2: FINAL was '5', expected '1'
- claude-haiku-5-5 ceil_reason_L6/track_3: FINAL was '5', expected '8'
