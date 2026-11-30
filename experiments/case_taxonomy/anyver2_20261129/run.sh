#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/anyver2_20261129 && mkdir -p logs
n="$(echo "$*" | tr ' /' '__')"
echo "== $(date +%T) $*"; python3 anyver2.py "$@" > logs/$n.log 2>&1; echo "exit $?"
grep -E "Traceback|Error|^cc |^symbols|^G1|done|^\{" logs/$n.log | cut -c1-1500 | tail -20
