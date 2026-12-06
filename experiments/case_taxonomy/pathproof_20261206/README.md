# `pathproof_20261206` — Plan 20 第 1 轮（待办 1）：A1 路径证据修复（`path_mode="v2"`）

> **预算与纪律**：**0 次新增模型调用、0 次内核构建、0 行修改任何旧实验目录**；Python API 默认 `path_mode="legacy"` 保持历史逐字段 0 差异，CLI `--path-mode` 默认 `v2`；`/root/repos/linux` 保持干净位于 `df2908090cda`。

---

## 1. 一句话结论

- **G0 / G1 / G2 / G3 全部 PASS（`ALL_PASS: True`）**。
- 在 [`static_analyzer/postproc.py`](../../../static_analyzer/postproc.py) 实现 6 项通用确定性修复（P1–P6，无任何函数名白名单），并在 [`ranker.py`](../../../static_analyzer/ranker.py) 修正 `T2b` 不再滞留 `已证明满足` 行（`legacy` 保持 0 差异）：
  - **原第 3 轮 Top 35 全部 8/8 个误报包（6 个独立函数 / 7 个审查族）100% 移出 Top 35**，其中 **5 个不同原 Top 35 误报族直接获得可重放的 `充分保护` 静态证明**（门槛 ≥2），原 **9/9 静态成立盲审包 0 误伤**；
  - **对 `07b4377bdbe7` 补入 Top 35 的全部 11 行（9 族）逐条对照源码核审**：**6 族静态证据成立**（含已登记真实缺陷 `B-2026-11-20-2` `quirk_amd_mmconfig_area`、第 3 轮盲审成立项 `B024` `riscv64 pmd_mkinvalid`、4 处 PCI 64→32 位 `ioremap` 截断）、1 族证据不足、仅 2 族已被反证 → **Top 35 误报族净减 `-5` 族（7 出 2 进），静态成立族净增 `+6` 族**；
  - **全部真缺陷与历史命中 0 丢失且全线升档**：
    - `07b4377bdbe7` 未见盲测命中 `P3_S_migrate_device`（`no=94`）：Rank **`#15 → #10` (`T1`)**；
    - `df2908090cda` 17/17 已知缺陷行**全员排名上升**：Top 35 命中 **`3/17 → 8/17`**（补入 `acpi_os_ioremap`、`BERT`、`EINJ1/2`、`ERST1`），Top 99 命中 **`12/17 (5/9 族) → 14/17 (7/9 族)`**（补入已合入上游的 `B-2026-11-28-2 kexec_crash` #97 与 `B-2026-11-20-2 AMD MMCONFIG` #93）；
    - `97156a6c355c`：`mm/rmap` `#27 → #17`，`crash_core` `#58 → #43`；
    - `cd4a3ced4d1c`：`crash_core` `#69 → #58`。

---

## 2. 六项确定性修复（P1–P6）与实测证明清单

| 编号 | 通用修复点 | 解决的典型根因（附可重放证明） |
|---|---|---|
| **P1** | 跨调用表达式规范化：`*(&x) → x`、`(&x)->f → x.f` | `madvise_folio_pte_batch`（`B001`/`B045`）→ `pte_present(ptent)`（1 层）；`folio_unmap_pte_batch`（`B004`）→ `pte_present(pteval)`（1 层）；`touch_pmd` → `pmd_trans_huge`/`pmd_present`（2 层） |
| **P2** | 指针偏移与数组下标等价：`*(base+idx) ↔ base[idx]`（取消截断 `+i`，检查 `base`/`idx` 重赋值） | `walk_pmd_range_locked`（`B036`）→ `pmd_present(pmd[i])`（本函数） |
| **P3** | 交换项构造后条件（`swp_entry_to_{pte,pmd,pud}` / `softleaf_to_{pte,pmd}`） | `copy_huge_non_present_pmd`（`B029`）→ `构造后条件: pmd = swp_entry_to_pmd(entry)`（本函数） |
| **P4** | 跨层传播非空守卫，排除调用方传字面量 `NULL` 的不可达分支 | `damos_va_filter_young_match`（`B019`）→ `pte_present(ptent)` / `pmd_present(pmde)`（2 层，跳过 2 处 `NULL` 不可达调用） |
| **P5** | 区分指针自身重赋值与 `*param` 保性质修饰（如 `*ptentp = pte_mkwrite(*ptentp, ...)`） | `folio_pte_batch_flags`（`B012`/`B015`）不再误判 `值不来自形参` 塞入 T1，上溯调用方后合理降为 `未知（守卫不充分）` |
| **P6** | 健全停止原因：深度上限/递归转 `未知`、`skipped_callers > 0` 禁判 `充分保护`、保留局部加载 `无保护` | 修正 `97156` `damon_va_young_addr` 深度上限误判；同时 100% 保留局部加载真缺陷（`migrate_vma_collect_pmd`、`folio_referenced_one`、`lru_gen_look_around`、`get_pte_pfn`） |

---

## 3. 6 版本 T1 压缩与关键真缺陷排名对照（G1）

| 版本 | T1 行数（旧 → 新） | 路径状态变化统计 | 关键真缺陷排名（旧 → 新） |
|---|---:|---|---|
| `df2908090cda` | **35 → 23** (-12) | `未找到保护→已证明满足` 10、`→未知` 4、`未知→已证明满足` 1 | 17/17 全升：Top 35 `3→8`，Top 99 `12→14`（`AMD` 107→93、`kexec` 111→97） |
| `07b4377bdbe7` | **27 → 18** (-9) | `未找到保护→已证明满足` 10、`→未知` 4、`未知→已证明满足` 1 | 未见盲测 `P3_S_migrate_device`：**`#15 → #10` (`T1`)** |
| `1a087033a6ba` | **27 → 18** (-9) | `未找到保护→已证明满足` 10、`→未知` 4、`未知→已证明满足` 1 | — |
| `121f9fd1c308` | **27 → 18** (-9) | `未找到保护→已证明满足` 10、`→未知` 4、`未知→已证明满足` 1 | — |
| `97156a6c355c` | **38 → 23** (-15) | `未找到保护→已证明满足` 10、`→未知` 7、`未知→已证明满足` 1 | `mm/rmap` **`#27 → #17`**、`crash_core` **`#58 → #43`** |
| `cd4a3ced4d1c` | **26 → 18** (-8) | `未找到保护→已证明满足` 9、`→未知` 4、`未知→已证明满足` 1 | `crash_core` **`#69 → #58`** |

---

## 4. `07b4377bdbe7` Top 35 进出差集逐项核审（G2）

- **退出 Top 35（11 行 = 7 个审查族）**：**7/7（100%）原盲审均为 `已被反证`**（其中 5 族获 `已证明满足`，`folio_pte_batch_flags` P1/XV 2 族降为 `未知`）。
- **补入 Top 35（11 行 = 9 个审查族）**：逐条对照 `/root/repos/linux` `07b4377bdbe7` 源码核审结果：
  - **`静态证据成立`（6 族 / 8 行）**：`EC riscv64 pmd_mkinvalid`（#25/#26，原 `B024`）、`XA powerpc pudp_huge_get_and_clear_full`（#27）、`WS pci_iomap_range`（#30）、`WS pci_iomap_wc_range`（#31）、`WS __pci_ioremap_resource`（#32/#33）、**`WS quirk_amd_mmconfig_area`（#34，已登记真实缺陷 `B-2026-11-20-2`）**；
  - **`证据不足`（1 族 / 1 行）**：`WS devm_pci_remap_cfgspace`（#29）；
  - **`已被反证`（2 族 / 2 行）**：`TLB vmemmap_pte_populate`（#28）、`WS pagemap_scan_get_args`（#35）。
- **净收益**：Top 35 反证族净减 **`-5` 族**（7 出 2 进），静态成立族净增 **`+6` 族**（单审，注：对补位项核审属开发集核验）。

---

## 5. 产物清单

- [`criteria.md`](criteria.md)、[`criteria_sha256.txt`](criteria_sha256.txt)、[`frozen_refs_sha256.json`](frozen_refs_sha256.json)
- [`run_pathproof.py`](run_pathproof.py)、[`finalize_round1.py`](finalize_round1.py)、[`code_sha256.txt`](code_sha256.txt)
- [`result.json`](result.json)、[`out/diagnostic_replay.json`](out/diagnostic_replay.json)、`out/{table,ranked}_pathv2_*.json`
