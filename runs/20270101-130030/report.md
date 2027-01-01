# Claude model comparison via Claude Code (effort=low, 3 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3787 |
| claude-sonnet-5-5 | available | 3767 |
| claude-opus-5-5 | available | 3761 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 18/18 | 100% | 273185 | 100793 | $0.413 | 143.3 | 0 |
| claude-sonnet-5-5 | 18/18 | 100% | 106793 | 14177 | $3.428 | 76.4 | 0 |
| claude-opus-5-5 | 18/18 | 100% | 113411 | 14367 | $7.068 | 108.5 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 15177 |
| claude-sonnet-5-5 | 5933 |
| claude-opus-5-5 | 6301 |

## Failures

None.
