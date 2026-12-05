# preassign_20261204：实测 `[前赋值]` 重判与新正式主表升级

## 1. 本轮目标与结论

本轮（2026-12-04）在四阶段独立静态分析包（`static_analyzer/`，10 模块收敛）基础上，使用真实 Kimi 接口（`Kimi-K3.1-Pro-HighSpeed`，预算上限 ≤ 30 次调用）对 `df2908090cda` 上带有 `[前赋值]`（函数体内先被局部赋值/解引用再检查）的 25 条已送审锚点进行全量实测重判，并把增强版结果正式升级为新正式主表。

**四项闸门全部通过（G0 / G1 / G2 / G3 = PASS）：**

- **G0（离线预检）**：91 条全量纯离线回归（`sacore1`–`sacore4`）全部通过；342 条锚点（已过滤 `nommu.c` 1 条伪锚点）中 268 条送审，非 `[前赋值]` 锚点 243 条 100% 命中旧缓存（`non_pa_misses = 0`），仅 25 条 `[前赋值]` 需要实时重判。
- **G1（实测 `[前赋值]` 重判）**：实际消耗 **29 次** API 调用（预算 ≤ 30，含解析重试 4 次），25/25 全部解析成功（`unresolved_pa = 0`）。
  - **实证剔除 3 条历史假前提，0 条真前提被误伤**：
    1. `A098`（新号 `A097`，`arch/powerpc/kernel/module_32.c:327`）：`module->arch.tramp = do_plt_call(...)` 后的 `!module->arch.tramp` → 从 `已核对前提` 翻转为 `非前提角色（前一步失败处理）`。
    2. `A101`（新号 `A100`，`arch/powerpc/kernel/module_64.c:1154`）：`mod->arch.tramp = stub_for_addr(...)` 后的 `!mod->arch.tramp` → 从 `已核对前提` 翻转为 `非前提角色（前一步失败处理）`。
    3. `A176`（新号 `A175`，`arch/riscv/kernel/cpu.c:35`）：`*hart = of_get_cpu_hwid(node, 0)` 后的 `*hart == ~0UL` → 从 `已核对前提` 翻转为 `非前提角色（前一步失败处理）`。
  - 其余 22 条保持原判，其中包括 `A104`（新号 `A103`，`me->arch.got_section`，检查模块是否缺少 `.mygot` 节，保留为 `已核对前提`，语义站得住脚）。
  - 获准使用前提由 **203 个净化为 200 个**（另 64 个非前提角色、4 个待补证）。
- **G2（新正式主表与离线复现）**：
  - **新正式主表**：`out/table.json`（301 行，严格追加不增删行，`g2_append_only_pass = true`）。
  - **接收方用法覆盖提升**：由旧版 58 行提升至 **64 行**（`WS 54 / EC 5 / XV 3 / TLB 1 / XA 1`），`ws_seed` + `filter_nommu` 零调用补齐 `ioremap_cache` 全部 6 行（第 225/226/227/232/233/299 行，覆盖 `B-2026-11-28-3` 全部 4 个缺陷点）。
  - **状态归类升级**：全面切换为 `state_of_v2`，修正 15 处旧版 `SHAPE2PRED` 状态表述偏差（零回归）。
  - **无损四层优先队列**：`out/ranked_queue.json`（`T1 = 35` 与原 `priority_rows` 逐行一致，`T2a = 54`，`T2b = 10`，`T3 = 202`）；17 个已登记真漏洞在 `T1∪T2` 中覆盖 **12/17（70.6%）**（较旧版 `T1` 3/17 = 17.6% 大幅跃升）。
  - **旁路新候选提示**：`out/new_candidates.json`（203 簇，核心 `C1∩C2_non_debug` **29 簇**，严格不写入 301 行主表）。
  - **离线复现一致**：全量离线重跑 0 次模型调用，输出与实测版逐字节语义一致（`offline_replay_identical = true`）。
- **G3（完整性与零泄漏）**：7 个冻结参考轮次 0 改动、0 密钥/敏感信息泄漏、内核树干净位于 `df2908090cda`、0 次内核编译、29 ≤ 30 次调用。

## 2. 产物清单

- **新正式主表**：`out/table.json`（301 行）
- **动态验证任务单**：`out/cards/`（301 份）
- **净化后接收方前提表**：`out/receiver_premises.json`（200 个获准前提，`state_of_v2`）
- **四层优先队列**：`out/ranked_queue.json`（`T1 35 / T2a 54 / T2b 10 / T3 202`）
- **旁路新候选提示**：`out/new_candidates.json`（203 簇，核心 29 簇）
- **`[前赋值]` 重判明细对照**：`out/preassign_diff.json`
- **持久化缓存**：`out/cache/`（支持 0 调用离线复现）
- **冻结判据与验签**：`criteria.md`、`criteria_sha256.txt`、`code_sha256.txt`、`frozen_refs_sha256.json`、`result.json`、`stats.json`

## 3. 复现命令（离线 0 调用）

```bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze
python3 static_analyzer/pipeline.py run \
  --rev df2908090cda \
  --base-table experiments/case_taxonomy/pathall_20261202/out/table.json \
  --ws full \
  --recv cached \
  --cache-dir experiments/case_taxonomy/preassign_20261204/out/cache \
  --out-dir /tmp/preassign_replay
```
