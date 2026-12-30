#!/bin/sh
# Media, round 2: the ffmpeg-first condition again with clearer command rules, keyframe
# analysis under all four conditions, and fine-tuning diagnosis on every model.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
M="claude-haiku-5-5 claude-sonnet-5-5 claude-opus-5-5 claude-fable-5-2"
python3 compare_models.py --runs 2 --workers 8 --judge none --effort low --models $M --only media_ffmpeg media_real_ffmpeg keyframe_ffmpeg > logs/media-ffmpeg.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 8 --judge none --effort low --models $M --only keyframe_hi keyframe_lo keyframe_zoom > logs/keyframes.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 8 --judge none --effort low --only finetune_diagnosis > logs/finetune.log 2>&1 &
echo "Media round 2 started (logs/media-ffmpeg.log, keyframes.log, finetune.log)"
wait
echo "MEDIA2 DONE"
