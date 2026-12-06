# `noisefix_20261206` 冻结判据（轻量确定性降噪：ORD `SWAPFILE_CLUSTER` 与 EC `riscv64_thp` 未映射）

> **定位**：针对计划 19 第 3 轮（`blindeval_20261205`）分层盲审暴露的两处高确定性误报噪声源，在 `static_analyzer/` 中新增独立可审计的确定性降噪模块 `noise_filter.py`，并接入 `ranker.py` / `pipeline.py` / `go_checker.py`。
> **约束**：0 新增模型调用、0 新增内核构建、0 行修改任何旧实验目录、保持全部既有 API 默认向后兼容（`noise_filter_mode="off"` 时逐字节 0 差异）。

---

## 1. 两条确定性降噪规则（`noise_filter_mode="v1"`）

### 规则 N1：`ORD_NON_ORDER_SWAP_CLUSTER`
- **触发条件**：`engine == "ORD"` 且将 `sig` 按 `"|"` 拆分后的非空宏集合**全部**属于非页缓存阶数交换簇常量集合 `{"SWAPFILE_CLUSTER"}`（即纯 `SWAPFILE_CLUSTER` 行）。
- **排除保护**：若行同时含真实阶数宏（如 `SWAPFILE_CLUSTER|SWAP_NR_ORDERS`），**不得过滤**，完整保留。
- **依据**：`SWAPFILE_CLUSTER`（`mm/swap.h:32-35`）是 swap 磁盘簇槽位数量（`HPAGE_PMD_NR` 或 `256`），用于簇偏移取模与槽位遍历，绝非传给页缓存/xarray 的 folio 阶数；在 `blindeval_20261205` 盲审中 7/7 抽样均被盲判为 `已被反证`。

### 规则 N2：`EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM`
- **触发条件**：`engine == "EC"`，且 (`check == "未映射"` 或 `rule_id in (None, "", "UNMAPPED")`)，且 `sig` 含 `"|id:pfn→transform|"`（即 `cls3_20261128/rules.json` 未映射的 PFN 低位对齐变换形态，非截断 `截断:*`、非布尔/保持性偏离）。
- **排除保护**：所有已映射的 5 类 EC 规则（`EC-TR`、`EC-BO`、`EC-BM`、`EC-CK`、`EC-KC`）**一律不触发**。
- **依据**：RISC-V `pmd_pfn`/`pud_pfn`（`arch/riscv/include/asm/pgtable.h:780-791`）对物理地址执行 `& PMD_MASK` / `& PUD_MASK` 低位对齐掩码，导致 EC 符号求值在未对齐合成 PFN 上报出 `id:pfn→transform`（`repro={}`，无截断反例），因无对应 `cls3` 规则而被标为 `未映射` 却仍挤占 Top 99（含 `T2b` 第 38 名及第 93～99 名）。

### 透明审计原则
- 所有被抑制的行**绝不静默丢弃**：在 `ranked_queue.json` 中单列 `suppressed_noise` 清单与按规则计数，在 `pipeline.py` 输出独立的 `suppressed_noise.json`，保留完整 `table.json` 行号与 `g2_append_only_pass`。

---

## 2. 验收关口（G0–G3）

- **G0（纯夹具与向后兼容）**：
  - 新增 `noise_filter` 单元夹具（覆盖 N1 命中/组合行保护/普通 ORD、N2 命中/已映射 EC 保护、`ranker` 过滤与 `T1 == orig_priority`、`go_checker` 过滤与实编）全部通过；
  - 既有 160+ 纯夹具 0 回归；
  - `noise_filter_mode="off"` 下 `df` 排序与 Go 导出与历史产物 0 差异。
- **G1（8 版本零退化复测）**：
  - 在 `df2908090cda`、`6617da8fb565`、`5c7388bcd59d`、`97156a6c355c`、`cd4a3ced4d1c`、`1a087033a6ba`、`121f9fd1c308`、`07b4377bdbe7` 共 8 个版本上重跑排序对比；
  - 全部已知/确认/真修复命中 **0 丢失、0 降档**（`df` 17/17 行、`6617` 3/3、`5c73` 5/5、`97156` 2/2 仍 ≤58 名、`cd4a` 2/2 仍 ≤69 名、`07b4` `P3_S_migrate_device` 仍为 T1 第 15 名）；
  - 逐一检查 `07b4` 补入 Top 99 的 7 条新行并如实报告。
- **G2（Go Checker v2 实编与 Round 3 盲审包一致性核验）**：
  - 对 `df`（`v1` 过滤后 267 行）与 `07b4`（`v1` 过滤后 195 行）导出 Go Checker v2，真实 `go1.22.2` `gofmt -l` / `go vet` / `go test` 100% PASS；
  - 对照 `blindeval_20261205` 已冻结的 54 个盲审包，核验被 N1/N2 过滤的包 **100% 原盲判为 `已被反证`**（0 条 `静态证据成立`、0 条 `证据不足` 被误删）；并明确注明任何过滤后误报率重算均属“事后诊断复盘”，非新的独立盲抽样。
- **G3（纪律）**：0 次 Kimi 调用、0 次内核构建、旧实验目录 0 改动、`/root/repos/linux` 保持 `df2908090cda` 干净。
