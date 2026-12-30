# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |
| claude-fable-5-2 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | media_tool | keyframe_tool | media_real_tool | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 24/24 | 12/12 | 10/10 | 100% | 53892 | 25927 | $0.120 | 21.8 | 0 |
| claude-sonnet-5-5 | 24/24 | 12/12 | 10/10 | 100% | 14867 | 1838 | $1.616 | 13.5 | 0 |
| claude-opus-5-5 | 24/24 | 12/12 | 10/10 | 100% | 14335 | 1509 | $3.213 | 15.0 | 0 |
| claude-fable-5-2 | 24/24 | 12/12 | 10/10 | 100% | 17504 | 2224 | $6.485 | 17.7 | 0 |

## Mean output tokens per call, by category

| model | media_tool | keyframe_tool | media_real_tool |
|---|---:|---:|---:|
| claude-haiku-5-5 | 1239 | 1231 | 938 |
| claude-sonnet-5-5 | 284 | 300 | 444 |
| claude-opus-5-5 | 271 | 294 | 430 |
| claude-fable-5-2 | 295 | 389 | 575 |

## Failures

None.
