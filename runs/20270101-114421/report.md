# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3739 |
| claude-sonnet-5-5 | available | 3719 |
| claude-opus-5-5 | available | 3713 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_follow | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 3/3 | 100% | 77919 | 8028 | $0.089 | 107.1 | 0 |
| claude-sonnet-5-5 | 3/3 | 100% | 56905 | 775 | $0.613 | 76.8 | 0 |
| claude-opus-5-5 | 3/3 | 100% | 54106 | 704 | $1.226 | 106.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_follow |
|---|---:|
| claude-haiku-5-5 | 25973 |
| claude-sonnet-5-5 | 18968 |
| claude-opus-5-5 | 18035 |

## Failures

None.
