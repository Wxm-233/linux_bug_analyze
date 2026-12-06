# llm_witness_v2_20261206 评测判据（Plan 21 方向 A v2：只读临时拷贝无写回证明 + plausible > uncertain 次级排序）

- 轮次：`llm_witness_v2_20261206`（Plan 21 方向 A v2）
- 日期：2026-12-06
- 模型：`Kimi-K3.1-Pro`（网关 `https://llmapi.isrc.ac.cn/v1/chat/completions`，`max_tokens=16000`，按内容哈希缓存）
- 相对 v1 的两项通用升级（严禁写死任何函数名/文件名）：
  1. **新增机械核验类别 `benign_temp_copy_compare`（Gate W6，仅限 `XV` 引擎）**：
     - 语义：`XV` 修改接口仅作用于局部副本并仅送入 `pte_same`/`pmd_same`/`pud_same` 等只读比较，从未写回页表；
     - 机械核验 W6a–W6c：(a) 仅允许 `engine == "XV"`；(b) 必须给出通过 W2 的逐字源码比较行证据（`pte_same`/`pmd_same`/`pud_same`）；(c) 目标函数（调用行之后）及全部已枚举调用方（调用点之后）均不得出现页表写回操作（`set_pte*`/`ptep_set_*`/`ptep_modify_prot_commit`/`set_pmd*`/`pmdp_establish`/`set_pud*`/`clear_flush_young*`/`test_and_clear_young*`），且若结果返回给调用方则必须满足全调用方完备（`callers_complete == True`、`address_taken == False`、`exported == False`）。
  2. **次级排序信号（`llm_witness_mode="v2"`）**：
     - 核验通过的 `llm_proven_protected` 与 `llm_benign_temp_copy_compare` 迁至 `T3` 底部；
     - 其余未降级 `P1/XV` 行中，`llm_plausible_unguarded` 在同层内（及 `T3` 中证据桶内）排在 `llm_uncertain` 之前（无损不删行，`llm_witness_mode="off"` 保持历史 0 差异）。

## 验收关口（G0–G3）
- **G0（纯夹具与历史 0 回归，0 调用）**：
  - W6 正反夹具（合法只读 `pte_same` 通过；含 `set_pte_at`/`ptep_set_access_flags`/`clear_flush_young` 写回拒收；`P1` 引擎拒收；未穷举调用方拒收）+ `ranker` `v2` 次级排序夹具 + `off` 0 差异 + 既有回归全过。
- **G1（三版真缺陷零误杀安全红线）**：
  - `df2908090cda` 5 条已知 `P1/XV` 缺陷 **0/5** 误杀、全部 17/17 已知缺陷无降档；
  - `97156a6c355c` `folio_referenced_one` **0/1** 误杀；
  - `07b4377bdbe7` 未见真修复 `P3_S_migrate_device`（`L404`/`L425`）**0/1** 误杀且排名保持 Top 35；既有`静态证据成立` `P1/XV` 族误杀数 **≤ 1（目标 0）**。
- **G2（留出版本 `07b4377bdbe7` 端到端降误报实效，对比 `B4_full_A`）**：
  - 对 `B4_full_A + llm_witness(v2)` 的 Top 35 与 Top 99（含所有新递补家族）做 **100% 源码实审**：
    - Top 35 误报率较 `B4_full_A`（`37.5%`）再降 **≥ 8 pp**（即 `≤ 29.5%`）**或** Top 99 误报率较 `B4_full_A`（`53.6%`）再降 **≥ 6 pp**（即 `≤ 47.6%`）；
    - 且 Top 35 / Top 99 成立族数不降（或净增）。
- **G3（可复现与纪律）**：
  - 离线 0 调用回放一致；`/root/repos/linux` 干净停在 `df2908090cda`；0 旧实验目录改动。
