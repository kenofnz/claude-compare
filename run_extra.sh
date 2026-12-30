#!/bin/sh
# Extra targeted runs: (1) fiction with craft rules, to see whether guidance alone lifts
# quality at no extra cost per piece; (2) three more complex builds for Sonnet 5.5, the
# closest call for the builder rung. Then the panel, after other judging has finished.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
M="claude-opus-5-5 claude-sonnet-5-5 claude-fable-5-2 claude-haiku-5-5 claude-opus-5"
python3 compare_models.py --runs 3 --workers 8 --judge none --effort low --only story_guided --models $M > logs/guided-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 3 --workers 8 --judge none --effort high --only story_guided --models $M > logs/guided-high.log 2>&1 &
sleep 2
python3 compare_models.py --runs 3 --workers 6 --judge none --effort low --only integration sql_engine --models claude-sonnet-5-5 > logs/sonnet-builds.log 2>&1 &
echo "Extra runs started (logs/guided-*.log, logs/sonnet-builds.log)"
wait
echo "Runs done. Waiting for other judging to finish..."
until grep -q "REJUDGE DONE" logs/rejudge-rp.log 2>/dev/null; do sleep 10; done
python3 rejudge.py --workers 12 2>&1 | tee logs/rejudge-extra.log
echo "EXTRA DONE"
