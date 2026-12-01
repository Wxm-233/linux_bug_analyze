#!/bin/bash
# anyverec2 criteria 一: one version end to end through the any-version official entry. EC archive (evalec/ecany.py when
# missing) -> 5 builds (kbuild; --force when the tree has no .config; make -k continuation) -> caches -> chain (shadow CT
# checked by anyverec2.py, never reused across rounds) -> clean only when every step passed (trees kept on failure). WSL, root.
#   bash batch.sh <rev12>            FROM=<t3|task4|wire|prove|official|ecscore|g2> bash batch.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/anyverec2_20261201
EV=$REPO/experiments/case_taxonomy/evalec_20261130
KB="python3 $REPO/tools/kbuild/kbuild.py"
L=$HERE/logs
mkdir -p $L
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
cd $HERE
R=$1
O=$HERE/out/$R
mkdir -p $O; rm -f $O/failed.json
fail() { echo "{\"failed_step\": \"$1\", \"tail\": $(tail -c 600 $2 2>/dev/null | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json; echo "== stopped at $1 (trees kept)"; python3 anyverec2.py - g3 > $L/g3_${R}_stop.log 2>&1; tail -1 $L/g3_${R}_stop.log; exit 1; }
python3 anyverec2.py - g3 > $L/g3_${R}_start.log 2>&1; tail -1 $L/g3_${R}_start.log
echo "== $(date '+%F %T') $R start; free $(df -h / | tail -1 | awk '{print $4}')"
STEPS="caches oldtable segA bres t3 task4 wire prove official ecscore g2"
if [ -n "$FROM" ]; then
  case "$FROM" in t3|task4|wire|prove|official|ecscore|g2) ;; *) echo "FROM=$FROM not allowed"; exit 2;; esac
  S2=""; on=0; for s in $STEPS; do [ "$s" = "$FROM" ] && on=1; [ $on = 1 ] && S2="$S2 $s"; done; STEPS=$S2
  echo "   resume from $FROM:$STEPS"
else
if [ ! -f /root/work/ec_cache/r10/p_$R/p_$R.json ]; then
  python3 $EV/ecany.py variants $R > $L/ecany_variants_$R.log 2>&1; grep -a VARIANTS $L/ecany_variants_$R.log | cut -c1-500
  python3 $EV/ecany.py archive $R > $L/ecany_archive_$R.log 2>&1 || fail ec_archive $L/ecany_archive_$R.log
  grep -a ARCHIVE $L/ecany_archive_$R.log | cut -c1-500
fi
echo "   $(date +%T) ec archive ready"
: > $O/build.txt
for a in riscv x86_64 arm64 arm powerpc; do
  p=${PROF[$a]}; t=/root/work/kbuild/trees/${R}_${a}_${p}; t0=$(date +%s)
  F=""; [ -f $t/out/.config ] || F=--force
  $KB get $R $a $p $F > $L/img_${R}_$a.txt 2> $L/kbuild_${R}_$a.log; rc=$?
  t1=$(date +%s); crc=-
  if [ $rc -ne 0 ] && [ -f $t/out/.config ]; then
    make -C $t/src O=$t/out ARCH=$a LLVM=1 -j20 -k > $L/cont_${R}_$a.log 2>&1; crc=$?
  fi
  echo "$a $p force=${F:-no} rc=$rc build_secs=$((t1 - t0)) cont_rc=$crc cont_secs=$(( $(date +%s) - t1 )) tree=$( [ -d $t ] && du -sh $t | cut -f1 ) cmd_files=$(find $t/out -name '*.o.cmd' 2>/dev/null | wc -l)" | tee -a $O/build.txt
done
fi
for s in $STEPS; do
  python3 anyverec2.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
  echo "   $(date +%T) $s exit $rc"
  [ $rc -ne 0 ] && fail $s $L/${R}_$s.log
done
grep -h 'ec_rows' $L/${R}_ecscore.log 2>/dev/null | cut -c1-600
[ -f $O/shadow.json ] && echo "   shadow: $(python3 -c "import json;d=json.load(open('$O/shadow.json'));print([(x['moved_to'],x['n_problems']) for x in d])")"
python3 anyverec2.py $R clean > $L/${R}_clean.log 2>&1; tail -1 $L/${R}_clean.log
python3 anyverec2.py - g3 > $L/g3_${R}_end.log 2>&1; tail -1 $L/g3_${R}_end.log
echo "== $(date '+%F %T') $R done; free $(df -h / | tail -1 | awk '{print $4}')"
