# sacore3_20261204 — 去行号二级缓存索引、来源二参与排序分层与新候选探索

- 日期：2026-12-04
- 准则文件：[criteria.md](criteria.md)（SHA256 `650575a0cce61f4e64c2c5d9a3925f9cc178ea9bf64b504277460696a924dc12`，见 [criteria_sha256.txt](criteria_sha256.txt)）
- 代码校验和：[code_sha256.txt](code_sha256.txt)
- 统计摘要：模型调用 0；构建 0；新确认缺陷 0；新疑点 0

## 1. 新增与更新模块

1. [`static_analyzer/recv_premise.py`](../../../static_analyzer/recv_premise.py) 与 [`static_analyzer/anyver_recv.py`](../../../static_analyzer/anyver_recv.py)：新增 `normalize_package_text`、`norm_cache_key`、`build_norm_index`（带冲突拒收）及 `norm_cache_dirs` 两级查缓存（先精确、后去行号）。
2. [`static_analyzer/ranker.py`](../../../static_analyzer/ranker.py)：非破坏性四层审查队列排序器（`T1` 原 35 行核心优先清单不变、`T2a` WS 同实参槽强接收方前提、`T2b` 非 WS 叠加接收方前提、`T3` 其余候选），绝不否决告警、不改 `path.outcome` 或 `n_need`。
3. [`static_analyzer/recv_candidates.py`](../../../static_analyzer/recv_candidates.py)：零调用旁路新候选生成器，基于已核对接收方前提与边界记录提取 **C1（跨架构前提不对称）** 与 **C2（接收方硬断言缺守卫）** 聚簇，自动剔除测试文件、已有守卫调用与现主表重叠项。

## 2. 门禁结果（G0、G2、G3、G4 通过；G1 实测未达预设 65% 线，原因已核清）

完整结果见 [result.json](result.json)。

| 门禁 | 内容 | 结果 | 关键指标 |
|---|---|---|---|
| **G0** | 新增纯夹具 + 阶段一/二回归 | **通过** | **10 / 10**（含阶段一 66/66 与阶段二 10/10，只读不改旧 `result.json`） |
| **G1** | 去行号二级缓存与三版本命中率 | **未过 65% 线** | 零碰撞（267 键、0 碰撞）；`df` 兼容 301 行 0 差异；两父版本命中率由 ~22% 升至 **55.14%**（118/214）和 **56.87%**（120/211），已核对前提由 15/16 升至 **76/78**（约 5 倍） |
| **G2** | 四层排序与已知缺陷检验 | **通过** | 原 35 行 `priority_rows` 与全部已有字段 0 改动；17 条已知缺陷行前排覆盖率从 `3/17 = 17.6%`（仅 T1）跃升至 **`12/17 = 70.6%`**（T1 ∪ T2，前 99 行） |
| **G3** | C1/C2 新候选探索（三版本） | **通过** | `df` 产出 **205 簇**（滤掉 52 处已守卫调用），核心交叉集 **`C1 ∩ C2_非调试` 仅 29 簇**；两父版本未命中历史修复函数（原因与 `pareval` 一致） |
| **G4** | 纪律与环境检查 | **通过** | 13 个冻结旧脚本 **0 变动**；0 密钥泄露；`/root/repos/linux` 保持 `df` 干净；0 调用；0 构建 |

## 3. 核心实测发现与诚实诊断

### 3.1 G1 为什么是 55.1% / 56.9% 而非预设的 65%？
按纪律不修改冻结判据、也不为了凑数放宽语义匹配。对 `6617da8fb565` 剩余 96 条未命中逐条核查：
- **44 条**：函数或条件在 v6.10 与 v7.3 之间本身不同（新增/改动条件）；
- **52 条**：虽与 `df` 共享相同的 `(文件, 函数名, 参数, 条件)`，但**函数体内的后续使用语句确实发生过真实代码修改**（例如 `ioremap_page_range` 改为 `vmap_page_range`、`pte_alloc_map` 改为 `pte_alloc_huge`、新增 `WARN_ON_ONCE` 等）。
- 因此，**严格只去行号的二级缓存拒绝复用这 52 条是完全正确的安全行为**；跨约 1.5 年大版本跨度（v6.10 → v7.3）的真实无损复用上限就是 **55%–57%**（已把命中率提高 2.5 倍、把有效接收方前提从 15/16 提升至 76/78）。

### 3.2 四层排序（`ranker.py`）的收益与边界
- 在 `df` 上：`T1` 35 行（原 `P1/XV` 优先清单原样保留）+ `T2a` 54 行（WS 同槽强前提截断）+ `T2b` 10 行（EC `pmd_mkinvalid` 等叠加前提）+ `T3` 202 行。
- 17 条已知缺陷行中，原 `T1` 只覆盖 3 条（140、152、164，占 17.6%）；加入 `T2` 后一次补入 **9 条真缺陷行**（`acpi_os_ioremap` 第 37 位、`BERT` 第 39 位、`EINJ` 第 40/41 位、`ERST` 第 44/81 位、`xhci-dbc` 第 69 位、`arm LPAE pmd_mkinvalid` 第 93/94 位），前排覆盖率达到 **12/17（70.6%）**。
- 在 `6617`、`5c7388` 上：`T2` 目前为 0 行，原因很清楚——`anyverec3` 尚未并入 `WS`（属于阶段四），且 `6617` 对应的 Xen PV 能力与 `5c7388` 对应的 sparc64 `pte_mkdirty` 本就不在 5 个主构建的下行显式检查里。

### 3.3 C1 / C2 新候选探索（`recv_candidates.py`）的定位与信噪比
- `df` 203 条已核对前提经守卫过滤（滤除 52 处已守卫调用）与测试文件排除后产出 205 簇，其中最紧凑的高价值交集 **`C1（跨架构不对称）∩ C2（非调试硬断言）` 仅 29 簇**，包含多条高质量跨架构隐式契约：
  - `x86` `pfn_pte#1`：`WARN_ON_ONCE((pgprot_val(pgprot) & (_PAGE_DIRTY | _PAGE_RW)) == _PAGE_DIRTY)`（10 处无守卫公共调用，powerpc/riscv 无此断言）；
  - `arm64` `huge_pte_alloc#2/#3`：`WARN_ON(addr & (sz - 1))`（5 处无守卫公共调用，powerpc/riscv 无此断言）；
  - `arm64` `vmemmap_free`：`WARN_ON(!free_mapped && altmap)` 与范围断言（2 处调用）；
  - `arm64` `arch_bpf_trampoline_size` / `arch_prepare_bpf_trampoline`：`BPF_TRAMP_F_INDIRECT` 标志组合断言（2 处调用）。
- **诚实局限**：高扇出成对原语（如 `powerpc` `arch_local_irq_restore#0`，597 处调用，实参来自 `arch_local_irq_save()`）本身不含违例证明，仅适合作为**人工审查/模糊测试定向提示（sidecar hints）**，尚不能直接作为独立低误报引擎并入正式主表。

## 4. 过程中的代码修正记录
1. `recv_candidates.py` 首跑发现 `skipped_guarded_calls = 0`，排查是 `bres` 的 `guards` 字段在记录顶层 `r["guards"]` 而非资源项 `res["guards"]`；合并读取后重跑滤除 52 处已守卫调用与 9 个冗余簇。
2. `sacore3/verify.py g0` 首跑通过子进程调用旧 `sacore2/verify.py g0`，意外把新增统计键写进了 `sacore2/result.json`（被 G4 立即抓出）；已恢复 `sacore2/result.json` 回原 SHA 并把 `sacore3/verify.py g0` 改为只读加载旧回归、不写旧目录，重跑 G0 与 G4 全过。

## 5. 下一步（进入阶段四）
将 `WS`（32 位截断扫描）按分级开关 `--ws={none|lite|full}` 并入任意版本入口（`lite` 复用主构建 `arm` LPAE 并补轻量 `i386_defconfig` 不开 PAE），让历史任意版本也能跑出 WS 行并激活 `T2a` 排序与来源二挂载。
