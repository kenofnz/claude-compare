# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1510 |
| claude-fable-5-2 | available | 1510 |
| claude-fable-5-1 | available | 1533 |
| claude-opus-5 | available | 1528 |
| claude-sonnet-5-5 | available | 1514 |
| claude-haiku-5-5 | available | 1535 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | accuracy | roleplay_session accuracy | roleplay_session overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | n/a | n/a | n/a | 17253 | 6932 | $1.623 | 127.2 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | 32135 | 21464 | $3.831 | 179.8 | 0 |
| claude-fable-5-1 | n/a | n/a | n/a | 12397 | 1709 | $3.838 | 142.7 | 0 |
| claude-opus-5 | n/a | n/a | n/a | 9694 | 677 | $1.760 | 123.8 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | 21883 | 12758 | $0.828 | 120.2 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | 26886 | 20385 | $0.058 | 105.6 | 0 |

## Mean output tokens per call, by category

| model | roleplay_session |
|---|---:|
| claude-opus-5-5 | 4313 |
| claude-fable-5-2 | 8034 |
| claude-fable-5-1 | 3099 |
| claude-opus-5 | 2424 |
| claude-sonnet-5-5 | 5471 |
| claude-haiku-5-5 | 6722 |

## Failures

None.
