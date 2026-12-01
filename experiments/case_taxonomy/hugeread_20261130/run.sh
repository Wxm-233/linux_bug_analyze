#!/bin/bash
# hugeread: WSL, root. bash run.sh g0 | run <rev> | g1 | frozen | all
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/hugeread_20261130
cd $HERE
mkdir -p logs
case "$1" in
  all)
    python3 hugeread.py frozen
    python3 hugeread.py g0 > logs/g0.log 2>&1; tail -1 logs/g0.log
    python3 hugeread.py g1 > logs/g1.log 2>&1; tail -1 logs/g1.log
    python3 hugeread.py frozen ;;
  *) python3 hugeread.py "$@" ;;
esac
