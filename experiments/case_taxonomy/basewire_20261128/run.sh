#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/basewire_20261128 && mkdir -p logs
echo "== $(date +%T) $1"; python3 basewire.py "$1" > logs/$1.log 2>&1; echo "exit $?"
grep -E "^(R[0-9]|    |e2e)|Traceback|Error|failed" logs/$1.log | cut -c1-3000
