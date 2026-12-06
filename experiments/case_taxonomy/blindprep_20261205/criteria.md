# 第十九次规划第 2 轮冻结判据：冻结整版入口、解耦消融与预登记 3+1 未见父版本名单（`blindprep_20261205`）

日期：2026-12-05  
预算上限：**0 次大模型调用、0 次内核构建**；旧实验目录只读、0 改动。

---

## 一、本轮两项核心产出

### 1. 冻结的解耦整版扫描与消融入口
- `run_blind_ver.sh` / `run_blind_ver.py`：面向任意单个父版本 `<rev12>` 的整版驱动，输入仅为 `(rev12, 通用 5+1 构建矩阵, 冻结分析档)`：
  - **严格不含任何目标信息**：不接收修复文件路径、修复函数名、旧行号或 `EXPECTED_UNITS`（后者仅保留给开发回归）；
  - 在清理构建树之前，用**同一批构建树**同时生成两份 WS 产物：`ws_legacy/{arm,i386}`（旧 1 层 `widthchain`）与 `ws_v2/{arm,i386}`（`static_analyzer/ws_consumer.py` 3 层 + `位域写入`）；
  - 输出每版运行清单 `run_manifest.json`，完整登记：源码与配置哈希、实际编译单元数、宽/窄侧实测或推断状态、WS 深度档、排序档、来源二覆盖率、各产物 SHA256 与任何缺失/失败原因。
- `run_blind_ablation.py`：彻底解耦 **扫描（WS 档）× 来源二（S2 档）× 排序器（Ranker 档）× 评分**：
  - WS 档：`W0`（关）、`W1_old`（旧深度 1）、`W1_v2`（增强深度 3 + `位域写入`）；
  - 来源二档：`S0`（关）、`Sk`（冻结 Kimi 缓存，0 活调用）、`Sp_matched`（同锚点纯程序 `program_answer5`）、`Sp_all`（全有使用证据锚点纯程序 `program_answer5`）；
  - 排序器档：对上述全部组合**统一同时运行** `R_legacy`（`ws_t3_mode="legacy"`）与 `R_v2`（`ws_t3_mode="v2"`），确保比较 `S0` vs `Sk` vs `Sp_matched` vs `Sp_all` 时使用完全相同的排序器；旧 `rank_table_baseline_no_recv` 单列为历史基线 `R_no_recv_hist`，绝不与 `S0` 混杂；
  - 同步在 `df2908090cda` 上生成明确标版本的旧正式队列（`legacy`）与 `v2` 队列，并通过稳定 `RowKey`（`rev|engine|file:line|func|sig`）建立主表、队列、任务单与 Go Checker v2 包的一一关联清单 `out/df_artifact_links.json`。

### 2. 预注册的新版本回测名单（3 主测 + 1 第 4 轮预留）
- **透明口径声明**：因本对话由同一代理执行选样与后续第 3 轮运行，无法做到双人物理隔离，严格按规划约定将本批样本命名为 **“预注册的新版本回测（pre-registered unseen-version backtest）”**，并通过“固定窗口 + 自动化黑名单 + 固定随机种子 + 逐条透明审计日志 + 先冻评分键再建树运行 + 运行前禁止改分析器代码”最大限度防止选样偏差。
- **确定性候选池与抽样规则**（固定窗口 `v6.12..df2908090cda`，`--no-merges`，单父提交，含 `Fixes:`，修改 `<= 3` 个非 `arch/` 文件且至少 1 个 `.c` 文件位于标准构建矩阵已编译单元集，且 0 重叠于黑名单中的全部既有 `rev12` 与既有文件路径）：
  - **Pool W（位宽截断池）**：提交说明匹配 32 位物理/DMA/资源位宽截断关键词，且涉及文件位于标准 `arm` 编译单元集；
  - **Pool S（状态/页表/阶数/TLB 池）**：提交说明匹配页表/交换项/页缓存阶数/TLB 刷新关键词，且涉及 `mm`/`kernel`/`fs` 中位于标准 5 构建编译单元集的文件；
  - 对 Pool W 与 Pool S 分别按固定随机种子 **`seed = 20261205`** 确定性洗牌，**严格按洗牌下标从 0 顺序审查**，每条跳过候选必须在 `selection_audit.json` 写明明确拒收原因（禁止静默跳过）：
    - **Pool W 资格标准**：确实修复了公共代码中 64 位/宽类型（`phys_addr_t`/`dma_addr_t`/`resource_size_t`/`u64` 等）向 32 位/窄类型（`unsigned long`/`u32`/`int` 等）的跨架构位宽截断或溢出缺陷，非纯注释/重构/锁问题，且与已选样本不属于同一子系统/根因族；顺序选出 **2 个主测 + 1 个第 4 轮预留**（共 3 个不同根因族，跨至少 2 个子系统）；
    - **Pool S 资格标准**：确实修复了公共代码中跨架构页表项状态/交换项/页缓存阶数/TLB 刷新契约失配缺陷，非纯注释/重构/无关死锁，且与已选样本不属于同一根因族；顺序选出 **1 个主测**（若 Pool W 不足 3 个不同根因族，第 4 轮预留可从 Pool S 顺序补足）。
- **冻结产物**：
  - `heldout_manifest.json`：仅含运行方所需字段（`slot_id`, `role`=`primary|reserved_r4`, `parent_rev12`, `broad_category`, `subsystem`, `commit_date`）；
  - `scoring_key.json` + `scoring_key_sha256.txt`：预登记评分依据（`fix_rev12`, `parent_rev12`, `fix_files`, `fix_funcs`, `operation`, `required_property`, `applicable_configs`, `family_id`），第 3 轮全部父版本产出哈希冻结后才允许揭盲计分；
  - `selection_audit.json`：按洗牌顺序完整记录每一条受检候选的留/拒原因。

---

## 二、硬关口（全部通过才可进入第 3 轮）

- **G0（历史存档回放与解耦校验，0 构建）**：
  - 用新解耦入口 `run_blind_ablation.py` 在历史存档上回放：
    1. `cd4a3ced4d1c`（`W1_v2 + Sk + R_v2`）：主表 **261 行**、`irq-gic-v3-its` 排第 **44**、`crash_core` 排第 **69**；
    2. `97156a6c355c`（`W1_old + Sk + R_v2`）：主表 **245 行**、`B1 crash_core` 排第 **58**、`B2 mm/rmap` 排第 **27**；
    3. `df2908090cda`：`legacy` 队列与 `condpol_20261204/out/ranked_queue.json` 0 差异，`v2` 队列 `kexec_crash` 111 / `AMD` 107，`out/df_artifact_links.json` 301/301 行全部通过 `RowKey` 对齐 Go Checker v2 包；
  - 核实 `run_blind_ver.py` 真正安装增强 `ws_consumer`（`max_depth=3`）、`--ws lite` 真正读同版本 `arm`/`i386` 任务、`Sp_all` 真正走纯程序 `program_answer5` 路径、且同一排序器下 `S0` 与 `Sk` 无排序器混杂。
- **G1（预注册名单纯净性与冻结完整性）**：
  - 成功选出 **3 主测 + 1 预留**共 4 个不同父版本、至少 4 个独立根因族、跨至少 2 个子系统（主测 3 版含 2 位宽族 + 1 状态族）；
  - 全部 4 个 `fix_rev12`、`parent_rev12` 与涉及文件与黑名单 0 重叠、非既有修复的回移或同根变体；
  - `selection_audit.json` 顺序完整无跳号，`scoring_key.json`、`heldout_manifest.json`、`code_sha256.txt`、`criteria_sha256.txt` 全部生成并验签。
- **G2（纪律与零成本）**：
  - 0 次大模型调用、0 次内核构建、旧参考文件（`frozen_refs_sha256.json`）0 改动、未触碰任何 `sealed*` 目录、`/root/repos/linux` 保持 `df2908090cda` 干净。

## 三、停止条件

- 若存档回放与历史已验证名次（`cd4a` 44/69、`97156` 58/27）不一致，或 Pool W/Pool S 经顺序审计后不足 3 主测 + 1 预留个合格独立根因族，则如实报告缺口并停止，绝不把已看过的旧样本冒充盲样，也绝不跳过洗牌顺序挑拣样本。
