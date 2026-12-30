#!/bin/sh
# Wave 2: expensive main sessions with a firm rule to delegate builds (small work stays in
# the session). Two attempts per task. Then the house-style rescoring of saved fiction,
# once all other judging has finished (they write the same result files).
cd "$(dirname "$0")" || exit 1
mkdir -p logs
for v in opus-5-5-firm sonnet-5-5-firm; do
  python3 compare_models.py --models routed --effort workflow --routed-dir variants/$v --label routed:$v --runs 2 --workers 6 --judge none --only coding_hard build_shell integration sql_engine > logs/wave2-$v.log 2>&1 &
  sleep 2
done
echo "Wave 2 started (logs/wave2-*.log)"
wait
echo "Wave 2 runs done. Waiting for judging to finish before house-style rescoring..."
until grep -q "REJUDGE DONE" logs/rejudge-extra.log 2>/dev/null; do sleep 10; done
python3 house_style.py rescore 2>&1 | tee logs/house-rescore.log
echo "WAVE2 DONE"
