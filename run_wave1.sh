#!/bin/sh
# Wave 1: six routed setups (three main-session models x two delegation thresholds) on the
# tuning categories, plus the four code strategies on the complex builds, all in parallel.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
TUNE="coding_hard build_shell integration sql_engine architecture research story_writing long_fiction"
for v in haiku-5-5-sized haiku-5-5-all sonnet-5-5-sized sonnet-5-5-all opus-5-5-sized opus-5-5-all; do
  python3 compare_models.py --models routed --effort workflow --routed-dir variants/$v --label routed:$v --runs 1 --workers 5 --judge none --only $TUNE > logs/wave1-$v.log 2>&1 &
  sleep 2
done
python3 strategies.py --only code --cheap claude-haiku-5-5 --strong claude-opus-5-5 --cheap-effort low --strong-effort low --runs 3 --workers 6 > logs/wave1-strategies.log 2>&1 &
echo "Wave 1 started (logs/wave1-*.log)"
wait
echo "WAVE1 RUNS DONE"
