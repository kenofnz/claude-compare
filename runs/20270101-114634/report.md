# Claude model comparison via Claude Code (effort=medium, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3738 |
| claude-opus-5-5 | available | 3712 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/3 | 100% | 80541 | 8247 | $0.089 | 105.1 | 0 |
| claude-opus-5-5 | 3/3 | 100% | 81420 | 2378 | $2.220 | 172.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow |
|---|---:|
| claude-haiku-5-5 | 26847 |
| claude-opus-5-5 | 27140 |

## Failures

None.
