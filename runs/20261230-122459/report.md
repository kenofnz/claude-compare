# Claude model comparison via Claude Code (effort=medium, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 589 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1421 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1419 |
| claude-opus-4-7 | available | 1915 |
| claude-opus-4-8 | available | 1532 |
| claude-opus-5 | available | 1528 |
| claude-opus-5-5 | available | 1510 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1514 |
| claude-fable-5 | available | 1528 |
| claude-fable-5-1 | available | 1533 |
| claude-fable-5-2 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | accuracy | story_writing accuracy | story_writing overall | roleplay accuracy | roleplay overall | long_fiction accuracy | long_fiction overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 51939 | 44195 | $0.283 | 53.5 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 35399 | 24681 | $0.027 | 25.9 | 0 |
| claude-sonnet-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 10494 | 2115 | $0.307 | 33.3 | 0 |
| claude-sonnet-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 10133 | 70 | $0.230 | 24.5 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 14097 | 3191 | $0.222 | 22.4 | 0 |
| claude-opus-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 9383 | 182 | $0.393 | 36.9 | 0 |
| claude-opus-4-7 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12081 | 915 | $0.598 | 35.5 | 0 |
| claude-opus-4-8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 10913 | 355 | $0.533 | 30.7 | 0 |
| claude-opus-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12149 | 1008 | $0.568 | 32.7 | 0 |
| claude-opus-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 19308 | 7444 | $0.549 | 32.2 | 0 |
| claude-fable-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12430 | 873 | $1.176 | 33.7 | 0 |
| claude-fable-5-1 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 16437 | 4801 | $1.196 | 38.9 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 23361 | 12094 | $1.223 | 37.6 | 0 |

## Mean output tokens per call, by category

| model | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|
| claude-haiku-4-5 | 3928 | 4374 | 9367 |
| claude-haiku-5-5 | 3509 | 650 | 9381 |
| claude-sonnet-4-6 | 743 | 123 | 3516 |
| claude-sonnet-5 | 711 | 166 | 3313 |
| claude-sonnet-5-5 | 718 | 433 | 4747 |
| claude-opus-4-6 | 586 | 173 | 3174 |
| claude-opus-4-7 | 842 | 221 | 3916 |
| claude-opus-4-8 | 787 | 188 | 3506 |
| claude-opus-5 | 837 | 246 | 3908 |
| claude-opus-5-5 | 1652 | 583 | 5184 |
| claude-fable-5 | 792 | 232 | 4167 |
| claude-fable-5-1 | 1618 | 261 | 4461 |
| claude-fable-5-2 | 1975 | 576 | 6578 |

## Failures

None.
