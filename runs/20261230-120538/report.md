# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-4-5 | available | 590 |
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-4-6 | available | 1422 |
| claude-sonnet-5 | available | 1921 |
| claude-sonnet-5-5 | available | 1514 |
| claude-sonnet-5-6 | unavailable: answered by ['claude-haiku-5-5', 'claude-sonnet-5-5'] instead of claude-sonnet-5-6 | 1514 |
| claude-opus-4-6 | available | 1420 |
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

| model | story_reading | accuracy | story_writing accuracy | story_writing overall | roleplay accuracy | roleplay overall | long_fiction accuracy | long_fiction overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 5/6 | 83% | 6.0 | 4.0 | 3.5 | 3.5 | 3.0 | 4.0 | 31724 | 27003 | $0.180 | 32.2 | 0 |
| claude-haiku-5-5 | 6/6 | 100% | 6.5 | 5.5 | 6.5 | 7.0 | 6.0 | 7.0 | 21510 | 15419 | $0.020 | 16.8 | 0 |
| claude-sonnet-4-6 | 6/6 | 100% | 7.0 | 6.0 | 7.5 | 8.0 | 6.0 | 6.0 | 5411 | 855 | $0.253 | 19.0 | 0 |
| claude-sonnet-5 | 5/6 | 83% | 6.5 | 6.0 | 6.0 | 6.0 | 8.0 | 7.0 | 5411 | 100 | $0.207 | 15.0 | 0 |
| claude-sonnet-5-5 | 6/6 | 100% | 9.0 | 7.0 | 7.0 | 7.0 | 8.0 | 8.0 | 7288 | 946 | $0.177 | 13.6 | 0 |
| claude-opus-4-6 | 6/6 | 100% | 7.5 | 6.0 | 7.0 | 7.5 | 6.0 | 7.0 | 5031 | 101 | $0.271 | 21.6 | 0 |
| claude-opus-4-7 | 6/6 | 100% | 8.0 | 7.0 | 6.5 | 7.0 | 6.0 | 7.0 | 6579 | 621 | $0.533 | 19.8 | 0 |
| claude-opus-4-8 | 6/6 | 100% | 8.5 | 6.5 | 6.5 | 7.0 | 9.0 | 8.0 | 6356 | 380 | $0.485 | 18.4 | 0 |
| claude-opus-5 | 6/6 | 100% | 8.5 | 7.5 | 7.0 | 7.5 | 7.0 | 8.0 | 7290 | 917 | $0.508 | 19.8 | 0 |
| claude-opus-5-5 | 6/6 | 100% | 8.0 | 7.5 | 8.5 | 8.0 | 8.0 | 8.0 | 11638 | 5023 | $0.436 | 19.3 | 0 |
| claude-fable-5 | 6/6 | 100% | 9.0 | 6.5 | 7.5 | 7.0 | 9.0 | 8.0 | 6928 | 591 | $0.996 | 20.2 | 0 |
| claude-fable-5-1 | 6/6 | 100% | 9.0 | 7.0 | 9.0 | 9.0 | 6.0 | 7.0 | 8730 | 1948 | $0.943 | 22.4 | 0 |
| claude-fable-5-2 | 6/6 | 100% | 9.5 | 8.0 | 8.5 | 8.5 | 10.0 | 9.0 | 12572 | 6213 | $0.898 | 22.1 | 0 |

## Mean output tokens per call, by category

| model | story_reading | story_writing | roleplay | long_fiction |
|---|---:|---:|---:|---:|
| claude-haiku-4-5 | 573 | 5370 | 5224 | 7101 |
| claude-haiku-5-5 | 379 | 3636 | 1072 | 9820 |
| claude-sonnet-4-6 | 65 | 726 | 119 | 3332 |
| claude-sonnet-5 | 100 | 722 | 152 | 3067 |
| claude-sonnet-5-5 | 172 | 738 | 284 | 4213 |
| claude-opus-4-6 | 57 | 614 | 171 | 3120 |
| claude-opus-4-7 | 60 | 837 | 211 | 4123 |
| claude-opus-4-8 | 120 | 824 | 170 | 3651 |
| claude-opus-5 | 180 | 847 | 189 | 4138 |
| claude-opus-5-5 | 200 | 2042 | 482 | 5387 |
| claude-fable-5 | 128 | 777 | 234 | 4139 |
| claude-fable-5-1 | 135 | 1440 | 294 | 4453 |
| claude-fable-5-2 | 209 | 1602 | 560 | 6997 |

## Failures

- claude-sonnet-5 story_reading/day: FINAL was 'Thursday'
- claude-haiku-4-5 story_reading/second_hand: FINAL was 'not stated'
