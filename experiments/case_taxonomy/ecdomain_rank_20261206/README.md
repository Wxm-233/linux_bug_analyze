# `ecdomain_rank_20261206` — Plan 20 第 2 轮（待办 2）：A2 `EC` 合法输入域与契约证据 + 收紧 N2 + A3 证据驱动重排

> **结论**：**G0～G3 全部通过（`ALL_PASS: True`）**；**0 次新增模型调用、0 次内核构建、0 改动旧参考**；`双审关：未验（单审）`。
> **冻结判据**：[`criteria.md`](criteria.md)（SHA256 `7819a6dd5b4000a1de27cf61612169b5175205f4f00aca7d4cd4277871fdb5eb`，无修订）。
> **代码哈希**：[`code_sha256.txt`](code_sha256.txt)；**机读结果**：[`result.json`](result.json)。

---

## 1. 做了什么（全部确定性、无函数名白名单、默认 `off`/`v2` 保持历史 0 差异）

1. **A2 `EC` 合法输入域与 Linux MM 契约证据（[`static_analyzer/ec_domain.py`](../../../static_analyzer/ec_domain.py)）**：
   - **E1 `EC_PHYS_DOMAIN_NO_TRUNC`**：读取 EC 存档 `idlow:(pfn|offset):<K>` 与 `beh_<build>.json` 的 `PAGE_SHIFT`，对照架构硬件物理地址位宽上限（`riscv64`/`riscv64_thp`: 56 位 `arch/riscv/include/asm/sparsemem.h:8`、`ppc44x`: 36 位、`arm_lpae`: 40 位等）；仅当**所有受影响构建**均满足 `encoded_bits >= arch_max_physmem_bits - page_shift` 时抑制（消除 `riscv64_thp pfn_pte` `44 >= 56-12` 与 `ppc44x __swp_entry` `24 >= 36-12`；**严格保留** `arm_lpae __swp_entry` `24 < 40-12=28`）。
   - **E2 `EC_PROTNONE_PRESENT_CONTRACT`**：抑制 `EC-BM`/`EC-BO` 中 `false→true` + `*_present` + `PAGE_NONE` + `example_deviant=="const:1"`（少数架构符合 Linux `PROT_NONE ⇒ present==true` 契约，如 `ppc64le` 5 个 `pud_*` 行）；**方向保护**使 `true→false`（`riscv64_thp` 1GB `PROT_NONE` PUD 缺陷族与 `pmd_mkinvalid`）绝不触发。
   - **E3 `EC_CLEARING_POSTCOND_SATISFIED`**：抑制 `EC-CK`（`改变→保持`）中自清位修饰器-观察器配对（`*_wrprotect→*_write`、`*_mkclean→*_dirty`、`*_mkold→*_young`）且 `example_deviant=="const:0"` 的行（清位后条件已满足，x86 6 行）。
   - **非抑制 4 档证据标注（留表不删）**：`evidenced_contract` / `evidenced_side_effect` / `arch_encoding_diff_only`（`const:other` 且 `repro=={}`） / `no_common_consumer`（`len(evidence)==0`）。
2. **收紧 N2（[`static_analyzer/noise_filter.py`](../../../static_analyzer/noise_filter.py)）**：
   - 进一步要求观察函数为大页 PFN 提取器（`pmd_pfn`/`pud_pfn`）且在有 EC 存档时核验 `repro == {}`。
3. **A3 证据驱动排序（[`static_analyzer/ranker.py`](../../../static_analyzer/ranker.py) `rank_mode="v3"`）**：
   - 保持 `T1`/`T2a`/`T2b` 分层不变，在 `T3` 中将证据细分为 4 档：
     - `0`（高证据）：实测 `WS` → `EC evidenced_contract` → `P1/XV 未找到保护`；
     - `1`（中证据）：推断 `WS` → `P1/XV 未知` → `EC evidenced_side_effect`；
     - `2`（低证据/编码差异/无公共消费者/尾部引擎）：`EC arch_encoding_diff_only`、`EC no_common_consumer`、`ORD`/`CTX`/`TLB`/`WK`/`XA`/`WT`；
     - `3`（已证明满足）：`P1/XV 已证明满足`。
4. **全链路与 Go Checker v2 导出端一致性同步（[`pipeline.py`](../../../static_analyzer/pipeline.py)、[`go_checker.py`](../../../static_analyzer/go_checker.py)）**：
   - 接入 `--ec-domain`、`--ec-archive-dir`/`--ec-archive`、`--rank-mode`；确保 `ranker` 与 `go_checker` 在同一模式下抑制**完全相同的行集合**。

---

## 2. G0 验收（夹具、向后兼容与 Go Checker v2 实编一致）

- **16/16 新增单元夹具全过**（含 `arm_lpae` 保留、`riscv64_thp` 1GB PUD 保留、`ppc64le PAGE_NONE` 抑制、`x86 wrprotect const:0` 抑制、收紧 N2 正反对照、`rank_mode="v3"` 分层测试）。
- **既有夹具 0 回归**：`condpol` 18/18、`sacore4` 91/91；`ec_domain_mode="off"` + `rank_mode="v2"` 与历史产物 **0 差异**。
- **Go Checker v2 导出端一致性（真实 `go version go1.22.2 linux/amd64` 实测）**：
  - `df2908090cda`：**255 checkers**（抑制 46 = N1/N2 34 + A2 12），活跃与抑制行号集合与 `ranker` 100% 一致，`gofmt` / `go vet` / `go test` 全过；
  - `07b4377bdbe7`：**182 checkers**（抑制 64 = N1/N2 51 + A2 13），活跃与抑制行号集合与 `ranker` 100% 一致，`gofmt` / `go vet` / `go test` 全过；
  - 默认 `off` 仍为 246 checkers，0 差异。

---

## 3. G1 验收（6 版本四臂解耦消融与全量真缺陷零退化）

基线 `base` = 第 1 轮输出（`W1_v2_Sk + path_v2 + noise_filter=v1 + R_v2`）；分别测试 **`A2_only`**（仅 EC 合法域抑制）、**`A3_only`**（仅证据驱动重排）、**`A2_A3`**（合用）：

| 版本 | 总行数 (`base → A2_A3`) | Top 99 中 EC 行数 (`base / A2 / A3 / A2+A3`) | `arm_lpae __swp_entry` 排名 | `riscv64_thp` 1GB PUD 7 行缺陷族排名 | 关键真缺陷 / 已知命中排名 (`base → A2+A3`) | Top 35 反弹 |
|---|---:|---:|---:|---:|---|---:|
| **`df2908090cda`** | `267 → 255` (-12) | `5 / 5 / 5 / 5` | `124 → 100` | `142..151 → 103..109` | **17/17 全员 0 退化**（Top 99 14 行全保；`smaps` `159→134`、`insert_page` `169→144`、`ORD_shmem` `231→219`） | **0** |
| **`07b4377bdbe7`** | `195 → 182` (-13) | `39 / 26 / 21 / 14` | `58 → 39` | `74,80..86 → 42..48`（全进 Top 50！） | `P3_S_migrate_device` **`#10 → #10`**；同函数 L404 同源缺陷 **`109 → 84`**；`smaps_pmd_entry` **`111..112 → 86..87`**；`riscv pmd_mkinvalid` `[25,26]` | **0** |
| **`1a087033a6ba`** | `195 → 182` (-13) | `39 / 26 / 21 / 14` | `58 → 39` | `74,80..86 → 42..48` | `riscv pmd_mkinvalid` `[25,26]` | **0** |
| **`121f9fd1c308`** | `195 → 182` (-13) | `39 / 26 / 21 / 14` | `58 → 39` | `74,80..86 → 42..48` | `riscv pmd_mkinvalid` `[25,26]` | **0** |
| **`97156a6c355c`** | `210 → 198` (-12) | `40 / 28 / 21 / 15` | `58 → 44` | `76..85 → 47..53` | `rmap` `[14,15]`、`crash_core` `#41`、`riscv pmd_mkinvalid` `[31,32]` | **0** |
| **`cd4a3ced4d1c`** | `238 → 226` (-12) | `17 / 17 / 21 / 15` | `88 → 61` | `106..114 → 64..70`（全进 Top 99！） | `crash_core` `#58`、`riscv pmd_mkinvalid` `[25,26]` | **0** |

### 对照第 3 轮盲审全部 `EC` 误报包
- 第 3 轮盲审 36..99 名剩余的 **8 个 `EC` 误报包**（加上 N2 已滤除的 `B033`/`B035` 共 10 个）：
  - `base`：Top 99 内留存 **8** 个；
  - `A2_only`：抑制 **6** 个（`B011`/`B013` E1，`B016`/`B026`/`B037`/`B042` E2），Top 99 内剩余 **2** 个（`B002`/`B022`）；
  - `A3_only`：降出 Top 99 **2** 个（`B002` `60→136`、`B022` `66→129`），Top 99 内剩余 **6** 个；
  - **`A2_A3`**：Top 99 内留存 **`0` 个（10/10 全部清出 Top 99）**，且原 `静态证据成立` 包 **`B024`（`pmd_mkinvalid`）稳居第 25 名**、`证据不足` 包 `B007` 稳居第 23 名。

---

## 4. G2 验收（`07b4377bdbe7` Top 99 进出差集全量源码核审，单审）

> **双审关**：`未验（单审）`；所有差集行均逐条回查 `/root/repos/linux`（`git show 07b4377bdbe7:<file>`）源码，证据不足严格单列。

| 对比臂（相对 `base`） | 退出 Top 99（行 / 族） | 退出族构成（反证 / 成立 / 不足） | 补入 Top 99（行 / 族） | 补入族构成（反证 / 成立 / 不足） | **Top 99 净变化（反证 / 成立 / 不足）** | Top 35 反弹 | G2 判定 |
|---|---:|---:|---:|---:|---:|---:|---|
| **`A2_only`** | 13 行 / 13 族 | **13 / 0 / 0** | 13 行 / 11 族 | **7 / 4 / 0** | **`-6` 误报族 / `+4` 成立族 / `0` 不足** | 0 | **PASS** |
| **`A2_A3`** | 25 行 / 25 族 | **19 / 0 / 6** | 25 行 / 19 族 | **14 / 4 / 1** | **`-5` 误报族 / `+4` 成立族 / `-5` 不足** | 0 | **PASS** |

- **补入的 4 个`静态证据成立`族（`A2_only` 与 `A2_A3` 共同补入）**：
  1. `P1|mm/migrate_device.c|migrate_vma_collect_pmd`（`no=93`，L404：`L289 !pte_present(pte)` device-private 分支直落 `flush_cache_page(..., pte_pfn(pte))`，与 `P3_S_migrate_device` 同函数同源真缺陷！）；
  2. `P1|fs/proc/task_mmu.c|smaps_pmd_entry`（`no=59,60`，L1129：已知真缺陷家族 `P1_smaps_pmd_dirty`）；
  3. `P1|mm/mprotect.c|prot_none_pte_entry`（`no=100`，L697：`walk_pte_range_inner` 未查 `pte_present`/`pte_none` 直接调回调做 `pte_pfn(ptep_get(pte))`，x86_64/arm 逐构建实证出错）；
  4. `P1|mm/mprotect.c|prot_none_hugetlb_entry`（`no=101`，L706：`walk_hugetlb_range` 未查 `pte_present` 直接调回调做 `pte_pfn(ptep_get(pte))`，x86_64/arm 逐构建实证出错）。
- **诚实记录 `A3` 的权衡**：
  - `A3` 把 12 条低证据 `EC`（6 误报族含 `B002`/`B022` + 6 证据不足族含 `B052`）降到第 114～125 名，同时将 `arm_lpae __swp_entry`（`#58→#39`）与 `riscv64_thp` 1GB PUD 7 行缺陷族（`#74/#80..86 → #42..#48`）全部推入 **Top 50**（`df` 上也前推 24～42 名、`cd4a` 上 7 行全推入 Top 99）；
  - 代价是第 88～99 名多拉入了 7 个 `P1/XV 未知` 辅助函数误报族（含第 1 轮已降出 Top 35 的 `folio_pte_batch_flags` `#98/#99` 与 `pmd_needs_soft_dirty_wp` `#94`），故 `A2_A3` 在 Top 99 的净反证族减少为 **`-5` 族**（略低于 `A2_only` 的 **`-6` 族**），但两者均大幅超过冻结门槛（`≥ 2` 族），且 `A2_A3` 在 **Top 50 真缺陷集中度**与 **6 版本全局排序**上收益显著，因此**保留 `A2+A3` 作为第 2 轮默认推荐配置**，同时在总报告中并行给出 `A2_only` 的解耦数字。

---

## 5. G3 纪律核验

- **0 次新增 Kimi 模型调用，0 次新增内核构建**；
- `criteria.md` SHA256 与冻结值完全一致；
- 7 份冻结旧参考（`frozen_refs_sha256.json`）0 改动；
- `/root/repos/linux` 保持在 `df2908090cda` 工作树完全干净。
