#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/widthchain_20261128 && mkdir -p logs
echo "== $(date +%T) $1"; python3 widthchain.py "$1" > logs/$1.log 2>&1; echo "exit $?"
grep -E "^(C[0-9]|    )|Traceback|Error|failed" logs/$1.log | cut -c1-3000
