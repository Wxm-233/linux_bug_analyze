#!/bin/bash
# anyverec criteria 一/二: one EC-archived parent end to end (build -> chain with EC from the archive -> EC scoring -> clean).
# Same build / continuation as anyver3/batch.sh. A failing step stops; clean always runs. WSL, root.
#   bash batch.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/anyverec_20261130
KB="python3 $REPO/tools/kbuild/kbuild.py"
L=$HERE/logs
mkdir -p $L
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
cd $HERE
python3 anyverec.py - g3 > $L/g3_start.log 2>&1; tail -1 $L/g3_start.log
R=$1
O=$HERE/out/$R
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
  echo "$a $p rc=$rc build_secs=$((t1 - t0)) cont_rc=$crc cont_secs=$(( $(date +%s) - t1 )) tree=$( [ -d $t ] && du -sh $t | cut -f1 ) cmd_files=$(find $t/out -name '*.o.cmd' 2>/dev/null | wc -l)" | tee -a $O/build.txt
done
for s in oldtable segA bres t3 task4 wire prove official ecscore g2; do
  python3 anyverec.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
  echo "   $(date +%T) $s exit $rc"
  if [ $rc -ne 0 ]; then
    echo "{\"failed_step\": \"$s\", \"tail\": $(tail -c 600 $L/${R}_$s.log | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json
    break
  fi
done
python3 anyverec.py $R clean > $L/${R}_clean.log 2>&1; tail -1 $L/${R}_clean.log
grep -h 'ec_rows' $L/${R}_ecscore.log 2>/dev/null | cut -c1-800
python3 anyverec.py - g3 > $L/g3_end.log 2>&1; tail -1 $L/g3_end.log
echo "== $(date '+%F %T') batch done"
