# 第十八次规划第 2 轮：旁路线索盲审与单信号对照（`sidecar_audit_20261204`）

日期：2026-12-04  
内核基准：`df2908090cda`（`/root/repos/linux`）  
输入主表与旁路产物：`experiments/case_taxonomy/condpol_20261204/out/`  
冻结判据：`criteria.md`（SHA256 `7f9d844bc9188447289885fcb51d88558e8fb7ecb3a88ef2aad3b95e64634ce4`，无修订）  
盲审者 A 冻结哈希：`out/reviewer_a.json`（SHA256 `11bd4fb418a0d11b91bd8c5642a012e8b2f0188924ba0f4ffd95e14178a99017`，严格先冻结再揭盲 `out/manifest_secret.json`）  
资源消耗：**0 次 Kimi 调用、0 次内核构建、0 份旧实验目录改动、0 个新确认缺陷编号**

---

## 一、核心结论（触及停线条件）

1. **最终决策（G2）**：**触及停线条件——停止扩 C1/C2，旁路新候选仅保留在 `new_candidates.json` 旁表，不升格进正式主表。**
2. **A 组（低扇出 `C1∩C2` 核心组，20 个独立语义族 = 全部 28 核心簇 / 45 处不同调用点）**：
   - `有独立静态证据`：**0 / 20（0.0%）**；`已被反证`：**20 / 20（100.0%）**（扩线门槛要求 `≥ 3 族且跨 ≥ 2 子系统`，未达标）。
   - 误报主因高度集中：
     - **调用方不变量/常量已保证**：**11 / 20（55%）**（`F01`/`F04`/`F05`/`F08`/`F15`/`F16`/`F18`/`F19`/`F20`/`F23`/`F25`）；
     - **架构私有内部状态/自检断言**：**5 / 20（25%）**（`F17`/`F21`/`F28`/`F30`/`F31`）；
     - **其他架构存在等价检查（宏/深层封装/形参改名导致未抽齐）**：**3 / 20（15%）**（`F11`/`F29`/`F32`）；
     - **架构内部常量传参死分支**：**1 / 20（5%）**（`F22` `vmemmap_free` 硬编码 `free_mapped=true`）。
3. **同额对照（预先匹配的 12 核心族 vs 12 单信号对照族）**：
   - 核心组（`C1∩C2`，12 族）：**0 / 12** `有独立静态证据`；
   - 单信号对照组（12 族 = `C1_only` 6 族 + `C2_nd_only` 6 族）：**2 / 12** `有独立静态证据`（`C1_only` 命中 `1/6`：`F27 ioremap_wt @ kernel/iomem.c:111 memremap`；`C2_nd_only` 命中 `1/6`：`F03 dmi_alloc @ drivers/firmware/dmi_scan.c`）；
   - 核心组相对单信号组的净增益为 **`-2` 族**（扩线门槛要求 `≥ +2` 族，未达标）。
4. **B 组（高扇出大簇 `A091:arch_local_irq_restore#0`，从 597 处完整表外调用按子系统分层抽 6 处）**：
   - `有独立静态证据`：**0 / 6**；`已被反证`：**6 / 6**（全部为成对 `local_irq_save/restore`、`spin_lock_irqsave/unlock_irqrestore` 或 `this_cpu_*` 宏展开；前提仅是 powerpc `CONFIG_PPC_IRQ_SOFT_MASK_DEBUG` 私有软中断掩码断言）。
5. **D 组（已过滤守卫误删抽查，从 52 条已过滤调用抽 6 处）**：
   - 正确过滤 **4 / 6**，**错对象误删 2 / 6（33.3%）**：
     - `G03`（`kernel/dma/direct.c:420 dma_direct_free`，`set_memory_encrypted#0` 要求 `PAGE_ALIGNED(addr)`）：因第 400 行 `dma_free_from_pool(..., PAGE_ALIGN(size))` 含 `PAGE_ALIGN` 字样被错对象滤掉（检查的是 `size` 而非 `lm_addr`，且并非对齐判定）；
     - `G06`（`kernel/sched/core.c:8452 sched_force_init_mm`，`switch_mm_irqs_off#1` 要求 `next != &init_mm`）：因第 8448 行 `if (mm != &init_mm)` 命中而滤掉，但该守卫检查的是槽 0 `mm`，而槽 1 实参传入的就是 `&init_mm`。
   - 这直接定位出 `recv_candidates.py` 中 `_caller_has_matching_guard` 缺少“实参槽变量绑定”的真实缺陷。
6. **双审关口声明**：因外部 Codex 服务端对内核缺陷分析内容触发安全拦截，本轮严格按 `criteria.md` 第三节规定保留全部逐项单审（审查者 A）记录与冻结哈希，**双审关口如实记为 `未验`**，不伪造双审结论。

---

## 二、结构性根因诊断：为什么 `C1∩C2` 反而不如单信号？

这次盲审揭盲后非常清晰地暴露了当前 `C1∩C2` 组合的两个结构性盲区：

1. **`C2_非调试硬断言`（只挑 `BUG_ON`/`WARN_ON`）天然偏向“内部不变量自检”，反而排除了真正的跨架构入口校验**：
   - 真正的静态线索 `F27`（`ioremap_wt` 在 `kernel/iomem.c:111 memremap`）：x86 在 `if (!phys_addr_valid(phys_addr))` 里做的是**提前返回 NULL**（并附 `WARN_ON_ONCE(1)`），所以没打上 `C2_非调试硬断言`，落在了 `C1_only`；
   - 而打上 `C2` 的 `WARN_ON`/`BUG_ON` 里，绝大多数（A 组 16/20 = 80%）都是“调用方不变量已保证”或“架构私有内部状态自检”。
2. **`C1_跨架构不对称`（仅基于函数定义表 `funcs.json.gz` 同名比对）既会漏掉宏实现，又会误报宏/深层封装的等价检查**：
   - 真正的静态线索 `F03`（`dmi_alloc` 在 `drivers/firmware/dmi_scan.c`）：x86 用 `extend_brk`（64 KiB 固定 brk + 超限 `BUG_ON`），而 `arm`/`arm64`/`riscv` 是用**宏** `#define dmi_alloc(l) kzalloc(l, GFP_KERNEL)` 实现的，`funcs.json.gz` 查不到其他架构同名函数，因此 `C1` 把它漏掉，使其落在了 `C2_nd_only`；
   - 反过来，`ioremap`（`F10`）、`arch_futex_atomic_op_inuser`（`F13`）、`virt_to_phys`（`F32`）、`bpf_jit_free`（`F11`/`F29`）在其他架构里通过 `generic_ioremap_prot`、`masked_user_access_begin`/`scoped_user_rw_access`、`CONFIG_DEBUG_VIRTUAL` 或改名形参实现了完全等价的检查，却被 `C1` 误判为“跨架构不对称”。

> 注：本轮按判据只做静态证据等级裁定，`F03`（`dmi_alloc`）与 `F27`（`ioremap_wt`）记为 `有独立静态证据` 的静态候选线索，**不新登记 `B-*` 确认缺陷编号**。

---

## 三、四道关口核验结果（`result.json`）

| 关口 | 状态 | 关键核验指标 |
| --- | --- | --- |
| **G0（完整性与盲化）** | **PASS** | 完整还原 28 低扇出核心簇（45 位置 → 20 独立族，预匹配 12）、A091 完整表外 597 处（分层抽 6）、C1_only 6 族、C2_nd_only 6 族、已过滤守卫 52 条（抽 6）；盲审包泄露项 `[]`（0 泄露） |
| **G1（审查覆盖与冻结）** | **PASS**（双审 `未验`） | 32 族 + 6 大簇位置 + 6 守卫位置 100% 逐项填写四问与源码证据；`reviewer_a.json` SHA256 在揭盲前冻结并复核一致；双审关如实标 `未验` |
| **G2（扩线门槛与停线）** | **PASS（触发停线）** | A 组 `0/20`（< 3 族/2 子系统）；同额 12 核心 vs 12 单信号 = `0 vs 2`（净增益 `-2` < `+2`）→ **停止扩 C1/C2，仅保留在旁表，不升格进主表** |
| **G3（纪律与零泄漏）** | **PASS** | `criteria.md` SHA 未变；6 份冻结旧参考文件 0 变动；0 泄露；`/root/repos/linux` 保持 `df2908090cda` 干净；0 Kimi 调用；0 构建；0 新确认编号 |

---

## 四、逐项揭盲审查明细

### 4.1 A 组：低扇出 `C1∩C2` 核心组（全部 20 独立语义族 = 28 核心簇 / 45 源码位置）

| 盲审号 | 接口名 | 子系统 | 调用点数 | 预匹配12 | Q1 | Q2 | Q3 | Q4 | 裁定 | 主因归类 | 源码依据简述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | `__set_fixmap` | mm | 2 | 否 | 是 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | powerpc 32-bit map_kernel_page:86 BUG_ON((pte_present(*pg)\|pte_hashpte(*pg)) && pgprot_val(prot)) 确实比 arm/arm64/riscv/x86 更严；但 mm/early_ioremap.c:165 仅选取 !prev_map[slot] 的空闲槽（early_iounmap 先清 PTE 再置 prev_map[slot]=NULL），且 early_iounmap:214 传 FIXMAP_PAGE_CLEAR==__pgprot(0) 使 && pgprot_val(prot) 恒假。 |
| F04 | `arch_prepare_bpf_trampoline` | kernel | 2 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 prepare_trampoline:2731 检查 BPF_TRAMP_F_INDIRECT 与其他标志位互斥属 BPF 通用语义；且两处公共调用均静态保证：bpf_struct_ops.c:644-652 仅置 BPF_TRAMP_F_INDIRECT 与可选 BPF_TRAMP_F_RET_FENTRY_RET，trampoline.c:718 先清掉除 SHARE_IPMODIFY/TAIL_CALL_CTX 外的全部位且从不置 F_INDIRECT。 |
| F05 | `huge_pte_alloc` | fs,mm | 5 | 否 | 是 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 huge_pte_alloc:262 对未对齐 addr 告警而 powerpc:50 与 riscv:70 主动向下掩码对齐；但 5 处调用（task_mmu.c:3050 ALIGN_DOWN、hugetlb.c:6012 address & huge_page_mask(h)、copy/move/change_protection 按 huge_page_size 步进 hugetlb VMA）均已保证 addr 按 sz 对齐。 |
| F08 | `vmemmap_free` | mm | 2 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 vmemmap_free:1858 检查 [start,end] 落在 [VMEMMAP_START,VMEMMAP_END] 为通用 vmemmap 范围不变量；mm/sparse-vmemmap.c:701/712 的 start/end 由有效 section 的 pfn_to_page(pfn) 构造，按定义必落入 vmemmap 区间。 |
| F11 | `bpf_jit_free` | kernel | 2 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | powerpc bpf_jit_free:504 的 WARN_ON_ONCE(!bpf_prog_kallsyms_verify_off(fp)) 在 x86 (:4218)、arm64 (:3384)、riscv (:242) 全部存在完全一致的检查；且 bpf_prog_free_deferred 在 kallsyms 注销后才释放。 |
| F15 | `vmemmap_populate` | mm | 1 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 vmemmap_populate:1845 断言单次调用不超过一个 section；唯一上游 __populate_section_memmap 仅由 mm/sparse.c:304（传 PAGES_PER_SECTION）与 section_activate (mm/sparse-vmemmap.c:686，单 section 内 nr_pages <= PAGES_PER_SECTION) 调用。 |
| F16 | `arch_cpuhp_cleanup_dead_cpu` | kernel | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | clear_tasks_mm_cpumask:1256 断言 !cpu_online(cpu) 在 arm 与 riscv 均被调用且属死 CPU 清理接口通用契约；kernel/cpu.c:371-373 已由 cpuhp_wait_for_sync_state(cpu, SYNC_STATE_DEAD, SYNC_STATE_DEAD) 保证 CPU 已下线。 |
| F17 | `switch_mm_irqs_off` | kernel | 3 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | prev->context.active 为 powerpc nohash 私有引用计数字段，仅在 powerpc 自身 switch_mmu_context 内部增减；公共调用点传入的均为当前 CPU 的 active_mm。 |
| F18 | `vmemmap_populate` | mm | 1 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 (:1843) 与 riscv (:1373) 均检查 [start,end] 落在 [VMEMMAP_START,VMEMMAP_END]，为 SPARSEMEM_VMEMMAP 通用不变量；mm/sparse-vmemmap.c:553-564 由有效 section PFN 经 pfn_to_page 构造。 |
| F19 | `destroy_context` | kernel | 2 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | mm->context.active 为 powerpc nohash 私有字段；kernel/fork.c:736 __mmdrop 在 cleanup_lazy_tlbs 之后且 mm_count 归零时调用，kernel/fork.c:1159 mm_init 失败回滚时 mm 从未激活过。 |
| F20 | `efi_create_mapping` | drivers | 1 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | arm64 create_pgd_mapping:1033 断言 mm != &init_mm；唯一调用点 drivers/firmware/efi/arm-runtime.c:69 硬编码传入全局对象 &efi_mm，编译期保证 != &init_mm。 |
| F21 | `module_finalize` | kernel | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | x86 arch/x86/kernel/module.c:255 先调用 its_init_mod(me) 加锁并置 its_mod = me，紧接着 :278 调用 its_fini_mod(me) 检查 its_mod == me，完全是 x86 函数内部自闭环，与公共调用方无关。 |
| F22 | `vmemmap_free` | mm | 2 | 否 | 否 | 否 | 已排除 | 是 | **已被反证** | 架构内部常量传参死分支 | arm64 arch/arm64/mm/mmu.c:1860 vmemmap_free 调用 unmap_hotplug_range(start, end, true, altmap)，第三参 free_mapped 硬编码为 true，故 unmap_hotplug_range:1647 的 WARN_ON(!free_mapped && altmap) 在该路径恒为假（死条件）。 |
| F23 | `arch_dup_task_struct` | kernel | 1 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | powerpc flush_all_to_thread:595 断言 tsk == current（arm64:356 fpsimd_save_and_flush_current_state 同样假定 src==current）；kernel/fork.c:2133 copy_process 唯一调用 dup_task_struct(current, node)，恒传 current。 |
| F25 | `arch_bpf_trampoline_size` | kernel | 2 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | 同 F04，命中同一 arm64 prepare_trampoline:2731 标志互斥告警；bpf_struct_ops.c:654 与 trampoline.c:762 均在调用前静态保证 flags 合法。 |
| F28 | `arch_static_call_transform` | kernel | 3 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | x86 __static_call_validate:149 检查 tramp+5 处的 tramp_ud 字节码签名，是校验 x86 自身汇编宏生成的 trampoline 代码段未被破坏的私有完整性断言，tramp 均来自 DEFINE_STATIC_CALL 宏。 |
| F29 | `bpf_jit_free` | kernel | 2 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | 同 F11（仅因参数名 fp vs prog 未并族）；arm64:3384、powerpc:504、x86:4218、riscv:242 全架构均有相同 WARN_ON_ONCE(!bpf_prog_kallsyms_verify_off(...))。 |
| F30 | `destroy_context` | kernel | 2 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | mm->context.iommu_group_mem_list 为 powerpc book3s64 CONFIG_SPAPR_TCE_IOMMU 私有链表，由 powerpc mm_iommu_get/put 持有 mm 引用保证销毁前清空，非跨架构契约差异。 |
| F31 | `pfn_pte` | include,mm | 10 | 是 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | x86 pfn_pte:734 防止误拼出 CET Shadow Stack 硬件位组合 (_PAGE_DIRTY && !_PAGE_RW)；arch/x86/include/asm/pgtable_types.h:205-235 的全部 PAGE_* 与 vm_get_page_prot 宏定义均不产生该位组合，10 处通用调用点均传入标准 pgprot。 |
| F32 | `virt_to_phys` | drivers,kernel,mm,net | 7 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | powerpc io.h:879 的 CONFIG_DEBUG_VIRTUAL 线性地址检查在 x86 (physaddr.c:28)、arm64 (physaddr.c:12)、arm (physaddr.c)、riscv (physaddr.c:14) 全架构均存在等价实现；且 7 处调用传入均为线性映射/页分配地址。 |

### 4.2 C 组（单信号对照一）：`C1_only` 6 族

| 盲审号 | 接口名 | 子系统 | 调用点数 | 预匹配12 | Q1 | Q2 | Q3 | Q4 | 裁定 | 主因归类 | 源码依据简述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F02 | `set_memory_rox` | include,kernel | 4 | 否 | 是 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | powerpc change_memory_attr:83 拒绝 vmalloc 大页映射返回 -EINVAL，而 x86/arm64/riscv 可拆分叶映射；但 4 处 BPF 调用均经 bpf_jit_alloc_exec -> execmem_alloc(EXECMEM_BPF) -> execmem_vmalloc(..., VM_FLUSH_RESET_PERMS)，powerpc execmem_arch_setup 未启用 EXECMEM_ROX_CACHE 且未传 VM_ALLOW_HUGE_VMAP，mm/vmalloc.c:4047 不会建大页映射。 |
| F06 | `arch_get_unmapped_area` | mm | 1 | 否 | 否 | 是 | 未排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | powerpc slice_get_unmapped_area:449 在 MAP_FIXED 下检查 addr 对齐返回 -EINVAL；而 generic/x86/arm 直接返回 addr，紧接着公共调用者 mm/mmap.c:874 (__get_unmapped_area) 统一执行 if (offset_in_page(addr)) return -EINVAL，跨架构行为等价（hugetlb 走 file->f_op->get_unmapped_area 而非本路径）。 |
| F10 | `ioremap` | drivers | 15 | 否 | 否 | 是 | 未排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | x86 __ioremap_caller:200 检查 !size \|\| last_addr < phys_addr 返回 NULL；经核对 arm (__arm_ioremap_caller:363)、arm64/riscv (经 generic_ioremap_prot mm/ioremap.c:28)、powerpc (ioremap_32.c:54/66 与 ioremap_64.c:28/32 均经 generic_ioremap_prot) 全架构均存在等价检查，仅因宏展开或深层封装未抽齐。 |
| F13 | `arch_futex_atomic_op_inuser` | kernel | 1 | 否 | 否 | 是 | 未排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | arm64/arm/riscv 显式调用 access_ok(uaddr, sizeof(u32))，而 powerpc (:36 masked_user_access_begin + EX_TABLE) 与 x86 (:51 scoped_user_rw_access(uaddr, Efault)) 采用等价的掩码/作用域用户态访问校验并在非法指针时同样返回 -EFAULT。 |
| F14 | `arch_hibernation_header_save` | kernel | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 其他架构存在等价检查（宏/深层封装） | arm64 (:112)、riscv (:96)、x86 (:99) 均执行完全相同的 max_size < sizeof(*hdr) -> -EOVERFLOW 检查；且唯一调用点 kernel/power/power.h:37 传入编译期常量 MAX_ARCH_HEADER_SIZE。 |
| F27 | `ioremap_wt` | kernel | 1 | 否 | 是 | 是 | 未排除 | 是 | **有独立静态证据** | — | x86 __ioremap_caller:203 显式检验 !phys_addr_valid(phys_addr) 并 WARN_ON_ONCE 后返回 NULL，arm64 __ioremap_prot:23 等价检验 last_addr & ~PHYS_MASK 返回 NULL；而 riscv 与 powerpc64 的 ioremap_wt 经 generic_ioremap_prot (mm/ioremap.c:15) / ioremap_64.c 直接进入 ioremap_page_range -> pfn_pte，缺乏物理地址位宽合法性检查。公共导出接口 kernel/iomem.c:111 memremap 仅检查是否与 System RAM 重叠（越界地址会落入 REGION_DISJOINT）而未校验 phys_addr_valid，301 行主表未覆盖。 |

### 4.3 C 组（单信号对照二）：`C2_non_debug_only` 6 族

| 盲审号 | 接口名 | 子系统 | 调用点数 | 预匹配12 | Q1 | Q2 | Q3 | Q4 | 裁定 | 主因归类 | 源码依据简述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F03 | `dmi_alloc` | drivers | 10 | 否 | 是 | 是 | 未排除 | 是 | **有独立静态证据** | — | x86 arch/x86/include/asm/dmi.h:13 用 extend_brk 实现 dmi_alloc，固定预留 64 KiB（setup.c:74 RESERVE_BRK(dmi_alloc, 65536)）并在超限时硬断言 BUG_ON((char *)(_brk_end + size) > __brk_limit)（setup.c:267）；而 arm/arm64/riscv 使用 kzalloc(l, GFP_KERNEL)、loongarch/mips 使用 memblock_alloc，失败返回 NULL 且无 64 KiB 硬上限。drivers/firmware/dmi_scan.c 10 处调用按可返回 NULL 编写（if (!s) return）且无总分配字节上限，301 行主表未覆盖。 |
| F07 | `__switch_to_vector` | kernel | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 架构私有内部状态/自检 | __switch_to_vector 是 riscv 私有 switch_to 宏内部辅助函数，检查 riscv 私有字段 prev->thread.riscv_v_flags 嵌套深度，非跨架构公共接口契约。 |
| F09 | `cpu_logical_map` | drivers | 4 | 否 | 否 | 否 | 已排除 | 是 | **已被反证** | 符号重名碰撞/错绑目标 | 前提来源 arch/arm64/kvm/hyp/nvhe/hyp-smp.c:21 是 KVM nVHE EL2 私有符号，与 drivers/irqchip/ 调用的内核宏 cpu_logical_map (smp_plat.h) 重名碰撞；且调用方传入的均是有效逻辑 CPU 号 (< NR_CPUS)。 |
| F12 | `arch_phys_wc_del` | lib | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | x86 MTRR handle 偏移是 arch_phys_wc_add/del 配对内部约定（其他架构返回 0 并为空实现）；lib/devres.c:319 仅释放 devm_arch_phys_wc_add:341 保存的 arch_phys_wc_add 非负返回值。 |
| F24 | `__ptrace_unlink` | include | 1 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | kernel/ptrace.c:138 为通用代码而非架构接口；且 include/linux/ptrace.h:98-99 在紧邻上一行直接以 if (unlikely(child->ptrace)) 守卫调用。 |
| F26 | `clear_pages` | kernel,mm | 2 | 否 | 否 | 是 | 已排除 | 是 | **已被反证** | 调用方不变量/常量已保证 | clear_pages 通用契约即要求页对齐地址（>= L1_CACHE_BYTES）；kernel/fork.c:352 传 vm_area->addr（vmalloc 页对齐），mm/page_alloc.c:1225 传 page_address(page)（页对齐）。 |

### 4.4 B 组：高扇出大簇 `A091:arch_local_irq_restore#0`（597 处完整表外调用按子系统分层抽 6 处）

| 盲审号 | 子系统 | 调用点 | Q1 | Q2 | Q3 | Q4 | 裁定 | 源码依据简述 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L01 | net | `net/ipv4/tcp_minisocks.c:889` (`tcp_check_req`) | 否 | 是 | 已排除 | 是 | **已被反证** | arch/powerpc/include/asm/hw_irq.h:150 仅在 CONFIG_PPC_IRQ_SOFT_MASK_DEBUG 下检查 powerpc 私有软中断掩码编码；TCP_INC_STATS 经每 CPU 统计宏配对调用 local_irq_save/restore。 |
| L02 | block | `block/bio.c:1845` (`__bio_complete_in_task`) | 否 | 是 | 已排除 | 是 | **已被反证** | block/bio.c:1841 local_irq_save(flags) 与 :1845 local_irq_restore(flags) 严格成对，flags 为不透明保存值；前提仅属 powerpc 内部软掩码调试断言。 |
| L03 | lib | `lib/irq_poll.c:39` (`irq_poll_sched`) | 否 | 是 | 已排除 | 是 | **已被反证** | lib/irq_poll.c:36 local_irq_save(flags) 与 :39 local_irq_restore(flags) 严格成对。 |
| L04 | mm | `mm/vmstat.c:720` (`dec_zone_page_state`) | 否 | 是 | 已排除 | 是 | **已被反证** | mm/vmstat.c:718 local_irq_save(flags) 与 :720 local_irq_restore(flags) 严格成对。 |
| L05 | fs | `fs/ext4/mballoc.c:6301` (`ext4_mb_new_blocks`) | 否 | 是 | 已排除 | 是 | **已被反证** | fs/ext4/mballoc.c:6301 this_cpu_read(discard_pa_seq) 宏展开内部严格成对调用 raw_local_irq_save/restore。 |
| L06 | kernel | `kernel/bpf/queue_stack_maps.c:156` (`__stack_map_get`) | 否 | 是 | 已排除 | 是 | **已被反证** | kernel/bpf/queue_stack_maps.c:134 raw_res_spin_lock_irqsave(&qs->lock, flags) 与 :156 raw_res_spin_unlock_irqrestore(&qs->lock, flags) 严格成对。 |

### 4.5 D 组：已过滤守卫误删抽查（52 条已过滤调用抽 6 处）

| 盲审号 | 接口名 | 调用点 | 过滤判定 | 问题类型 | 源码依据简述 |
| --- | --- | --- | --- | --- | --- |
| G01 | `pmdp_invalidate` | `fs/proc/task_mmu.c:1748` (`clear_soft_dirty_pmd`) | 正确过滤 | — | 第 1741 行 pmd = *pmdp，第 1746 行 if (pmd_present(pmd)) 直接守卫同一 PMD 对象，过滤正确。 |
| G02 | `pmdp_collapse_flush` | `mm/khugepaged.c:2196` (`retract_page_tables`) | 正确过滤 | — | 前置提前返回守卫 addr & ~HPAGE_PMD_MASK 检查的就是传入槽 1 的 addr，过滤正确。 |
| G03 | `set_memory_encrypted` | `kernel/dma/direct.c:420` (`dma_direct_free`) | **错对象误删** | 错对象匹配 (`wrong_object_guard`) | 误删：前提要求 PAGE_ALIGNED(addr)（实参为第 419 行 lm_addr = phys_to_virt(phys)），但过滤命中的守卫是第 400 行 dma_free_from_pool(dev, cpu_addr, PAGE_ALIGN(size))，仅因文本含 PAGE_ALIGN 字样匹配到了长度参数 size（错对象且非对齐判断）。 |
| G04 | `pmdp_invalidate` | `mm/huge_memory.c:2412` (`madvise_free_huge_pmd`) | 正确过滤 | — | 前置提前返回守卫 unlikely(!pmd_present(orig_pmd)) 检查同一 PMD 值，过滤正确。 |
| G05 | `pmdp_invalidate` | `mm/rmap.c:1164` (`page_vma_mkclean_one`) | 正确过滤 | — | 第 1157 行 if (!pmd_present(entry)) continue 直接守卫同一 PMD 值，过滤正确。 |
| G06 | `switch_mm_irqs_off` | `kernel/sched/core.c:8452` (`sched_force_init_mm`) | **错对象误删** | 错对象匹配 (`wrong_object_guard`) | 误删：前提要求槽 1 next != &init_mm，但第 8452 行实参槽 1 直接传入的就是 &init_mm，而命中的第 8448 行守卫 if (mm != &init_mm) 检查的是槽 0 prev (mm)，典型错对象匹配。 |

---

## 五、复现命令与产物清单

```bash
# 1. 生成盲审包与保密揭盲表（G0）
python3 experiments/case_taxonomy/sidecar_audit_20261204/build_packets.py

# 2. 校验冻结的审查者 A 盲审结果哈希并揭盲计分（G1/G2/G3）
python3 experiments/case_taxonomy/sidecar_audit_20261204/score_audit.py
```

- `criteria.md` / `criteria_sha256.txt`：审查前冻结判据与哈希；
- `frozen_refs_sha256.json`：6 份只读旧参考文件哈希基线；
- `build_packets.py` / `score_audit.py` / `code_sha256.txt`：本轮脚本与代码哈希；
- `out/blind_packets.json`：脱敏盲审包（0 泄露）；
- `out/reviewer_a.json` / `out/reviewer_a_sha256.txt`：揭盲前冻结的逐项盲审判定；
- `out/manifest_secret.json` / `out/unblinded_report.json`：揭盲映射与完整逐项揭盲报告；
- `result.json` / `stats.json`：G0～G3 关口与汇总统计。
