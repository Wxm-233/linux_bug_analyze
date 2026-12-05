# pareval_ws_20261204 冻结判据（第十八次规划第 3 轮：用真实 WS 输入做父版本成对评测）

制定日期：2026-12-04（在执行任何新增父版本构建、基础扫描或 WS 扫描之前冻结）

## 一、本轮目标与预算约束

对照 `plan18_20261204/astra_plan.md` 第 3 轮要求，在两个不同根因族的真实历史修复父版本上，生成**同版本真实的 `arm` 与 `i386` WS 截断扫描产物**（`arm/tasks.json.gz`、`i386/tasks.json.gz`），配合 `anyverec3` 整版基础扫描与 `static_analyzer` 统一流水线，执行 2×2 受控消融（`WS=none/lite × 来源二=off/cached`）与程序角色基线对照，测量相同审查名额（前 35、前 99）下的跨版本真实严格命中与组件归因。

- **预算约束**：
  - Kimi / 外部主线模型调用：**0 次**（仅复用 `condpol_20261204` / `preassign_20261204` 已冻结的共享缓存池）；
  - 内核构建上限：**≤ 12 个**（每个新增父版本至多 5 个基础构建 + 1 个同版本 `i386_defconfig` 构建；已有匹配产物优先复用；**一次处理一个版本**，验签并留存小型产物后立即清理 6 棵构建树与 `pristine` 源码副本，保持 WSL 剩余空间安全）；
  - 旧实验目录（含 `anyverec3_20261202/`、`wfix_20261129/`、`condpol_20261204/`、`sidecar_audit_20261204/`、`preassign_20261204/` 等）：**绝对只读，0 改动**；
  - `/root/repos/linux`：保持 `df2908090cda` 干净工作树；
  - 本轮第 2 轮已停线（不扩 C1/C2），旁表不计入主表召回。

## 二、冻结样本清单与固定替补顺序（写死于任何构建与扫描之前）

1. **既有回归对照父版本（2 个，只作对照，不计入新增召回分母，沿用已有 `anyverec3_20261202` 基础表）**：
   - `6617da8fb565`（修复 `4aaf269c768d`，`mm: introduce arch_has_hw_nonleaf_pmd_young()`）：校验已有 3 行原口径命中（2 严 1 宽）零丢失，并报告 `WS=none` 下来源二关 / 缓存 / 程序角色基线对照；
   - `5c7388bcd59d`（修复 `96a9c287e25d`，`mm/migrate: fix wrongly apply write bit after mkdirty on sparc64`）：校验已有 5 行原口径命中（5 严）零丢失，并报告 `WS=none` 下来源二关 / 缓存 / 程序角色基线对照。

2. **新增父版本 A（留出组 `heldout` — 未用来调本轮方法的非 `ioremap` 32 位位宽修复族）**：
   - **主选父版本**：`cd4a3ced4d1c`（2026-01-19，v6.19-rc6）
   - **对应上游真实修复**：`8d76a7d89c12`（`irqchip/gic-v3-its: Avoid truncating memory addresses`）
   - **修复文件与函数**：`drivers/irqchip/irq-gic-v3-its.c`，函数 `its_build_mapd_cmd`、`its_build_vmapp_cmd`、`its_setup_baser`
   - **缺陷本质与必要配置**：32 位 `arm` 开 `CONFIG_ARM_LPAE=y`（`phys_addr_t` 为 64 位，`unsigned long` 为 32 位）且编入 `CONFIG_ARM_GIC_V3_ITS=y`（`arm widearm2` 默认编入）；`virt_to_phys()` 返回 64 位物理地址，被截断存入 32 位 `unsigned long`（`itt_addr`、`vpt_addr`、`vconf_addr` 等），与 `ioremap` 族完全无关，且在 `df2908090cda` 之前 8 个月已修、从未用于调优本流水线任何组件。
   - **严格命中定义**：在 `drivers/irqchip/irq-gic-v3-its.c` 的上述任一修复函数内报出，且操作/性质明确指向 64 位物理地址（`virt_to_phys` / `phys_addr_t`）向 32 位 `unsigned long` 的位宽截断。
   - **固定替补顺序**（仅当主选因构建/工具链不可恢复失败时启用）：`05144ab7b7ea`（修复 `000f6d588a8f` `of: address: Report error on resource bounds overflow`）→ `8f5ae30d69d7`（修复 `04ff48239f46` `copy_sighand` 32 位 `clone_flags` 截断）。

3. **新增父版本 B（校准组 `cal` — 已知 32 位位宽修复 + 已知 P1/XV 真实修复双校准）**：
   - **主选父版本**：`97156a6c355c`（2026-10-31，v7.4-rc2/rc3 周期，独立于 `df2908090cda`）
   - **对应真实修复目标（均具备可核实的上游修复提交；仅有静态登记而无上游修复提交的 `B-2026-11-28-3`/`B-2026-11-20-2` 只作工程附注观测，不计入召回分母）**：
     - **校准目标 B1（32 位位宽截断族，`WS-down`）**：`B-2026-11-28-2`（上游 `kexec-7.5` 已合入修复 `1d33d7e3c786`，`kexec: use phys_addr_t in generic crash_free_reserved_phys_range()`），修复位置：`kernel/crash_core.c:__crash_shrink_memory` 调用 `include/linux/kexec.h:crash_free_reserved_phys_range`；必要配置：`arm widearm2`（`CONFIG_ARM_LPAE=y`, `CONFIG_KEXEC=y`）；严格命中须位置与 `crash_free_reserved_phys_range` 实参 64→32 位截断性质一致；
     - **校准目标 B2（资源状态失配族，`P1/XV`）**：上游主线修复 `f3c493d2f42b`（`mm/rmap: handle device-exclusive entries in folio_referenced_one()`），修复位置：`mm/rmap.c:folio_referenced_one`；必要配置：`arm64 widemte2`（`CONFIG_LRU_GEN=y`）；严格命中须位置与非在位页表项调用 `ptep_test_and_clear_young` / `clear_flush_young` / `lru_gen_look_around` 的在位前提性质一致。
   - **固定替补顺序**（仅当主选因构建/工具链不可恢复失败时启用）：`edd3cb05c00a`（修复 `bbc46b23af5b` `arch: copy_thread: pass clone_flags as u64`）。

## 三、真实 WS 扫描与同版 2×2 消融设计

1. **保证真的扫到了（严禁空表/旧版替身）**：
   - 对每个新增父版本 `<rev12>`：
     1. 通过只读导入 `anyverec3`（将所有输出重定向到 `/root/work/pareval_ws/<rev12>/` 与本轮 `out/<rev12>/`，绝不写回 `anyverec3_20261202/`）运行 5 个主构建（`riscv wide2`、`x86_64 wide2`、`arm64 widemte2`、`arm widearm2`、`powerpc wide2`）与 EC 归档，跑完完整基础链直至 `final`（`table.json`、`cards/`）；
     2. **在清理构建树之前**，在同一版本源码上独立构建 `ARCH=i386 LLVM=1 i386_defconfig`（生成 `compile_commands.json` 与 `.o.cmd`）；
     3. 复用该版本匹配的 `arm widearm2`（窄端）+ 4 个 64 位宽构建，以及同版本 `i386_defconfig`（窄端）+ `x86_64 wide2`（宽端），调用冻结的 `wfix` 规则分别执行整版 `arm` 与 `i386` WS 扫描，生成同版本真实 `ws/arm/tasks.json.gz` 与 `ws/i386/tasks.json.gz`；
     4. 同步落盘 `ws/provenance.json`：记录源码精确 `rev`、`.config` SHA256 与关键选项（`ARM_LPAE`、`PHYS_ADDR_T_64BIT`、`KEXEC`、`ARM_GIC_V3_ITS`、`ACPI`、`PCI`）、`compile_commands.json` SHA256 与编译单元数、`tasks.json.gz` SHA256、总任务数、窄端/宽端实测与推断分布、候选任务数。缺构建、错版本或单元数为 0 一律判为 `不可评`。
2. **同版 6 组受控消融（`static_analyzer.pipeline` + 程序角色基线）**：
   - 固定同一份基础 `table.json` 与同版真实 `ws/{arm,i386}/tasks.json.gz`，使用 `polarity_mode="v2"`、`ws_seed=True`、`filter_nommu=True`、`include_pre_assign=True`、`state_mode="v2"`、`cache_only=True`（0 次 Kimi 调用），跑满 6 组组合：
     1. `W0_S0`：`WS=none`、`S2=off`（屏蔽来源二，固定基线排序 `rank_table_baseline_no_recv`）
     2. `W0_Sk`：`WS=none`、`S2=cached`（冻结 Kimi 缓存，含去行号二级缓存，四层排序）
     3. `W0_Sp`：`WS=none`、`S2=program`（在**相同可评锚点**上用 `recvrole5.program_answer5` 替换缓存角色，四层排序）
     4. `W1_S0`：`WS=lite`（真实 `arm`+`i386`）、`S2=off`（固定基线排序）
     5. `W1_Sk`：`WS=lite`、`S2=cached`（四层排序）
     6. `W1_Sp`：`WS=lite`、`S2=program`（四层排序）
   - 同步重算两新增版本的缓存命中分母（精确命中、去行号二级命中、因代码体变动未命中、获准前提数）与未知率。
   - **归因拆解**：
     - WS 增量：`W1_S0` vs `W0_S0`（及 `W1_Sk` vs `W0_Sk`）；
     - 来源二整步增量：`W1_Sk` vs `W1_S0`（及 `W0_Sk` vs `W0_S0`）；
     - Kimi 自身相对程序角色增量：`W1_Sk` vs `W1_Sp`（及 `W0_Sk` vs `W0_Sp`）。

## 四、硬关口与停线口径

- **G0（前置自检与只读隔离）**：`wfix` 自测夹具全过；确认本轮封装脚本只读导入旧模块、输出全部隔离在本轮目录与 `/root/work/pareval_ws/`。
- **G1（两新增版本真实基础扫描与真实 WS 扫描完备）**：两新增版本（或固定替补）全部完成 5 主构建基础链 + 同版本 `i386_defconfig` 构建 + 真实 `arm`/`i386` WS 扫描，`provenance.json` 完整且校验通过，构建树按规清理并记录 WSL 剩余空间。
- **G2（对照回归零退化 + 6 组消融产出完整）**：
  - `6617da8fb565`（3 行）与 `5c7388bcd59d`（5 行）共 8 行既有原口径命中全部保留（丢失 = 0）；
  - 两新增版本 6 组消融全部完成，输出前 35 / 前 99 严格修复族命中、首次正确排名、增删行、未知率、缓存分母与三类组件归因。
- **G3（跨版本净收益判定与停线口径）**：
  - 既有严格命中丢失 = **0**；
  - **泛化门槛**：在留出非 `ioremap` 修复族（`cd4a3ced4d1c` → `8d76a7d89c12` `irq-gic-v3-its`）上新增至少 **1 个严格、同操作同性质命中**，或在相同审查名额（前 35 或前 99）下相对基线净增至少 **1 个独立修复族**，并清晰指出贡献组件；
  - 若只在校准版成功、只有宽命中或缓存覆盖差异无法控制，则明确记为**不作跨版本泛化主张**（仅报告校准工程验证与失败断点）。
- **G4（纪律与零泄漏）**：冻结旧参考文件 0 变动、`criteria.md` SHA 未变、0 次 Kimi 调用、总新增构建数 ≤ 12、`/root/repos/linux` 保持 `df2908090cda` 干净。
