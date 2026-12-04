#!/bin/bash
# anyverec3 criteria 一: anyverec2's entry plus the new-field steps (cls2 cards wchain evid4 outfix perbuild pathall final) before clean.
# anyverec2 part: EC archive (evalec/ecany.py when
# missing) -> 5 builds (kbuild; --force when the tree has no .config; make -k continuation) -> caches -> chain (shadow CT
# checked by anyverec3.py, never reused across rounds) -> clean only when every step passed (trees kept on failure). WSL, root.
# amendment 2: g2pre before clean; FROM resumes rebuild missing trees. amendment 4: FROM=g2pre runs no step, only g2pre -> clean -> g2check.
#   bash batch.sh <rev12>            FROM=<t3|...|g2|cls2|cards|wchain|evid4|outfix|perbuild|pathall|final> bash batch.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0          # amendment 1: reproducible pathchk records
HERE=$REPO/experiments/case_taxonomy/anyverec3_20261202
EV=$REPO/experiments/case_taxonomy/evalec_20261130
KB="python3 $REPO/tools/kbuild/kbuild.py"
L=$HERE/logs
mkdir -p $L
declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)
cd $HERE
R=$1
O=$HERE/out/$R
mkdir -p $O; rm -f $O/failed.json
fail() { echo "{\"failed_step\": \"$1\", \"tail\": $(tail -c 600 $2 2>/dev/null | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json; echo "== stopped at $1 (trees kept)"; python3 anyverec3.py - g3 > $L/g3_${R}_stop.log 2>&1; tail -1 $L/g3_${R}_stop.log; exit 1; }
python3 anyverec3.py - g3 > $L/g3_${R}_start.log 2>&1; tail -1 $L/g3_${R}_start.log
echo "== $(date '+%F %T') $R start; free $(df -h / | tail -1 | awk '{print $4}')"
STEPS="caches oldtable segA bres t3 task4 wire prove official ecscore g2 cls2 cards wchain evid4 outfix perbuild pathall final"
if [ -n "$FROM" ]; then
  case "$FROM" in g2pre|t3|task4|wire|prove|official|ecscore|g2|cls2|cards|wchain|evid4|outfix|perbuild|pathall|final) ;; *) echo "FROM=$FROM not allowed"; exit 2;; esac
  S2=""; on=0; for s in $STEPS; do [ "$s" = "$FROM" ] && on=1; [ $on = 1 ] && S2="$S2 $s"; done; STEPS=$S2
  echo "   resume from $FROM:$STEPS"
fi
need_build=1                     # amendment 2: a resume rebuilds the trees when any of the 5 is missing
if [ -n "$FROM" ]; then
  need_build=0
  for a in riscv x86_64 arm64 arm powerpc; do [ -f /root/work/kbuild/trees/${R}_${a}_${PROF[$a]}/out/.config ] || need_build=1; done
  echo "   need_build=$need_build"
fi
if [ $need_build = 1 ]; then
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
  python3 anyverec3.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
  echo "   $(date +%T) $s exit $rc"
  [ $rc -ne 0 ] && fail $s $L/${R}_$s.log
done
grep -h 'ec_rows' $L/${R}_ecscore.log 2>/dev/null | cut -c1-600
[ -f $O/shadow.json ] && echo "   shadow: $(python3 -c "import json;d=json.load(open('$O/shadow.json'));print([(x['moved_to'],x['n_problems']) for x in d])")"
python3 anyverec3.py $R g2pre > $L/${R}_g2pre.log 2>&1 || fail g2pre $L/${R}_g2pre.log   # amendment 2: G2b/c/d before clean
echo "   $(date +%T) g2pre: $(tail -1 $L/${R}_g2pre.log)"
python3 anyverec3.py $R clean > $L/${R}_clean.log 2>&1; tail -1 $L/${R}_clean.log
python3 anyverec3.py - g3 > $L/g3_${R}_afterclean.log 2>&1
python3 anyverec3.py $R g2check > $L/${R}_g2check.log 2>&1; echo "   g2check: $(grep -o '\"G2_pass\": [a-z]*' $L/${R}_g2check.log)"
python3 anyverec3.py - g3 > $L/g3_${R}_end.log 2>&1; tail -1 $L/g3_${R}_end.log
echo "== $(date '+%F %T') $R done; free $(df -h / | tail -1 | awk '{print $4}')"
