#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole3_20261203
python3 recvrole3.py run > logs/run.log 2>&1; echo "run exit $?"
tail -3 logs/run.log | cut -c1-300
