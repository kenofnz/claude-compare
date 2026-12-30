#!/bin/sh
# Multi-turn roleplay scene, with and without craft rules, at low and high effort; then the
# panel scores the transcripts (after any judging already in progress has finished).
cd "$(dirname "$0")" || exit 1
mkdir -p logs
M="claude-opus-5-5 claude-fable-5-2 claude-fable-5-1 claude-opus-5 claude-sonnet-5-5 claude-haiku-5-5"
python3 compare_models.py --runs 2 --workers 8 --judge none --effort low --only roleplay_session --models $M > logs/rp-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 8 --judge none --effort high --only roleplay_session --models $M > logs/rp-high.log 2>&1 &
echo "Roleplay scene runs started (logs/rp-*.log)"
wait
echo "Scenes done. Waiting for other judging to finish..."
until grep -q "REJUDGE DONE" logs/rejudge-loops.log 2>/dev/null; do sleep 10; done
python3 rejudge.py --workers 12 2>&1 | tee logs/rejudge-rp.log
echo "RP DONE"
