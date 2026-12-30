#!/bin/sh
# Complex builds (multi-system integration, SQL engine) with sandboxed shell access.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
python3 compare_models.py --runs 1 --workers 6 --judge none --effort medium --only integration sql_engine > logs/complex-medium.log 2>&1 &
sleep 2
python3 compare_models.py --runs 1 --workers 6 --judge none --effort low --only integration sql_engine > logs/complex-low.log 2>&1 &
sleep 2
python3 compare_models.py --runs 1 --workers 6 --judge none --effort high --only integration sql_engine > logs/complex-high.log 2>&1 &
echo "Complex build runs started (logs/complex-*.log)"
wait
echo "COMPLEX DONE"
