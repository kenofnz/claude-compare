# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1534 |
| claude-sonnet-5-5 | available | 1513 |
| claude-opus-5-5 | available | 1509 |
| claude-fable-5-2 | available | 1509 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | media_ffmpeg | media_real_ffmpeg | keyframe_ffmpeg | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 17/24 | 7/10 | 4/12 | 61% | 120992 | 50505 | $0.263 | 33.9 | 0 |
| claude-sonnet-5-5 | 10/24 | 4/10 | 5/12 | 41% | 26025 | 3996 | $1.737 | 16.4 | 0 |
| claude-opus-5-5 | 14/24 | 6/10 | 6/12 | 57% | 42229 | 5504 | $4.922 | 27.7 | 0 |
| claude-fable-5-2 | 24/24 | 10/10 | 12/12 | 100% | 90062 | 7810 | $13.811 | 51.6 | 0 |

## Mean output tokens per call, by category

| model | media_ffmpeg | media_real_ffmpeg | keyframe_ffmpeg |
|---|---:|---:|---:|
| claude-haiku-5-5 | 2523 | 2528 | 2930 |
| claude-sonnet-5-5 | 407 | 872 | 627 |
| claude-opus-5-5 | 804 | 774 | 1266 |
| claude-fable-5-2 | 1610 | 2744 | 1999 |

## Failures

- claude-haiku-5-5 keyframe_ffmpeg/foot_slide: no FINAL line
- claude-haiku-5-5 keyframe_ffmpeg/foot_slide: FINAL was '13', expected '14'
- claude-opus-5-5 keyframe_ffmpeg/foot_slide: FINAL was 'unknown', expected '14'
- claude-opus-5-5 keyframe_ffmpeg/foot_slide: FINAL was 'unknown', expected '14'
- claude-sonnet-5-5 keyframe_ffmpeg/foot_slide: FINAL was 'unknown', expected '14'
- claude-sonnet-5-5 keyframe_ffmpeg/foot_slide: FINAL was 'unknown', expected '14'
- claude-haiku-5-5 keyframe_ffmpeg/hold: FINAL was '10-12', expected '8-12'
- claude-opus-5-5 keyframe_ffmpeg/hold: FINAL was 'undetermined', expected '8-12'
- claude-sonnet-5-5 keyframe_ffmpeg/hold: FINAL was 'unknown', expected '8-12'
- claude-haiku-5-5 keyframe_ffmpeg/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- claude-haiku-5-5 keyframe_ffmpeg/ordering: FINAL was '2 3 1 4', expected '2 4 1 3'
- claude-haiku-5-5 keyframe_ffmpeg/peak: no FINAL line
- claude-opus-5-5 keyframe_ffmpeg/peak: FINAL was 'unknown', expected '13'
- claude-opus-5-5 keyframe_ffmpeg/peak: FINAL was '12', expected '13'
- claude-sonnet-5-5 keyframe_ffmpeg/peak: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 keyframe_ffmpeg/peak: FINAL was 'unable to determine', expected '13'
- claude-haiku-5-5 keyframe_ffmpeg/pop: FINAL was 'unknown (not yet analysed)', expected '10'
- claude-haiku-5-5 keyframe_ffmpeg/pop: FINAL was "` line because I haven't verified any frame.", expected '10'
- claude-opus-5-5 keyframe_ffmpeg/pop: FINAL was 'unknown', expected '10'
- claude-sonnet-5-5 keyframe_ffmpeg/pop: FINAL was 'unknown', expected '10'
- claude-sonnet-5-5 keyframe_ffmpeg/pop: FINAL was 'unknown', expected '10'
- claude-haiku-5-5 media_ffmpeg/continuity: FINAL was 'unknown', expected '9'
- claude-opus-5-5 media_ffmpeg/continuity: FINAL was 'unknown', expected '9'
- claude-opus-5-5 media_ffmpeg/continuity: FINAL was 'undetermined', expected '9'
- claude-sonnet-5-5 media_ffmpeg/continuity: FINAL was 'unknown', expected '9'
- claude-sonnet-5-5 media_ffmpeg/continuity: FINAL was 'unknown', expected '9'
- claude-haiku-5-5 media_ffmpeg/cut: FINAL was '` line.', expected '15'
- claude-opus-5-5 media_ffmpeg/cut: FINAL was 'unknown', expected '15'
- claude-sonnet-5-5 media_ffmpeg/cut: FINAL was 'unknown', expected '15'
- claude-sonnet-5-5 media_ffmpeg/cut: FINAL was 'unknown', expected '15'
- claude-haiku-5-5 media_ffmpeg/freeze: no FINAL line
- claude-haiku-5-5 media_ffmpeg/glitch: FINAL was '12', expected '11'
- claude-haiku-5-5 media_ffmpeg/glitch: FINAL was '9', expected '11'
- claude-opus-5-5 media_ffmpeg/glitch: FINAL was 'unknown', expected '11'
- claude-opus-5-5 media_ffmpeg/glitch: FINAL was 'undetermined', expected '11'
- claude-sonnet-5-5 media_ffmpeg/glitch: no FINAL line
- claude-sonnet-5-5 media_ffmpeg/glitch: FINAL was 'unknown', expected '11'
- claude-haiku-5-5 media_ffmpeg/label_change: FINAL was 'unknown', expected '14'
- claude-sonnet-5-5 media_ffmpeg/label_change: FINAL was '` line.', expected '14'
- claude-sonnet-5-5 media_ffmpeg/label_change: FINAL was 'unknown', expected '14'
- claude-haiku-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-opus-5-5 media_ffmpeg/motion: FINAL was 'undetermined', expected 'right'
- claude-opus-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-opus-5-5 media_ffmpeg/timecode_jump: FINAL was 'unknown', expected '13'
- claude-opus-5-5 media_ffmpeg/timecode_jump: FINAL was 'undetermined', expected '13'
- claude-sonnet-5-5 media_ffmpeg/timecode_jump: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 media_ffmpeg/timecode_jump: FINAL was 'unknown', expected '13'
- claude-opus-5-5 media_ffmpeg/tracking: FINAL was 'undetermined', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/tracking: FINAL was 'unknown', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/tracking: FINAL was 'unknown', expected 'right'
- claude-sonnet-5-5 media_real_ffmpeg/find_8ball: FINAL was 'unable to determine', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/montage_cuts: no FINAL line
- claude-opus-5-5 media_real_ffmpeg/montage_cuts: FINAL was '<number>` line.', expected '3'
- claude-opus-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-sonnet-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-sonnet-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-haiku-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown (analysis not run)', expected '13'
- claude-haiku-5-5 media_real_ffmpeg/montage_third_shot: no FINAL line
- claude-opus-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-opus-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 media_real_ffmpeg/odd_one_out: no FINAL line
