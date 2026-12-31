# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1534 |
| claude-opus-5-5 | available | 1509 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_app | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 6/6 | 100% | 241816 | 165227 | $0.940 | 233.0 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 38817 | 10327 | $4.944 | 102.8 | 0 |

## Mean output tokens per call, by category

| model | ceil_app |
|---|---:|
| claude-haiku-5-5 | 40303 |
| claude-opus-5-5 | 6470 |

## Failures

None.
