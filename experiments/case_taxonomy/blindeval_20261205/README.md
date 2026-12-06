# `blindeval_20261205` — 计划 19 第 3 轮：预注册新版本盲测回测与分层误报审计

> **评估定位**：**预注册的新版本回测（pre-registered unseen-version backtest）**。
> 3 个未见 Linux 内核修复提交的父版本在开跑前已由第 2 轮（[`blindprep_20261205`](../blindprep_20261205/README.md)）按确定性抽样冻结（`scoring_key.json` SHA256 `399c9ae888d507fa4b3d1007ac3715ad4c25117981ee9fb961e2b5841ba4f967`）；整个构建、扫描、消融与排序阶段对目标文件/函数完全盲态，全部 **144 份输出文件** 先做 SHA256 冻结（`out/frozen_outputs_sha256.json`），随后一次性解盲打分；误报审计包同样先盲审冻结（`out/fp_reviewer_a.json` SHA256 `c8cf4de23399c2fed09ab92bd6446666f3e688ac7c0f2969f842cbc3a62f6703`）再合层加权。

---

## 1. 一句话结论

- **G0 / G1 / G2 / G4 全部 PASS**；**G3 诚实止步（`NO_NET_GAIN_OVER_BASELINE_HONEST_STOP`）**，**不触发第 4 轮（`trigger_round4: false`）**。
- **工程执行**：3 个未见父版本 × 6 组完整内核构建 = **18/18 次 `rc=0`**（严格卡在 ≤18 次预算内），**0 次新增 Kimi API 调用**，全部构建树跑完即清理（WSL 剩余 112G），`/root/repos/linux` 保持干净在 `df2908090cda`。
- **双分母召回**：预注册分母 = **3**，可评分分母 = **3**（3 个版本均在标准 5+1 构建矩阵中编出目标文件）。
  - **跨架构页表状态不匹配（`P3_S_migrate_device` / `07b4377bdbe7` / `mm/migrate_device.c`）**：**严格命中，稳定排在第 15 名（Top 35 `T1` 档）**，对应 `no=93`（`P1 pte_pfn|*ptep`）与 `no=94`（`P1 pte_dirty|*ptep`，`路径结论=未找到保护`），在冻结基线（`W0_S0 + R_legacy`）与增强档（`W1_v2_Sk + R_v2`）均严格命中。
  - **两处位宽截断（`P1_W_trace` / `1a087033a6ba` 与 `P2_W_dmacma` / `121f9fd1c308`）**：**全臂 0/2 漏报**。根因均为**公共层内部截断（common-to-common）**——`nr_context_switches_cpu()`（`kernel/sched/` → `kernel/trace/`）与 `memparse()` / `cma_declare_contiguous_nid()`（`lib/`、`mm/` → `kernel/dma/`）均不经过 `arch/` 边界调用，目标函数内跨架构边界调用记录数 = `0`，属于当前“跨架构边界调用窄化”检测范围之外。
  - **增强档相对基线净增量**：前 99 名严格命中 **`1/3` vs `1/3`（`Δ = 0`，0 丢失）**。按冻结判据 `G3`，本批次**不宣称**增强档相对冻结基线的新版本增量改进，且因两处漏报均属“范围外公共层内部截断”而非范围内部件（WS/守卫/路径）的重复断点，按计划 19 规则**不启动第 4 轮**。
- **分层误报负担（`双审关：未验（单审）`）**：在 `W1_v2_Sk + R_v2` 盲审 54 个分层抽样包（每版本 3 层 × 6 条，46 个唯一候选，证据不足单列绝不计为误报）：
  - **Top 35**：静态证据成立 **44.4%**（8/18）、已被反证 **44.4%**（8/18）、证据不足 **11.1%**（2/18）；
  - **36..99**：静态证据成立 **5.6%**（1/18）、已被反证 **66.7%**（12/18）、证据不足 **27.8%**（5/18）；
  - **100+**：静态证据成立 **0.0%**（0/18）、已被反证 **88.9%**（16/18）、证据不足 **11.1%**（2/18）。
  - 排序器 `R_v2` 展现出清晰的单调分离度——几乎所有静态成立的跨架构风险信号都集中在 Top 35，而 100 名以外接近 89% 为误报；同时定位出两处高价值降噪点（`ORD` 在 `mm/swapfile.c` 中的 `SWAPFILE_CLUSTER` 常量误报占其抽样 7/8；`EC` 在 2026 Linux 7.x `riscv64_thp` 上产生 19 条 `rule_id=None` 未映射条目）。

---

## 2. 实验设置、修正案与门禁（G0–G4）

- **冻结判据**：[`criteria.md`](criteria.md)（SHA256 `10248a84b6cc31c2920389f544348e80736888e024bd56e6215a4a00823fe42f`）。
- **透明崩溃防护修正案**：[`criteria_amendment1.md`](criteria_amendment1.md)（仅在 `blindeval_20261205/run_ver_safe.py` 运行时包装中处理两处纯崩溃错误，0 行修改任何旧实验目录、不改规则/排序逻辑）：
  1. `cls3wire_20261128/wire.py:306` 在 2026 内核 `EC` 出现 19 条 `riscv64_thp` `rule_id=None` 时触发 `None < str` 的 `TypeError` → 运行时将 `None` 规范为 `"UNMAPPED"`（`check` 保持 `"未映射"`）；
  2. `ws_consumer.install_ws_consumer()` 返回的统计字典含 callable 与 `set` 导致 `json.dump` 报错 → 仅在写 `wfix_stats.json` 前清洗 callable 并排序 `set`。
- **只读基线校验**：11 份历史/冻结参考文件在 [`frozen_refs_sha256.json`](frozen_refs_sha256.json) 中验证 **0 处改动**。

| 门禁 | 结果 | 关键证据 |
|---|---|---|
| **G0 构建与清单** | **PASS** | 3/3 版本完成，18/18 完整构建 `rc=0`，全部 `run_manifest.json` `pass=true` 且构建树已清理 |
| **G1 解耦消融与冻结** | **PASS** | 每版本 12 组合 × 3 排序器 = 144 份输出冻结进 `out/frozen_outputs_sha256.json`，0 处 SHA 不一致，0 次实时 Kimi 调用 |
| **G2 一次性解盲与误报负担** | **PASS** | `scoring_key.json` 与 144 份输出全校验通过；54 份盲审包冻结 SHA 后合层加权（标明 `双审关：未验（单审）`） |
| **G3 改进宣称门禁** | **诚实止步** | `NO_NET_GAIN_OVER_BASELINE_HONEST_STOP`：前 99 严格命中增强档 `1/3` vs 基线 `1/3`（`Δ=0`，0 丢失）；**不宣称增量改进，不触发第 4 轮** |
| **G4 工程纪律** | **PASS** | 0 live Kimi、18/18 构建预算、11 份冻结引用 0 diff、`/root/repos/linux` 干净位于 `df2908090cda` |

---

## 3. 双分母召回结果与逐案剖析

| 槽位 | 父版本（修复提交） | 大类 | 目标文件 / 函数 | 标准 5+1 矩阵编译情况 | 边界调用记录数 | 基线 (`W0_S0 + R_legacy`) | 增强档 (`W1_v2_Sk + R_v2`) | 诊断结论 |
|---|---|---|---|---|---:|---|---|---|
| `P1_W_trace` | `1a087033a6ba` (`8f76afb9b114`) | 类型或位宽失配 | `kernel/trace/trace.c` / `trace_user_fault_read` | 编译 4/5（riscv/x86_64/arm/powerpc） | 0 | 未命中 | 未命中 | 公共层内部截断（`nr_context_switches_cpu()` 非 `arch/` 边界） |
| `P2_W_dmacma` | `121f9fd1c308` (`1476cca098f6`) | 类型或位宽失配 | `kernel/dma/contiguous.c` / `early_numa_cma`, `dma_numa_cma_reserve` | 编译 2/5（arm64/arm） | 0 | 未命中 | 未命中 | 公共层内部截断（`memparse()` / `cma_declare_contiguous_nid()` 非 `arch/` 边界） |
| `P3_S_migrate_device` | `07b4377bdbe7`（`mm/migrate_device.c`） | 页表/状态假设失配 | `mm/migrate_device.c` / `migrate_vma_collect_pmd` | 编译 4/5（riscv/x86_64/arm64/powerpc） | >0 | **严格命中（Rank #15，Top 35 `T1`）** | **严格命中（Rank #15，Top 35 `T1`）** | **真实未见跨架构缺陷命中**：`no=93 P1 pte_pfn|*ptep` + `no=94 P1 pte_dirty|*ptep`（`未找到保护`） |
| **合计（双分母）** | **预注册分母 = 3；可评分分母 = 3** | — | — | **3/3 可评分** | — | **1/3 (33.3%)** | **1/3 (33.3%)，Δ = 0** | 跨架构页表类 **1/1 (100%)**；公共层内部窄化 **0/2** |

---

## 4. 解耦消融与 3 路 `path.outcome` 统计

在 3 个未见父版本上，所有 12 组（`W0 / W1_old / W1_v2` × `S0 / Sk / Sp_matched / Sp_all`）× 3 个排序器（`R_legacy / R_v2 / R_no_recv_hist`）均完成独立冻结运行（规范化缓存 292 键 0 碰撞，0 次实时 Kimi 调用）：

| 组合 | 每版本总行数 | 3 路 `path.outcome`（每版本） | `P3_S_migrate_device` 命中排名 (`R_legacy`) | `P3_S_migrate_device` 命中排名 (`R_v2`) | `P3_S_migrate_device` 命中排名 (`R_no_recv_hist`) | 3 版本前 99 严格命中 |
|---|---:|---|---:|---:|---:|---:|
| `W0_S0`（冻结基线） | 233 | `analyzed_conclusive=56` / `analyzed_unknown=177` / `unanalyzed_or_na=0` | **#15**（次条 #123） | **#15**（次条 #123） | **#15**（次条 #42） | 1/3 |
| `W0_Sk` / `W0_Sp_matched` / `W0_Sp_all` | 233 | `analyzed_conclusive=56` / `analyzed_unknown=177` / `unanalyzed_or_na=0` | **#15**（次条 #125） | **#15**（次条 #125） | **#15**（次条 #42） | 1/3 |
| `W1_old_S0` / `W1_v2_S0` | 246 | `analyzed_conclusive=56` / `analyzed_unknown=177` / `unanalyzed_or_na=13` | **#15**（次条 #123） | **#15**（次条 #136） | **#15**（次条 #42） | 1/3 |
| `W1_old_Sk` / `W1_old_Sp_*` | 246 | `analyzed_conclusive=56` / `analyzed_unknown=177` / `unanalyzed_or_na=13` | **#15**（次条 #128） | **#15**（次条 #138） | **#15**（次条 #42） | 1/3 |
| **`W1_v2_Sk`（增强主臂）** / `W1_v2_Sp_*` | 246 | `analyzed_conclusive=56` / `analyzed_unknown=177` / `unanalyzed_or_na=13` | **#15**（次条 #128） | **#15**（次条 #138） | **#15**（次条 #42） | **1/3** |

> 说明：3 个 2026 新版本均新增 13 条 `WS` 跨架构宽缩窄候选（`233 → 246`），这些 `WS` 候选暂未接通路径保护引擎，在 3 路统计中如实记入 `unanalyzed_or_na=13`（绝不与已分析的 `analyzed_unknown` 混为一谈）。

---

## 5. 分层盲审误报负担（`双审关：未验（单审）`）

针对增强主臂（`W1_v2_Sk + R_v2`），每个未见版本在去重后的 196 个候选家族中按 3 层抽样（每层 6 条，3 版本共 54 个盲审包，含 46 个唯一候选）：
- 层 1 `top35`：每版本 $N=21, n=6$（入样权重 $w=3.5$）
- 层 2 `mid36_99`：每版本 $N=50, n=6$（入样权重 $w=8.3333$）
- 层 3 `tail100p`：每版本 $N=125, n=6$（入样权重 $w=20.8333$）

### 5.1 按层汇总（3 版本合并，`n=18/层`）

| 排名分层 | 抽样数 | 静态证据成立 | 已被反证（误报） | 证据不足（单列） | 样本误报率 | 样本成立率 |
|---|---:|---:|---:|---:|---:|---:|
| **Top 35** | 18 | **8** | 8 | 2 | **44.4%** | **44.4%** |
| **36..99** | 18 | 1 | 12 | 5 | **66.7%** | **5.6%** |
| **100+** | 18 | 0 | 16 | 2 | **88.9%** | **0.0%** |

### 5.2 按版本与合并 Horvitz–Thompson 入样加权估算

| 版本 | Top 99 家族数 | Top 99 加权误报估算 | Top 99 加权成立估算 | Top 99 加权证据不足 | 全表家族数 | 全表加权误报估算 | 全表加权成立估算 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `07b4377bdbe7` | 71 | 32.0 (45.1%) | 22.3 (31.5%) | 16.7 (23.5%) | 196 | 157.0 (80.1%) | 22.3 (11.4%) |
| `121f9fd1c308` | 71 | 55.7 (78.4%) | 3.5 (4.9%) | 11.8 (16.7%) | 196 | 139.0 (70.9%) | 3.5 (1.8%) |
| `1a087033a6ba` | 71 | 40.3 (56.8%) | 10.5 (14.8%) | 20.2 (28.4%) | 196 | 165.3 (84.4%) | 10.5 (5.4%) |
| **3 版本加权合计** | **213** | **128.0 (60.1%)** | **36.3 (17.1%)** | **48.7 (22.8%)** | **588** | **461.3 (78.5%)** | **36.3 (6.2%)** |

### 5.3 按引擎拆解（54 个盲审包）与降噪启示

| 引擎 | 抽样数 | 静态证据成立 | 已被反证 | 证据不足 | 主要现象 |
|---|---:|---:|---:|---:|---|
| `WS` | 6 | 2 | **0** | 4 | **0% 已反证误报**；新增宽缩窄检测器精度表现干净 |
| `P1` | 9 | 3 | 5 | 1 | 命中真实未见缺陷 `mm/migrate_device.c`；误报主要来自持锁/跨函数前置已保护场景 |
| `XV` | 14 | 3 | 11 | 0 | 存在有效跨变量假设信号，但尾部宏展开/常量保护误报较多 |
| `EC` | 13 | 1 | 10 | 2 | 受 2026 内核 `riscv64_thp` 未映射 `id:pfn→transform`（19 条）与常量移位拖累 |
| `ORD` | 8 | 0 | 7 | 1 | **7/8 均为 `mm/swapfile.c` 的 `SWAPFILE_CLUSTER` (=256) 常量噪声**，极易定向治理 |
| `TLB` / `WT` / `CTX` | 4 | 0 | 3 | 1 | 尾部少量低优条目 |

---

## 6. 为什么不触发第 4 轮（Plan 19 诚实收口）

按照 [`plan19_20261205/README.md`](../plan19_20261205/README.md) 预注册的第 4 轮触发条款：仅当“**≥2 个独立未见家族暴露同一范围内部件（WS 收集/守卫过滤/路径保护/排序器）的确定性断点**”时，才允许进入第 4 轮修复并复测保留版本 `R4_W_ntfs`。

本轮实测表明：
1. 唯一落在跨架构边界范围内的未见缺陷 `P3_S_migrate_device` 已在第 15 名稳定严格命中（无范围内部件断点）；
2. 两处未命中的位宽截断（`P1_W_trace` 与 `P2_W_dmacma`）均为**公共层内部截断**（`arch/` 边界调用数 = 0），属于系统明确界定的检测边界之外（跨架构接口边界 vs 公共层一般性整数截断）；
3. 因此**不存在**触发第 4 轮的条件，计划 19 在第 3 轮诚实误差分析处自然收口，避免在样本量 $N=3$ 上做过拟合式调参或无效消耗构建预算。

---

## 7. 关键产物清单

- 汇总结果：[`result.json`](result.json)
- 冻结判据与修正案：[`criteria.md`](criteria.md)、[`criteria_amendment1.md`](criteria_amendment1.md)、[`criteria_sha256.txt`](criteria_sha256.txt)
- 144 份输出冻结指纹：[`out/frozen_outputs_sha256.json`](out/frozen_outputs_sha256.json)
- 一次性解盲评分：[`out/unblinded_scores.json`](out/unblinded_scores.json)
- 盲审包、单审冻结结论与分层误报报告：[`out/fp_blind_packets.json`](out/fp_blind_packets.json)、[`out/fp_reviewer_a.json`](out/fp_reviewer_a.json)、[`out/fp_burden_report.json`](out/fp_burden_report.json)
- 脚本指纹与参考文件指纹：[`code_sha256.txt`](code_sha256.txt)、[`frozen_refs_sha256.json`](frozen_refs_sha256.json)
