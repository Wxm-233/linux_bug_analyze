#!/bin/bash
# sacore2_20261204 任意版本统一入口（包装 anyverec3_20261202/batch.sh，不修改旧目录，追加来源二接收方前提）
# 用法：
#   bash anyver_entry.sh <rev12> [--recv=cached|live|off] [--state=v2|v1] [--pre-assign] [--skip-base]
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
set -e

REV="$1"
shift || true
if [ -z "$REV" ]; then
  echo "用法: bash anyver_entry.sh <rev12> [--recv=cached|live|off] [--state=v2|v1] [--pre-assign] [--skip-base]"
  exit 2
fi

RECV_MODE="cached"
STATE_MODE="v2"
PRE_ASSIGN=""
SKIP_BASE=0
BUDGET=320

for arg in "$@"; do
  case "$arg" in
    --recv=*) RECV_MODE="${arg#--recv=}" ;;
    --state=*) STATE_MODE="${arg#--state=}" ;;
    --pre-assign) PRE_ASSIGN="--include-pre-assign" ;;
    --skip-base) SKIP_BASE=1 ;;
    --budget=*) BUDGET="${arg#--budget=}" ;;
    *) echo "未知参数: $arg"; exit 2 ;;
  esac
done

CT="$REPO/experiments/case_taxonomy"
BASE_OUT="$CT/anyverec3_20261202/out/$REV"
OUT_DIR="$CT/sacore2_20261204/out/anyver/$REV"
REC_DIR="/root/work/anyver/$REV"
SHARED_CACHE="/root/work/recv_shared_cache"
mkdir -p "$SHARED_CACHE" "$OUT_DIR"

if [ "$SKIP_BASE" = "0" ]; then
  bash "$CT/anyverec3_20261202/batch.sh" "$REV"
fi

if [ ! -f "$BASE_OUT/table.json" ]; then
  echo "缺少基础表: $BASE_OUT/table.json"
  exit 1
fi

EXTRA_CACHES=(
  --extra-cache-dir "$CT/recvmain_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole5_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole4_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole3_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole2_20261203/out/cache"
)

KEY_ARG=()
if [ "$RECV_MODE" = "live" ]; then
  KEY_ARG=(--key-file "$REPO/.env.kimi" --budget "$BUDGET")
fi

FUNCS_ARG=()
if [ -f "$CT/recvrole1_20261202/out/$REV/funcs.json.gz" ] && [ -f "$CT/recvrole1_20261202/out/$REV/reqs.json.gz" ]; then
  FUNCS_ARG=(--funcs "$CT/recvrole1_20261202/out/$REV/funcs.json.gz" --reqs "$CT/recvrole1_20261202/out/$REV/reqs.json.gz")
fi

PYTHONPATH="$REPO" python3 -m static_analyzer.anyver_recv \
  --rev "$REV" \
  --src "$KSRC" \
  --git-rev "$REV" \
  --rec-dir "$REC_DIR" \
  --table "$BASE_OUT/table.json" \
  --cards "$BASE_OUT/cards" \
  --out "$OUT_DIR" \
  --cache-dir "$SHARED_CACHE" \
  --mode "$RECV_MODE" \
  --state-mode "$STATE_MODE" \
  $PRE_ASSIGN \
  "${EXTRA_CACHES[@]}" \
  "${FUNCS_ARG[@]}" \
  "${KEY_ARG[@]}"
