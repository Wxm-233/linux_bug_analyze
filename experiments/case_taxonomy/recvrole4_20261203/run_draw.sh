#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole4_20261203
python3 recvrole4.py draw > logs/draw.log 2>&1; echo "draw exit $?"; tail -3 logs/draw.log | cut -c1-600
