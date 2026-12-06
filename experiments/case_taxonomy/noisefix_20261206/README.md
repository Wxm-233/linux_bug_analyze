# `noisefix_20261206` — 轻量确定性降噪：清理 `ORD SWAPFILE_CLUSTER` 与 `EC riscv64_thp` 未映射噪声

> **预算与纪律**：**0 次模型调用、0 次内核构建、0 行修改任何旧实验目录**，全部既有 API 默认向后兼容（`noise_filter_mode="off"` 逐字节 0 差异；CLI `--noise-filter` 默认 `v1`），所有被抑制行均透明留痕于 `suppressed_noise.json` 与 `ranked_queue.json["suppressed_noise"]`。

---

## 1. 一句话结论

- **G0 / G1 / G2 / G3 全部 PASS（`ALL_PASS: True`）**。
- 新增独立模块 [`static_analyzer/noise_filter.py`](../../../static_analyzer/noise_filter.py) 并接入 [`ranker.py`](../../../static_analyzer/ranker.py)、[`pipeline.py`](../../../static_analyzer/pipeline.py)、[`go_checker.py`](../../../static_analyzer/go_checker.py)，落地两条根因明确的确定性规则：
  1. **`ORD_NON_ORDER_SWAP_CLUSTER`（N1）**：过滤 `ORD` 中仅含 `SWAPFILE_CLUSTER`（`mm/swap.h` 磁盘簇槽位数量常量，非页缓存/xarray folio 阶数）的行；保留含真实阶数宏的组合行（如 `SWAPFILE_CLUSTER|SWAP_NR_ORDERS`）。
  2. **`EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM`（N2）**：过滤 `EC` 中未映射（`check=="未映射"` 或 `rule_id in (None, "", "UNMAPPED")`）且形态为 `|id:pfn→transform|` 的行（RISC-V `pmd_pfn`/`pud_pfn` 执行 `& PMD_MASK`/`& PUD_MASK` 低位对齐掩码，在未对齐合成 PFN 探针下无截断反例 `repro={}`）；完整保留全部 5 类已映射 EC 规则（`EC-TR`/`EC-BO`/`EC-BM`/`EC-CK`/`EC-KC`）。
- **8 个历史与未见版本全量复测 0 退化**：
  - `df2908090cda`：`301 → 267`（**-34 行 / -11.3%**），17/17 已知缺陷 0 丢失、0 降档；
  - 3 个 2026 未见父版本（`1a087033a6ba`/`121f9fd1c308`/`07b4377bdbe7`）：**`246 → 195`（-51 行 / -20.7%** = 34 `N1` + 17 `N2`），`P3_S_migrate_device` 仍稳居 **T1 第 15 名**；
  - **意外正向收益**：在 3 个 2026 版本中，清出挤占 Top 99 的 **7 条未映射 `EC` 垃圾行**（含 `T2b` 第 38 名与 `T3` 第 93～99 名）后，自然补入 Top 99 的 7 条新行里包含 **5 条此前已在 QEMU 复现崩溃的真实 RISC-V `PROT_NONE` 1GB PUD 大页缺陷**（`pud_wrprotect`/`pud_mkyoung`/`pud_mkold`/`pud_mkdirty`/`pud_mkclean` `true→false|pud_leaf`，升至第 94～99 名）。
- **Go Checker v2 实编全过**：`df`（267 个 checker，清掉 34 个无效 `SWAPFILE_CLUSTER` checker）与 `07b4377bdbe7`（195 个 checker）在真实 `go1.22.2` 下 `gofmt -l` / `go vet ./...` / `go test ./...` 全部 PASS。
- **第 3 轮盲审包一致性（事后诊断复盘，非新盲抽样）**：对照 `blindeval_20261205` 已冻结的 54 个盲审包，被 N1+N2 过滤的 **9/9（100.0%）** 原盲判均为 **`已被反证`**，**0 条** `静态证据成立`、**0 条** `证据不足` 被误删。

---

## 2. 8 版本零退化复测表（G1）

| 版本 | 过滤前 | 过滤后 | 抑制行数（占比） | N1 (`ORD`) | N2 (`EC`) | Top 99 清出噪声 | 已知/真修复保留 |
|---|---:|---:|---:|---:|---:|---:|---|
| `df2908090cda` | 301 | 267 | -34 (-11.3%) | 34 | 0 | 0 | 17/17 已知行全留，0 降档，`T1` 全同 |
| `6617da8fb565` | 289 | 276 | -13 (-4.5%) | 13 | 0 | 0 | `T1` 全同，既有命中 0 丢失 |
| `5c7388bcd59d` | 265 | 252 | -13 (-4.9%) | 13 | 0 | 0 | `T1` 全同，既有命中 0 丢失 |
| `97156a6c355c` | 245 | 210 | -35 (-14.3%) | 35 | 0 | 0 | `crash_core` (58) + `mm/rmap` (27) 0 降档 |
| `cd4a3ced4d1c` (`W1_Sk`) | 258 | 238 | -20 (-7.8%) | 20 | 0 | 0 | `crash_core` 0 降档，`T1` 全同 |
| `1a087033a6ba` | 246 | 195 | -51 (-20.7%) | 34 | 17 | **7** | `T1` 全同 |
| `121f9fd1c308` | 246 | 195 | -51 (-20.7%) | 34 | 17 | **7** | `T1` 全同 |
| `07b4377bdbe7` | 246 | 195 | -51 (-20.7%) | 34 | 17 | **7** | `P3_S_migrate_device` 稳居 **T1 第 15 名**；5 条 QEMU 实锤 RISC-V 1GB PUD 缺陷补入第 94～99 名 |

---

## 3. 验收关口与产物清单

- **G0（夹具与向后兼容）**：PASS — 25 项新检（覆盖 N1/N2 正反例、`ranker`/`go_checker` `mode="off"` 0 差异、CLI `--noise-filter` 开关）+ 18 项 `condpol` 极性夹具 + 91 项 `sacore4` 夹具全过。
- **G1（8 版本零退化）**：PASS — 见上表。
- **G2（Go v2 实编 & 盲审一致性）**：PASS — `df` 267 checkers 与 `07b4` 195 checkers `go1.22.2` `gofmt`/`go vet`/`go test` 全过；第 3 轮盲审包命中 9/9 = 100% `已被反证`（0 误删）；存留抽样事后分布：`top35` 44.4% 误报 / 44.4% 成立，`mid36_99` 64.7% 误报（原 66.7%），`tail100p` 80.0% 误报（原 88.9%）。注：此处仅作既有盲审包事后诊断核验，不等同于重新分层盲抽。
- **G3（纪律）**：PASS — 0 Kimi 调用、0 内核构建、8 份冻结参考 0 变动、`/root/repos/linux` 干净位于 `df2908090cda`。

关键文件：[`criteria.md`](criteria.md)、[`criteria_sha256.txt`](criteria_sha256.txt)、[`run_noisefix.py`](run_noisefix.py)、[`result.json`](result.json)、[`code_sha256.txt`](code_sha256.txt)。
