#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/e2bind_20261128 && mkdir -p logs
echo "== $(date +%T) $1"; python3 e2bind.py "$1" > logs/$1.log 2>&1; echo "exit $?"
grep -E "^(G[0-9]|TASK|NO-RECORD|    |==|SELFTEST)|Traceback|Error" logs/$1.log | cut -c1-1500
