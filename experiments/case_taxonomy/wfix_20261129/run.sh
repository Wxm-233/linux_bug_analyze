#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/wfix_20261129 && mkdir -p logs
n="$1${2:+_$2}"
echo "== $(date +%T) $n"; python3 wfix.py "$@" > logs/$n.log 2>&1; echo "exit $?"
cut -c1-400 logs/$n.log | grep -v "^    OK " | tail -25
