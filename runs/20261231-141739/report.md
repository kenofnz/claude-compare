# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-opus-5-5 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_reason_L5 | ceil_reason_L6 | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 34/42 | 29/42 | 75% | 3161762 | 3130042 | $1.669 | 144.4 | 1 |
| claude-opus-5-5 | 40/42 | 33/42 | 87% | 776137 | 709779 | $15.847 | 75.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_reason_L5 | ceil_reason_L6 |
|---|---:|---:|
| claude-haiku-5-5 | 25329 | 49951 |
| claude-opus-5-5 | 6035 | 12445 |

## Failures

- claude-haiku-5-5 ceil_reason_L5/ledger_1: FINAL was '114', expected '115'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '812', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_2: FINAL was '815', expected '864'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '315', expected '318'
- claude-haiku-5-5 ceil_reason_L5/ledger_3: FINAL was '319', expected '318'
- claude-haiku-5-5 ceil_reason_L5/nested_1: FINAL was '35', expected '74'
- claude-opus-5-5 ceil_reason_L5/nested_1: FINAL was '52', expected '74'
- claude-haiku-5-5 ceil_reason_L5/nested_2: FINAL was '31', expected '1'
- claude-opus-5-5 ceil_reason_L5/nested_2: FINAL was '58', expected '1'
- claude-haiku-5-5 ceil_reason_L5/nested_3: FINAL was '44', expected '48'
- claude-opus-5-5 ceil_reason_L6/graph_3: FINAL was '33', expected '32'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '478', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_1: FINAL was '463', expected '580'
- claude-opus-5-5 ceil_reason_L6/ledger_1: FINAL was '579', expected '580'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '429', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_2: FINAL was '401', expected '428'
- claude-opus-5-5 ceil_reason_L6/ledger_2: FINAL was '457', expected '428'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '402', expected '406'
- claude-haiku-5-5 ceil_reason_L6/ledger_3: FINAL was '398', expected '406'
- claude-opus-5-5 ceil_reason_L6/ledger_3: FINAL was '393', expected '406'
- claude-haiku-5-5 ceil_reason_L6/nested_1: FINAL was 'Not determined. The hand evaluation was incomplete, so run the script above to get the value.', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_1: timeout after 900s
- claude-opus-5-5 ceil_reason_L6/nested_1: FINAL was '39', expected '82'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was 'not determined (the evaluation is incomplete and the parse of the second half is unverified)', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_2: FINAL was 'not determined. The top level is 15 $ RT, and RT is still unevaluated.', expected '54'
- claude-opus-5-5 ceil_reason_L6/nested_2: FINAL was '58', expected '54'
- claude-opus-5-5 ceil_reason_L6/nested_2: FINAL was '43', expected '54'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was 'not determined by hand; run the evaluator script above to get the value', expected '57'
- claude-haiku-5-5 ceil_reason_L6/nested_3: FINAL was 'not determined (evaluation incomplete)', expected '57'
- claude-opus-5-5 ceil_reason_L6/nested_3: FINAL was '77', expected '57'
- claude-opus-5-5 ceil_reason_L6/nested_3: FINAL was '79', expected '57'
- claude-haiku-5-5 ceil_reason_L6/trace_2: FINAL was '1077', expected '1213'
