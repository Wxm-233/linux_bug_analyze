#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole2_20261203
mkdir -p logs
python3 recvrole2.py select > logs/select.log 2>&1; echo "exit $?"
