#!/bin/bash
# anyver2 criteria 二.1: five wide builds of one version through kbuild (trees are deleted after the run, criteria 二.7). WSL, root.
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
R=$1
KB="python3 $REPO/tools/kbuild/kbuild.py"
HERE=$REPO/experiments/case_taxonomy/anyver2_20261129
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
echo "== $(date +%T) start $R; disk free $(df -h / | tail -1 | awk '{print $4}')"
for a in riscv x86_64 arm64 arm powerpc; do
  p=${PROF[$a]}; t0=$(date +%s)
  $KB get $R $a $p > $HERE/logs/img_${R}_$a.txt 2> $HERE/logs/kbuild_${R}_$a.log; rc=$?
  t=/root/work/kbuild/trees/${R}_${a}_${p}
  echo "   $a $p rc=$rc secs=$(( $(date +%s) - t0 )) tree=$( [ -d $t ] && du -sh $t | cut -f1 ) cmd_files=$(find $t/out -name '*.o.cmd' 2>/dev/null | wc -l)"
done
cd /root/repos/linux && echo "HEAD $(git rev-parse --short=12 HEAD) status_lines=$(git status --short | wc -l)"
echo "== $(date +%T) done; disk free $(df -h / | tail -1 | awk '{print $4}')"
