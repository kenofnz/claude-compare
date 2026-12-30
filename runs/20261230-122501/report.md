# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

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
| claude-haiku-4-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 63199 | 55224 | $0.339 | 60.9 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 26807 | 15767 | $0.022 | 22.1 | 0 |
| claude-sonnet-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 8847 | 255 | $0.279 | 30.4 | 0 |
| claude-sonnet-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 10105 | 22 | $0.229 | 24.8 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12305 | 1319 | $0.200 | 20.9 | 0 |
| claude-opus-4-6 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 9234 | 0 | $0.389 | 37.0 | 0 |
| claude-opus-4-7 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 11630 | 500 | $0.589 | 34.4 | 0 |
| claude-opus-4-8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 10828 | 20 | $0.532 | 30.1 | 0 |
| claude-opus-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 11343 | 30 | $0.566 | 30.9 | 0 |
| claude-opus-5-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 14183 | 2313 | $0.439 | 26.8 | 0 |
| claude-fable-5 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 11618 | 132 | $1.141 | 32.4 | 0 |
| claude-fable-5-1 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 12051 | 155 | $0.977 | 35.6 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 19539 | 8483 | $1.071 | 34.1 | 0 |

## Mean output tokens per call, by category

| model | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|
| claude-haiku-4-5 | 6147 | 4188 | 10930 |
| claude-haiku-5-5 | 1896 | 825 | 7960 |
| claude-sonnet-4-6 | 586 | 124 | 3004 |
| claude-sonnet-5 | 700 | 177 | 3300 |
| claude-sonnet-5-5 | 753 | 264 | 4118 |
| claude-opus-4-6 | 605 | 164 | 3078 |
| claude-opus-4-7 | 751 | 209 | 3896 |
| claude-opus-4-8 | 741 | 165 | 3602 |
| claude-opus-5 | 795 | 182 | 3718 |
| claude-opus-5-5 | 989 | 266 | 4580 |
| claude-fable-5 | 772 | 197 | 3871 |
| claude-fable-5-1 | 816 | 252 | 3888 |
| claude-fable-5-2 | 1490 | 558 | 5674 |

## Failures

None.
