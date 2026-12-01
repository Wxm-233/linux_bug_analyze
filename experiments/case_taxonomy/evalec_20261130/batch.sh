#!/bin/bash
# evalec criteria 3: one parent end to end. EC archive (ecany) -> 5 builds (kbuild, make -k continuation as anyver3) -> lookup
# caches -> anyverec chain -> hugeread -> score; clean only when every step passed (trees kept on failure). WSL, root.
#   bash batch.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/evalec_20261130
KB="python3 $REPO/tools/kbuild/kbuild.py"
L=$HERE/logs
mkdir -p $L
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
cd $HERE
R=$1
O=$HERE/out/$R
mkdir -p $O; rm -f $O/failed.json
fail() { echo "{\"failed_step\": \"$1\", \"tail\": $(tail -c 600 $2 2>/dev/null | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json; echo "== stopped at $1 (trees kept)"; python3 ev6.py - g3 > $L/g3_${R}_stop.log 2>&1; tail -1 $L/g3_${R}_stop.log; exit 1; }
python3 ev6.py - g3 > $L/g3_${R}_start.log 2>&1; tail -1 $L/g3_${R}_start.log
echo "== $(date '+%F %T') $R start; free $(df -h / | tail -1 | awk '{print $4}')"
if [ ! -f /root/work/ec_cache/r10/p_$R/p_$R.json ]; then
  python3 ecany.py variants $R > $L/ecany_variants_$R.log 2>&1; grep -a VARIANTS $L/ecany_variants_$R.log | cut -c1-500
  python3 ecany.py archive $R > $L/ecany_archive_$R.log 2>&1 || fail ec_archive $L/ecany_archive_$R.log
  grep -a ARCHIVE $L/ecany_archive_$R.log | cut -c1-500
fi
echo "   $(date +%T) ec archive ready"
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
for s in caches oldtable segA bres t3 task4 wire prove official ecscore g2 hugeread score; do
  python3 ev6.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
  echo "   $(date +%T) $s exit $rc"
  [ $rc -ne 0 ] && fail $s $L/${R}_$s.log
done
tail -1 $L/${R}_score.log | cut -c1-1500
python3 ev6.py $R clean > $L/${R}_clean.log 2>&1; tail -1 $L/${R}_clean.log
python3 ev6.py - g3 > $L/g3_${R}_end.log 2>&1; tail -1 $L/g3_${R}_end.log
echo "== $(date '+%F %T') $R done; free $(df -h / | tail -1 | awk '{print $4}')"
