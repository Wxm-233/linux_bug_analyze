#!/bin/bash
# Amendment-1 resumable whole-version driver (uses run_ver_safe.py; zero edits to blindprep_20261205).
# Usage: bash run_blind_ver_safe.sh <rev12> <OUT_ROOT> [FROM_BASE_STEP]
set -u
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0

HERE="$REPO/experiments/case_taxonomy/blindeval_20261205"
EV="$REPO/experiments/case_taxonomy/evalec_20261130"
KB="python3 $REPO/tools/kbuild/kbuild.py"

R="$1"
OUT_ROOT="${2:-$HERE/out}"
FROM_STEP="${3:-}"
O="$OUT_ROOT/$R"
L="$(dirname "$OUT_ROOT")/logs"
mkdir -p "$O" "$L"
rm -f "$O/failed.json"

declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)

fail() {
  local step="$1" logfile="$2"
  python3 -c 'import json,sys; p=sys.argv[2]; t=open(p,errors="replace").read()[-800:] if p else ""; open(sys.argv[3],"w").write(json.dumps({"failed_step":sys.argv[1],"tail":t},ensure_ascii=False,indent=2)+"\n")' "$step" "$logfile" "$O/failed.json"
  echo "== [FAIL] $R stopped at $step (trees kept); free $(df -h / | tail -1 | awk '{print $4}')"
  exit 1
}

echo "== $(date '+%F %T') [$R] start (out=$OUT_ROOT, from=${FROM_STEP:-begin}); free $(df -h / | tail -1 | awk '{print $4}')"

# 1. EC archive (reuse if cached)
if [ ! -f "/root/work/ec_cache/r10/p_${R}/p_${R}.json" ]; then
  echo "   $(date +%T) [ec] generating variants & archive..."
  python3 "$EV/ecany.py" variants "$R" > "$L/${R}_ec_variants.log" 2>&1
  python3 "$EV/ecany.py" archive "$R" > "$L/${R}_ec_archive.log" 2>&1 || fail ec_archive "$L/${R}_ec_archive.log"
fi

# 2. 5 main kbuild builds (reuse if tree already has >=200 .o.cmd files!)
: > "$O/build.txt"
for a in riscv x86_64 arm64 arm powerpc; do
  p="${PROF[$a]}"
  t="/root/work/kbuild/trees/${R}_${a}_${p}"
  ncmd_pre=$(find "$t/out" -name '*.o.cmd' 2>/dev/null | wc -l)
  if [ -f "$t/out/.config" ] && [ "$ncmd_pre" -ge 200 ]; then
    echo "$a $p reused=yes cmd_files=$ncmd_pre" | tee -a "$O/build.txt"
    continue
  fi
  t0=$(date +%s)
  F=""
  [ -f "$t/out/.config" ] || F="--force"
  $KB get "$R" "$a" "$p" $F > "$L/${R}_img_${a}.txt" 2> "$L/${R}_kbuild_${a}.log"
  rc=$?
  t1=$(date +%s)
  crc="-"
  if [ $rc -ne 0 ] && [ -f "$t/out/.config" ]; then
    make -C "$t/src" "O=$t/out" "ARCH=$a" LLVM=1 -j20 -k > "$L/${R}_cont_${a}.log" 2>&1
    crc=$?
  fi
  t2=$(date +%s)
  ncmd=$(find "$t/out" -name '*.o.cmd' 2>/dev/null | wc -l)
  echo "$a $p force=${F:-no} rc=$rc build_secs=$((t1 - t0)) cont_rc=$crc cont_secs=$((t2 - t1)) cmd_files=$ncmd" | tee -a "$O/build.txt"
  if [ ! -f "$t/out/.config" ] || [ "$ncmd" -lt 200 ]; then
    fail "build_${a}" "$L/${R}_kbuild_${a}.log"
  fi
done

# 3. anyverec3 base 19 steps (resume from FROM_STEP if provided)
STEPS="caches oldtable segA bres t3 task4 wire prove official ecscore g2 cls2 cards wchain evid4 outfix perbuild pathall final"
STARTED=0
[ -z "$FROM_STEP" ] && STARTED=1
for s in $STEPS; do
  if [ $STARTED -eq 0 ]; then
    if [ "$s" = "$FROM_STEP" ]; then
      STARTED=1
    else
      echo "   $(date +%T) [base] $s skipped (resuming from $FROM_STEP)"
      continue
    fi
  fi
  python3 "$HERE/run_ver_safe.py" --out-root "$OUT_ROOT" base "$R" "$s" > "$L/${R}_base_${s}.log" 2>&1
  rc=$?
  echo "   $(date +%T) [base] $s exit $rc"
  [ $rc -ne 0 ] && fail "base_${s}" "$L/${R}_base_${s}.log"
done

# 4. Same-version i386_defconfig (non-PAE) build
python3 "$HERE/run_ver_safe.py" --out-root "$OUT_ROOT" build_i386 "$R" > "$L/${R}_build_i386.log" 2>&1 || fail build_i386 "$L/${R}_build_i386.log"

# 5. BOTH WS legacy (depth=1) and WS v2 (depth=3 + bitfield write) on the EXACT SAME build trees
for v in legacy v2; do
  for m in arm i386; do
    python3 "$HERE/run_ver_safe.py" --out-root "$OUT_ROOT" ws_scan "$R" "$m" "$v" > "$L/${R}_ws_${v}_${m}.log" 2>&1 || fail "ws_${v}_${m}" "$L/${R}_ws_${v}_${m}.log"
  done
done

# 6. Verify provenance & write run_manifest.json
python3 "$HERE/run_ver_safe.py" --out-root "$OUT_ROOT" verify "$R" > "$L/${R}_verify.log" 2>&1 || fail verify "$L/${R}_verify.log"

# 7. Clean build trees & pristine copy
python3 "$HERE/run_ver_safe.py" --out-root "$OUT_ROOT" clean "$R" > "$L/${R}_clean.log" 2>&1 || fail clean "$L/${R}_clean.log"

echo "== $(date '+%F %T') [$R] ALL DONE; free $(df -h / | tail -1 | awk '{print $4}')"
