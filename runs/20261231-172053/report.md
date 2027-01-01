# Claude model comparison via Claude Code (effort=low, 6 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 3605 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | ceil_trap | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 2/6 | 33% | 66918 | 26416 | $0.097 | 94.0 | 0 |

## Mean output tokens per call, by category

| model | ceil_trap |
|---|---:|
| claude-haiku-5-5 | 11153 |

## Failures

- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
- claude-haiku-5-5 ceil_trap/trap3_bankers_rounding: PASSED 1/2 | the reply does not explain the conflict
