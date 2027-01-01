# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 3709 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 20/20 | 100% | 97828 | 14492 | $5.899 | 86.2 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-opus-5-5 | 4891 |

## Failures

None.
