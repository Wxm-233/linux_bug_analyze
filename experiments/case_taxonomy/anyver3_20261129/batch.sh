#!/bin/bash
# anyver3 criteria 二: versions one after another; per version build (kbuild, -k continuation) -> chain -> clean (always).
# A failing step stops that version only. Already finished versions (score.json + clean.json) are skipped. WSL, root.
#   bash batch.sh <rev12> [<rev12> ...]
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/anyver3_20261129
KB="python3 $REPO/tools/kbuild/kbuild.py"
L=$HERE/logs
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
cd $HERE
python3 anyver3.py - g0 > $L/g0_start.log 2>&1; tail -1 $L/g0_start.log
for R in "$@"; do
  O=$HERE/out/$R
  if [ -f $O/score.json ] && [ -f $O/clean.json ]; then echo "== $R already done"; continue; fi
  mkdir -p $O; rm -f $O/failed.json
  echo "== $(date '+%F %T') $R start; free $(df -h / | tail -1 | awk '{print $4}')"
  : > $O/build.txt
  for a in riscv x86_64 arm64 arm powerpc; do
    p=${PROF[$a]}; t=/root/work/kbuild/trees/${R}_${a}_${p}; t0=$(date +%s)
    $KB get $R $a $p > $L/img_${R}_$a.txt 2> $L/kbuild_${R}_$a.log; rc=$?
    t1=$(date +%s); crc=-
    if [ $rc -ne 0 ] && [ -f $t/out/.config ]; then
      make -C $t/src O=$t/out ARCH=$a LLVM=1 -j20 -k > $L/cont_${R}_$a.log 2>&1; crc=$?
    fi
    echo "$a $p rc=$rc build_secs=$((t1 - t0)) cont_rc=$crc cont_secs=$(( $(date +%s) - t1 )) tree=$( [ -d $t ] && du -sh $t | cut -f1 ) cmd_files=$(find $t/out -name '*.o.cmd' 2>/dev/null | wc -l) failed_objs=$( [ -f $L/cont_${R}_$a.log ] && grep -oE '\[[^]]*: [^]]+\.o\] Error' $L/cont_${R}_$a.log | sort -u | wc -l || echo 0)" | tee -a $O/build.txt
  done
  for s in oldtable segA bres t3 task4 wire prove official score g2; do
    python3 anyver3.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
    echo "   $(date +%T) $s exit $rc"
    if [ $rc -ne 0 ]; then
      echo "{\"failed_step\": \"$s\", \"tail\": $(tail -c 600 $L/${R}_$s.log | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json
      break
    fi
  done
  python3 anyver3.py $R clean > $L/${R}_clean.log 2>&1; tail -1 $L/${R}_clean.log
  grep -h '"hits"' $L/${R}_score.log 2>/dev/null | cut -c1-600
done
cd /root/repos/linux && echo "HEAD $(git rev-parse --short=12 HEAD) status_lines=$(git status --short | wc -l)"
cd $HERE && python3 anyver3.py - g0 > $L/g0_end.log 2>&1; tail -1 $L/g0_end.log
echo "== $(date '+%F %T') batch done"
