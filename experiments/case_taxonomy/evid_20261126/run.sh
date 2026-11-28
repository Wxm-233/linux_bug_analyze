#!/bin/bash
# evid_20261126: WSL, root
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/evid_20261126 && mkdir -p logs
echo "== $(date +%T) run"; python3 evid.py run > logs/run.log 2>&1; grep -E "^(==|G[1-4]|done)|Traceback|Error" logs/run.log | cut -c1-400
echo "== $(date +%T) done"
