# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1536 |
| claude-sonnet-5-5 | available | 1515 |
| claude-opus-5-5 | available | 1511 |
| claude-fable-5-2 | available | 1511 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | keyframe_hi | keyframe_lo | keyframe_zoom | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 4/12 | 4/12 | 7/12 | 42% | 102479 | 37222 | $0.231 | 19.1 | 0 |
| claude-sonnet-5-5 | 6/12 | 9/12 | 8/12 | 64% | 60588 | 2365 | $3.625 | 17.5 | 0 |
| claude-opus-5-5 | 11/12 | 11/12 | 12/12 | 94% | 43141 | 2440 | $5.173 | 21.3 | 0 |
| claude-fable-5-2 | 12/12 | 12/12 | 12/12 | 100% | 64716 | 2004 | $14.944 | 24.8 | 0 |

## Mean output tokens per call, by category

| model | keyframe_hi | keyframe_lo | keyframe_zoom |
|---|---:|---:|---:|
| claude-haiku-5-5 | 2926 | 2419 | 3195 |
| claude-sonnet-5-5 | 1823 | 1782 | 1444 |
| claude-opus-5-5 | 1360 | 1433 | 802 |
| claude-fable-5-2 | 1800 | 1786 | 1806 |

## Failures

- claude-haiku-5-5 keyframe_hi/foot_slide: FINAL was '13', expected '14'
- claude-haiku-5-5 keyframe_hi/foot_slide: FINAL was '18', expected '14'
- claude-opus-5-5 keyframe_hi/foot_slide: FINAL was '13', expected '14'
- claude-sonnet-5-5 keyframe_hi/foot_slide: FINAL was '12', expected '14'
- claude-sonnet-5-5 keyframe_hi/foot_slide: FINAL was '13', expected '14'
- claude-haiku-5-5 keyframe_hi/hold: FINAL was '17-18**', expected '8-12'
- claude-haiku-5-5 keyframe_hi/hold: FINAL was '16-18', expected '8-12'
- claude-haiku-5-5 keyframe_hi/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- claude-haiku-5-5 keyframe_hi/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- claude-haiku-5-5 keyframe_hi/peak: FINAL was '12', expected '13'
- claude-sonnet-5-5 keyframe_hi/peak: FINAL was '12', expected '13'
- claude-sonnet-5-5 keyframe_hi/peak: FINAL was '12', expected '13'
- claude-haiku-5-5 keyframe_hi/pop: FINAL was '12', expected '10'
- claude-sonnet-5-5 keyframe_hi/pop: FINAL was '9', expected '10'
- claude-sonnet-5-5 keyframe_hi/pop: FINAL was '9', expected '10'
- claude-haiku-5-5 keyframe_lo/foot_slide: FINAL was '8', expected '14'
- claude-haiku-5-5 keyframe_lo/foot_slide: FINAL was '12', expected '14'
- claude-opus-5-5 keyframe_lo/foot_slide: FINAL was '12', expected '14'
- claude-haiku-5-5 keyframe_lo/hold: FINAL was '7-8', expected '8-12'
- claude-haiku-5-5 keyframe_lo/hold: FINAL was '9-11', expected '8-12'
- claude-haiku-5-5 keyframe_lo/peak: FINAL was '12', expected '13'
- claude-haiku-5-5 keyframe_lo/peak: FINAL was '12', expected '13'
- claude-sonnet-5-5 keyframe_lo/peak: FINAL was '12', expected '13'
- claude-sonnet-5-5 keyframe_lo/peak: FINAL was '12', expected '13'
- claude-haiku-5-5 keyframe_lo/pop: FINAL was '9', expected '10'
- claude-haiku-5-5 keyframe_lo/pop: FINAL was '9', expected '10'
- claude-sonnet-5-5 keyframe_lo/pop: FINAL was '9', expected '10'
- claude-haiku-5-5 keyframe_zoom/foot_slide: FINAL was '12', expected '14'
- claude-haiku-5-5 keyframe_zoom/foot_slide: FINAL was '12', expected '14'
- claude-sonnet-5-5 keyframe_zoom/foot_slide: FINAL was '13', expected '14'
- claude-sonnet-5-5 keyframe_zoom/hold: FINAL was '8-11', expected '8-12'
- claude-haiku-5-5 keyframe_zoom/peak: FINAL was '12', expected '13'
- claude-haiku-5-5 keyframe_zoom/pop: FINAL was '9', expected '10'
- claude-haiku-5-5 keyframe_zoom/pop: FINAL was '8', expected '10'
- claude-sonnet-5-5 keyframe_zoom/pop: FINAL was '9', expected '10'
- claude-sonnet-5-5 keyframe_zoom/pop: FINAL was '9', expected '10'
