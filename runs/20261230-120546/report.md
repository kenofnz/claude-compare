# Claude model comparison via Claude Code (effort=low, 1 run(s) per prompt)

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
| claude-haiku-4-5 | 6/6 | 100% | 7.0 | 5.0 | 6.0 | 5.5 | 5.0 | 5.0 | 24705 | 20006 | $0.145 | 26.9 | 0 |
| claude-haiku-5-5 | 6/6 | 100% | 6.5 | 5.5 | 6.5 | 7.0 | 7.0 | 7.0 | 11331 | 4935 | $0.015 | 12.8 | 0 |
| claude-sonnet-4-6 | 6/6 | 100% | 8.5 | 6.5 | 6.5 | 7.0 | 5.0 | 6.0 | 4670 | 134 | $0.243 | 17.8 | 0 |
| claude-sonnet-5 | 6/6 | 100% | 6.0 | 5.0 | 5.0 | 6.0 | 4.0 | 5.0 | 5502 | 0 | $0.207 | 15.1 | 0 |
| claude-sonnet-5-5 | 6/6 | 100% | 6.5 | 6.5 | 6.5 | 7.0 | 6.0 | 7.0 | 6611 | 224 | $0.152 | 13.1 | 0 |
| claude-opus-4-6 | 6/6 | 100% | 6.0 | 6.0 | 6.5 | 7.0 | 6.0 | 7.0 | 4882 | 21 | $0.268 | 21.2 | 0 |
| claude-opus-4-7 | 6/6 | 100% | 8.5 | 7.5 | 7.5 | 7.5 | 8.0 | 8.0 | 6314 | 346 | $0.524 | 19.5 | 0 |
| claude-opus-4-8 | 6/6 | 100% | 7.5 | 7.0 | 5.5 | 6.0 | 7.0 | 7.0 | 5944 | 154 | $0.476 | 17.9 | 0 |
| claude-opus-5 | 6/6 | 100% | 9.0 | 8.0 | 6.5 | 7.0 | 8.0 | 8.0 | 6335 | 80 | $0.488 | 18.6 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 8.5 | 7.5 | 8.5 | 8.5 | 9.0 | 8.0 | 7850 | 1172 | $0.326 | 16.7 | 0 |
| claude-fable-5 | 6/6 | 100% | 9.0 | 7.0 | 8.0 | 8.0 | 6.0 | 7.0 | 6485 | 264 | $0.978 | 20.0 | 0 |
| claude-fable-5-1 | 6/6 | 100% | 6.0 | 7.0 | 8.5 | 8.5 | 5.0 | 7.0 | 7179 | 313 | $0.783 | 22.0 | 0 |
| claude-fable-5-2 | 6/6 | 100% | 7.5 | 7.5 | 8.5 | 8.5 | 9.0 | 8.0 | 11204 | 4653 | $0.806 | 21.0 | 0 |

## Mean output tokens per call, by category

| model | story_reading | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 468 | 2740 | 4034 | 8347 |
| claude-haiku-5-5 | 312 | 1633 | 310 | 5570 |
| claude-sonnet-4-6 | 44 | 569 | 124 | 3021 |
| claude-sonnet-5 | 78 | 728 | 164 | 3247 |
| claude-sonnet-5-5 | 149 | 752 | 281 | 3650 |
| claude-opus-4-6 | 43 | 613 | 160 | 3079 |
| claude-opus-4-7 | 63 | 764 | 216 | 3979 |
| claude-opus-4-8 | 97 | 716 | 185 | 3562 |
| claude-opus-5 | 104 | 763 | 178 | 3828 |
| claude-opus-5-5 | 150 | 952 | 310 | 4429 |
| claude-fable-5 | 93 | 764 | 216 | 3968 |
| claude-fable-5-1 | 123 | 828 | 252 | 4281 |
| claude-fable-5-2 | 167 | 1366 | 368 | 6734 |

## Failures

None.
