# sacore4_20261204 — WS 分级并入任意版本入口与统一独立流水线收官

- 日期：2026-12-04
- 准则文件：[criteria.md](criteria.md)（SHA256 `48bd2889174caa6a7e7a7cf54062733aacde728b4f0b4a6bfb2d5cda9d53ae5c`，见 [criteria_sha256.txt](criteria_sha256.txt)）
- 代码校验和：[code_sha256.txt](code_sha256.txt)
- 统计摘要：模型调用 0；构建 0；新确认缺陷 0；新疑点 0

## 1. 新增与收官模块（独立包 `static_analyzer/` 全链完整）

1. [`static_analyzer/ws_merge.py`](../../../static_analyzer/ws_merge.py)：收敛 `wsmain_20261201/wsmain.py`、内建源码 `#if` 与 `Makefile` 链解析（支持目录和 `git_rev`），提供分级模式开关 `--ws={none|lite|full}`；历史版本缺少 WS 扫描存档时在 `ws_status.json` 中诚实记录缺失模式并优雅降级不崩溃。
2. [`static_analyzer/pipeline.py`](../../../static_analyzer/pipeline.py) 与 [`run_pipeline.sh`](run_pipeline.sh)：统一独立端到端流水线，一键串联 `ws_merge` → `postproc`（`outfix` → `perbuild` → `pathall`）→ `anyver_recv`（`state_of_v2`、`ws_seed`、`filter_nommu`、去行号二级缓存）→ `ranker`（非破坏性四层队列）→ `recv_candidates`（可选 C1/C2 旁路新候选），全部显式传参、0 跨轮导入、0 硬编码路径。

至此，独立包 [`static_analyzer/`](../../../static_analyzer/) 包含完整 10 个核心模块：
`textutil.py` / `req_extract.py` / `recv_premise.py` / `postproc.py` / `anyver_recv.py` / `upstream_scan.py` / `ranker.py` / `recv_candidates.py` / `ws_merge.py` / `pipeline.py`（外加 `prompt_role.txt`）。

## 2. 门禁结果（G0–G4 全部通过）

完整结果见 [result.json](result.json)。

| 门禁 | 内容 | 结果 | 关键指标 |
|---|---|---|---|
| **G0** | 纯静态夹具 + 阶段一~三只读回归 | **通过** | **6 / 6**（累计 **91 项**纯静态夹具全过，不写任何旧目录） |
| **G1** | `ws_merge` `df` 精确回归 | **通过** | `full` **301/301 行 0 差异、78 份 WS 任务单 0 差异**；`lite` **236 行**（223 + 13 WS，涵盖 `kexec`、`AMD MMCONFIG`、`acpi_os_ioremap` 三类已登记缺陷）；`none` 223 行不变 |
| **G2** | 统一 `pipeline.py` `df` 三档端到端 | **通过** | 兼容档 **301/301 行与 `recvmain_20261203` 0 差异**、`priority_rows` **35/35 一致**；增强档 **64 行挂载**、`12/17` 已知缺陷进 `T1∪T2`、205 旁路簇（29 核心）；轻量档 236 行自动将 `acpi_os_ioremap` 等 3 行推入 `T2a` |
| **G3** | 统一 `pipeline.py` 历史父版本验证 | **通过** | `6617da8fb565`（289 行 / 273 锚点 / 76 通过 / 67 旁路簇）与 `5c7388bcd59d`（265 行 / 271 锚点 / 78 通过 / 75 旁路簇）在 `ws=none` 与 `ws=lite` 下全部跑通，缺 WS 存档优雅降级，原 `T1` 0 变动 |
| **G4** | 纪律与环境检查 | **通过** | 14 个冻结旧脚本 **0 变动**；0 密钥泄露；`/root/repos/linux` 保持 `df` 干净；0 调用；0 构建 |

## 3. 过程中的小修正记录
1. `pipeline.py` 首跑 `df_compat` 时将 12 位 `rev` 传给 `ws_merge` 覆盖了基表的 40 位 `rev`，导致 78 行 WS 的 `row_key` 前缀不同（其余全部字段已逐字一致）；改为优先沿用 `base_table["rev"]` 后重跑 G2 实现 301/301 行 0 差异。
2. `verify.py g3` 首次在沙箱中因读不到 `/root/work/anyver` 产生锚点为 0 的空过；立即切换至真实边界记录环境重跑并确认实际 273 / 271 锚点全过。

## 4. 四阶段整体收官与后续建议
- **已完成（累计 0 模型调用、0 内核构建、未修改任何旧实验目录、未改正式主表）**：
  - 阶段一（`sacore1`）：消除 7 层跨轮导入与硬编码；`state_of_v2` 修正 15/203 条状态误判；`[前赋值]` 捕获 `M08` 并暴露 4 条旧假前提。
  - 阶段二（`sacore2`）：收敛 `req_extract`（702,490 函数/332,577 要求 0 差异）；`git show` 零解压跨版本接入；`ws_seed` 零调用补齐 `ioremap_cache` 6 行（58→64 行）；审计 132 条 WS 回退匹配全干净；上行 96,176+630 条供给盘点结论“不上大模型”。
  - 阶段三（`sacore3`）：去行号二级缓存 0 碰撞使两父版本命中率翻 2.5 倍（~22%→55.1%/56.9%，通过前提 15/16→76/78）；非破坏性四层排序将已知缺陷前排覆盖率从 17.6% 提至 70.6%；筛出 29 簇核心 `C1∩C2_非调试` 旁路定向提示。
  - 阶段四（`sacore4`）：`ws_merge` 分级开关（`none`/`lite`/`full`）与统一 `pipeline.py` 端到端收敛收官。
- **可选后续（均需用户拍板才动预算/构建/文档）**：
  1. 若要刷新正式主表为阶段四增强版（301 行，64 行挂载 + `state_of_v2` + 四层队列），或同步更新《静态分析器》文档；
  2. 若要实测 `[前赋值]` 对 `df` 30 条命中锚点的精度提升（约 ≤30 次 Kimi 调用，确认剔除 `A098`/`A101`/`A104`/`A176` 等假前提）；
  3. 若要对某个历史版本实际执行 `wfix` 轻量构建（复用主构建 `arm` + 新增 `i386_defconfig`）以在历史版本上激活 `WS` + `T2a`。
