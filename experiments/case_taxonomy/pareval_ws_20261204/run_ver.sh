#!/bin/bash
# End-to-end single-version driver for pareval_ws_20261204 (builds -> base -> i386 -> WS arm/i386 -> verify -> clean).
set -u
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0

HERE="$REPO/experiments/case_taxonomy/pareval_ws_20261204"
EV="$REPO/experiments/case_taxonomy/evalec_20261130"
KB="python3 $REPO/tools/kbuild/kbuild.py"
L="$HERE/logs"
mkdir -p "$L"

R="$1"
O="$HERE/out/$R"
mkdir -p "$O"
rm -f "$O/failed.json"

declare -A PROF=([riscv]=wide2 [x86_64]=wide2 [arm64]=widemte2 [arm]=widearm2 [powerpc]=wide2)

fail() {
  local step="$1" logfile="$2"
  python3 -c 'import json,sys; p=sys.argv[2]; t=open(p,errors="replace").read()[-800:] if p else ""; open(sys.argv[3],"w").write(json.dumps({"failed_step":sys.argv[1],"tail":t},ensure_ascii=False,indent=2)+"\n")' "$step" "$logfile" "$O/failed.json"
  echo "== [FAIL] $R stopped at $step (trees kept); free $(df -h / | tail -1 | awk '{print $4}')"
  exit 1
}

echo "== $(date '+%F %T') [$R] start; free $(df -h / | tail -1 | awk '{print $4}')"

# 1. EC archive (if not already present in /root/work/ec_cache/r10)
if [ ! -f "/root/work/ec_cache/r10/p_${R}/p_${R}.json" ]; then
  echo "   $(date +%T) [ec] generating variants & archive..."
  python3 "$EV/ecany.py" variants "$R" > "$L/${R}_ec_variants.log" 2>&1
  grep -a VARIANTS "$L/${R}_ec_variants.log" | cut -c1-400 || true
  python3 "$EV/ecany.py" archive "$R" > "$L/${R}_ec_archive.log" 2>&1 || fail ec_archive "$L/${R}_ec_archive.log"
  grep -a ARCHIVE "$L/${R}_ec_archive.log" | cut -c1-400 || true
fi
echo "   $(date +%T) [ec] archive ready"

# 2. 5 main kbuild builds (reuse if .config already exists)
: > "$O/build.txt"
for a in riscv x86_64 arm64 arm powerpc; do
  p="${PROF[$a]}"
  t="/root/work/kbuild/trees/${R}_${a}_${p}"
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
  sz=$( [ -d "$t" ] && du -sh "$t" | cut -f1 || echo "0" )
  ncmd=$(find "$t/out" -name '*.o.cmd' 2>/dev/null | wc -l)
  echo "$a $p force=${F:-no} rc=$rc build_secs=$((t1 - t0)) cont_rc=$crc cont_secs=$((t2 - t1)) tree=$sz cmd_files=$ncmd" | tee -a "$O/build.txt"
  if [ ! -f "$t/out/.config" ] || [ "$ncmd" -lt 200 ]; then
    fail "build_${a}" "$L/${R}_kbuild_${a}.log"
  fi
done
echo "   $(date +%T) [builds5] done; free $(df -h / | tail -1 | awk '{print $4}')"

# 3. anyverec3 full base pipeline (isolated into pareval_ws_20261204/out/$R)
STEPS="caches oldtable segA bres t3 task4 wire prove official ecscore g2 cls2 cards wchain evid4 outfix perbuild pathall final"
for s in $STEPS; do
  python3 "$HERE/run_ver.py" base "$R" "$s" > "$L/${R}_base_${s}.log" 2>&1
  rc=$?
  echo "   $(date +%T) [base] $s exit $rc"
  [ $rc -ne 0 ] && fail "base_${s}" "$L/${R}_base_${s}.log"
done

# 4. Same-version i386_defconfig (non-PAE) build
python3 "$HERE/run_ver.py" build_i386 "$R" > "$L/${R}_build_i386.log" 2>&1 || fail build_i386 "$L/${R}_build_i386.log"
tail -1 "$L/${R}_build_i386.log"

# 5. Real WS truncation scan (arm + i386) BEFORE cleaning trees
for m in arm i386; do
  python3 "$HERE/run_ver.py" ws_scan "$R" "$m" > "$L/${R}_ws_${m}.log" 2>&1 || fail "ws_${m}" "$L/${R}_ws_${m}.log"
  tail -1 "$L/${R}_ws_${m}.log"
done

# 6. Verify provenance & integrity
python3 "$HERE/run_ver.py" verify_ws "$R" > "$L/${R}_verify_ws.log" 2>&1 || fail verify_ws "$L/${R}_verify_ws.log"
cat "$L/${R}_verify_ws.log"

# 7. Clean build trees & pristine copy
python3 "$HERE/run_ver.py" clean "$R" > "$L/${R}_clean.log" 2>&1 || fail clean "$L/${R}_clean.log"
cat "$L/${R}_clean.log"

echo "== $(date '+%F %T') [$R] ALL DONE; free $(df -h / | tail -1 | awk '{print $4}')"
