# Claude model comparison via Claude Code (effort=low, 2 run(s) per prompt)

## Model availability (one identical small request each)

| model | status | input tokens |
|---|---|---:|
| claude-haiku-5-5 | available | 1535 |
| claude-sonnet-5-5 | available | 1514 |
| claude-opus-5-5 | available | 1510 |
| claude-fable-5-2 | available | 1510 |

## Accuracy and cost per model

Objective accuracy = coding tests + exact answers + fact checks. Cost is what Claude Code reports at API list rates.

| model | media_hi | media_lo | media_zoom | media_ffmpeg | media_real_hi | media_real_lo | media_real_ffmpeg | accuracy | output tok | thinking tok | cost | mean secs | failed calls |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 23/24 | 22/24 | 18/24 | 13/24 | 2/10 | 4/10 | 1/10 | 66% | 267084 | 76629 | $0.560 | 19.4 | 0 |
| claude-sonnet-5-5 | 19/24 | 19/24 | 19/24 | 14/24 | 4/10 | 3/10 | 3/10 | 64% | 152199 | 8312 | $8.353 | 17.9 | 0 |
| claude-opus-5-5 | 24/24 | 22/24 | 23/24 | 20/24 | 4/10 | 4/10 | 0/10 | 77% | 119658 | 9034 | $11.870 | 22.8 | 0 |
| claude-fable-5-2 | 24/24 | 22/24 | 24/24 | 23/24 | 4/10 | 4/10 | 4/10 | 83% | 175024 | 7027 | $37.231 | 25.8 | 0 |

## Mean output tokens per call, by category

| model | media_hi | media_lo | media_zoom | media_ffmpeg | media_real_hi | media_real_lo | media_real_ffmpeg |
|---|---:|---:|---:|---:|---:|---:|---:|
| claude-haiku-5-5 | 2531 | 1966 | 2098 | 2013 | 1941 | 1781 | 2328 |
| claude-sonnet-5-5 | 1467 | 1402 | 1223 | 803 | 1286 | 1400 | 784 |
| claude-opus-5-5 | 933 | 973 | 910 | 926 | 943 | 911 | 1131 |
| claude-fable-5-2 | 1523 | 1600 | 1497 | 1026 | 1354 | 1356 | 1241 |

## Failures

- claude-haiku-5-5 media_ffmpeg/continuity: no FINAL line
- claude-sonnet-5-5 media_ffmpeg/continuity: FINAL was 'unknown', expected '9'
- claude-haiku-5-5 media_ffmpeg/cut: FINAL was 'unable to determine', expected '15'
- claude-opus-5-5 media_ffmpeg/cut: FINAL was 'unknown', expected '15'
- claude-sonnet-5-5 media_ffmpeg/cut: FINAL was 'unknown', expected '15'
- claude-sonnet-5-5 media_ffmpeg/difference: FINAL was '` answer.', expected 'row 2 column 3'
- claude-sonnet-5-5 media_ffmpeg/difference: no FINAL line
- claude-haiku-5-5 media_ffmpeg/freeze: FINAL was 'unable to determine (ffmpeg/ffprobe commands were not approved, so no analysis was performed)', expected '17'
- claude-sonnet-5-5 media_ffmpeg/freeze: FINAL was '` line.', expected '17'
- claude-haiku-5-5 media_ffmpeg/glitch: FINAL was 'unknown', expected '11'
- claude-opus-5-5 media_ffmpeg/glitch: FINAL was 'unknown', expected '11'
- claude-sonnet-5-5 media_ffmpeg/glitch: FINAL was '` line.', expected '11'
- claude-haiku-5-5 media_ffmpeg/label_change: FINAL was '` line.', expected '14'
- claude-haiku-5-5 media_ffmpeg/label_change: no FINAL line
- claude-opus-5-5 media_ffmpeg/label_change: FINAL was 'unknown', expected '14'
- claude-sonnet-5-5 media_ffmpeg/label_change: FINAL was 'unknown', expected '14'
- claude-haiku-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-opus-5-5 media_ffmpeg/motion: FINAL was 'unknown', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/motion: FINAL was 'undetermined', expected 'right'
- claude-haiku-5-5 media_ffmpeg/timecode_jump: no FINAL line
- claude-haiku-5-5 media_ffmpeg/timecode_jump: no FINAL line
- claude-sonnet-5-5 media_ffmpeg/timecode_jump: FINAL was 'unknown', expected '13'
- claude-fable-5-2 media_ffmpeg/tracking: FINAL was 'none — the clip shows no three white discs or marked disc to track', expected 'right'
- claude-haiku-5-5 media_ffmpeg/tracking: FINAL was '` line.', expected 'right'
- claude-haiku-5-5 media_ffmpeg/tracking: FINAL was 'unable to determine', expected 'right'
- claude-sonnet-5-5 media_ffmpeg/tracking: no FINAL line
- claude-haiku-5-5 media_hi/continuity: FINAL was '8', expected '9'
- claude-sonnet-5-5 media_hi/cut: FINAL was '13', expected '15'
- claude-sonnet-5-5 media_hi/cut: FINAL was '13', expected '15'
- claude-sonnet-5-5 media_hi/glitch: FINAL was '10', expected '11'
- claude-sonnet-5-5 media_hi/glitch: FINAL was '10', expected '11'
- claude-sonnet-5-5 media_hi/timecode_jump: FINAL was '12', expected '13'
- claude-haiku-5-5 media_lo/cut: FINAL was '18', expected '15'
- claude-haiku-5-5 media_lo/cut: FINAL was '17', expected '15'
- claude-fable-5-2 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-fable-5-2 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-opus-5-5 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-opus-5-5 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-sonnet-5-5 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-sonnet-5-5 media_lo/fine_detail: FINAL was '4871', expected '4071'
- claude-sonnet-5-5 media_lo/freeze: FINAL was '16', expected '17'
- claude-sonnet-5-5 media_lo/freeze: FINAL was '16', expected '17'
- claude-sonnet-5-5 media_lo/label_change: FINAL was '13', expected '14'
- claude-fable-5-2 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-opus-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-opus-5-5 media_real_ffmpeg/montage_cuts: FINAL was 'unknown', expected '3'
- claude-haiku-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-haiku-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unable to determine', expected '13'
- claude-opus-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-opus-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-sonnet-5-5 media_real_ffmpeg/montage_third_shot: FINAL was 'unknown', expected '13'
- claude-fable-5-2 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_ffmpeg/odd_one_out: FINAL was 'photo_6.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_ffmpeg/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/montage_third_shot: FINAL was '11', expected '13'
- claude-haiku-5-5 media_real_hi/montage_third_shot: FINAL was '11', expected '13'
- claude-fable-5-2 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_hi/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/find_8ball: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/find_zebra: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/montage_third_shot: FINAL was '12', expected '13'
- claude-fable-5-2 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-fable-5-2 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-opus-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-sonnet-5-5 media_real_lo/odd_one_out: FINAL was 'photo_3.jpg', expected 'photo_3.jpg'
- claude-haiku-5-5 media_zoom/continuity: FINAL was '8', expected '9'
- claude-haiku-5-5 media_zoom/continuity: FINAL was '09', expected '9'
- claude-opus-5-5 media_zoom/continuity: FINAL was '8', expected '9'
- claude-sonnet-5-5 media_zoom/continuity: FINAL was '8', expected '9'
- claude-sonnet-5-5 media_zoom/continuity: FINAL was '8', expected '9'
- claude-haiku-5-5 media_zoom/cut: FINAL was '20', expected '15'
- claude-haiku-5-5 media_zoom/cut: FINAL was '16', expected '15'
- claude-sonnet-5-5 media_zoom/freeze: FINAL was '16', expected '17'
- claude-haiku-5-5 media_zoom/glitch: FINAL was '13', expected '11'
- claude-haiku-5-5 media_zoom/glitch: FINAL was '10', expected '11'
- claude-sonnet-5-5 media_zoom/glitch: FINAL was '10', expected '11'
- claude-sonnet-5-5 media_zoom/glitch: FINAL was '10', expected '11'
