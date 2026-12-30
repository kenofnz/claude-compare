# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 588 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1420 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1418 |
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
| claude-haiku-4-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 88196 | 80409 | $0.465 | 74.3 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 48559 | 37896 | $0.035 | 31.3 | 0 |
| claude-sonnet-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 41683 | 33709 | $0.770 | 69.8 | 0 |
| claude-sonnet-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 11259 | 1193 | $0.233 | 25.8 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 28742 | 17894 | $0.364 | 33.6 | 0 |
| claude-opus-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 16515 | 7327 | $0.570 | 45.6 | 0 |
| claude-opus-4-7 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12695 | 1631 | $0.615 | 34.8 | 0 |
| claude-opus-4-8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12293 | 1404 | $0.584 | 32.7 | 0 |
| claude-opus-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12921 | 1759 | $0.583 | 33.1 | 0 |
| claude-opus-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 30689 | 18836 | $0.771 | 42.2 | 0 |
| claude-fable-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 13517 | 2187 | $1.196 | 35.0 | 0 |
| claude-fable-5-1 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 18351 | 6491 | $1.303 | 42.0 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 39832 | 28659 | $1.890 | 54.0 | 0 |

## Mean output tokens per call, by category

| model | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|
| claude-haiku-4-5 | 6486 | 8366 | 14392 |
| claude-haiku-5-5 | 4311 | 1266 | 13126 |
| claude-sonnet-4-6 | 4957 | 251 | 10426 |
| claude-sonnet-5 | 736 | 151 | 3856 |
| claude-sonnet-5-5 | 2713 | 672 | 7600 |
| claude-opus-4-6 | 1918 | 290 | 3842 |
| claude-opus-4-7 | 852 | 273 | 4096 |
| claude-opus-4-8 | 830 | 178 | 4130 |
| claude-opus-5 | 836 | 296 | 4198 |
| claude-opus-5-5 | 3223 | 651 | 7596 |
| claude-fable-5 | 870 | 266 | 4488 |
| claude-fable-5-1 | 2060 | 278 | 4498 |
| claude-fable-5-2 | 4170 | 895 | 9788 |

## Failures

None.
