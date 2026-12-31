# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-5-5 | available | 1515 |
| claude-opus-5-5 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 6/6 | 100% | 162759 | 110210 | $0.511 | 165.0 | 0 |
| claude-sonnet-5-5 | 5/6 | 83% | 42977 | 18577 | $2.416 | 87.7 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 26124 | 4059 | $3.827 | 84.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_app |
|---|---:|
| claude-haiku-5-5 | 27126 |
| claude-sonnet-5-5 | 7163 |
| claude-opus-5-5 | 4354 |

## Failures

- claude-sonnet-5-5 ceil_app/bughunt_16: PASSED 16/17 | 1 planted bugs not fixed: money.py:23
