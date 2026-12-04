#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole4_20261203
python3 recvrole4.py run > logs/run.log 2>&1; echo "run exit $?"; tail -2 logs/run.log | cut -c1-300
