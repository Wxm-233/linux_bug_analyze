#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvmain_20261203
python3 recvmain.py units > logs/units.log 2>&1 || { echo units failed; tail -5 logs/units.log; exit 1; }
tail -1 logs/units.log
python3 recvmain.py run > logs/run.log 2>&1; echo "run exit $?"; tail -2 logs/run.log | cut -c1-200
