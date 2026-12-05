# condpol_20261204：第十八次规划第 1 轮——修正接收方条件极性、建立同额基线与对齐复现入口

## 1. 本轮目标与结论

本轮（2026-12-04）按 `plan18_20261204/astra_plan.md` 第 1 轮方案执行，**0 次大模型调用、0 次内核构建、11 份冻结旧参考文件 0 改动**，四道硬关口（G0～G3）全部通过，并完成全部 12 个已挂载锚点 + 20 个分层抽查锚点的逐条源码人工核审（32/32 零方向错误）。

### 核心成果

1. **彻底修正正式主表与任务单中“接收方条件写反”的交付错误**：
   - 在 `static_analyzer/recv_premise.py` 实现确定性极性解析器 `resolve_condition_polarity()` 与布尔安全取反 `negate_c_expr()`（`polarity_mode="v2"` 为 CLI 默认，保留 `"legacy"` 以 0 差异复现旧版），对每条前提和挂载项结构化补齐 `raw_cond`、`trigger_action`、`resource_ref`、`required_cond`、`polarity_status`。
   - 200 个获准前提全部完成定向与分层区分：**144 个 `已定向`**（提前退出或硬断言中止）+ **56 个 `告警期望（可能继续）`**（`WARN_ON`/`VM_WARN_ON*`/`WARN`，明确注明不等于已保护），**0 个 `未知`**。
   - **全部 12 个已挂载锚点（覆盖全部 163/163 次挂载）+ 20 个分层抽查锚点（`seed=20261204`，复合条件 7 / 仅告警 7 / 提前退出与硬断言 6，来自 20 个不同函数）逐条核对源码，确定项方向错误数 = 0**：
     - 第 225 行 `ioremap_cache`：`!phys_addr_valid(phys_addr)` → 要求满足 `phys_addr_valid(phys_addr)`；`!size || last_addr < phys_addr` → 要求满足 `size && last_addr >= phys_addr`；`!is_new_memtype_allowed(...)` → 要求满足 `is_new_memtype_allowed(...)`；
     - 第 165 行 `pmdp_invalidate`：`!pmd_present(*pmdp)` → 期望满足（仅告警后可能继续 `VM_WARN_ON_ONCE`，不等于已保护）：`pmd_present(*pmdp)`；
     - 第 153 行 `pmdp_clear_flush_young`：`address & ~HPAGE_PMD_MASK` → 要求满足 `(address & ~HPAGE_PMD_MASK) == 0`（`VM_BUG_ON`）；`pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft()` → 期望满足（仅告警 `VM_WARN_ON`）：`!(pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft())`。
2. **建立可复现的同等审查名额与分族排序基线（`out/equal_budget_eval.json`）**：
   - 在同一 301 行主表上构造屏蔽来源二的确定性基线队列（保住 `T1` 35 行，其余 266 行按 `(prio, eng_order, -n_need, no)` 固定排序，绝不读标签），将 17 个已登记缺陷行映射至 **9 个独立登记族**（并标明 QEMU 确认 vs 仅静态证据）。
   - **实测等额曲线对比（新队列 vs 屏蔽来源二基线）**：

     | 审查名额 | 全部 17 行 / 9 族（新 vs 基线） | 剔除 `B-2026-11-28-3`（10 行 / 8 族） | 再剔除 `B-2026-11-22-2`（8 行 / 7 族） |
     |---|---|---|---|
     | 前 20 | 1 行 1 族 vs 1 行 1 族（Δ 0） | 1 行 1 族 vs 1 行 1 族（Δ 0） | 1 行 1 族 vs 1 行 1 族（Δ 0） |
     | 前 35（T1） | 3 行 3 族 vs 3 行 3 族（Δ 0） | 3 行 3 族 vs 3 行 3 族（Δ 0） | 3 行 3 族 vs 3 行 3 族（Δ 0） |
     | 前 50 | 8 行 4 族 vs 5 行 4 族（行+3，族0） | 3 行 3 族 vs 5 行 4 族（行-2，族-1） | 3 行 3 族 vs 5 行 4 族（行-2，族-1） |
     | 前 89（T1+T2a） | 10 行 4 族 vs 5 行 4 族（行+5，族0） | 3 行 3 族 vs 5 行 4 族（行-2，族-1） | 3 行 3 族 vs 5 行 4 族（行-2，族-1） |
     | 前 99（T1+T2） | 12 行 5 族 vs 5 行 4 族（行+7，族+1） | 5 行 4 族 vs 5 行 4 族（Δ 0） | 3 行 3 族 vs 5 行 4 族（行-2，族-1） |

   - **如实结论**：新增 `T2a`/`T2b` 确实把 `B-2026-11-28-3`（映射族 7 行）和 `B-2026-11-22-2`（EC `pmd_mkinvalid` 2 行）显著提前；但若剔除这两个族，在 50～99 名额下屏蔽来源二的基线反而比新队列多排进 2 行 / 1 族（`P1` 的 `B-2026-11-15-1` `smaps_pmd_dirty` 排在第 36 位）。因此跨族泛化收益必须由第 3 轮的跨父版本配对评测独立检验。
3. **对齐 CLI 复现入口、5 产物全量复现与 `unique_cluster_key` 防重名**：
   - `static_analyzer/pipeline.py` CLI 默认 `--polarity-mode v2`，支持 `--base-table`（`--table` 别名）和 `--out-dir`（`--out` 别名）；
   - 单条 CLI 命令在独立临时目录跑通 0 调用离线复现，**全部 5 份产物**（`table.json`、`cards/` 301 份、`receiver_premises.json`、`ranked_queue.json`、`new_candidates.json`）100% 逐项一致；
   - `static_analyzer/recv_candidates.py` 为全部 203 个簇生成无碰撞 `unique_cluster_key`（203/203 唯一），同时显式记录原 `cluster_id` 碰撞项（`A306:arch_cpuhp_cleanup_dead_cpu#0`）。

## 2. 产物清单（新正式主表）

- **新正式主表**：`out/table.json`（301 行，仅 64 行的接收方属性升级为正向极性 + 结构化字段，其余全部字段与 301 行键 0 改动）
- **动态验证任务单**：`out/cards/`（301 份，同步补充 `原条件`/`触发动作`/`资源对象`/`要求满足`/`极性状态`）
- **接收方前提表**：`out/receiver_premises.json`（200 个获准前提，144 已定向 + 56 告警期望）
- **四层优先队列与同额基线评估**：`out/ranked_queue.json`、`out/equal_budget_eval.json`
- **旁路新候选提示**：`out/new_candidates.json`（203 簇，203 个无碰撞 `unique_cluster_key`）
- **极性审计与差分报告**：`out/polarity_audit.json`、`out/diff_vs_preassign.json`
- **冻结判据与验签**：`criteria.md`、`criteria_sha256.txt`、`frozen_refs_sha256.json`、`code_sha256.txt`、`result.json`、`stats.json`

## 3. 经实测通过的单条 0 调用离线复现命令

```bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze
python3 -m static_analyzer.pipeline \
  --rev df2908090cda \
  --src /root/repos/linux \
  --rec-dir /root/work/anyver/df2908090cda \
  --base-table experiments/case_taxonomy/pathall_20261202/out/table.json \
  --cards experiments/case_taxonomy/pathall_20261202/out/cards \
  --out-dir /tmp/condpol_replay \
  --ws none \
  --recv cached \
  --state-mode v2 \
  --polarity-mode v2 \
  --include-pre-assign \
  --cache-dir experiments/case_taxonomy/preassign_20261204/out/cache \
  --extra-cache-dir experiments/case_taxonomy/recvmain_20261203/out/cache \
  --extra-cache-dir experiments/case_taxonomy/recvrole5_20261203/out/cache \
  --extra-cache-dir experiments/case_taxonomy/recvrole4_20261203/out/cache \
  --extra-cache-dir experiments/case_taxonomy/recvrole3_20261203/out/cache \
  --extra-cache-dir experiments/case_taxonomy/recvrole2_20261203/out/cache \
  --funcs experiments/case_taxonomy/recvrole1_20261202/out/df2908090cda/funcs.json.gz \
  --reqs experiments/case_taxonomy/recvrole1_20261202/out/df2908090cda/reqs.json.gz \
  --emit-sidecar-candidates
```
