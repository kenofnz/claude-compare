#!/bin/sh
# Two more attempts per fiction/roleplay task at each effort level (three in total with the
# first run), unjudged; then the three-judge panel scores every judged response so far.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
python3 compare_models.py --runs 2 --workers 4 --judge none --effort medium --only story_writing roleplay long_fiction > logs/repeat-medium.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --judge none --effort low --only story_writing roleplay long_fiction > logs/repeat-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --judge none --effort high --only story_writing roleplay long_fiction > logs/repeat-high.log 2>&1 &
echo "Repeat runs started (logs/repeat-*.log)"
wait
echo "Repeats done. Starting judge panel..."
python3 rejudge.py --workers 8 2>&1 | tee logs/rejudge.log
echo "REPEATS AND PANEL DONE"
