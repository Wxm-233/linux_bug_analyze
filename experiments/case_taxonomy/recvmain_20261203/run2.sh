#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvmain_20261203
python3 recvmain.py units > logs/units2.log 2>&1 || { echo units failed; tail -5 logs/units2.log; exit 1; }
tail -1 logs/units2.log
python3 recvmain.py run > logs/run2.log 2>&1; echo "run exit $?"
python3 recvmain.py write > logs/write2.log 2>&1; echo "write exit $?"
python3 recvmain.py g34 > logs/g34_2.log 2>&1; echo "g34 exit $?"; tail -1 logs/g34_2.log
