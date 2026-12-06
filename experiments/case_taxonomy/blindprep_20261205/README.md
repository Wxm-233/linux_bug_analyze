# 第十九次规划第 2 轮：冻结整版入口、解耦消融与预登记 3+1 未见父版本名单（`blindprep_20261205`）

日期：2026-12-05  
冻结判据：`criteria.md`（SHA256 `2e2edadb06e6cd1881d6e4294d4a2d7e3690bc0c0b2a514842b9c4298db1488d`，无修订）  
资源消耗：**0 次大模型调用、0 次内核构建、旧实验目录 0 改动（10 份 `frozen_refs_sha256.json` 校验 0 差异）**  
结论：**G0～G2 全部 PASS，整版入口、解耦消融与 3+1 预注册回测名单已全部冻结，可进入第 3 轮。**

---

## 一、冻结的解耦整版入口与存档回放验证（G0 PASS）

1. **目标盲化整版驱动**：`run_blind_ver.sh` + `run_blind_ver.py`
   - 仅接受 `(rev12, 通用 5+1 构建矩阵, OUT_ROOT)`，AST 核验无 `EXPECTED_UNITS` 及任何目标修复文件/函数名；
   - 在清理构建树前用同一批构建树同时产出 `ws_legacy/{arm,i386}`（旧 1 层）与 `ws_v2/{arm,i386}`（`ws_consumer.install_ws_consumer(W, max_depth=3)`），并生成含配置哈希、编译单元数、宽窄侧实测/推断分布与输出 SHA256 的 `run_manifest.json`。
2. **解耦消融与排序脚本**：`run_blind_ablation.py`
   - 彻底解耦 `WS 档（W0 / W1_old / W1_v2） × 来源二档（S0 / Sk / Sp_matched / Sp_all） × 排序器档（R_legacy / R_v2 / 独立历史基线 R_no_recv_hist）`；
   - 0 构建存档回放全部精确复现：
     - `cd4a3ced4d1c`（`W1_v2 + Sk + R_v2`）：**261 行**、`irq-gic-v3-its` 排第 **44**、`crash_core` 排第 **69**；
     - `97156a6c355c`（`W1_old + Sk + R_v2`）：**245 行**、`B1 crash_core` 排第 **58**、`B2 mm/rmap` 排第 **27**；
     - 排序器解耦实证：`97156` `W1_old_S0` 在同排序器 `R_v2` 下 `crash_core` 排第 **49**，而在旧历史基线 `R_no_recv_hist` 下排第 **232**，彻底消除此前 `S0 → Sk` 混入排序器切换的偏差；
     - `Sp_all` 确走确定性 `program_answer5 + RP.check5` 路径（`live_calls = 0`），去行号二级缓存 292 键 0 碰撞；
     - `df2908090cda`：`out/df_ranked_queue_legacy.json` 与 `condpol_20261204/out/ranked_queue.json` 0 差异，`out/df_ranked_queue_v2.json` 中 `kexec_crash` 第 **111** / `AMD` 第 **107**，`out/df_artifact_links.json` 将全部 **301/301** 行通过稳定 `RowKey` 与任务单及 Go Checker v2 包一一绑定（0 缺失）。

---

## 二、预注册的新版本回测名单（G1 PASS）

> **透明口径声明**：因本对话由同一代理完成顺序资格审查与后续第 3 轮运行，未实行双人物理隔离，按规划约定如实标称为 **“预注册的新版本回测（pre-registered unseen-version backtest）”**。全部候选来自 `v6.12..df2908090cda`（排除 361 个既有 `rev12` 与全部既有文件路径），按固定种子 **`seed = 20261205`** 确定性洗牌，严格按洗牌下标 `0, 1, 2, ...` 顺序审查并在 `selection_audit.json` 记录每条拒收理由（0 跳号）。

| 槽位 | 角色 | 父版本 `parent_rev12` | 子系统 | 失配大类 | 修复日期 | 对应预注册评分族（已冻结 `scoring_key.json`） |
|---|---|---|---|---|---|---|
| `P1_W_trace` | **主测 1** | `1a087033a6ba` | `kernel` | 类型或位宽失配 | 2026-07-24 | `kernel/trace/trace.c`（`trace_user_fault_read`：`u64`/`unsigned long long` → `unsigned int` 截断） |
| `P2_W_dmacma` | **主测 2** | `121f9fd1c308` | `kernel` | 类型或位宽失配 | 2026-08-24 | `kernel/dma/contiguous.c`（`early_numa_cma` `memparse→unsigned long` & `dma_numa_cma_reserve` `phys_addr_t→int` 截断） |
| `P3_S_migrate_device` | **主测 3** | `07b4377bdbe7` | `mm` | 资源状态失配 | 2026-07-20 | `mm/migrate_device.c`（`migrate_vma_collect_pmd` 未守卫 `pte_present` 调用 `pte_pfn`/`pte_dirty`） |
| `R4_W_ntfs` | **第 4 轮预留** | `98634df5b1cb` | `fs` | 类型或位宽失配 | 2026-06-08 | `fs/ntfs/logfile.c`（`ntfs_check_restart_area`：`size_t` → `u16` 截断） |

- `scoring_key.json` SHA256：`399c9ae888d507fa4b3d1007ac3715ad4c25117981ee9fb961e2b5841ba4f967`
- `heldout_manifest.json` SHA256：`b25964b407d7385d578a95dea18d541cf7d29757670afe62eb7402b71fa54264`
- 顺序拒收记录（均记入 `selection_audit.json`）：Pool W `W[0]`（32 位算术乘法溢出非 64→32 窄化）、`W[1]`（`-ENOENT` 符号错非位宽截断）、`W[4]`（常量位掩码写错）；Pool S `S[0]`（已在 `!pmd_present` 分支内放宽 `VM_BUG_ON`）、`S[1]`（swapoff 并发竞态）。

---

## 三、三道硬关口结果（`result.json`）

| 关口 | 状态 | 关键核验指标 |
|---|---|---|
| **G0（存档回放与解耦）** | **PASS** | `cd4a` 261 行（44/69）、`97156` 245 行（58/27）、`df` legacy 0 差异 / v2（111/107）/ 301 `RowKey` 0 缺失、`Sp_all` 确走程序路径、排序器解耦实证、`run_blind_ver.py` 目标盲化 AST 核验通过 |
| **G1（预注册名单与冻结）** | **PASS** | 3 主测（2 位宽 + 1 状态，跨 `kernel`/`mm`）+ 1 预留（`fs`），4 独立根因族，0 黑名单重叠，顺序审计 0 跳号，`scoring_key`/`heldout_manifest` 哈希已冻结 |
| **G2（纪律与零成本）** | **PASS** | 0 次大模型调用、0 次内核构建、10 份冻结旧参考 0 改动、`criteria.md` SHA 一致、未触碰 `sealed*`、`/root/repos/linux` 保持 `df2908090cda` 干净 |
