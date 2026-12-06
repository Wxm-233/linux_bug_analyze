#!/bin/bash
# Amendment-1 Round 3 serial batch driver (resumes 1a087033a6ba at wire, then runs 121f9fd1c308 & 07b4377bdbe7).
set -u
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0

PREP="$REPO/experiments/case_taxonomy/blindprep_20261205"
HERE="$REPO/experiments/case_taxonomy/blindeval_20261205"
OUT_ROOT="$HERE/out"
mkdir -p "$OUT_ROOT" "$HERE/logs"

REVS=$(python3 -c 'import json,sys; d=json.loads(open(sys.argv[1]).read()); print(" ".join(x["parent_rev12"] for x in d["versions"] if x["role"]=="primary"))' "$PREP/heldout_manifest.json")
echo "== $(date '+%F %T') Round 3 (Amendment 1) primary revs: $REVS; free $(df -h / | tail -1 | awk '{print $4}')"

FAILED=0
for R in $REVS; do
  if [ -f "$OUT_ROOT/$R/run_manifest.json" ] && python3 -c 'import json,sys; sys.exit(0 if json.loads(open(sys.argv[1]).read()).get("pass") else 1)' "$OUT_ROOT/$R/run_manifest.json" 2>/dev/null; then
    echo "== $(date '+%F %T') [$R] already verified PASS, skipping"
    continue
  fi
  FROM=""
  if [ "$R" = "1a087033a6ba" ] && [ -f "$OUT_ROOT/$R/failed.json" ]; then
    FROM="wire"
  fi
  echo "== $(date '+%F %T') [$R] launching run_blind_ver_safe.sh (from=${FROM:-begin})..."
  bash "$HERE/run_blind_ver_safe.sh" "$R" "$OUT_ROOT" "$FROM" > "$HERE/logs/${R}_driver_a1.log" 2>&1
  rc=$?
  echo "== $(date '+%F %T') [$R] finished rc=$rc; free $(df -h / | tail -1 | awk '{print $4}')"
  if [ $rc -ne 0 ]; then
    echo "   tail of $HERE/logs/${R}_driver_a1.log:"
    tail -n 20 "$HERE/logs/${R}_driver_a1.log"
    FAILED=$((FAILED + 1))
  fi
done

echo "== $(date '+%F %T') Round 3 (Amendment 1) batch builds finished (failed=$FAILED); free $(df -h / | tail -1 | awk '{print $4}')"
exit $FAILED
