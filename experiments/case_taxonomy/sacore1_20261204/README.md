# sacore1_20261204 — 独立静态分析核心包收敛、`state_of_v2` 修正与 `[前赋值]` 捕获

- 日期：2026-12-04
- 准则文件：[criteria.md](criteria.md)（SHA256 `826c34b6f242406a386a2e87a3cd553cda8ef5562fba46c89adf4eb19a555368`，见 [criteria_sha256.txt](criteria_sha256.txt)）
- 代码校验和：[code_sha256.txt](code_sha256.txt)
- 统计摘要：模型调用 0；构建 0；新确认缺陷 0；新疑点 0

## 1. 目标与产出

将 `recvmain`（原 7 层跨轮只读导入 + 运行时替换：`recvmain → recvrole5 → ... → recvreq`）以及 `cls2` / `evid4` / `outfix` / `perbuild` / `pathall` 后处理链收敛进独立、参数化、无硬编码版本的 Python 包 [`static_analyzer/`](../../../static_analyzer/)，同时修正两个已知质量缺陷：

1. **新包模块**（均不修改任何旧轮次目录）：
   - [`static_analyzer/textutil.py`](../../../static_analyzer/textutil.py)：C 代码清洗、括号/实参/布尔拆解、多类型词别名提取 `aliases_of`、`parse_functions`、`SourceCache`、无 `.git` 依赖的 `grep_like_git`。
   - [`static_analyzer/recv_premise.py`](../../../static_analyzer/recv_premise.py)：显式 `VersionContext`（不再硬编码 `df2908090cda` 或全局 `VCtx`）、下行接收方解析、S1 筛查、`build_package`（支持 `include_pre_assign=False|True`）、`on_path`、`check5`、`ask` 缓存层与熔断、`state_of_v1` / `state_of_v2`、`extract_units` / `evaluate_units` / `build_premises` / `apply_to_table` / `g2_check`。
   - [`static_analyzer/postproc.py`](../../../static_analyzer/postproc.py)：参数化收敛 `cls2_map_table`、`evid4_enrich`、`outfix_apply`、`perbuild_apply`（含 `probe_sources` / `split_probe` / `read_ir`）、`pathall_apply`（`PathChecker`）及 `priority_rows`。
   - [`static_analyzer/prompt_role.txt`](../../../static_analyzer/prompt_role.txt)：与 `recvrole5_20261203/prompt.txt` 逐字节一致（SHA256 前缀 `67c202bb3f50`）。

## 2. 门禁结果（G0–G3 全部通过）

完整结果见 [result.json](result.json)。

| 门禁 | 内容 | 结果 | 关键指标 |
|---|---|---|---|
| **G0** | 纯静态单元夹具（0 调用、0 构建、不读内核树） | **通过** | **66 / 66**（`prompt_role` 逐字节一致 1 + `recvrole5` 21 + `recvmain` 16 + `state_of_v2` 17 + `[前赋值]` 5 + `postproc` 6） |
| **G1** | `df2908090cda` 离线缓存重放回归 + `state_of_v2` & `[前赋值]` 扫描（0 调用） | **通过** | 锚点 **343**、送模型 **268**（100% 命中旧缓存）、通过 **203**、挂上接收方性质 **58 行**；`table.json` **301/301 行完全一致**、`receiver_premises.json` **343/343 完全一致**、`cards/` **0 差异**；G2 只追加检查通过 |
| **G2** | `df2908090cda` 后处理端到端回归（`wsmain` → `outfix` → `perbuild` → `pathall`，0 构建） | **通过** | **301/301 行 0 exact_diffs、0 why_only_diffs**；`priority_rows` **35/35 完全一致** |
| **G3** | 纪律与环境检查 | **通过** | 15 个冻结旧脚本 SHA256 **0 变动**；密钥扫描 **0 泄露**；`/root/repos/linux` 保持 `df2908090cda` 干净工作树；模型调用 0；构建 0 |

## 3. `state_of_v2` 修正结果（`df2908090cda` 203 条通过前提）

旧 `state_of()` 复用 `recvreq.SHAPE2PRED`，因用 `[<>]=?` 匹配范围而把移位符 `<<` / `>>` 误判为 `范围内`，且漏掉位掩码对齐与误把通用 `MASK` 当对齐。`state_of_v2` 在 203 条通过前提上共改判 **15 条**（完整清单见 [out/state_v2_diff.json](out/state_v2_diff.json)），经逐条核查 **15/15 均属真实修正、0 回退**：

- 分布变化：`对齐` 15 → **24**，`范围内` 43 → **40**，`其他` 46 → **41**，`谓词为真` 96 → **95**，`非空` 3 → **3**。
- 移位误判 `范围内` 修正（3 条）：
  - `A020`（`(addr - (pgoff << PAGE_SHIFT)) & (SHMLBA - 1)`）：`范围内` → `对齐`
  - `A036` / `A038`（`((addr >> PGDIR/P4D_SHIFT) ^ ((u64)p*p >> 3)) % PTRS_PER_*`）：`范围内` → `其他`
- 位掩码对齐漏判修正（10 条）：`A049`/`A050`/`A051`（`& 0x3`）、`A065`（`& (sz - 1)`）、`A095`（`& (L1_CACHE_BYTES - 1)`）、`A115`（`& 0x03`）、`A116`（`(addr & 0x3f) == 60`，不再被无关 `cpu_has_feature` 抢占为谓词）、`A134`/`A135`（`& (page_size - 1)`）、`A205`（`& (attr->bp_len - 1)`）→ 均判为 `对齐`。
- 非对齐掩码误判修正（2 条）：`A091`（`(pfn << PAGE_SHIFT) & ~PTE_RPN_MASK` 高位越界检查）、`A172`（`riscv_v_flags & RISCV_V_CTX_DEPTH_MASK` 标志位）→ `对齐` → `其他`；同时 6 条 `address & ~HPAGE_PMD_MASK` 正确保留为 `对齐`。

## 4. `[前赋值]` 捕获扫描结果（0 调用离线诊断）

开启 `include_pre_assign=True` 时，若条件前的函数体内存在对受检形参或其成员的普通赋值，提取最后一条作为 `[前赋值]` 语句（关闭时与旧包逐字节一致，不破旧缓存）。扫描结果见 [out/pre_assign_scan.json](out/pre_assign_scan.json)：

- `recvrole5` 基准集 `df` 样本中，准确捕获 **`M08`**（`arch/x86/coco/sev/core.c:1561`：`mdesc->vmpck = get_vmpck(...)`），补齐此前导致模型误判 `M08` 的缺失前文。
- `df2908090cda` 全部 343 个锚点中命中 **30 个** `[前赋值]`；对照 `recvmain_20261203` 旧结果，仅这批样本中就立即暴露出至少 **4 条此前因缺少前文而被误判为 `已核对前提` 的假前提**：
  - `A098`（`module->arch.tramp = do_plt_call(...)` → `if (!module->arch.tramp)`）
  - `A101`（`mod->arch.tramp = stub_for_addr(...)` → `if (!mod->arch.tramp)`）
  - `A104`（`me->arch.got_section = i;` → `if (!me->arch.got_section)`）
  - `A176`（`*hart = (unsigned long)of_get_cpu_hwid(node, 0);` → `if (*hart == ~0UL)`，出参而非入参前提）

## 5. 局限性与后续（进入阶段二）

- 本轮严格保持 0 模型调用、0 内核构建，因此 `[前赋值]` 开启后的模型重判精度收益将在阶段二并入 `anyverec3` 时按需实测（默认仅对新增缓存键触发调用，或按显式参数开关控制）。
- 阶段一尚未把 `static_analyzer.recv_premise` 接入 `anyverec3` 任意版本入口，也尚未处理 32 位 WS 退路匹配与声明型接收方覆盖（如 `ioremap_cache`）以及上行方向（架构返回/出参 → 公共层接收方）供给盘点——这些属于阶段二范围。
