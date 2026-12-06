# llm_witness_20261206（Plan 21 方向 A：Kimi-K3.1-Pro 证据驱动跨函数路径/不变量验证器）

- **模型与网关**：`Kimi-K3.1-Pro`（`https://llmapi.isrc.ac.cn/v1/chat/completions`，按内容哈希缓存）
- **核心代码**：`static_analyzer/llm_witness.py`、`static_analyzer/prompt_witness.txt`、`static_analyzer/ranker.py`（默认 `llm_witness_mode="off"` 保持历史 0 差异）
- **判据哈希**：`f0239ba42ff42a7295df158e0b8202d9d60e7781cff40ee57445920a6cb2745c`（`criteria.md`，无修订）

## 关口验收结论（诚实收官：`G0/G1/G3 PASS`，`G2 FAIL` → 保留为默认关闭的高精度验证旁路）

| 关口 | 结果 | 关键数字 |
|---|---|---|
| **G0 纯夹具与 0 回归** | **PASS** | `15/15` 全过（覆盖 W1～W5 五道机械核验关 + `ranker` `off` 0 差异 + `sacore4` 92 项旧回归全过） |
| **G1 真缺陷零误杀红线** | **PASS** | `df` 已知 `P1/XV` 缺陷 **0/5** 误杀、`97156` `folio_referenced_one` **0/1** 误杀、`07b4` 未见真修复 `P3_S_migrate_device`（L404/L425）**0/1** 误杀、既有`静态证据成立` `P1/XV` 行 **0/13** 误杀；三版全部 **9/9（100.0%）** 通过 W1～W5 降级为 `llm_proven_protected` 的行均为实证真误报 |
| **G2 `07b4` 端到端降误报** | **FAIL（诚实止步）** | Top 35 误报率 `37.5% → 37.5%`（`0 pp`，未达 `≥10 pp`）；Top 99 仅移出 1 个误报族 `__split_huge_zero_page_pmd`（加 `migrate_vma_insert_page:1082`、`unuse_pte:2497` 单行与 4 条 Top 99 外行，共 7 行降级），未达 `≥8 pp` |
| **G3 离线可复现与纪律** | **PASS** | `07b4` 78/84 成功缓存行离线 0 调用回放 `0` 差异；`/root/repos/linux` 干净；0 旧实验文件改动 |

## 核心发现（为什么精度 100% 但覆盖率偏低）
1. **`Kimi-K3.1-Pro` + W1～W5 的安全性与诊断质量极高**：不仅 0 误杀全部真缺陷，还对 `smaps_pmd_entry`、`insert_page_into_pte_locked`、`folio_referenced_one`、`lru_gen_look_around`、`P3_S_migrate_device`（L404/L425）给出了逐行精准的缺守卫路径说明，并在 `mm/migrate_device.c` 同文件内精准区分了真缺陷 `migrate_vma_collect_pmd` 与靠 `bool flush` 数据流保护的 `migrate_vma_insert_page:1082`。
2. **剩余 `P1/XV` 误报难以被严格 W1～W5 覆盖的三大结构性原因**：
   - **只读临时拷贝比较（`pte_same`）**：如 `__pte_batch_clear_ignored`（4 行）、`pte_swp_clear_flags`（3 行）、`pte_same_as_swp`（1 行）均未写回页表，但严格运行时守卫口径下 `Kimi` 如实判其缺少 `pte_present`/`swap` 检查；
   - **高扇出公共工具函数**：如 `vm_normal_page`（19 调用方）、`vm_normal_page_pmd`（7 调用方）、`userfaultfd_pte_wp`（8 调用方）因 W4 要求全量调用方穷举而被保守判 `uncertain`；
   - **未明文写入控制流的 MM 数据结构不变量**：如 `hugetlb` 不可为 `device-exclusive`、`PVMW_MIGRATION` 迭代后条件、`VM_WARN_ON_FOLIO` 约定等。
3. **后续可验证的 v2 改进方向**：若继续迭代方向 A，可增加受控的 `benign_temp_copy_compare`（验证无写回页表且结果仅进 `pte_same`）及利用 `llm_plausible_unguarded`（`07b4` 成立行占 84.6%）高于 `llm_uncertain` 的次级排序信号。
