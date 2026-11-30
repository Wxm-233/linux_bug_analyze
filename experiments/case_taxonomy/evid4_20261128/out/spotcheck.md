# G4 抽查（种子 20261128，每个引擎至少 1 行）

## 第 223 行 CTX `kernel/power/snapshot.c:71 set_memory_rw`
- sig：`set_memory_rw|loongarch|sleep|调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page`
- **依赖操作**（有，任务单 定位）：在 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page 的上下文里调用架构钩子
- **要求的状态**（有，类型预定义（上下文））：在调用点的上下文（原子/持锁）里调用它不会睡眠
- **各架构的处理**（有，任务单 差分对照（CTX 引擎：报告的架构有这个效果，其余架构的实现判为没有））：偏离：loongarch；正常：riscv, arm64, x86_64, arm, powerpc
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：arm64：包住（then）：hibernate_restore_protection_active。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致。依赖操作、偏离 loongarch 与任务单相同；守卫来自 arm64 的边界记录。

## 第 172 行 EC `arch/loongarch/include/asm/pgtable.h:608 pmd_mkinvalid`
- sig：`EC|PT|pmd_mkinvalid|保持→改变|pmd_dirty|组合 1|构建 loongarch`
- **依赖操作**（有，任务单 定位（EC 公共消费者））：公共代码在 fs/proc/task_mmu.c:1748 clear_soft_dirty_pmd；mm/debug_vm_pgtable.c:1331 debug_vm_pgtable；mm/madvise.c:429 madvise_cold_or_pageout_pte_range 等 5 处 使用这个接口处理后的页表项
- **要求的状态**（有，多数架构）：pmd_mkinvalid() 对 pmd_dirty() 的影响与多数架构一致（多数：保持，本构建：改变）
- **各架构的处理**（有，任务单 差分对照（EC 实现对照组））：偏离：loongarch；正常：arm_lpae, hexagon, i386, i386_pae, mips32, mips32xpa, mips64, ppc44x, ppc64le, ppc64le_hash, ppc8xx, riscv64, riscv64_thp, rv32_abi, x86_64
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：riscv：包住（then）：pmd_present(pmd)；riscv：提前返回：!pgtable_supports_soft_dirty()；riscv：提前返回：ret；riscv：包住（then）：!pageout && pmd_young(orig_pmd)；riscv：提前返回：!ptl；riscv：提前返回：is_huge_zero_pmd(orig_pmd) 等 13 条。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致。5 处公共消费者、偏离 loongarch 与任务单差分对照相同。

## 第 47 行 ORD `mm/swapfile.c:1518 swap_extend_table_try_free`
- sig：`SWAPFILE_CLUSTER`
- **依赖操作**（有，任务单 定位）：在 mm/swapfile.c:1525 swap_extend_table_try_free 使用这个由页大小派生的阶数或大小（引擎要求它不超过页缓存上限）
- **要求的状态**（有，接收方用法（页缓存上限））：在每种“架构 × 页大小”下都不超过页缓存上限 MAX_PAGECACHE_ORDER
- **各架构的处理**（有，任务单 差分对照（ORD 违例组合；正常取同架构的不违例组合））：偏离：arm64-64k, loongarch-64k, mips-64k；正常：arm64-16k, arm64-4k, loongarch-16k, loongarch-4k, mips-16k, mips-4k
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：边界处没有记到守卫。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致（第二次运行）。第一次运行有两处规则错误：路径保护被标成“缺”，判据要求标“部分”；依赖操作的措辞写成“页缓存大页的 order”，这一行是 SWAPFILE_CLUSTER。两处都已改正重跑。

## 第 109 行 P1 `mm/rmap.c:2627 try_to_migrate_one`
- sig：`pte_write|*pvmw.pte`
- **依赖操作**（有，任务单 定位）：在 mm/rmap.c:2627 try_to_migrate_one 调用 pte_write()，它只对 present 项有定义
- **要求的状态**（有，类型预定义（接口定义域））：调用 pte_write() 时该项是 present 项（pte_write 只对 present 项有定义）
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定的实现不同（riscv: arch/riscv/include/asm/pgtable.h:370；arm64: arch/arm64/include/asm/pgtable.h:156；x86_64: arch/x86/include/asm/pgtable.h:205；arm: arch/arm/include/asm/pgtable.h:173；powerpc: arch/powerpc/include/asm/book3s/64/pgtable.h:391）；没判断哪个架构出错
- **路径保护**（有，边界证据守卫 + p1xvprove）：守卫：riscv：包住（then）：folio_test_hugetlb(folio)；riscv：提前返回：!pvmw.pte。补证层没证出：证不出
- 核对：一致。守卫与边界证据相同；补证层对该任务的结论是“证不出”。

## 第 205 行 TLB `mm/highmem.c:707 __kmap_local_sched_in`
- sig：`T2|set_pte_at(&init_mm)`
- **依赖操作**（部分，任务单 定位）：改动发生在 mm/highmem.c:707 __kmap_local_sched_in；改动后的映射在哪里被使用没有追
- **要求的状态**（有，类型预定义（刷新））：改动后本函数或调用链（向上至多 8 层）调用了 TLB/缓存刷新钩子，使改动在需要刷新的架构上生效
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定同一实现（arm: arch/arm/include/asm/pgtable.h:203（声明））；5 个构建里看不出差异
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：arm：提前返回：IS_ENABLED(CONFIG_DEBUG_KMAP_LOCAL) && !(i & 0x01)；arm：提前返回：WARN_ON_ONCE(pte_none(pteval))。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致。只有 arm 一个构建、绑定的是声明，5 个构建看不出差异，与任务单相同。

## 第 209 行 WK `arch/arm/mm/init.c:419 free_initmem`
- sig：`WK|free_initmem|arm|free_initmem_default|conditional-effect|!machine_is_integrator()&&!machine_is_cintegrator()`
- **依赖操作**（部分，任务单 定位）：在 init/main.c:1569 kernel_init 调用覆盖实现；默认效果被谁依赖没有追
- **要求的状态**（有，多数架构（默认实现的效果））：arm 的覆盖实现在所有路径上都完成这项效果（它只在 `!machine_is_integrator()&&!machine_is_cintegrator()` 成立时才做）
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定的实现不同（riscv: arch/riscv/kernel/setup.c:376；arm64: arch/arm64/mm/init.c:389；x86_64: arch/x86/mm/init.c:973；arm: arch/arm/mm/init.c:413；powerpc: arch/powerpc/mm/mem.c:313）；没判断哪个架构出错
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：边界处没有记到守卫。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致（第二次运行）。路径保护第一次被标成“缺”，同上改为“部分”。

## 第 220 行 WT `kernel/rcu/tree.c:2621 rcu_do_batch`
- sig：`A|assign:tlimit|local_clock()+rrn`
- **依赖操作**（有，widthchain 窄构建（arm））：真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）；比较 `kernel/rcu/tree.c:2566` local_clock ( ) >= tlimit（传给 rcu_do_batch_check_time() 的形参 tlimit）；真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）
- **要求的状态**（有，类型预定义（位宽））：在 32 位架构上，这个值放得下目标类型，高位不被截掉
- **各架构的处理**（有，widthchain 两侧）：arm（32 位）：u64 → long，窄化；x86_64：u64 → long，不窄化
- **路径保护**（有，边界证据守卫 + widthchain）：守卫：powerpc：包住（then）：(in_serving_softirq() || rdp->rcu_cpu_kthread_status == RCU_；powerpc：提前返回：!rcu_segcblist_ready_cbs(&rdp->cblist)。可达性：可达（绝对纳秒时钟，开机约 2.1 秒 后超过 31 位）
- 核对：一致。使用链与 widthchain 相同。守卫只来自 powerpc，这是原始边界证据的局限（第十二次规划第 1 轮已记录），不是规则错误。

## 第 212 行 XA `arch/powerpc/mm/book3s64/pgtable.c:0 pudp_huge_get_and_clear_full`
- sig：`XA|B|pudp_huge_get_and_clear_full|powerpc`
- **依赖操作**（有，任务单 定位）：公共调用方在 mm/debug_vm_pgtable.c:389 pud_advanced_tests；mm/huge_memory.c:3013 zap_huge_pud 调用架构实现（实现里有断言）
- **要求的状态**（有，接收方用法（架构实现里的断言））：架构实现对非 present 项的假设（VM_BUG_ON(!p?d_present)）与公共调用方实际传入的项一致
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定的实现不同（riscv: include/linux/pgtable.h:836；x86_64: include/linux/pgtable.h:836；powerpc: arch/powerpc/include/asm/book3s/64/pgtable.h:1397（声明））；没判断哪个架构出错
- **路径保护**（部分，边界证据守卫 + 引擎规则）：守卫：riscv：提前返回：!；riscv：提前返回：!page；riscv：提前返回：!ptl；powerpc：提前返回：!has_transparent_pud_hugepage()。充分性只按引擎规则判（判为未受保护），没做路径或数值分析
- 核对：一致。守卫里有一条“提前返回：!”是边界记录原样截断的，原始数据就是这样，不是规则错误。

## 第 134 行 XV `mm/internal.h:460 folio_pte_batch_flags`
- sig：`dom|pte_mkyoung|*ptentp`
- **依赖操作**（有，任务单 定位）：在 mm/internal.h:460 folio_pte_batch_flags 调用 pte_mkyoung()，它只对 present 项有定义
- **要求的状态**（有，类型预定义（接口定义域））：调用 pte_mkyoung() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定的实现不同（riscv: arch/riscv/include/asm/pgtable.h:475；arm64: arch/arm64/include/asm/pgtable.h:303；x86_64: arch/x86/include/asm/pgtable.h:459；arm: arch/arm/include/asm/pgtable.h:244；powerpc: arch/powerpc/include/asm/book3s/64/pgtable.h:611）；没判断哪个架构出错
- **路径保护**（有，边界证据守卫 + p1xvprove）：守卫：riscv：包住（then）：any_young。补证层没证出：证不出
- 核对：一致。

## 第 81 行 P1 `mm/internal.h:432 folio_pte_batch_flags`
- sig：`pte_pfn|*ptentp`
- **依赖操作**（有，任务单 定位）：在 mm/internal.h:432 folio_pte_batch_flags 调用 pte_pfn()，它只对 present 项有定义
- **要求的状态**（有，类型预定义（接口定义域））：调用 pte_pfn() 时该项是 present 项（pte_pfn 只对 present 项有定义）
- **各架构的处理**（部分，任务单 差分对照）：各构建绑定的实现不同（arm64: arch/arm64/include/asm/pgtable.h:136；arm: arch/arm/include/asm/pgtable.h:158）；没判断哪个架构出错
- **路径保护**（有，边界证据守卫 + p1xvprove）：守卫：边界处没有记到守卫。补证层没证出：证不出
- 核对：一致。边界处没有守卫，补证层对该任务的结论是“证不出”。
