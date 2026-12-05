#!/bin/bash
# sacore4_20261204 统一任意版本静态分析入口（衔接 anyverec3 基础构建 + static_analyzer.pipeline）
# 不修改任何旧轮次目录，支持 WS 分级开关与来源二共享/二级缓存。
# 用法：
#   bash run_pipeline.sh <rev12> [--ws=none|lite|full] [--ws-dir=<dir>] [--recv=off|cached|live]
#                        [--state=v2|v1] [--pre-assign] [--sidecar] [--skip-base]
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
set -e

REV="$1"
shift || true
if [ -z "$REV" ]; then
  echo "用法: bash run_pipeline.sh <rev12> [--ws=none|lite|full] [--ws-dir=<dir>] [--recv=off|cached|live] [--state=v2|v1] [--pre-assign] [--sidecar] [--skip-base]"
  exit 2
fi

WS_PROFILE="lite"
WS_DIR=""
RECV_MODE="cached"
STATE_MODE="v2"
PRE_ASSIGN=""
SIDECAR=""
SKIP_BASE=0
BUDGET=320

for arg in "$@"; do
  case "$arg" in
    --ws=*) WS_PROFILE="${arg#--ws=}" ;;
    --ws-dir=*) WS_DIR="${arg#--ws-dir=}" ;;
    --recv=*) RECV_MODE="${arg#--recv=}" ;;
    --state=*) STATE_MODE="${arg#--state=}" ;;
    --pre-assign) PRE_ASSIGN="--include-pre-assign" ;;
    --sidecar) SIDECAR="--emit-sidecar-candidates" ;;
    --skip-base) SKIP_BASE=1 ;;
    --budget=*) BUDGET="${arg#--budget=}" ;;
    *) echo "未知参数: $arg"; exit 2 ;;
  esac
done

CT="$REPO/experiments/case_taxonomy"
BASE_OUT="$CT/anyverec3_20261202/out/$REV"
OUT_DIR="$CT/sacore4_20261204/out/cli/$REV"
REC_DIR="/root/work/anyver/$REV"
SHARED_CACHE="/root/work/recv_shared_cache"
NORM_CACHE="$CT/sacore3_20261204/out/norm_index"
mkdir -p "$SHARED_CACHE" "$OUT_DIR"

if [ "$SKIP_BASE" = "0" ]; then
  bash "$CT/anyverec3_20261202/batch.sh" "$REV"
fi

if [ ! -f "$BASE_OUT/table.json" ]; then
  echo "缺少基础表: $BASE_OUT/table.json"
  exit 1
fi

if [ -z "$WS_DIR" ] && [ -d "/root/work/ws_any/$REV" ]; then
  WS_DIR="/root/work/ws_any/$REV"
fi

EXTRA_CACHES=(
  --extra-cache-dir "$CT/recvmain_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole5_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole4_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole3_20261203/out/cache"
  --extra-cache-dir "$CT/recvrole2_20261203/out/cache"
)

NORM_ARG=()
if [ -d "$NORM_CACHE" ]; then
  NORM_ARG=(--norm-cache-dir "$NORM_CACHE")
fi

WS_DIR_ARG=()
if [ -n "$WS_DIR" ]; then
  WS_DIR_ARG=(--ws-dir "$WS_DIR")
fi

FUNCS_ARG=()
if [ -f "$CT/recvrole1_20261202/out/$REV/funcs.json.gz" ] && [ -f "$CT/recvrole1_20261202/out/$REV/reqs.json.gz" ]; then
  FUNCS_ARG=(--funcs "$CT/recvrole1_20261202/out/$REV/funcs.json.gz" --reqs "$CT/recvrole1_20261202/out/$REV/reqs.json.gz")
fi

KEY_ARG=()
if [ "$RECV_MODE" = "live" ]; then
  KEY_ARG=(--key-file "$REPO/.env.kimi" --budget "$BUDGET")
fi

PYTHONPATH="$REPO" python3 -m static_analyzer.pipeline \
  --rev "$REV" \
  --src "$KSRC" \
  --git-rev "$REV" \
  --rec-dir "$REC_DIR" \
  --table "$BASE_OUT/table.json" \
  --cards "$BASE_OUT/cards" \
  --out "$OUT_DIR" \
  --ws "$WS_PROFILE" \
  "${WS_DIR_ARG[@]}" \
  --recv "$RECV_MODE" \
  --state-mode "$STATE_MODE" \
  --cache-dir "$SHARED_CACHE" \
  "${EXTRA_CACHES[@]}" \
  "${NORM_ARG[@]}" \
  "${FUNCS_ARG[@]}" \
  "${KEY_ARG[@]}" \
  $PRE_ASSIGN \
  $SIDECAR
