# 动态分析 Go Checker 导出层（`gochecker_20261205`）

- **日期**：2026-12-05
- **定位**：位于静态分析流水线最末端的独立只读导出模块（`static_analyzer/go_checker.py`，并在 `static_analyzer/pipeline.py` 提供可选参数 `--emit-go-checkers`，默认关闭，对前面所有静态阶段零侵入）
- **资源消耗**：0 次模型调用、0 次内核构建、旧实验目录 0 改动
- **核心产出**：把 `table.json` 中的每一行（点位 + 关键资源 + 候选性质 + 来源二硬前提）100% 确定性翻译成独立、可直接对接 Go / Syzkaller 动态测试的 Go 检查函数 `CheckRowXXXXX(obs ResourceObs) bool`（`true` = 满足状态，正常；`false` = 违背状态，疑似语义失配）

---

## 一、统一接口协议（`types.go`）

```go
type ResourceObs struct {
    Arch   string            // "arm", "arm64", "riscv", "x86_64", "i386", "powerpc"
    Val    uint64            // 主资源无符号标量（地址、长度、阶数、指针等）
    Signed int64             // 有符号标量（有符号 32 位截断场景）
    Aux    map[string]uint64 // 辅助数值（size / last_addr / align_mask / decoded_val / max_pagecache_order）
    Flags  map[string]bool   // 内核侧探针上报的状态位（present / none / in_atomic_or_irq_disabled / flushed_after_change 等）
}

type CheckerFunc func(obs ResourceObs) bool
```

每条候选行在 `Registry[rowNo]` 中同时附带 `Mode`（`pure_value` / `hybrid` / `needs_probe_flag`）和 `RequiredInputs` 字段清单，明确告知动态插桩需要采集哪些观测值。来源二前提严格遵循极性语义：`已定向`（硬退出/硬断言）生成进主判断，`告警期望（可能继续）` 仅作注释与 `manifest.json` 的 `soft_advisories`，不强制判 `false`。

---

## 二、三版本批量生成与校验汇总

| 版本 | 来源主表 | 生成 Go 函数数 | 模式分布（`pure_value` / `hybrid` / `needs_probe_flag`） | 含来源二硬前提 / 软提示 | 离线词法/括号/签名校验 | 成对正反例镜像验证 |
|---|---|---:|---|---:|---:|---:|
| `df2908090cda`（正式主表） | `condpol_20261204/out/table.json` | **301** | 94 / 56 / 151 | 56 / 9 | **PASS** | **602 / 602** |
| `97156a6c355c`（校准父版本） | `pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json` | **245** | 83 / 5 / 157 | 5 / 8 | **PASS** | **490 / 490** |
| `cd4a3ced4d1c`（含 `gic-v3-its`） | `wdepth_rank_20261205/out/cd4a3ced4d1c/pipeline_W1_Sk/table.json` | **261** | 98 / 4 / 159 | 4 / 6 | **PASS** | **522 / 522** |
| **合计** | — | **807** | **275 / 65 / 467** | **65 / 23** | **3 / 3 PASS** | **1,614 / 1,614** |

- 独立 CLI 复现一致性：`python3 -m static_analyzer.go_checker --table ... --out ...` 产出与上述 `out/df2908090cda/go_checkers/` **逐字节 0 差异**；
- 回归校验：`wdepth_rank_20261205/run_eval.py g0` 全部 **160/160** 既有纯夹具继续通过；
- **真实 Go 编译器实测通过（`go1.22.2 linux/amd64`）**：经用户批准在 WSL 安装 `golang-go`（1.22.2），并使 `go_checker.py` 自动调用 `gofmt -w`；对三个版本的 Go 模块包实跑 `gofmt -l`、`go vet ./...` 与 `go test -v ./... -count=1`，**全部 3/3 包（807 函数、1,614 个成对正反例）零警告编译、零格式差异、全部 `PASS`**（各耗时 ~0.002s）。

---

## 三、复现与独立调用命令

```bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0 PYTHONPATH="$REPO"
# 方式 1：从任意已生成的 table.json 独立导出 Go Checker 包
python3 -m static_analyzer.go_checker \
  --table "$REPO/experiments/case_taxonomy/condpol_20261204/out/table.json" \
  --out "$REPO/experiments/case_taxonomy/gochecker_20261205/out/df2908090cda/go_checkers"

# 方式 2：随统一流水线末端一并导出
# python3 -m static_analyzer.pipeline ... --emit-go-checkers
```
