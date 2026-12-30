# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1510 |
| claude-sonnet-5-5 | available | 1514 |
| claude-fable-5-2 | available | 1510 |
| claude-haiku-5-5 | available | 1535 |
| claude-opus-5 | available | 1528 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | accuracy | story_guided accuracy | story_guided overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | n/a | n/a | n/a | 8476 | 3553 | $0.256 | 25.5 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | 4707 | 0 | $0.082 | 15.1 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | 17164 | 12372 | $0.872 | 43.6 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | 15660 | 11313 | $0.011 | 21.2 | 0 |
| claude-opus-5 | n/a | n/a | n/a | 5619 | 933 | $0.216 | 24.8 | 0 |

## Mean output tokens per call, by category

| model | story_guided |
|---|---:|
| claude-opus-5-5 | 1413 |
| claude-sonnet-5-5 | 784 |
| claude-fable-5-2 | 2861 |
| claude-haiku-5-5 | 2610 |
| claude-opus-5 | 936 |

## Failures

None.
