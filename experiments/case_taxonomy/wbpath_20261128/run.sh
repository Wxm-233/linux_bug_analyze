#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/wbpath_20261128 && mkdir -p logs
echo "== $(date +%T) $1"; python3 wbpath.py "$1" > logs/$1.log 2>&1; echo "exit $?"
cut -c1-500 logs/$1.log | tail -45
