#!/bin/bash
# anyver2 criteria 二.1: a failed kbuild build is continued with -k (same make arguments as kbuild.py:145) so that every
# compilable unit gets its .cmd file; link failures (vdso) and single-file errors are recorded, not fixed. WSL, root.
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
R=$1; shift
HERE=$REPO/experiments/case_taxonomy/anyver2_20261129
declare -A KA=([riscv]=riscv [x86_64]=x86_64 [arm64]=arm64 [arm]=arm [powerpc]=powerpc)
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
for a in "$@"; do
  t=/root/work/kbuild/trees/${R}_${a}_${PROF[$a]}; t0=$(date +%s)
  make -C $t/src O=$t/out ARCH=${KA[$a]} LLVM=1 -j20 -k > $HERE/logs/cont_${R}_$a.log 2>&1; rc=$?
  echo "   $a cont rc=$rc secs=$(( $(date +%s) - t0 )) cmd_files=$(find $t/out -name '*.o.cmd' | wc -l) errors=$(grep -c ' error:' $HERE/logs/cont_${R}_$a.log) failed_objs=$(grep -oE '\[[^]]*: [^]]+\.o\] Error' $HERE/logs/cont_${R}_$a.log | sort -u | wc -l)"
done
df -h / | tail -1
