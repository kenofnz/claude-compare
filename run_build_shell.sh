#!/bin/sh
# Build task with sandboxed shell access (writes limited to a scratch folder, no network).
cd "$(dirname "$0")" || exit 1
mkdir -p logs
python3 compare_models.py --runs 2 --workers 4 --effort medium --only build_shell > logs/buildshell-medium.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --effort low --only build_shell > logs/buildshell-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 2 --workers 4 --effort high --only build_shell > logs/buildshell-high.log 2>&1 &
echo "Sandboxed build runs started (logs/buildshell-*.log)"
wait
echo "BUILD SHELL DONE"
