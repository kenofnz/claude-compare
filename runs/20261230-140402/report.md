# Claude model comparison via Claude Code (effort=high, 3 run(s) per prompt)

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
| claude-opus-5-5 | n/a | n/a | n/a | 22738 | 18123 | $0.472 | 52.8 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | 22959 | 18541 | $0.240 | 43.2 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | 59277 | 54577 | $2.402 | 125.8 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | 44772 | 40576 | $0.025 | 45.6 | 0 |
| claude-opus-5 | n/a | n/a | n/a | 20205 | 15605 | $0.556 | 67.8 | 0 |

## Mean output tokens per call, by category

| model | story_guided |
|---|---:|
| claude-opus-5-5 | 3790 |
| claude-sonnet-5-5 | 3826 |
| claude-fable-5-2 | 9880 |
| claude-haiku-5-5 | 7462 |
| claude-opus-5 | 3368 |

## Failures

None.
