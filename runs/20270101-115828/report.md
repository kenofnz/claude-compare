# Claude model comparison via Claude Code (effort=low, 4 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3737 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 2/4 | 50% | 106194 | 68223 | $0.394 | 175.7 | 0 |

## Mean output tokens per call, by category

| model | ceil_app |
|---|---:|
| claude-haiku-5-5 | 26548 |

## Failures

- claude-haiku-5-5 ceil_app/bughunt_14c: PASSED 14/15 | 1 planted bugs not fixed: invoicing.py:329
- claude-haiku-5-5 ceil_app/bughunt_14c: PASSED 14/15 | 1 planted bugs not fixed: invoicing.py:329
