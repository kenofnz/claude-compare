# Claude model comparison via Claude Code (effort=high, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 590 |
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-4-6 | available | 1422 |
| claude-sonnet-5 | available | 1922 |
| claude-sonnet-5-5 | available | 1515 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1515 |
| claude-opus-4-6 | available | 1420 |
| claude-opus-4-7 | available | 1916 |
| claude-opus-4-8 | available | 1533 |
| claude-opus-5 | available | 1529 |
| claude-opus-5-5 | available | 1511 |
| claude-opus-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-opus-5-6 | 1515 |
| claude-fable-5 | available | 1529 |
| claude-fable-5-1 | available | 1534 |
| claude-fable-5-2 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | story_reading | accuracy | story_writing accuracy | story_writing overall | roleplay accuracy | roleplay overall | long_fiction accuracy | long_fiction overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 6/6 | 100% | 6.5 | 4.5 | 5.5 | 5.5 | 5.0 | 5.0 | 29841 | 25074 | $0.171 | 30.1 | 0 |
| claude-haiku-5-5 | 6/6 | 100% | 9.5 | 7.5 | 7.5 | 7.5 | 6.0 | 6.0 | 27328 | 21264 | $0.022 | 19.4 | 0 |
| claude-sonnet-4-6 | 6/6 | 100% | 9.0 | 6.5 | 7.0 | 7.0 | 6.0 | 7.0 | 18541 | 13785 | $0.451 | 33.6 | 0 |
| claude-sonnet-5 | 5/6 | 83% | 8.0 | 6.0 | 6.5 | 7.0 | 6.0 | 7.0 | 5979 | 404 | $0.213 | 15.3 | 0 |
| claude-sonnet-5-5 | 6/6 | 100% | 8.5 | 7.0 | 7.0 | 7.0 | 8.0 | 8.0 | 15258 | 9215 | $0.208 | 19.0 | 0 |
| claude-opus-4-6 | 6/6 | 100% | 5.0 | 5.5 | 7.5 | 7.5 | 9.0 | 8.0 | 6422 | 1404 | $0.306 | 23.6 | 0 |
| claude-opus-4-7 | 6/6 | 100% | 8.5 | 7.0 | 7.5 | 7.5 | 8.0 | 8.0 | 6674 | 671 | $0.534 | 19.7 | 0 |
| claude-opus-4-8 | 6/6 | 100% | 9.0 | 6.5 | 6.0 | 6.5 | 8.0 | 8.0 | 6754 | 702 | $0.496 | 18.7 | 0 |
| claude-opus-5 | 6/6 | 100% | 7.0 | 7.0 | 6.0 | 6.5 | 7.0 | 8.0 | 8191 | 1597 | $0.532 | 21.1 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 9.5 | 8.0 | 9.0 | 8.5 | 9.0 | 8.0 | 14694 | 7894 | $0.403 | 21.9 | 0 |
| claude-fable-5 | 6/6 | 100% | 9.0 | 7.0 | 8.5 | 8.0 | 8.0 | 8.0 | 7788 | 1208 | $1.040 | 21.4 | 0 |
| claude-fable-5-1 | 6/6 | 100% | 9.0 | 7.5 | 8.5 | 8.0 | 7.0 | 8.0 | 10523 | 3882 | $0.791 | 24.0 | 0 |
| claude-fable-5-2 | 6/6 | 100% | 9.0 | 8.0 | 8.5 | 8.5 | 9.0 | 8.0 | 23492 | 17180 | $1.144 | 31.4 | 0 |

## Mean output tokens per call, by category

| model | story_reading | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 470 | 4508 | 5043 | 7923 |
| claude-haiku-5-5 | 365 | 5002 | 840 | 13455 |
| claude-sonnet-4-6 | 242 | 3098 | 232 | 10431 |
| claude-sonnet-5 | 109 | 751 | 148 | 3527 |
| claude-sonnet-5-5 | 223 | 2128 | 660 | 8345 |
| claude-opus-4-6 | 80 | 803 | 292 | 3752 |
| claude-opus-4-7 | 71 | 861 | 210 | 4104 |
| claude-opus-4-8 | 140 | 810 | 200 | 3889 |
| claude-opus-5 | 231 | 824 | 276 | 4603 |
| claude-opus-5-5 | 214 | 2778 | 680 | 6494 |
| claude-fable-5 | 146 | 850 | 263 | 4686 |
| claude-fable-5-1 | 125 | 2358 | 243 | 4570 |
| claude-fable-5-2 | 237 | 5150 | 824 | 10119 |

## Failures

- claude-sonnet-5 story_reading/day: FINAL was 'Thursday'
