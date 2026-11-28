#!/bin/bash
# cls3wire_20261128: WSL, root.  bash run.sh table | scan <rev> | evalscore
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/cls3wire_20261128 && mkdir -p logs
echo "== $(date +%T) $*"; python3 wire.py "$@" > logs/$1${2:+_$2}.log 2>&1; echo "exit $?"
grep -E "^(==|G[1-4]|K[0-9]|done)|Traceback|Error" logs/$1${2:+_$2}.log | cut -c1-600
echo "== $(date +%T) done"
