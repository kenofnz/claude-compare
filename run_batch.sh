#!/bin/sh
# Runs the senior-level tasks at three effort levels in parallel, and at the same time
# generates the shared 100,000-word manuscript and then tests every model against it.
cd "$(dirname "$0")" || exit 1
mkdir -p logs

python3 compare_models.py --runs 2 --workers 4 --effort medium --only architecture build > logs/senior-medium.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --effort low --only architecture build > logs/senior-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --effort high --only architecture build > logs/senior-high.log 2>&1 &

echo "Senior-level runs started (logs/senior-*.log). Generating manuscript..."
if python3 long_context.py generate 2>&1 | tee logs/manuscript.log | grep -v "^  \["; then
    if [ -f manuscript.md ]; then
        echo "Manuscript ready. Starting long-context tests at three effort levels..."
        python3 compare_models.py --runs 1 --workers 3 --effort medium --only long_context long_context_writing > logs/longctx-medium.log 2>&1 &
        sleep 2
        python3 compare_models.py --runs 1 --workers 3 --effort low --only long_context long_context_writing > logs/longctx-low.log 2>&1 &
        sleep 2
        python3 compare_models.py --runs 1 --workers 3 --effort high --only long_context long_context_writing > logs/longctx-high.log 2>&1 &
    fi
fi
wait
echo "BATCH DONE"
