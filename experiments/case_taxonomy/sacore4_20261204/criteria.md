# sacore4_20261204 判据（阶段四：WS 分级并入任意版本入口与统一独立流水线收官）

- 轮次：`sacore4_20261204`
- 日期：2026-12-04
- 预算与资源约束：**0 次大模型调用、0 次内核构建**；不修改任何旧轮次目录（含 `wsmain_20261201`、`wfix_20261129`、`anyverec3_20261202`、`recvmain_20261203`、`sacore1~3_20261204`）；不动 `/root/repos/linux` 工作树。

## 一、交付范围

1. **WS 合并与任务单收敛（`static_analyzer/ws_merge.py`）**：
   - 将 `wsmain_20261201/wsmain.py` 收敛进 `static_analyzer/ws_merge.py`，去掉所有硬编码路径与跨轮导入（内建基于源码根目录/git 的 `ifstack` 与 `makefile_chain`）；
   - 支持分级模式开关 `--ws={none|lite|full}`：
     - `none`：不合并 WS 行，原表与原任务单透传；
     - `lite`：仅合并轻量 32 位模式 `("arm", "i386")`（复用主构建 `arm` LPAE + 轻量 `i386_defconfig` 不开 PAE）；
     - `full`：合并全部 7 种 32 位模式 `("arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32")`；
   - 当某历史版本尚无对应 WS 扫描产物时，不报错崩溃，在 `ws_status.json` 中诚实记录缺失模式列表与可用模式列表。
2. **统一独立端到端流水线（`static_analyzer/pipeline.py` 与 `sacore4_20261204/run_pipeline.sh`）**：
   - 串起 `ws_merge` → `postproc`（`outfix` → `perbuild` → `pathall`，可跳过已后处理表）→ `anyver_recv`（含 `state_of_v2`、`ws_seed`、`filter_nommu`、去行号二级缓存）→ `ranker`（非破坏性四层排序）→ `recv_candidates`（可选 C1/C2 旁路新候选），全部通过显式参数驱动，无跨轮导入、无硬编码版本路径；
   - 统一输出 `table.json`、`cards/`、`receiver_premises.json`、`ranked_queue.json`、`new_candidates.json`（可选）、`ws_status.json`、`pipeline_manifest.json`；
   - 提供 `run_pipeline.sh` 统一包装脚本（可在任意版本上衔接 `anyverec3` 基础构建/边界分析与 `static_analyzer.pipeline`，支持 `--ws=none|lite|full` 与 `--recv=off|cached|live`）。

## 二、关口（G0–G4）

- **G0（纯静态夹具 + 前三阶段只读回归，0 调用，0 构建）**：
  - `ws_merge` 纯夹具（`none`/`lite`/`full` 过滤、`tkey` 合并、三方向映射、任务单键集、缺模式优雅降级）及 `pipeline.py` 端到端合成夹具全部通过；
  - 阶段一 G0（66/66）、阶段二 G0（10/10）、阶段三 G0（10/10）只读回归全部保持通过（不改写旧目录任何文件）。
- **G1（`ws_merge` `df` 精确回归，0 调用，0 构建）**：
  - `ws_mode="full"` 在 `pathchk_20261129/out/table.json` + `wfix_20261129/out` 上与 `wsmain_20261201/out/table.json` **301/301 行 0 差异**；
  - `ws_mode="lite"` 产出 223 + 13 = **236 行**（涵盖 `kexec`、`AMD MMCONFIG`、`acpi_os_ioremap` 三类已登记缺陷）；`ws_mode="none"` 保持 223 行不变。
- **G2（统一 `static_analyzer.pipeline` `df` 端到端全链验证，0 调用，0 构建）**：
  - **兼容档**（`ws=full, recv=cached, state=v1, ws_seed=False, filter_nommu=False`）：从 `pathchk_20261129` + `wfix` 一键跑到最终表，与 `recvmain_20261203/out/table.json` **301/301 行 0 差异**，`priority_rows` **35/35 完全一致**；
  - **增强档**（`ws=full, recv=cached, state=v2, ws_seed=True, filter_nommu=True, sidecar=True`）：301 行 G2 只追加通过、挂载 **64 行**（含 `ioremap_cache` 全部 6 行）、四层队列 `T1=35 / T2a=54 / T2b=10 / T3=202`、已知缺陷 `12/17` 进前两层、旁路新候选 205 簇（29 核心簇）；
  - **轻量档**（`ws=lite, recv=cached, state=v2, ws_seed=True, filter_nommu=True`）：236 行 G2 通过，验证 `acpi_os_ioremap` 等轻量 WS 行自动经 `ws_seed` 挂载接收方前提并进入 `T2a`。
- **G3（统一 `static_analyzer.pipeline` 历史父版本验证，0 调用，0 构建）**：
  - 在 `6617da8fb565` 和 `5c7388bcd59d` 上分别跑通 `ws=none` 与 `ws=lite`（诚实记 `ws_status` 缺扫描存档、不崩溃）+ `recv=cached`（带去行号二级缓存）+ `ranker` + `sidecar`，两版本 G2 只追加通过、原 `T1` 优先清单与 `pareval` 路径结论 0 变动。
- **G4（纪律与环境）**：
  - 所有冻结旧参考脚本（含 `wsmain`、`wfix`、`anyverec3`、`recvmain`、`sacore1~3`）SHA256 **0 变动**；
  - 0 密钥泄露；`/root/repos/linux` 保持 `df2908090cda` 干净；模型调用 0；构建 0。

## 三、停止与修订规则

- 本文件冻结后不得修改；若发现判据口径缺陷或设计问题，须停止并记录 `criteria_amendment1.md` 交用户确认。
- 本轮不新编历史版本 `i386_defconfig` 内核（0 构建）；如需对历史父版本实际跑 `wfix scan arm` / `i386` 构建，待本轮收官后按用户指示执行。
