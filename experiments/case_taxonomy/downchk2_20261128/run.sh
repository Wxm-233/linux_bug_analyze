#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/downchk2_20261128 && mkdir -p logs
echo "== $(date +%T) $1"; python3 downchk2.py "$1" > logs/$1.log 2>&1; echo "exit $?"
grep -E "^(G[0-9]|K[0-9]|build|families|fresh)|Traceback|Error" logs/$1.log | cut -c1-1500
