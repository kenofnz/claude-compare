# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 590 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1422 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1420 |
| claude-opus-4-7 | available | 1915 |
| claude-opus-4-8 | available | 1532 |
| claude-opus-5 | available | 1528 |
| claude-opus-5-5 | available | 1510 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1514 |
| claude-fable-5 | available | 1528 |
| claude-fable-5-1 | available | 1533 |
| claude-fable-5-2 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | finetune_diagnosis | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 18/18 | 100% | 23903 | 19995 | $0.142 | 18.5 | 0 |
| claude-haiku-5-5 | 18/18 | 100% | 5740 | 2702 | $0.014 | 7.4 | 0 |
| claude-sonnet-4-6 | 18/18 | 100% | 1507 | 0 | $0.181 | 8.1 | 0 |
| claude-sonnet-5 | 18/18 | 100% | 2803 | 0 | $0.170 | 8.1 | 0 |
| claude-sonnet-5-5 | 18/18 | 100% | 4145 | 0 | $0.152 | 7.7 | 0 |
| claude-opus-4-6 | 18/18 | 100% | 1444 | 0 | $0.203 | 9.2 | 0 |
| claude-opus-4-7 | 18/18 | 100% | 1893 | 0 | $0.370 | 8.2 | 0 |
| claude-opus-4-8 | 18/18 | 100% | 2111 | 105 | $0.304 | 7.8 | 0 |
| claude-opus-5 | 18/18 | 100% | 2555 | 0 | $0.373 | 8.3 | 0 |
| claude-opus-5-5 | 18/18 | 100% | 3356 | 7 | $0.312 | 8.0 | 0 |
| claude-fable-5 | 18/18 | 100% | 1986 | 0 | $0.786 | 9.1 | 0 |
| claude-fable-5-1 | 18/18 | 100% | 2898 | 0 | $0.755 | 9.2 | 0 |
| claude-fable-5-2 | 18/18 | 100% | 4678 | 0 | $0.733 | 9.8 | 0 |

## Mean output tokens per call, by category

| model | finetune_diagnosis |
|---|---:|
| claude-haiku-4-5 | 1328 |
| claude-haiku-5-5 | 319 |
| claude-sonnet-4-6 | 84 |
| claude-sonnet-5 | 156 |
| claude-sonnet-5-5 | 230 |
| claude-opus-4-6 | 80 |
| claude-opus-4-7 | 105 |
| claude-opus-4-8 | 117 |
| claude-opus-5 | 142 |
| claude-opus-5-5 | 186 |
| claude-fable-5 | 110 |
| claude-fable-5-1 | 161 |
| claude-fable-5-2 | 260 |

## Failures

None.
