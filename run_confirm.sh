#!/bin/sh
# Confirmation: a session with the rendered instructions installed, run as a contestant on
# the same tasks as the plain model, to see what the instructions themselves cost or save.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
python3 compare_models.py --models routed --effort workflow --routed-dir dist --label setup:final --runs 2 --workers 8 --judge none --only coding_hard build_shell integration sql_engine finetune_diagnosis media_tool keyframe_tool media_hi > logs/confirm.log 2>&1
tail -n 1 logs/confirm.log
echo "CONFIRM DONE"
