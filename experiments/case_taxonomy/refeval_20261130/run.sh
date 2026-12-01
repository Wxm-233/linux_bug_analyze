#!/bin/bash
# refeval: WSL wrapper.  bash run.sh g0 | supply | g2 | src | rmsrc
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/refeval_20261130 && mkdir -p logs
case $1 in
  src) bash ../ecbuild_20261122/ensure_src.sh df2908090cda ;;
  rmsrc) rm -rf /root/work/ecver/df2908090cda/src /root/work/refeval; echo removed ;;
  *) python3 refeval.py $1 > logs/$1.log 2>&1; echo "exit $?"; tail -40 logs/$1.log ;;
esac
