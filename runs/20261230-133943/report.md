# Claude model comparison via Claude Code (effort=high, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-opus-5-5 | available | 1510 |
| claude-fable-5-2 | available | 1510 |
| claude-fable-5-1 | available | 1533 |
| claude-opus-5 | available | 1528 |
| claude-sonnet-5-5 | available | 1514 |
| claude-haiku-5-5 | available | 1535 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | accuracy | roleplay_session accuracy | roleplay_session overall | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | n/a | n/a | n/a | 39559 | 29175 | $2.020 | 184.1 | 0 |
| claude-fable-5-2 | n/a | n/a | n/a | 51457 | 41020 | $4.516 | 228.3 | 0 |
| claude-fable-5-1 | n/a | n/a | n/a | 20217 | 9625 | $4.082 | 173.8 | 0 |
| claude-opus-5 | n/a | n/a | n/a | 18437 | 9168 | $1.989 | 162.5 | 0 |
| claude-sonnet-5-5 | n/a | n/a | n/a | 41907 | 33638 | $0.997 | 162.7 | 0 |
| claude-haiku-5-5 | n/a | n/a | n/a | 64523 | 57630 | $0.076 | 149.0 | 0 |

## Mean output tokens per call, by category

| model | roleplay_session |
|---|---:|
| claude-opus-5-5 | 9890 |
| claude-fable-5-2 | 12864 |
| claude-fable-5-1 | 5054 |
| claude-opus-5 | 4609 |
| claude-sonnet-5-5 | 10477 |
| claude-haiku-5-5 | 16131 |

## Failures

None.
