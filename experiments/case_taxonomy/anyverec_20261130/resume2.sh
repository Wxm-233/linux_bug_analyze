#!/bin/bash
# anyverec amendment 1: fill the four lookup caches for <rev> with each engine's own single-version entry, restore the riscv
# source tree from kbuild's pristine copy (cp -al, as kbuild does), then resume task4 .. g2; clean only after success. WSL, root.
#   bash resume2.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
CT=$REPO/experiments/case_taxonomy
HERE=$CT/anyverec_20261130
L=$HERE/logs
cd $HERE
R=$1
O=$HERE/out/$R
FULL=$(git -C /root/repos/linux rev-parse $R)
rm -f $O/failed.json
python3 anyverec.py - g3 > $L/g3_resume2.log 2>&1; tail -1 $L/g3_resume2.log
echo "== $(date '+%F %T') $R fill caches; free $(df -h / | tail -1 | awk '{print $4}')"
for e in "TLB commitmode_tlb_20261117/cmtlb.py" "CTX3 ctxeff3_20261118/ctxeff3.py" "WK weakov2_20261118/weakov2.py" "XA2 xvatom2_20261119/xvatom2.py"; do
  set -- $e
  (cd $CT/$(dirname $2) && python3 $(basename $2) engine $FULL) > $L/${R}_cache_$1.log 2>&1
  ok=$(python3 -c "import json;d=json.load(open('/root/work/commitmode_cache/$1/$FULL.json'));print(d.get('ok'), d.get('n', len(d.get('cands',[]))), d.get('secs'))" 2>&1)
  echo "   $(date +%T) cache $1: ok n secs = $ok"
  case "$ok" in True*) ;; *) echo "{\"failed_step\": \"cache_$1\", \"tail\": \"$ok\"}" > $O/failed.json; echo "cache $1 not ok, stop"; exit 1;; esac
done
T=/root/work/kbuild/trees/${R}_riscv_wide2
if [ ! -d $T/src ]; then mkdir -p $T && cp -al /root/work/kbuild/pristine/$R $T/src && echo "   restored $T/src from pristine"; fi
for s in task4 wire prove official ecscore g2; do
  python3 anyverec.py $R $s > $L/${R}_$s.log 2>&1; rc=$?
  echo "   $(date +%T) $s exit $rc"
  if [ $rc -ne 0 ]; then
    echo "{\"failed_step\": \"$s\", \"tail\": $(tail -c 600 $L/${R}_$s.log | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')}" > $O/failed.json
    echo "== stopped at $s (trees kept)"; exit 1
  fi
done
python3 anyverec.py $R clean > $L/${R}_clean2.log 2>&1; tail -1 $L/${R}_clean2.log
grep -h 'ec_rows' $L/${R}_ecscore.log 2>/dev/null | cut -c1-800
python3 anyverec.py - g3 > $L/g3_end2.log 2>&1; tail -1 $L/g3_end2.log
echo "== $(date '+%F %T') resume2 done"
