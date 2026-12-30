# Claude model comparison via Claude Code (effort=medium, 1 run(s) per prompt)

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

| model | long_context | accuracy | long_context_writing accuracy | long_context_writing overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 | 1/1 | 100% | 6.0 | 5.0 | 9814 | 8666 | $0.905 | 56.4 | 0 |
| claude-haiku-5-5 | 1/1 | 100% | 7.0 | 7.0 | 2823 | 1252 | $0.487 | 13.9 | 0 |
| claude-sonnet-4-6 | 1/1 | 100% | 5.0 | 6.0 | 2136 | 885 | $2.051 | 31.0 | 0 |
| claude-sonnet-5 | 1/1 | 100% | 5.0 | 5.0 | 1521 | 101 | $1.723 | 18.9 | 0 |
| claude-sonnet-5-5 | 1/1 | 100% | 8.0 | 7.0 | 1369 | 0 | $1.167 | 12.0 | 0 |
| claude-opus-4-6 | 1/1 | 100% | 6.0 | 6.0 | 1777 | 306 | $3.315 | 32.8 | 0 |
| claude-opus-4-7 | 1/1 | 100% | 8.0 | 7.0 | 1630 | 0 | $4.123 | 22.4 | 0 |
| claude-opus-4-8 | 1/1 | 100% | 6.0 | 6.0 | 2382 | 843 | $4.040 | 26.5 | 0 |
| claude-opus-5 | 1/1 | 100% | 9.0 | 7.0 | 1514 | 0 | $4.205 | 20.7 | 0 |
| claude-opus-5-5 | 1/1 | 100% | 6.0 | 7.0 | 2190 | 589 | $1.977 | 20.2 | 0 |
| claude-fable-5 | 1/1 | 100% | 6.0 | 7.0 | 2051 | 382 | $7.970 | 26.9 | 0 |
| claude-fable-5-1 | 1/1 | 100% | 6.0 | 6.0 | 2178 | 552 | $0.501 | 25.4 | 0 |
| claude-fable-5-2 | 1/1 | 100% | 8.0 | 8.0 | 3201 | 1653 | $0.404 | 27.5 | 0 |

## Mean output tokens per call, by category

| model | long_context | long_context_writing |
|---|---:|---:|
| claude-haiku-4-5 | 8209 | 1605 |
| claude-haiku-5-5 | 975 | 1848 |
| claude-sonnet-4-6 | 328 | 1808 |
| claude-sonnet-5 | 144 | 1377 |
| claude-sonnet-5-5 | 180 | 1189 |
| claude-opus-4-6 | 108 | 1669 |
| claude-opus-4-7 | 140 | 1490 |
| claude-opus-4-8 | 302 | 2080 |
| claude-opus-5 | 142 | 1372 |
| claude-opus-5-5 | 387 | 1803 |
| claude-fable-5 | 291 | 1760 |
| claude-fable-5-1 | 178 | 2000 |
| claude-fable-5-2 | 422 | 2779 |

## Failures

None.
