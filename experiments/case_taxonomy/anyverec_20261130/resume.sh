#!/bin/bash
# anyverec: resume after the user-requested stop (11-30 ~11:50, stopped inside segA). Builds and oldtable are done and kept;
# runs segA .. g2, then clean (always) and the end frozen check. Same steps and code as batch.sh. WSL, root.
#   bash resume.sh <rev12>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
HERE=$REPO/experiments/case_taxonomy/anyverec_20261130
L=$HERE/logs
cd $HERE
R=$1
O=$HERE/out/$R
rm -f $O/failed.json
python3 anyverec.py - g3 > $L/g3_resume.log 2>&1; tail -1 $L/g3_resume.log
echo "== $(date '+%F %T') $R resume from segA; free $(df -h / | tail -1 | awk '{print $4}')"
for s in segA bres t3 task4 wire prove official ecscore g2; do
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
echo "== $(date '+%F %T') resume done"
