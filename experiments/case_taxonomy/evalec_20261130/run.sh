#!/bin/bash
# evalec: WSL, root.  bash run.sh <ecany.py args...>  (logs to logs/ecany_<cmd>_<rev>.log)
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/evalec_20261130
cd $HERE
mkdir -p logs
echo "== $(date '+%F %T') ecany $*; free $(df -h / | tail -1 | awk '{print $4}')"
python3 ecany.py "$@" > logs/ecany_$1_${2:-9160cffd45ee}.log 2>&1; rc=$?
grep -a -E '^(G0|VARIANTS|ARCHIVE|EC4|EC5|only_orig)' logs/ecany_$1_${2:-9160cffd45ee}.log | cut -c1-600
echo "== $(date '+%F %T') exit $rc; free $(df -h / | tail -1 | awk '{print $4}')"
