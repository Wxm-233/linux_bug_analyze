#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole5_20261203
python3 recvrole5.py dev > logs/dev.log 2>&1; echo "dev exit $?"; cut -c1-300 logs/dev.log
