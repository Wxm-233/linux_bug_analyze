# sacore2_20261204 — 来源二并入任意版本入口、WS 覆盖修补与上行供给盘点

- 日期：2026-12-04
- 准则文件：[criteria.md](criteria.md)（SHA256 `23abdcd0d9226b2a4b683505e621374f86708634aa24a15c0eb6c5b0d0e9fe98`，见 [criteria_sha256.txt](criteria_sha256.txt)）
- 代码校验和：[code_sha256.txt](code_sha256.txt)
- 统计摘要：模型调用 0；构建 0；新确认缺陷 0；新疑点 0

## 1. 新增与收敛模块（均不修改旧轮次目录）

1. [`static_analyzer/req_extract.py`](../../../static_analyzer/req_extract.py)：收敛 `recvreq_20261129/recvreq.py`，支持对任意内核源码目录确定性提取 `funcs` 和 `reqs`，不再依赖跨轮导入。
2. [`static_analyzer/textutil.py`](../../../static_analyzer/textutil.py)：为 `SourceCache` 增加可选 `git_rev` 参数，可直接经 `git show <rev>:<rel>` 读取历史父版本源码，无需解压 1.5 GB 临时源码树。
3. [`static_analyzer/recv_premise.py`](../../../static_analyzer/recv_premise.py)：增加 `ws_seed_rows`（用 WS 表证据补充主构建未编入的同架构接收方）、`filter_nommu`（排除 MMU 构建中的 `nommu.c` 定义）、`extra_cache_dirs`（跨版本只读共享缓存池）与 `mode="off"|"cached"|"live"`（`cached` 模式绝不发网络请求，未命中显式记为 `缓存未命中`）。
4. [`static_analyzer/anyver_recv.py`](../../../static_analyzer/anyver_recv.py) 与 [`anyver_entry.sh`](anyver_entry.sh)：任意版本统一入口，包装 `anyverec3_20261202/batch.sh` 后自动执行来源二接收方前提挂载，并强制通过 G2 只追加检查。
5. [`static_analyzer/upstream_scan.py`](../../../static_analyzer/upstream_scan.py)：WS 回退匹配全量审计工具 + 上行方向（架构返回/出参 → 公共层）零调用供给盘点工具。

## 2. 门禁结果（G0–G4 全部通过）

完整数据见 [result.json](result.json)。

| 门禁 | 内容 | 结果 | 关键指标 |
|---|---|---|---|
| **G0** | 新增纯夹具 + 阶段一 66 项回归 | **通过** | **10 / 10**（含阶段一 G0 **66 / 66**） |
| **G1** | `req_extract` 全树回归（`df2908090cda`） | **通过** | 54,064 文件 / 78.5 秒；**702,490 函数、332,577 条要求与 `recvrole1` 0 差异** |
| **G2** | 三版本共享缓存接入（`df`、`6617`、`5c7388`） | **通过** | `df` 兼容模式 301 行 **0 差异**（58 行）；增强模式 **0 新调用**，挂载增至 **64 行（+6）**，`ioremap_cache` 6 行全挂上；两父版本 G2 全过 |
| **G3** | WS 全量审计 + 上行供给盘点 | **通过** | 产出 [out/ws_match_audit.json](out/ws_match_audit.json) 与 [out/upstream_supply.json](out/upstream_supply.json) |
| **G4** | 纪律与环境检查 | **通过** | 13 个冻结旧脚本 **0 变动**；**0 密钥泄露**；`/root/repos/linux` 保持 `df` 干净；0 调用；0 构建 |

## 3. 核心实测发现

### 3.1 WS 接收方匹配审计与 `ioremap_cache` 补全
- **旧版 132 条 `Q_WS` 回退匹配核查结论（全部干净）**：`q_ws_nommu_hits = 0`、`q_ws_multi_file_hits = 0`、`q_ws_same_arg_all = true`，全部落在 `ioremap`（123）、`ioremap_wc`（8）、`arch_phys_wc_add`（1），没有误绑到 `nommu.c` 或多文件冲突。
- **30 行未挂载 WS 行的逐因分解**：
  - **6 行**（225、226、227、232、233、299，均为 x86 `ioremap_cache`，涵盖 `B-2026-11-28-3` 全部 4 处已登记缺陷：BERT/EINJ/ERST/`acpi_os_ioremap`）：`arch/x86/mm/ioremap.c:435:ioremap_cache` 调用的正是已缓存的 `__ioremap_caller`，只是 5 个主构建未编译其调用方；开启 `ws_seed=True` 后 **0 新增模型调用直接全部补回**（主表挂载 58 → **64 行**）。
  - **10 行**：无同架构 `arch/` 函数定义（通用头文件/宏/外部）。
  - **6 行**：架构定义在 depth ≤ 1 内确实没有显式条件检查。
  - **6 行**：仅 `arch/arm/mm/nommu.c` 有显式检查（arm MMU 的 `ioremap`/`ioremap_wc` 走函数指针 `arch_ioremap_caller`）。
  - **2 行**：`ppc32` `ioremap#0`（架构定义只检查 `size` 槽 1，本行截断 `addr` 槽 0，如实不匹配）。

### 3.2 跨版本共享缓存命中率诊断（关键发现）
在两个历史父版本上直接复用 `df` 缓存（精确文本哈希 `sha256(model + prompt_sha + package_text)`）：
- `6617da8fb565`：273 锚点、214 待判、精确命中 **46**（**21.5%**）、未命中 **168**；
- `5c7388bcd59d`：271 锚点、211 待判、精确命中 **47**（**22.3%**）、未命中 **164**。

进一步比对发现，未命中项中分别有 **124 条**（`6617`）和 **122 条**（`5c7388`）与 `df` 里的函数/参数/条件完全一致，**仅仅因为文件上方增删了几行导致 `第 N 行：` 行号偏移而没命中哈希**！若在缓存层增加“去行号文本”的二级索引，两版本缓存命中率可直接从 **~22% 提升至 ~80%**（单版本补调次数从 ~165 次降至 ~43 次，节省约 **74%** API 开销）。

### 3.3 上行方向（架构返回/出参 → 公共层接收方）零调用供给盘点结论
全树共扫到 **96,176 条 `上行`**（返回 96,170 + 全局 6）与 **630 条 `下行+上行（出参）`**，去重后 47,355 个调用点（排除 `get_current`/`memcpy`/`readl` 等通用基础原语后剩 **13,470 点 / 1,229 个接口**）：
- **硬断言（`BUG_ON`/`WARN_ON`/`VM_BUG_ON`）**：非通用点位 728 处（159 个接口），其中绝大部分集中在**页表接口族**（`pmd_pte`、`ptep_get`、`pte_write`/`dirty`/`present`/`none`/`pfn` 等，46 个接口直接与现主表重叠，已由 `P1`/`XV`/`EC` 覆盖）、`preempt_count`（`in_interrupt()`，已由 `CTX` 覆盖）和 `ioremap` 判空；
- **出参方向**：630 条中仅 4 处硬断言（2 处 `div_u64_rem`、2 处 `debug_vm_pgtable` 自测）、1 处值域检查、2 处错误检查，供给极稀疏；
- **值域/对齐检查**：117 处（63 个接口），多为常规业务逻辑（如 `get_tb() > snooze_exit_time`、`memory_block_size_bytes()` 对齐校验）。
- **结论（不建议把上行方向塞进大模型来源二）**：上行显式检查里绝大部分是常规错误返回处理或已在现有页表/上下文引擎覆盖的接口，真正独立的非页表上行不变量极少且高度分散；不需要为此扩大模型调用，后续保持“来源二专注下行接收方”更划算。

## 4. 局限性与下一步（进入阶段三）
- 本轮按判据 0 模型调用，两个父版本尚未做 `live` 补调；且目前 `anyverec3` 不含 `WS` 行，因此父版本暂未出现 WS 挂载（阶段四将按需并入 WS）。
- 阶段三可顺带补上“去行号二级缓存键”（把跨版本命中率从 ~22% 提到 ~80%），并推进两项核心探索：
  1. 在不违反“模型不否决告警、不改 `path.outcome`、不给 `n_need` 加票”纪律下，评估来源二前提参与候选排序/分层的净收益；
  2. 探索基于来源二已核对前提生成**新候选**（如跨架构前提不对称、接收方硬断言缺失守卫）并在历史父版本上检验。
