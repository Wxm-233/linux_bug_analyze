#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvmain_20261203
python3 recvmain.py write > logs/write.log 2>&1; echo "write exit $?"
python3 recvmain.py g34 > logs/g34.log 2>&1; echo "g34 exit $?"; tail -1 logs/g34.log
