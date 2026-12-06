#!/bin/bash
# Plan 19 Round 3 serial batch driver (blindeval_20261205).
# Reads ONLY parent_rev12 (role == primary) from blindprep_20261205/heldout_manifest.json.
# Runs one version at a time: EC archive -> 5 builds -> anyverec3 -> i386 -> ws_legacy + ws_v2 -> verify -> clean.
set -u
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0

PREP="$REPO/experiments/case_taxonomy/blindprep_20261205"
HERE="$REPO/experiments/case_taxonomy/blindeval_20261205"
OUT_ROOT="$HERE/out"
mkdir -p "$OUT_ROOT" "$HERE/logs"

REVS=$(python3 -c 'import json,sys; d=json.loads(open(sys.argv[1]).read()); print(" ".join(x["parent_rev12"] for x in d["versions"] if x["role"]=="primary"))' "$PREP/heldout_manifest.json")
echo "== $(date '+%F %T') Round 3 primary revs: $REVS; free $(df -h / | tail -1 | awk '{print $4}')"

FAILED=0
for R in $REVS; do
  if [ -f "$OUT_ROOT/$R/run_manifest.json" ] && python3 -c 'import json,sys; sys.exit(0 if json.loads(open(sys.argv[1]).read()).get("pass") else 1)' "$OUT_ROOT/$R/run_manifest.json" 2>/dev/null; then
    echo "== $(date '+%F %T') [$R] already verified PASS, skipping"
    continue
  fi
  echo "== $(date '+%F %T') [$R] launching run_blind_ver.sh..."
  bash "$PREP/run_blind_ver.sh" "$R" "$OUT_ROOT" > "$HERE/logs/${R}_driver.log" 2>&1
  rc=$?
  echo "== $(date '+%F %T') [$R] finished rc=$rc; free $(df -h / | tail -1 | awk '{print $4}')"
  if [ $rc -ne 0 ]; then
    echo "   tail of $HERE/logs/${R}_driver.log:"
    tail -n 20 "$HERE/logs/${R}_driver.log"
    FAILED=$((FAILED + 1))
  fi
done

echo "== $(date '+%F %T') Round 3 batch builds finished (failed=$FAILED); free $(df -h / | tail -1 | awk '{print $4}')"
exit $FAILED
