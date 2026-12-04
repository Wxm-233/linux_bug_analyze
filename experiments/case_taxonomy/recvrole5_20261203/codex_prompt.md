# 静态分析结果的独立复核（学术研究，第二标注人）

你好。我们在做一项 Linux 内核静态分析研究：程序在内核函数里找到“一个判断语句用到了函数的某个形参”，想知道这个判断在代码里起什么作用。我们需要一位独立的审查者给下面 30 个样本（又是新的一批）打标签，作为评测的标准答案。样本都来自公开的内核源码（Linux 主线及其两个旧版本），不涉及任何漏洞利用。

**请只依据下面给的材料作答：不要读本地文件、不要运行命令、不要上网查源码。** 材料不够就标“不能裁定”。

每个样本给了：程序挑出的编号语句（“证据包”，签名、判断、出口、判断之后用到该形参的语句），以及该函数的源码（带行号）。请回答：

1. **value**：这个判断约束的是哪个值，从“候选值”里选一个名字。约定：判断约束的是该形参所指的对象或它的字段（如 `*p`、`p->x`）时，value 仍填这个形参；判断检查一次操作是否失败时，value 填传给那次操作的形参。如果判断真正约束的是另一个形参或局部量、和候选值无关，role 标“不能裁定”。
2. **role**（五选一，或“不能裁定”）：
   - 使用前提：这个值必须满足某个条件，后面的某次使用才正确，判断就是在使用前把不满足的情况挡掉（或用断言报错）。例如 `if (!p) return -EINVAL;` 之后 `p->x`。
   - 前一步失败处理：判断检查的是一次操作（分配、复制、映射、查找、调用钩子等）有没有失败，失败就退出；它说明那次操作可能失败，不是在要求这个值满足什么。例如 `if (get_user(len, optlen)) return -EFAULT;`。
   - 正常查询结果：函数本来就是查找 / 转换类，值不合适时返回“没有”（NULL、0、false）是正常的答案，不是错误。
   - 正常分派：按值选择不同的处理（解析命令行、按类型分支），匹配上就走某一支，不是在挡错误输入。
   - 证据不足 / 不能裁定：材料不够判断它起什么作用；或真正被约束的值不在候选值里。**这次只看判断的作用：证据包里有没有依赖它的“使用”语句不影响 role。**
3. **uses**（只用来评价程序，不影响 role）：证据包里在判断之后的继续路径上、真正依赖这个判断的“使用”语句编号（只写标“使用”的编号；在别的分支里、只是打印的不算）；没有就填空数组。

只输出一个 JSON 对象，不要别的文字：
{"labels": [{"uid": "M01", "value": "pe", "role": "使用前提", "uses": [4], "why": "不超过 40 字"}, ...]}
30 个样本都要有。

---

## M01  arch/arm/kernel/kgdb.c:65:dbg_set_reg（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/kernel/kgdb.c
候选值：regno
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 65 行：int dbg_set_reg(int regno, void *mem, struct pt_regs *regs)
#2 [条件] 第 66 行：if (regno >= DBG_MAX_REG_NUM || regno < 0)
#3 [出口] 第 66 行：return -EINVAL;
#4 [使用] 第 69 行：if (dbg_reg_def[regno].offset != -1) memcpy((void *)regs + dbg_reg_def[regno].offset, mem, dbg_reg_def[regno].size);
判断语句是 #2。
可以点名要定义的函数：memcpy
```

函数源码（第 64～73 行）：

```c
   64  int dbg_set_reg(int regno, void *mem, struct pt_regs *regs)
   65  {
   66  	if (regno >= DBG_MAX_REG_NUM || regno < 0)
   67  		return -EINVAL;
   68  
   69  	if (dbg_reg_def[regno].offset != -1)
   70  		memcpy((void *)regs + dbg_reg_def[regno].offset, mem,
   71  		       dbg_reg_def[regno].size);
   72  	return 0;
   73  }
```

## M02  lib/iov_iter.c:1446:import_ubuf（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：lib/iov_iter.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1446 行：int import_ubuf(int rw, void __user *buf, size_t len, struct iov_iter *i)
#2 [条件] 第 1449 行：if (unlikely(!access_ok(buf, len)))
#3 [出口] 第 1449 行：return -EFAULT;
#4 [调用者传值] 第 560 行：int ret = import_ubuf(rq_data_dir(rq), ubuf, len, &i);
#5 [使用] 第 1452 行：iov_iter_ubuf(i, rw, buf, len);
判断语句是 #2。
可以点名要定义的函数：access_ok, import_ubuf, iov_iter_ubuf
```

函数源码（第 1445～1454 行）：

```c
 1445  int import_ubuf(int rw, void __user *buf, size_t len, struct iov_iter *i)
 1446  {
 1447  	if (len > MAX_RW_COUNT)
 1448  		len = MAX_RW_COUNT;
 1449  	if (unlikely(!access_ok(buf, len)))
 1450  		return -EFAULT;
 1451  
 1452  	iov_iter_ubuf(i, rw, buf, len);
 1453  	return 0;
 1454  }
```

调用者（继承来的，只列一层）：

- `block/blk-map.c:558:blk_rq_map_user` 第 560 行：`int ret = import_ubuf(rq_data_dir(rq), ubuf, len, &i);`
- `block/blk-map.c:558:blk_rq_map_user` 第 560 行：`int ret = import_ubuf(rq_data_dir(rq), ubuf, len, &i);`
- `kernel/trace/trace_events_user.c:2360:user_events_write` 第 2366 行：`if (unlikely(import_ubuf(ITER_SOURCE, (char __user *)ubuf, count, &i)))`

## M03  mm/internal.h:415:folio_pte_batch_flags（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：mm/internal.h
候选值：ptentp
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 415 行：static inline unsigned int folio_pte_batch_flags(struct folio *folio, struct vm_area_struct *vma, pte_t *ptep, pte_t *ptentp, unsigned int max_nr, fpb_t flags)
#2 [条件] 第 428 行：VM_WARN_ON(virt_addr_valid(ptentp) && PageTable(virt_to_page(ptentp)))
#3 [调用者传值] 第 358 行：return folio_pte_batch_flags(folio, NULL, ptep, ptentp, max_nr,
#4 [使用] 第 457 行：if (any_writable) *ptentp = pte_mkwrite(*ptentp, vma);
#5 [使用] 第 459 行：if (any_young) *ptentp = pte_mkyoung(*ptentp);
#6 [使用] 第 461 行：if (any_dirty) *ptentp = pte_mkdirty(*ptentp);
判断语句是 #2。
可以点名要定义的函数：folio_pte_batch_flags, pte_mkdirty, pte_mkwrite, pte_mkyoung
```

函数源码（第 412～465 行）：

```c
  412  static inline unsigned int folio_pte_batch_flags(struct folio *folio,
  413  		struct vm_area_struct *vma, pte_t *ptep, pte_t *ptentp,
  414  		unsigned int max_nr, fpb_t flags)
  415  {
  416  	bool any_writable = false, any_young = false, any_dirty = false;
  417  	pte_t expected_pte, pte = *ptentp;
  418  	unsigned int nr, cur_nr;
  419  
  420  	VM_WARN_ON_FOLIO(!pte_present(pte), folio);
  421  	VM_WARN_ON_FOLIO(!folio_test_large(folio) || max_nr < 1, folio);
  422  	VM_WARN_ON_FOLIO(page_folio(pfn_to_page(pte_pfn(pte))) != folio, folio);
  423  	/*
  424  	 * Ensure this is a pointer to a copy not a pointer into a page table.
  425  	 * If this is a stack value, it won't be a valid virtual address, but
  426  	 * that's fine because it also cannot be pointing into the page table.
  427  	 */
  428  	VM_WARN_ON(virt_addr_valid(ptentp) && PageTable(virt_to_page(ptentp)));
  429  
  430  	/* Limit max_nr to the actual remaining PFNs in the folio we could batch. */
  431  	max_nr = min_t(unsigned long, max_nr,
  432  		       folio_pfn(folio) + folio_nr_pages(folio) - pte_pfn(pte));
  433  
  434  	nr = pte_batch_hint(ptep, pte);
  435  	expected_pte = __pte_batch_clear_ignored(pte_advance_pfn(pte, nr), flags);
  436  	ptep = ptep + nr;
  437  
  438  	while (nr < max_nr) {
  439  		pte = ptep_get(ptep);
  440  
  441  		if (!pte_same(__pte_batch_clear_ignored(pte, flags), expected_pte))
  442  			break;
  443  
  444  		if (flags & FPB_MERGE_WRITE)
  445  			any_writable |= pte_write(pte);
  446  		if (flags & FPB_MERGE_YOUNG_DIRTY) {
  447  			any_young |= pte_young(pte);
  448  			any_dirty |= pte_dirty(pte);
  449  		}
  450  
  451  		cur_nr = pte_batch_hint(ptep, pte);
  452  		expected_pte = pte_advance_pfn(expected_pte, cur_nr);
  453  		ptep += cur_nr;
  454  		nr += cur_nr;
  455  	}
  456  
  457  	if (any_writable)
  458  		*ptentp = pte_mkwrite(*ptentp, vma);
  459  	if (any_young)
  460  		*ptentp = pte_mkyoung(*ptentp);
  461  	if (any_dirty)
  462  		*ptentp = pte_mkdirty(*ptentp);
  463  
  464  	return min(nr, max_nr);
  465  }
```

调用者（继承来的，只列一层）：

- `mm/madvise.c:355:madvise_folio_pte_batch` 第 358 行：`return folio_pte_batch_flags(folio, NULL, ptep, ptentp, max_nr,`

## M04  fs/proc/task_mmu.c:1819:can_gather_numa_stats（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：fs/proc/task_mmu.c
候选值：pte
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1819 行：static struct page *can_gather_numa_stats(pte_t pte, struct vm_area_struct *vma, unsigned long addr)
#2 [条件] 第 1823 行：if (!pte_present(pte))
#3 [出口] 第 1823 行：return NULL;
#4 [使用] 第 1826 行：page = vm_normal_page(vma, addr, pte);
判断语句是 #2。
可以点名要定义的函数：pte_present, vm_normal_page
```

函数源码（第 1817～1838 行）：

```c
 1817  static struct page *can_gather_numa_stats(pte_t pte, struct vm_area_struct *vma,
 1818  		unsigned long addr)
 1819  {
 1820  	struct page *page;
 1821  	int nid;
 1822  
 1823  	if (!pte_present(pte))
 1824  		return NULL;
 1825  
 1826  	page = vm_normal_page(vma, addr, pte);
 1827  	if (!page || is_zone_device_page(page))
 1828  		return NULL;
 1829  
 1830  	if (PageReserved(page))
 1831  		return NULL;
 1832  
 1833  	nid = page_to_nid(page);
 1834  	if (!node_isset(nid, node_states[N_MEMORY]))
 1835  		return NULL;
 1836  
 1837  	return page;
 1838  }
```

## M05  arch/x86/mm/tlb.c:491:switch_mm_irqs_off（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/mm/tlb.c
候选值：next
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 491 行：void switch_mm_irqs_off(struct mm_struct *prev, struct mm_struct *next, struct task_struct *tsk)
#2 [条件] 第 555 行：VM_WARN_ON(this_cpu_read(cpu_tlbstate.ctxs[prev_asid].ctx_id) != next->context.ctx_id)
#3 [调用者传值] 第 324 行：switch_mm_irqs_off(prev, next, tsk);
#4 [使用] 第 563 行：if (WARN_ON_ONCE(real_prev != &init_mm && !cpumask_test_cpu(cpu, mm_cpumask(next)))) cpumask_set_cpu(cpu, mm_cpumask(next));
#5 [使用] 第 582 行：next_tlb_gen = atomic64_read(&next->context.tlb_gen);
#6 [使用] 第 614 行：if (next != &init_mm) cpumask_set_cpu(cpu, mm_cpumask(next));
#7 [使用] 第 616 行：next_tlb_gen = atomic64_read(&next->context.tlb_gen);
#8 [使用] 第 618 行：choose_new_asid(next, next_tlb_gen, &new_asid, &need_flush);
#9 [使用] 第 626 行：this_cpu_write(cpu_tlbstate.ctxs[new_asid].ctx_id, next->context.ctx_id);
#10 [使用] 第 628 行：load_new_mm_cr3(next->pgd, new_asid, true);
#11 [使用] 第 633 行：load_new_mm_cr3(next->pgd, new_asid, false);
#12 [使用] 第 641 行：this_cpu_write(cpu_tlbstate.loaded_mm, next);
判断语句是 #2。
可以点名要定义的函数：atomic64_read, choose_new_asid, cpumask_set_cpu, cpumask_test_cpu, load_new_mm_cr3, mm_cpumask, switch_mm_irqs_off
```

函数源码（第 489～608 行，已截断）：

```c
  489  void switch_mm_irqs_off(struct mm_struct *prev, struct mm_struct *next,
  490  			struct task_struct *tsk)
  491  {
  492  	struct mm_struct *real_prev = this_cpu_read(cpu_tlbstate.loaded_mm);
  493  	u16 prev_asid = this_cpu_read(cpu_tlbstate.loaded_mm_asid);
  494  	bool was_lazy = this_cpu_read(cpu_tlbstate_shared.is_lazy);
  495  	unsigned cpu = smp_processor_id();
  496  	u64 next_tlb_gen;
  497  	bool need_flush;
  498  	u16 new_asid;
  499  
  500  	/*
  501  	 * NB: The scheduler will call us with prev == next when switching
  502  	 * from lazy TLB mode to normal mode if active_mm isn't changing.
  503  	 * When this happens, we don't assume that CR3 (and hence
  504  	 * cpu_tlbstate.loaded_mm) matches next.
  505  	 *
  506  	 * NB: leave_mm() calls us with prev == NULL and tsk == NULL.
  507  	 */
  508  
  509  	/* We don't want flush_tlb_func() to run concurrently with us. */
  510  	if (IS_ENABLED(CONFIG_PROVE_LOCKING))
  511  		WARN_ON_ONCE(!irqs_disabled());
  512  
  513  	/*
  514  	 * Verify that CR3 is what we think it is.  This will catch
  515  	 * hypothetical buggy code that directly switches to swapper_pg_dir
  516  	 * without going through leave_mm() / switch_mm_irqs_off() or that
  517  	 * does something like write_cr3(read_cr3_pa()).
  518  	 *
  519  	 * Only do this check if CONFIG_DEBUG_VM=y because __read_cr3()
  520  	 * isn't free.
  521  	 */
  522  #ifdef CONFIG_DEBUG_VM
  523  	if (WARN_ON_ONCE(__read_cr3() != build_cr3(real_prev->pgd, prev_asid))) {
  524  		/*
  525  		 * If we were to BUG here, we'd be very likely to kill
  526  		 * the system so hard that we don't see the call trace.
  527  		 * Try to recover instead by ignoring the error and doing
  528  		 * a global flush to minimize the chance of corruption.
  529  		 *
  530  		 * (This is far from being a fully correct recovery.
  531  		 *  Architecturally, the CPU could prefetch something
  532  		 *  back into an incorrect ASID slot and leave it there
  533  		 *  to cause trouble down the road.  It's better than
  534  		 *  nothing, though.)
  535  		 */
  536  		__flush_tlb_all();
  537  	}
  538  #endif
  539  	if (was_lazy)
  540  		this_cpu_write(cpu_tlbstate_shared.is_lazy, false);
  541  
  542  	/*
  543  	 * The membarrier system call requires a full memory barrier and
  544  	 * core serialization before returning to user-space, after
  545  	 * storing to rq->curr, when changing mm.  This is because
  546  	 * membarrier() sends IPIs to all CPUs that are in the target mm
  547  	 * to make them issue memory barriers.  However, if another CPU
  548  	 * switches to/from the target mm concurrently with
  549  	 * membarrier(), it can cause that CPU not to receive an IPI
  550  	 * when it really should issue a memory barrier.  Writing to CR3
  551  	 * provides that full memory barrier and core serializing
  552  	 * instruction.
  553  	 */
  554  	if (real_prev == next) {
  555  		VM_WARN_ON(this_cpu_read(cpu_tlbstate.ctxs[prev_asid].ctx_id) !=
  556  			   next->context.ctx_id);
  557  
  558  		/*
  559  		 * Even in lazy TLB mode, the CPU should stay set in the
  560  		 * mm_cpumask. The TLB shootdown code can figure out from
  561  		 * cpu_tlbstate_shared.is_lazy whether or not to send an IPI.
  562  		 */
  563  		if (WARN_ON_ONCE(real_prev != &init_mm &&
  564  				 !cpumask_test_cpu(cpu, mm_cpumask(next))))
  565  			cpumask_set_cpu(cpu, mm_cpumask(next));
  566  
  567  		/*
  568  		 * If the CPU is not in lazy TLB mode, we are just switching
  569  		 * from one thread in a process to another thread in the same
  570  		 * process. No TLB flush required.
  571  		 */
  572  		if (!was_lazy)
  573  			return;
  574  
  575  		/*
  576  		 * Read the tlb_gen to check whether a flush is needed.
  577  		 * If the TLB is up to date, just use it.
  578  		 * The barrier synchronizes with the tlb_gen increment in
  579  		 * the TLB shootdown code.
  580  		 */
  581  		smp_mb();
  582  		next_tlb_gen = atomic64_read(&next->context.tlb_gen);
  583  		if (this_cpu_read(cpu_tlbstate.ctxs[prev_asid].tlb_gen) ==
  584  				next_tlb_gen)
  585  			return;
  586  
  587  		/*
  588  		 * TLB contents went out of date while we were in lazy
  589  		 * mode. Fall through to the TLB switching code below.
  590  		 */
  591  		new_asid = prev_asid;
  592  		need_flush = true;
  593  	} else {
  594  		/*
  595  		 * Apply process to process speculation vulnerability
  596  		 * mitigations if applicable.
  597  		 */
  598  		cond_mitigation(tsk);
  599  
  600  		/*
  601  		 * Stop remote flushes for the previous mm.
  602  		 * Skip kernel threads; we never send init_mm TLB flushing IPIs,
  603  		 * but the bitmap manipulation can cause cache line contention.
  604  		 */
  605  		if (real_prev != &init_mm) {
  606  			VM_WARN_ON_ONCE(!cpumask_test_cpu(cpu,
  607  						mm_cpumask(real_prev)));
  608  			cpumask_clear_cpu(cpu, mm_cpumask(real_prev));
```

调用者（继承来的，只列一层）：

- `arch/x86/mm/tlb.c:320:switch_mm` 第 324 行：`switch_mm_irqs_off(prev, next, tsk);`
- `kernel/kthread.c:1406:kthread_use_mm` 第 1423 行：`switch_mm_irqs_off(active_mm, mm, tsk);`

## M06  arch/arm64/mm/hugetlbpage.c:334:huge_pte_offset（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/mm/hugetlbpage.c
候选值：sz
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 334 行：pte_t *huge_pte_offset(struct mm_struct *mm, unsigned long addr, unsigned long sz)
#2 [条件] 第 350 行：if (sz != PUD_SIZE && pud_none(pud))
#3 [出口] 第 350 行：return NULL;
#4 [使用] 第 357 行：if (sz == CONT_PMD_SIZE) addr &= CONT_PMD_MASK;
#5 [使用] 第 362 行：if (!(sz == PMD_SIZE || sz == CONT_PMD_SIZE) && pmd_none(pmd)) return NULL;
#6 [使用] 第 368 行：if (sz == CONT_PTE_SIZE) return pte_offset_kernel(pmdp, (addr & CONT_PTE_MASK));
判断语句是 #2。
可以点名要定义的函数：pmd_none, pte_offset_kernel, pud_none
```

函数源码（第 332～372 行）：

```c
  332  pte_t *huge_pte_offset(struct mm_struct *mm,
  333  		       unsigned long addr, unsigned long sz)
  334  {
  335  	pgd_t *pgdp;
  336  	p4d_t *p4dp;
  337  	pud_t *pudp, pud;
  338  	pmd_t *pmdp, pmd;
  339  
  340  	pgdp = pgd_offset(mm, addr);
  341  	if (!pgd_present(READ_ONCE(*pgdp)))
  342  		return NULL;
  343  
  344  	p4dp = p4d_offset(pgdp, addr);
  345  	if (!p4d_present(READ_ONCE(*p4dp)))
  346  		return NULL;
  347  
  348  	pudp = pud_offset(p4dp, addr);
  349  	pud = READ_ONCE(*pudp);
  350  	if (sz != PUD_SIZE && pud_none(pud))
  351  		return NULL;
  352  	/* hugepage or swap? */
  353  	if (pud_huge(pud) || !pud_present(pud))
  354  		return (pte_t *)pudp;
  355  	/* table; check the next level */
  356  
  357  	if (sz == CONT_PMD_SIZE)
  358  		addr &= CONT_PMD_MASK;
  359  
  360  	pmdp = pmd_offset(pudp, addr);
  361  	pmd = READ_ONCE(*pmdp);
  362  	if (!(sz == PMD_SIZE || sz == CONT_PMD_SIZE) &&
  363  	    pmd_none(pmd))
  364  		return NULL;
  365  	if (pmd_huge(pmd) || !pmd_present(pmd))
  366  		return (pte_t *)pmdp;
  367  
  368  	if (sz == CONT_PTE_SIZE)
  369  		return pte_offset_kernel(pmdp, (addr & CONT_PTE_MASK));
  370  
  371  	return NULL;
  372  }
```

## M07  arch/powerpc/platforms/pseries/hvcserver.c:63:hvcs_free_partner_info（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/pseries/hvcserver.c
候选值：head
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 63 行：int hvcs_free_partner_info(struct list_head *head)
#2 [条件] 第 67 行：if (!head)
#3 [出口] 第 67 行：return -EINVAL;
#4 [调用者传值] 第 169 行：hvcs_free_partner_info(head);
#5 [使用] 第 70 行：while (!list_empty(head)) {
#6 [使用] 第 71 行：element = head->next;
判断语句是 #2。
可以点名要定义的函数：hvcs_free_partner_info, list_empty
```

函数源码（第 62～78 行）：

```c
   62  int hvcs_free_partner_info(struct list_head *head)
   63  {
   64  	struct hvcs_partner_info *pi;
   65  	struct list_head *element;
   66  
   67  	if (!head)
   68  		return -EINVAL;
   69  
   70  	while (!list_empty(head)) {
   71  		element = head->next;
   72  		pi = list_entry(element, struct hvcs_partner_info, node);
   73  		list_del(element);
   74  		kfree(pi);
   75  	}
   76  
   77  	return 0;
   78  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/platforms/pseries/hvcserver.c:121:hvcs_get_partner_info` 第 169 行：`hvcs_free_partner_info(head);`

## M08  arch/x86/coco/sev/core.c:1556:snp_msg_init（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/coco/sev/core.c
候选值：mdesc
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1556 行：int snp_msg_init(struct snp_msg_desc *mdesc, int vmpck_id)
#2 [条件] 第 1562 行：if (!mdesc->vmpck)
#3 [出口] 第 1562 行：{ pr_err("Invalid VMPCK%d communication key\n", vmpck_id); return -EINVAL; }
#4 [使用] 第 1568 行：if (!memchr_inv(mdesc->vmpck, 0, VMPCK_KEY_LEN)) {
#5 [使用] 第 1573 行：mdesc->vmpck_id = vmpck_id;
#6 [使用] 第 1575 行：mdesc->gcm_key = snp_init_crypto(mdesc->vmpck, VMPCK_KEY_LEN);
#7 [使用] 第 1576 行：if (!mdesc->gcm_key) return -ENOMEM;
判断语句是 #2。
可以点名要定义的函数：memchr_inv, snp_init_crypto
```

函数源码（第 1555～1580 行）：

```c
 1555  int snp_msg_init(struct snp_msg_desc *mdesc, int vmpck_id)
 1556  {
 1557  	/* Adjust the default VMPCK key based on the executing VMPL level */
 1558  	if (vmpck_id == -1)
 1559  		vmpck_id = snp_vmpl;
 1560  
 1561  	mdesc->vmpck = get_vmpck(vmpck_id, mdesc->secrets, &mdesc->os_area_msg_seqno);
 1562  	if (!mdesc->vmpck) {
 1563  		pr_err("Invalid VMPCK%d communication key\n", vmpck_id);
 1564  		return -EINVAL;
 1565  	}
 1566  
 1567  	/* Verify that VMPCK is not zero. */
 1568  	if (!memchr_inv(mdesc->vmpck, 0, VMPCK_KEY_LEN)) {
 1569  		pr_err("Empty VMPCK%d communication key\n", vmpck_id);
 1570  		return -EINVAL;
 1571  	}
 1572  
 1573  	mdesc->vmpck_id = vmpck_id;
 1574  
 1575  	mdesc->gcm_key = snp_init_crypto(mdesc->vmpck, VMPCK_KEY_LEN);
 1576  	if (!mdesc->gcm_key)
 1577  		return -ENOMEM;
 1578  
 1579  	return 0;
 1580  }
```

## M09  arch/powerpc/mm/pgtable.c:195:set_ptes（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/mm/pgtable.c
候选值：ptep
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 195 行：void set_ptes(struct mm_struct *mm, unsigned long addr, pte_t *ptep, pte_t pte, unsigned int nr)
#2 [条件] 第 219 行：VM_WARN_ON(pte_hw_valid(*ptep) && !pte_protnone(*ptep))
#3 [调用者传值] 第 1200 行：set_ptes(dst_vma->vm_mm, addr, dst_pte, pte, nr);
#4 [使用] 第 222 行：__set_pte_at(mm, addr, ptep, pte, 0);
#5 [使用] 第 225 行：ptep++;
判断语句是 #2。
可以点名要定义的函数：__set_pte_at, pte_hw_valid, pte_protnone, set_ptes
```

函数源码（第 193～229 行）：

```c
  193  void set_ptes(struct mm_struct *mm, unsigned long addr, pte_t *ptep,
  194  		pte_t pte, unsigned int nr)
  195  {
  196  
  197  	/* Note: mm->context.id might not yet have been assigned as
  198  	 * this context might not have been activated yet when this
  199  	 * is called. Filter the pte value and use the filtered value
  200  	 * to setup all the ptes in the range.
  201  	 */
  202  	pte = set_pte_filter(pte, addr);
  203  
  204  	/*
  205  	 * We don't need to call arch_enter/leave_lazy_mmu_mode()
  206  	 * because we expect set_ptes to be only be used on not present
  207  	 * and not hw_valid ptes. Hence there is no translation cache flush
  208  	 * involved that need to be batched.
  209  	 */
  210  
  211  	page_table_check_ptes_set(mm, addr, ptep, pte, nr);
  212  
  213  	for (;;) {
  214  
  215  		/*
  216  		 * Make sure hardware valid bit is not set. We don't do
  217  		 * tlb flush for this update.
  218  		 */
  219  		VM_WARN_ON(pte_hw_valid(*ptep) && !pte_protnone(*ptep));
  220  
  221  		/* Perform the setting of the PTE */
  222  		__set_pte_at(mm, addr, ptep, pte, 0);
  223  		if (--nr == 0)
  224  			break;
  225  		ptep++;
  226  		addr += PAGE_SIZE;
  227  		pte = pte_next_pfn(pte);
  228  	}
  229  }
```

调用者（继承来的，只列一层）：

- `mm/memory.c:1164:__copy_present_ptes` 第 1200 行：`set_ptes(dst_vma->vm_mm, addr, dst_pte, pte, nr);`
- `mm/memory.c:5393:map_anon_folio_pte_nopf` 第 5407 行：`set_ptes(vma->vm_mm, addr, pte, entry, nr_pages);`
- `include/linux/pgtable.h:458:set_pte_at` 第 458 行：`#define set_pte_at(mm, addr, ptep, pte) set_ptes(mm, addr, ptep, pte, 1)`

## M10  arch/x86/kernel/acpi/boot.c:1853:acpi_get_cpu_uid（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/acpi/boot.c
候选值：cpu
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1853 行：int acpi_get_cpu_uid(unsigned int cpu, u32 *uid)
#2 [条件] 第 1856 行：if (cpu >= nr_cpu_ids)
#3 [出口] 第 1856 行：return -EINVAL;
#4 [调用者传值] 第 448 行：if (acpi_get_cpu_uid(cpu, &acpi_cpu_id) != 0)
#5 [使用] 第 1859 行：#ifdef CONFIG_SMP acpi_id = per_cpu(x86_cpu_to_acpiid, cpu);
判断语句是 #2。
可以点名要定义的函数：acpi_get_cpu_uid
```

函数源码（第 1852～1869 行）：

```c
 1852  int acpi_get_cpu_uid(unsigned int cpu, u32 *uid)
 1853  {
 1854  	u32 acpi_id;
 1855  
 1856  	if (cpu >= nr_cpu_ids)
 1857  		return -EINVAL;
 1858  
 1859  #ifdef CONFIG_SMP
 1860  	acpi_id = per_cpu(x86_cpu_to_acpiid, cpu);
 1861  	if (acpi_id == CPU_ACPIID_INVALID)
 1862  		return -ENODEV;
 1863  #else
 1864  	acpi_id = 0;
 1865  #endif
 1866  
 1867  	*uid = acpi_id;
 1868  	return 0;
 1869  }
```

调用者（继承来的，只列一层）：

- `drivers/acpi/pptt.c:440:cache_setup_acpi_cpu` 第 448 行：`if (acpi_get_cpu_uid(cpu, &acpi_cpu_id) != 0)`
- `drivers/acpi/pptt.c:531:topology_get_acpi_cpu_tag` 第 535 行：`if (acpi_get_cpu_uid(cpu, &acpi_cpu_id) != 0)`
- `drivers/acpi/pptt.c:611:check_acpi_cpu_flag` 第 617 行：`if (acpi_get_cpu_uid(cpu, &acpi_cpu_id) != 0)`

## M11  arch/arm64/kvm/arch_timer.c:1247:kvm_timer_enable（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/kvm/arch_timer.c
候选值：vcpu
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1247 行：int kvm_timer_enable(struct kvm_vcpu *vcpu)
#2 [条件] 第 1263 行：if (!timer_irqs_are_valid(vcpu))
#3 [出口] 第 1263 行：{ kvm_debug("incorrectly configured timer irqs\n"); return -EINVAL; }
#4 [调用者传值] 第 564 行：ret = kvm_timer_enable(vcpu);
#5 [使用] 第 1268 行：get_timer_map(vcpu, &map);
#6 [使用] 第 1270 行：ret = kvm_vgic_map_phys_irq(vcpu, map.direct_vtimer->host_timer_irq, map.direct_vtimer->irq.irq, &arch_timer_irq_ops);
#7 [使用] 第 1278 行：ret = kvm_vgic_map_phys_irq(vcpu, map.direct_ptimer->host_timer_irq, map.direct_ptimer->irq.irq, &arch_timer_irq_ops);
判断语句是 #2。
可以点名要定义的函数：get_timer_map, kvm_timer_enable, kvm_vgic_map_phys_irq, timer_irqs_are_valid
```

函数源码（第 1246～1290 行）：

```c
 1246  int kvm_timer_enable(struct kvm_vcpu *vcpu)
 1247  {
 1248  	struct arch_timer_cpu *timer = vcpu_timer(vcpu);
 1249  	struct timer_map map;
 1250  	int ret;
 1251  
 1252  	if (timer->enabled)
 1253  		return 0;
 1254  
 1255  	/* Without a VGIC we do not map virtual IRQs to physical IRQs */
 1256  	if (!irqchip_in_kernel(vcpu->kvm))
 1257  		goto no_vgic;
 1258  
 1259  	/*
 1260  	 * At this stage, we have the guarantee that the vgic is both
 1261  	 * available and initialized.
 1262  	 */
 1263  	if (!timer_irqs_are_valid(vcpu)) {
 1264  		kvm_debug("incorrectly configured timer irqs\n");
 1265  		return -EINVAL;
 1266  	}
 1267  
 1268  	get_timer_map(vcpu, &map);
 1269  
 1270  	ret = kvm_vgic_map_phys_irq(vcpu,
 1271  				    map.direct_vtimer->host_timer_irq,
 1272  				    map.direct_vtimer->irq.irq,
 1273  				    &arch_timer_irq_ops);
 1274  	if (ret)
 1275  		return ret;
 1276  
 1277  	if (map.direct_ptimer) {
 1278  		ret = kvm_vgic_map_phys_irq(vcpu,
 1279  					    map.direct_ptimer->host_timer_irq,
 1280  					    map.direct_ptimer->irq.irq,
 1281  					    &arch_timer_irq_ops);
 1282  	}
 1283  
 1284  	if (ret)
 1285  		return ret;
 1286  
 1287  no_vgic:
 1288  	timer->enabled = 1;
 1289  	return 0;
 1290  }
```

调用者（继承来的，只列一层）：

- `arch/arm64/kvm/arm.c:535:kvm_arch_vcpu_run_pid_change` 第 564 行：`ret = kvm_timer_enable(vcpu);`

## M12  arch/arm/mm/dma-mapping.c:814:__free_iova（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/mm/dma-mapping.c
候选值：mapping
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 814 行：static inline void __free_iova(struct dma_iommu_mapping *mapping, dma_addr_t addr, size_t size)
#2 [条件] 第 825 行：BUG_ON(addr < mapping->base || bitmap_index > mapping->extensions)
#3 [使用] 第 827 行：bitmap_base = mapping->base + mapping_size * bitmap_index;
#4 [使用] 第 842 行：spin_lock_irqsave(&mapping->lock, flags);
#5 [使用] 第 843 行：bitmap_clear(mapping->bitmaps[bitmap_index], start, count);
#6 [使用] 第 844 行：spin_unlock_irqrestore(&mapping->lock, flags);
判断语句是 #2。
可以点名要定义的函数：bitmap_clear, spin_unlock_irqrestore
```

函数源码（第 812～845 行）：

```c
  812  static inline void __free_iova(struct dma_iommu_mapping *mapping,
  813  			       dma_addr_t addr, size_t size)
  814  {
  815  	unsigned int start, count;
  816  	size_t mapping_size = mapping->bits << PAGE_SHIFT;
  817  	unsigned long flags;
  818  	dma_addr_t bitmap_base;
  819  	u32 bitmap_index;
  820  
  821  	if (!size)
  822  		return;
  823  
  824  	bitmap_index = (u32) (addr - mapping->base) / (u32) mapping_size;
  825  	BUG_ON(addr < mapping->base || bitmap_index > mapping->extensions);
  826  
  827  	bitmap_base = mapping->base + mapping_size * bitmap_index;
  828  
  829  	start = (addr - bitmap_base) >>	PAGE_SHIFT;
  830  
  831  	if (addr + size > bitmap_base + mapping_size) {
  832  		/*
  833  		 * The address range to be freed reaches into the iova
  834  		 * range of the next bitmap. This should not happen as
  835  		 * we don't allow this in __alloc_iova (at the
  836  		 * moment).
  837  		 */
  838  		BUG();
  839  	} else
  840  		count = size >> PAGE_SHIFT;
  841  
  842  	spin_lock_irqsave(&mapping->lock, flags);
  843  	bitmap_clear(mapping->bitmaps[bitmap_index], start, count);
  844  	spin_unlock_irqrestore(&mapping->lock, flags);
  845  }
```

## M13  drivers/char/nwflash.c:145:flash_write（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/char/nwflash.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 145 行：static ssize_t flash_write(struct file *file, const char __user *buf, size_t size, loff_t * ppos)
#2 [条件] 第 171 行：if (!access_ok(buf, count))
#3 [出口] 第 171 行：return -EFAULT;
#4 [使用] 第 218 行：if (flashdebug) printk(KERN_DEBUG "flash_write: writing offset %lX, " "from buf %p, bytes left %X.\n", p, buf, count - written);
#5 [使用] 第 226 行：rc = write_block(p, buf, count - written);
#6 [使用] 第 250 行：buf += rc;
判断语句是 #2。
可以点名要定义的函数：access_ok, write_block
```

函数源码（第 143～261 行）：

```c
  143  static ssize_t flash_write(struct file *file, const char __user *buf,
  144  			   size_t size, loff_t * ppos)
  145  {
  146  	unsigned long p = *ppos;
  147  	unsigned int count = size;
  148  	int written;
  149  	int nBlock, temp, rc;
  150  	int i, j;
  151  
  152  	if (flashdebug)
  153  		printk("flash_write: offset=0x%lX, buffer=0x%p, count=0x%X.\n",
  154  		       p, buf, count);
  155  
  156  	if (!gbWriteEnable)
  157  		return -EINVAL;
  158  
  159  	if (p < 64 * 1024 && (!gbWriteBase64Enable))
  160  		return -EINVAL;
  161  
  162  	/*
  163  	 * check for out of range pos or count
  164  	 */
  165  	if (p >= gbFlashSize)
  166  		return count ? -ENXIO : 0;
  167  
  168  	if (count > gbFlashSize - p)
  169  		count = gbFlashSize - p;
  170  			
  171  	if (!access_ok(buf, count))
  172  		return -EFAULT;
  173  
  174  	/*
  175  	 * We now lock against reads and writes. --rmk
  176  	 */
  177  	if (mutex_lock_interruptible(&nwflash_mutex))
  178  		return -ERESTARTSYS;
  179  
  180  	written = 0;
  181  
  182  	nBlock = (int) p >> 16;	//block # of 64K bytes
  183  
  184  	/*
  185  	 * # of 64K blocks to erase and write
  186  	 */
  187  	temp = ((int) (p + count) >> 16) - nBlock + 1;
  188  
  189  	/*
  190  	 * write ends at exactly 64k boundary?
  191  	 */
  192  	if (((int) (p + count) & 0xFFFF) == 0)
  193  		temp -= 1;
  194  
  195  	if (flashdebug)
  196  		printk(KERN_DEBUG "flash_write: writing %d block(s) "
  197  			"starting at %d.\n", temp, nBlock);
  198  
  199  	for (; temp; temp--, nBlock++) {
  200  		if (flashdebug)
  201  			printk(KERN_DEBUG "flash_write: erasing block %d.\n", nBlock);
  202  
  203  		/*
  204  		 * first we have to erase the block(s), where we will write...
  205  		 */
  206  		i = 0;
  207  		j = 0;
  208  	  RetryBlock:
  209  		do {
  210  			rc = erase_block(nBlock);
  211  			i++;
  212  		} while (rc && i < 10);
  213  
  214  		if (rc) {
  215  			printk(KERN_ERR "flash_write: erase error %x\n", rc);
  216  			break;
  217  		}
  218  		if (flashdebug)
  219  			printk(KERN_DEBUG "flash_write: writing offset %lX, "
  220  			       "from buf %p, bytes left %X.\n", p, buf,
  221  			       count - written);
  222  
  223  		/*
  224  		 * write_block will limit write to space left in this block
  225  		 */
  226  		rc = write_block(p, buf, count - written);
  227  		j++;
  228  
  229  		/*
  230  		 * if somehow write verify failed? Can't happen??
  231  		 */
  232  		if (!rc) {
  233  			/*
  234  			 * retry up to 10 times
  235  			 */
  236  			if (j < 10)
  237  				goto RetryBlock;
  238  			else
  239  				/*
  240  				 * else quit with error...
  241  				 */
  242  				rc = -1;
  243  
  244  		}
  245  		if (rc < 0) {
  246  			printk(KERN_ERR "flash_write: write error %X\n", rc);
  247  			break;
  248  		}
  249  		p += rc;
  250  		buf += rc;
  251  		written += rc;
  252  		*ppos += rc;
  253  
  254  		if (flashdebug)
  255  			printk(KERN_DEBUG "flash_write: written 0x%X bytes OK.\n", written);
  256  	}
  257  
  258  	mutex_unlock(&nwflash_mutex);
  259  
  260  	return written;
  261  }
```

## M14  arch/powerpc/kernel/eeh.c:1373:eeh_pe_get_state（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/eeh.c
候选值：pe
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1373 行：int eeh_pe_get_state(struct eeh_pe *pe)
#2 [条件] 第 1378 行：if (!pe)
#3 [出口] 第 1378 行：return -ENODEV;
#4 [使用] 第 1390 行：if (pe->parent && !(pe->state & EEH_PE_REMOVED) && (pe->parent->state & (EEH_PE_ISOLATED | EEH_PE_RECOVERING))) return EEH_PE_STATE_UNAVAIL;
#5 [使用] 第 1395 行：result = eeh_ops->get_state(pe, NULL);
判断语句是 #2。
可以点名要定义的函数：get_state
```

函数源码（第 1372～1412 行）：

```c
 1372  int eeh_pe_get_state(struct eeh_pe *pe)
 1373  {
 1374  	int result, ret = 0;
 1375  	bool rst_active, dma_en, mmio_en;
 1376  
 1377  	/* Existing PE ? */
 1378  	if (!pe)
 1379  		return -ENODEV;
 1380  
 1381  	if (!eeh_ops || !eeh_ops->get_state)
 1382  		return -ENOENT;
 1383  
 1384  	/*
 1385  	 * If the parent PE is owned by the host kernel and is undergoing
 1386  	 * error recovery, we should return the PE state as temporarily
 1387  	 * unavailable so that the error recovery on the guest is suspended
 1388  	 * until the recovery completes on the host.
 1389  	 */
 1390  	if (pe->parent &&
 1391  	    !(pe->state & EEH_PE_REMOVED) &&
 1392  	    (pe->parent->state & (EEH_PE_ISOLATED | EEH_PE_RECOVERING)))
 1393  		return EEH_PE_STATE_UNAVAIL;
 1394  
 1395  	result = eeh_ops->get_state(pe, NULL);
 1396  	rst_active = !!(result & EEH_STATE_RESET_ACTIVE);
 1397  	dma_en = !!(result & EEH_STATE_DMA_ENABLED);
 1398  	mmio_en = !!(result & EEH_STATE_MMIO_ENABLED);
 1399  
 1400  	if (rst_active)
 1401  		ret = EEH_PE_STATE_RESET;
 1402  	else if (dma_en && mmio_en)
 1403  		ret = EEH_PE_STATE_NORMAL;
 1404  	else if (!dma_en && !mmio_en)
 1405  		ret = EEH_PE_STATE_STOPPED_IO_DMA;
 1406  	else if (!dma_en && mmio_en)
 1407  		ret = EEH_PE_STATE_STOPPED_DMA;
 1408  	else
 1409  		ret = EEH_PE_STATE_UNAVAIL;
 1410  
 1411  	return ret;
 1412  }
```

## M15  sound/isa/sb/emu8000_patch.c:139:snd_emu8000_sample_new（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：sound/isa/sb/emu8000_patch.c
候选值：sp
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 139 行：snd_emu8000_sample_new(struct snd_emux *rec, struct snd_sf_sample *sp, struct snd_util_memhdr *hdr, const void __user *data, long count)
#2 [条件] 第 173 行：if (!access_ok(data, sp->v.size))
#3 [出口] 第 173 行：return -EFAULT;
#4 [使用] 第 176 行：if (!access_ok(data, sp->v.size * 2)) return -EFAULT;
#5 [使用] 第 181 行：sp->v.end -= sp->v.start;
#6 [使用] 第 182 行：sp->v.loopstart -= sp->v.start;
#7 [使用] 第 183 行：sp->v.loopend -= sp->v.start;
#8 [使用] 第 184 行：sp->v.start = 0;
#9 [使用] 第 187 行：dram_offset = EMU8000_DRAM_OFFSET + (sp->block->offset >> 1);
#10 [使用] 第 191 行：sp->v.truesize = truesize * 2;
#11 [使用] 第 204 行：#if 0 if (! sp->block->offset) {
#12 [使用] 第 214 行：for (i = 0; i < sp->v.size; i++) {
判断语句是 #2。
可以点名要定义的函数：access_ok
```

函数源码（第 136～255 行，已截断）：

```c
  136  snd_emu8000_sample_new(struct snd_emux *rec, struct snd_sf_sample *sp,
  137  		       struct snd_util_memhdr *hdr,
  138  		       const void __user *data, long count)
  139  {
  140  	int  i;
  141  	int  rc;
  142  	int  offset;
  143  	int  truesize;
  144  	int  dram_offset, dram_start;
  145  	struct snd_emu8000 *emu;
  146  
  147  	emu = rec->hw;
  148  	if (snd_BUG_ON(!sp))
  149  		return -EINVAL;
  150  
  151  	if (sp->v.size == 0)
  152  		return 0;
  153  
  154  	/* be sure loop points start < end */
  155  	if (sp->v.loopstart > sp->v.loopend)
  156  		swap(sp->v.loopstart, sp->v.loopend);
  157  
  158  	/* compute true data size to be loaded */
  159  	truesize = sp->v.size;
  160  	if (sp->v.mode_flags & (SNDRV_SFNT_SAMPLE_BIDIR_LOOP|SNDRV_SFNT_SAMPLE_REVERSE_LOOP))
  161  		truesize += sp->v.loopend - sp->v.loopstart;
  162  	if (sp->v.mode_flags & SNDRV_SFNT_SAMPLE_NO_BLANK)
  163  		truesize += BLANK_LOOP_SIZE;
  164  
  165  	sp->block = snd_util_mem_alloc(hdr, truesize * 2);
  166  	if (sp->block == NULL) {
  167  		/*snd_printd("EMU8000: out of memory\n");*/
  168  		/* not ENOMEM (for compatibility) */
  169  		return -ENOSPC;
  170  	}
  171  
  172  	if (sp->v.mode_flags & SNDRV_SFNT_SAMPLE_8BITS) {
  173  		if (!access_ok(data, sp->v.size))
  174  			return -EFAULT;
  175  	} else {
  176  		if (!access_ok(data, sp->v.size * 2))
  177  			return -EFAULT;
  178  	}
  179  
  180  	/* recalculate address offset */
  181  	sp->v.end -= sp->v.start;
  182  	sp->v.loopstart -= sp->v.start;
  183  	sp->v.loopend -= sp->v.start;
  184  	sp->v.start = 0;
  185  
  186  	/* dram position (in word) -- mem_offset is byte */
  187  	dram_offset = EMU8000_DRAM_OFFSET + (sp->block->offset >> 1);
  188  	dram_start = dram_offset;
  189  
  190  	/* set the total size (store onto obsolete checksum value) */
  191  	sp->v.truesize = truesize * 2; /* in bytes */
  192  
  193  	snd_emux_terminate_all(emu->emu);
  194  	rc = snd_emu8000_open_dma(emu, EMU8000_RAM_WRITE);
  195  	if (rc)
  196  		return rc;
  197  
  198  	/* Set the address to start writing at */
  199  	snd_emu8000_write_wait(emu);
  200  	EMU8000_SMALW_WRITE(emu, dram_offset);
  201  
  202  	/*snd_emu8000_init_fm(emu);*/
  203  
  204  #if 0
  205  	/* first block - write 48 samples for silence */
  206  	if (! sp->block->offset) {
  207  		for (i = 0; i < BLANK_HEAD_SIZE; i++) {
  208  			write_word(emu, &dram_offset, 0);
  209  		}
  210  	}
  211  #endif
  212  
  213  	offset = 0;
  214  	for (i = 0; i < sp->v.size; i++) {
  215  		unsigned short s;
  216  
  217  		s = read_word(data, offset, sp->v.mode_flags);
  218  		offset++;
  219  		write_word(emu, &dram_offset, s);
  220  
  221  		/* we may take too long time in this loop.
  222  		 * so give controls back to kernel if needed.
  223  		 */
  224  		cond_resched();
  225  
  226  		if (i == sp->v.loopend &&
  227  		    (sp->v.mode_flags & (SNDRV_SFNT_SAMPLE_BIDIR_LOOP|SNDRV_SFNT_SAMPLE_REVERSE_LOOP)))
  228  		{
  229  			int looplen = sp->v.loopend - sp->v.loopstart;
  230  			int k;
  231  
  232  			/* copy reverse loop */
  233  			for (k = 1; k <= looplen; k++) {
  234  				s = read_word(data, offset - k, sp->v.mode_flags);
  235  				write_word(emu, &dram_offset, s);
  236  			}
  237  			if (sp->v.mode_flags & SNDRV_SFNT_SAMPLE_BIDIR_LOOP) {
  238  				sp->v.loopend += looplen;
  239  			} else {
  240  				sp->v.loopstart += looplen;
  241  				sp->v.loopend += looplen;
  242  			}
  243  			sp->v.end += looplen;
  244  		}
  245  	}
  246  
  247  	/* if no blank loop is attached in the sample, add it */
  248  	if (sp->v.mode_flags & SNDRV_SFNT_SAMPLE_NO_BLANK) {
  249  		for (i = 0; i < BLANK_LOOP_SIZE; i++) {
  250  			write_word(emu, &dram_offset, 0);
  251  		}
  252  		if (sp->v.mode_flags & SNDRV_SFNT_SAMPLE_SINGLESHOT) {
  253  			sp->v.loopstart = sp->v.end + BLANK_LOOP_START;
  254  			sp->v.loopend = sp->v.end + BLANK_LOOP_END;
  255  		}
```

## M16  drivers/watchdog/indydog.c:100:indydog_ioctl（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/watchdog/indydog.c
候选值：arg
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 100 行：static long indydog_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
#2 [条件] 第 119 行：if (get_user(options, (int *)arg))
#3 [出口] 第 119 行：return -EFAULT;
#4 [使用] 第 134 行：case WDIOC_GETTIMEOUT: return put_user(WATCHDOG_TIMEOUT, (int *)arg);
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 98～139 行）：

```c
   98  static long indydog_ioctl(struct file *file, unsigned int cmd,
   99  							unsigned long arg)
  100  {
  101  	int options, retval = -EINVAL;
  102  	static const struct watchdog_info ident = {
  103  		.options		= WDIOF_KEEPALIVEPING,
  104  		.firmware_version	= 0,
  105  		.identity		= "Hardware Watchdog for SGI IP22",
  106  	};
  107  
  108  	switch (cmd) {
  109  	case WDIOC_GETSUPPORT:
  110  		if (copy_to_user((struct watchdog_info *)arg,
  111  				 &ident, sizeof(ident)))
  112  			return -EFAULT;
  113  		return 0;
  114  	case WDIOC_GETSTATUS:
  115  	case WDIOC_GETBOOTSTATUS:
  116  		return put_user(0, (int *)arg);
  117  	case WDIOC_SETOPTIONS:
  118  	{
  119  		if (get_user(options, (int *)arg))
  120  			return -EFAULT;
  121  		if (options & WDIOS_DISABLECARD) {
  122  			indydog_stop();
  123  			retval = 0;
  124  		}
  125  		if (options & WDIOS_ENABLECARD) {
  126  			indydog_start();
  127  			retval = 0;
  128  		}
  129  		return retval;
  130  	}
  131  	case WDIOC_KEEPALIVE:
  132  		indydog_ping();
  133  		return 0;
  134  	case WDIOC_GETTIMEOUT:
  135  		return put_user(WATCHDOG_TIMEOUT, (int *)arg);
  136  	default:
  137  		return -ENOTTY;
  138  	}
  139  }
```

## M17  arch/arm64/mm/fault.c:1031:tag_clear_highpages（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/mm/fault.c
候选值：page
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1031 行：bool tag_clear_highpages(struct page *page, int numpages, bool clear_pages)
#2 [条件] 第 1042 行：WARN_ON_ONCE(!try_page_mte_tagging(page))
#3 [调用者传值] 第 1852 行：init = tag_clear_highpages(page, 1 << order, init);
#4 [使用] 第 1043 行：if (clear_pages) mte_zero_clear_page_tags(page_address(page));
#5 [使用] 第 1045 行：else mte_clear_page_tags(page_address(page));
#6 [使用] 第 1047 行：set_page_mte_tagged(page);
判断语句是 #2。
可以点名要定义的函数：mte_zero_clear_page_tags, page_address, set_page_mte_tagged, tag_clear_highpages, try_page_mte_tagging
```

函数源码（第 1030～1050 行）：

```c
 1030  bool tag_clear_highpages(struct page *page, int numpages, bool clear_pages)
 1031  {
 1032  	/*
 1033  	 * Check if MTE is supported and fall back to clear_highpage().
 1034  	 * get_huge_zero_folio() unconditionally passes __GFP_ZEROTAGS and
 1035  	 * post_alloc_hook() will invoke tag_clear_highpages().
 1036  	 */
 1037  	if (!system_supports_mte())
 1038  		return clear_pages;
 1039  
 1040  	/* Newly allocated pages, shouldn't have been tagged yet */
 1041  	for (int i = 0; i < numpages; i++, page++) {
 1042  		WARN_ON_ONCE(!try_page_mte_tagging(page));
 1043  		if (clear_pages)
 1044  			mte_zero_clear_page_tags(page_address(page));
 1045  		else
 1046  			mte_clear_page_tags(page_address(page));
 1047  		set_page_mte_tagged(page);
 1048  	}
 1049  	return false;
 1050  }
```

调用者（继承来的，只列一层）：

- `mm/page_alloc.c:1823:post_alloc_hook` 第 1852 行：`init = tag_clear_highpages(page, 1 << order, /* clear_pages= */init);`

## M18  arch/arm64/include/asm/pgtable.h:1346:pmdp_test_and_clear_young（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/include/asm/pgtable.h
候选值：pmdp
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1346 行：static inline bool pmdp_test_and_clear_young(struct vm_area_struct *vma, unsigned long address, pmd_t *pmdp)
#2 [条件] 第 1348 行：VM_WARN_ON(pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft())
#3 [调用者传值] 第 1792 行：pmdp_test_and_clear_young(vma, addr, pmd);
#4 [使用] 第 1349 行：return __ptep_test_and_clear_young(vma, address, (pte_t *)pmdp);
判断语句是 #2。
可以点名要定义的函数：__ptep_test_and_clear_young, pmdp_test_and_clear_young, system_supports_haft
```

函数源码（第 1344～1350 行）：

```c
 1344  static inline bool pmdp_test_and_clear_young(struct vm_area_struct *vma,
 1345  		unsigned long address, pmd_t *pmdp)
 1346  {
 1347  	/* Operation applies to PMD table entry only if FEAT_HAFT is enabled */
 1348  	VM_WARN_ON(pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft());
 1349  	return __ptep_test_and_clear_young(vma, address, (pte_t *)pmdp);
 1350  }
```

调用者（继承来的，只列一层）：

- `fs/proc/task_mmu.c:1772:clear_refs_pte_range` 第 1792 行：`pmdp_test_and_clear_young(vma, addr, pmd);`
- `mm/damon/ops-common.c:74:damon_pmdp_mkold` 第 91 行：`young |= pmdp_test_and_clear_young(vma, addr, pmd);`
- `mm/internal.h:1598:pmdp_test_and_clear_young_notify` 第 1601 行：`young = pmdp_test_and_clear_young(vma, addr, pmdp);`

## M19  drivers/tty/mxser.c:1169:mxser_ioctl_op_mode（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/tty/mxser.c
候选值：u_opmode
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1169 行：static int mxser_ioctl_op_mode(struct mxser_port *port, int index, bool set, int __user *u_opmode)
#2 [条件] 第 1178 行：if (get_user(opmode, u_opmode))
#3 [出口] 第 1178 行：return -EFAULT;
#4 [使用] 第 1198 行：return put_user(opmode & OP_MODE_MASK, u_opmode);
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 1167～1199 行）：

```c
 1167  static int mxser_ioctl_op_mode(struct mxser_port *port, int index, bool set,
 1168  		int __user *u_opmode)
 1169  {
 1170  	int opmode, p = index % 4;
 1171  	int shiftbit = p * 2;
 1172  	u8 val;
 1173  
 1174  	if (port->board->must_hwid != MOXA_MUST_MU860_HWID)
 1175  		return -EFAULT;
 1176  
 1177  	if (set) {
 1178  		if (get_user(opmode, u_opmode))
 1179  			return -EFAULT;
 1180  
 1181  		if (opmode & ~OP_MODE_MASK)
 1182  			return -EINVAL;
 1183  
 1184  		spin_lock_irq(&port->slock);
 1185  		val = inb(port->opmode_ioaddr);
 1186  		val &= ~(OP_MODE_MASK << shiftbit);
 1187  		val |= (opmode << shiftbit);
 1188  		outb(val, port->opmode_ioaddr);
 1189  		spin_unlock_irq(&port->slock);
 1190  
 1191  		return 0;
 1192  	}
 1193  
 1194  	spin_lock_irq(&port->slock);
 1195  	opmode = inb(port->opmode_ioaddr) >> shiftbit;
 1196  	spin_unlock_irq(&port->slock);
 1197  
 1198  	return put_user(opmode & OP_MODE_MASK, u_opmode);
 1199  }
```

## M20  drivers/platform/x86/intel/ifs/load.c:228:image_sanity_check（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/platform/x86/intel/ifs/load.c
候选值：data
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 228 行：static int image_sanity_check(struct device *dev, const struct microcode_header_intel *data)
#2 [条件] 第 237 行：if (intel_microcode_sanity_check((void *)data, true, MC_HEADER_TYPE_IFS))
#3 [出口] 第 237 行：{ dev_err(dev, "sanity check failed\n"); return -EINVAL; }
#4 [使用] 第 244 行：if (!intel_find_matching_signature((void *)data, uci.cpu_sig.sig, uci.cpu_sig.pf)) {
判断语句是 #2。
可以点名要定义的函数：intel_find_matching_signature, intel_microcode_sanity_check
```

函数源码（第 227～252 行）：

```c
  227  static int image_sanity_check(struct device *dev, const struct microcode_header_intel *data)
  228  {
  229  	struct ucode_cpu_info uci;
  230  
  231  	/* Provide a specific error message when loading an older/unsupported image */
  232  	if (data->hdrver != MC_HEADER_TYPE_IFS) {
  233  		dev_err(dev, "Header version %d not supported\n", data->hdrver);
  234  		return -EINVAL;
  235  	}
  236  
  237  	if (intel_microcode_sanity_check((void *)data, true, MC_HEADER_TYPE_IFS)) {
  238  		dev_err(dev, "sanity check failed\n");
  239  		return -EINVAL;
  240  	}
  241  
  242  	intel_cpu_collect_info(&uci);
  243  
  244  	if (!intel_find_matching_signature((void *)data,
  245  					   uci.cpu_sig.sig,
  246  					   uci.cpu_sig.pf)) {
  247  		dev_err(dev, "cpu signature, processor flags not matching\n");
  248  		return -EINVAL;
  249  	}
  250  
  251  	return 0;
  252  }
```

## M21  arch/powerpc/lib/code-patching.c:216:patch_branch（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/lib/code-patching.c
候选值：addr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 216 行：int patch_branch(u32 *addr, unsigned long target, int flags)
#2 [条件] 第 219 行：if (create_branch(&instr, addr, target, flags))
#3 [出口] 第 219 行：return -ERANGE;
#4 [调用者传值] 第 28 行：err = patch_branch(tramp, target, 0);
#5 [使用] 第 222 行：return patch_instruction(addr, instr);
判断语句是 #2。
可以点名要定义的函数：create_branch, patch_branch, patch_instruction
```

函数源码（第 215～223 行）：

```c
  215  int patch_branch(u32 *addr, unsigned long target, int flags)
  216  {
  217  	ppc_inst_t instr;
  218  
  219  	if (create_branch(&instr, addr, target, flags))
  220  		return -ERANGE;
  221  
  222  	return patch_instruction(addr, instr);
  223  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/kernel/static_call.c:8:arch_static_call_transform` 第 28 行：`err = patch_branch(tramp, target, 0);`

## M22  net/ax25/af_ax25.c:708:ax25_getsockopt（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：net/ax25/af_ax25.c
候选值：optlen
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 708 行：static int ax25_getsockopt(struct socket *sock, int level, int optname, char __user *optval, int __user *optlen)
#2 [条件] 第 720 行：if (get_user(maxlen, optlen))
#3 [出口] 第 720 行：return -EFAULT;
#4 [使用] 第 797 行：if (put_user(length, optlen)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 706～801 行）：

```c
  706  static int ax25_getsockopt(struct socket *sock, int level, int optname,
  707  	char __user *optval, int __user *optlen)
  708  {
  709  	struct sock *sk = sock->sk;
  710  	ax25_cb *ax25;
  711  	struct ax25_dev *ax25_dev;
  712  	char devname[IFNAMSIZ];
  713  	void *valptr;
  714  	int val = 0;
  715  	int maxlen, length;
  716  
  717  	if (level != SOL_AX25)
  718  		return -ENOPROTOOPT;
  719  
  720  	if (get_user(maxlen, optlen))
  721  		return -EFAULT;
  722  
  723  	if (maxlen < 1)
  724  		return -EFAULT;
  725  
  726  	valptr = &val;
  727  	length = min_t(unsigned int, maxlen, sizeof(int));
  728  
  729  	lock_sock(sk);
  730  	ax25 = sk_to_ax25(sk);
  731  
  732  	switch (optname) {
  733  	case AX25_WINDOW:
  734  		val = ax25->window;
  735  		break;
  736  
  737  	case AX25_T1:
  738  		val = ax25->t1 / HZ;
  739  		break;
  740  
  741  	case AX25_T2:
  742  		val = ax25->t2 / HZ;
  743  		break;
  744  
  745  	case AX25_N2:
  746  		val = ax25->n2;
  747  		break;
  748  
  749  	case AX25_T3:
  750  		val = ax25->t3 / HZ;
  751  		break;
  752  
  753  	case AX25_IDLE:
  754  		val = ax25->idle / (60 * HZ);
  755  		break;
  756  
  757  	case AX25_BACKOFF:
  758  		val = ax25->backoff;
  759  		break;
  760  
  761  	case AX25_EXTSEQ:
  762  		val = (ax25->modulus == AX25_EMODULUS);
  763  		break;
  764  
  765  	case AX25_PIDINCL:
  766  		val = ax25->pidincl;
  767  		break;
  768  
  769  	case AX25_IAMDIGI:
  770  		val = ax25->iamdigi;
  771  		break;
  772  
  773  	case AX25_PACLEN:
  774  		val = ax25->paclen;
  775  		break;
  776  
  777  	case SO_BINDTODEVICE:
  778  		ax25_dev = ax25->ax25_dev;
  779  
  780  		if (ax25_dev != NULL && ax25_dev->dev != NULL) {
  781  			strscpy(devname, ax25_dev->dev->name, sizeof(devname));
  782  			length = strlen(devname) + 1;
  783  		} else {
  784  			*devname = '\0';
  785  			length = 1;
  786  		}
  787  
  788  		valptr = devname;
  789  		break;
  790  
  791  	default:
  792  		release_sock(sk);
  793  		return -ENOPROTOOPT;
  794  	}
  795  	release_sock(sk);
  796  
  797  	if (put_user(length, optlen))
  798  		return -EFAULT;
  799  
  800  	return copy_to_user(optval, valptr, length) ? -EFAULT : 0;
  801  }
```

## M23  drivers/hid/uhid.c:421:uhid_event_from_user（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/hid/uhid.c
候选值：buffer
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 421 行：static int uhid_event_from_user(const char __user *buffer, size_t len, struct uhid_event *event)
#2 [条件] 第 425 行：if (get_user(type, buffer))
#3 [出口] 第 425 行：return -EFAULT;
#4 [调用者传值] 第 739 行：ret = uhid_event_from_user(buffer, len, &uhid->input_buf);
#5 [使用] 第 440 行：buffer += sizeof(type);
#6 [使用] 第 442 行：if (copy_from_user(compat, buffer, min(len, sizeof(*compat)))) {
#7 [使用] 第 473 行：if (copy_from_user(event, buffer, min(len, sizeof(*event)))) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：copy_from_user, uhid_event_from_user
```

函数源码（第 419～477 行）：

```c
  419  static int uhid_event_from_user(const char __user *buffer, size_t len,
  420  				struct uhid_event *event)
  421  {
  422  	if (in_compat_syscall()) {
  423  		u32 type;
  424  
  425  		if (get_user(type, buffer))
  426  			return -EFAULT;
  427  
  428  		if (type == UHID_CREATE) {
  429  			/*
  430  			 * This is our messed up request with compat pointer.
  431  			 * It is largish (more than 256 bytes) so we better
  432  			 * allocate it from the heap.
  433  			 */
  434  			struct uhid_create_req_compat *compat;
  435  
  436  			compat = kzalloc(sizeof(*compat), GFP_KERNEL);
  437  			if (!compat)
  438  				return -ENOMEM;
  439  
  440  			buffer += sizeof(type);
  441  			len -= sizeof(type);
  442  			if (copy_from_user(compat, buffer,
  443  					   min(len, sizeof(*compat)))) {
  444  				kfree(compat);
  445  				return -EFAULT;
  446  			}
  447  
  448  			/* Shuffle the data over to proper structure */
  449  			event->type = type;
  450  
  451  			memcpy(event->u.create.name, compat->name,
  452  				sizeof(compat->name));
  453  			memcpy(event->u.create.phys, compat->phys,
  454  				sizeof(compat->phys));
  455  			memcpy(event->u.create.uniq, compat->uniq,
  456  				sizeof(compat->uniq));
  457  
  458  			event->u.create.rd_data = compat_ptr(compat->rd_data);
  459  			event->u.create.rd_size = compat->rd_size;
  460  
  461  			event->u.create.bus = compat->bus;
  462  			event->u.create.vendor = compat->vendor;
  463  			event->u.create.product = compat->product;
  464  			event->u.create.version = compat->version;
  465  			event->u.create.country = compat->country;
  466  
  467  			kfree(compat);
  468  			return 0;
  469  		}
  470  		/* All others can be copied directly */
  471  	}
  472  
  473  	if (copy_from_user(event, buffer, min(len, sizeof(*event))))
  474  		return -EFAULT;
  475  
  476  	return 0;
  477  }
```

调用者（继承来的，只列一层）：

- `drivers/hid/uhid.c:723:uhid_char_write` 第 739 行：`ret = uhid_event_from_user(buffer, len, &uhid->input_buf);`

## M24  include/linux/pagemap.h:564:folio_flush_mapping（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：include/linux/pagemap.h
候选值：folio
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 564 行：static inline struct address_space *folio_flush_mapping(struct folio *folio)
#2 [条件] 第 565 行：if (unlikely(folio_test_swapcache(folio)))
#3 [出口] 第 565 行：return NULL;
#4 [调用者传值] 第 353 行：mapping = folio_flush_mapping(folio);
#5 [使用] 第 568 行：return folio_mapping(folio);
判断语句是 #2。
可以点名要定义的函数：folio_flush_mapping, folio_mapping, folio_test_swapcache
```

函数源码（第 563～569 行）：

```c
  563  static inline struct address_space *folio_flush_mapping(struct folio *folio)
  564  {
  565  	if (unlikely(folio_test_swapcache(folio)))
  566  		return NULL;
  567  
  568  	return folio_mapping(folio);
  569  }
```

调用者（继承来的，只列一层）：

- `arch/arm/mm/flush.c:337:flush_dcache_folio` 第 353 行：`mapping = folio_flush_mapping(folio);`

## M25  drivers/gpu/drm/drm_vm.c:524:drm_mmap_locked（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/gpu/drm/drm_vm.c
候选值：vma
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 524 行：static int drm_mmap_locked(struct file *filp, struct vm_area_struct *vma)
#2 [条件] 第 598 行：if (io_remap_pfn_range(vma, vma->vm_start, (map->offset + offset) >> PAGE_SHIFT, vma->vm_end - vma->vm_start, vma->vm_page_prot))
#3 [出口] 第 601 行：return -EAGAIN;
#4 [调用者传值] 第 647 行：ret = drm_mmap_locked(filp, vma);
#5 [使用] 第 603 行：DRM_DEBUG(" Type = %d; start = 0x%lx, end = 0x%lx," " offset = 0x%llx\n", map->type, vma->vm_start, vma->vm_end, (unsigned long long)(map->offset + offset));
#6 [使用] 第 608 行：vma->vm_ops = &drm_vm_ops;
#7 [使用] 第 610 行：case _DRM_CONSISTENT: if (remap_pfn_range(vma, vma->vm_start, page_to_pfn(virt_to_page(map->handle)), vma->vm_end - vma->vm_start, vma->vm_page_prot)) return -EAGAIN;
#8 [使用] 第 617 行：vma->vm_page_prot = drm_dma_prot(map->type, vma);
#9 [使用] 第 619 行：case _DRM_SHM: vma->vm_ops = &drm_vm_shm_ops;
#10 [使用] 第 621 行：vma->vm_private_data = (void *)map;
#11 [使用] 第 623 行：case _DRM_SCATTER_GATHER: vma->vm_ops = &drm_vm_sg_ops;
#12 [使用] 第 625 行：vma->vm_private_data = (void *)map;
判断语句是 #2。
可以点名要定义的函数：drm_dma_prot, drm_mmap_locked, io_remap_pfn_range, remap_pfn_range
```

函数源码（第 523～635 行）：

```c
  523  static int drm_mmap_locked(struct file *filp, struct vm_area_struct *vma)
  524  {
  525  	struct drm_file *priv = filp->private_data;
  526  	struct drm_device *dev = priv->minor->dev;
  527  	struct drm_local_map *map = NULL;
  528  	resource_size_t offset = 0;
  529  	struct drm_hash_item *hash;
  530  
  531  	DRM_DEBUG("start = 0x%lx, end = 0x%lx, page offset = 0x%lx\n",
  532  		  vma->vm_start, vma->vm_end, vma->vm_pgoff);
  533  
  534  	if (!priv->authenticated)
  535  		return -EACCES;
  536  
  537  	/* We check for "dma". On Apple's UniNorth, it's valid to have
  538  	 * the AGP mapped at physical address 0
  539  	 * --BenH.
  540  	 */
  541  	if (!vma->vm_pgoff
  542  #if IS_ENABLED(CONFIG_AGP)
  543  	    && (!dev->agp
  544  		|| dev->agp->agp_info.device->vendor != PCI_VENDOR_ID_APPLE)
  545  #endif
  546  	    )
  547  		return drm_mmap_dma(filp, vma);
  548  
  549  	if (drm_ht_find_item(&dev->map_hash, vma->vm_pgoff, &hash)) {
  550  		DRM_ERROR("Could not find map\n");
  551  		return -EINVAL;
  552  	}
  553  
  554  	map = drm_hash_entry(hash, struct drm_map_list, hash)->map;
  555  	if (!map || ((map->flags & _DRM_RESTRICTED) && !capable(CAP_SYS_ADMIN)))
  556  		return -EPERM;
  557  
  558  	/* Check for valid size. */
  559  	if (map->size < vma->vm_end - vma->vm_start)
  560  		return -EINVAL;
  561  
  562  	if (!capable(CAP_SYS_ADMIN) && (map->flags & _DRM_READ_ONLY)) {
  563  		vma->vm_flags &= ~(VM_WRITE | VM_MAYWRITE);
  564  #if defined(__i386__) || defined(__x86_64__)
  565  		pgprot_val(vma->vm_page_prot) &= ~_PAGE_RW;
  566  #else
  567  		/* Ye gads this is ugly.  With more thought
  568  		   we could move this up higher and use
  569  		   `protection_map' instead.  */
  570  		vma->vm_page_prot =
  571  		    __pgprot(pte_val
  572  			     (pte_wrprotect
  573  			      (__pte(pgprot_val(vma->vm_page_prot)))));
  574  #endif
  575  	}
  576  
  577  	switch (map->type) {
  578  #if !defined(__arm__)
  579  	case _DRM_AGP:
  580  		if (dev->agp && dev->agp->cant_use_aperture) {
  581  			/*
  582  			 * On some platforms we can't talk to bus dma address from the CPU, so for
  583  			 * memory of type DRM_AGP, we'll deal with sorting out the real physical
  584  			 * pages and mappings in fault()
  585  			 */
  586  #if defined(__powerpc__)
  587  			vma->vm_page_prot = pgprot_noncached(vma->vm_page_prot);
  588  #endif
  589  			vma->vm_ops = &drm_vm_ops;
  590  			break;
  591  		}
  592  		fallthrough;	/* to _DRM_FRAME_BUFFER... */
  593  #endif
  594  	case _DRM_FRAME_BUFFER:
  595  	case _DRM_REGISTERS:
  596  		offset = drm_core_get_reg_ofs(dev);
  597  		vma->vm_page_prot = drm_io_prot(map, vma);
  598  		if (io_remap_pfn_range(vma, vma->vm_start,
  599  				       (map->offset + offset) >> PAGE_SHIFT,
  600  				       vma->vm_end - vma->vm_start,
  601  				       vma->vm_page_prot))
  602  			return -EAGAIN;
  603  		DRM_DEBUG("   Type = %d; start = 0x%lx, end = 0x%lx,"
  604  			  " offset = 0x%llx\n",
  605  			  map->type,
  606  			  vma->vm_start, vma->vm_end, (unsigned long long)(map->offset + offset));
  607  
  608  		vma->vm_ops = &drm_vm_ops;
  609  		break;
  610  	case _DRM_CONSISTENT:
  611  		/* Consistent memory is really like shared memory. But
  612  		 * it's allocated in a different way, so avoid fault */
  613  		if (remap_pfn_range(vma, vma->vm_start,
  614  		    page_to_pfn(virt_to_page(map->handle)),
  615  		    vma->vm_end - vma->vm_start, vma->vm_page_prot))
  616  			return -EAGAIN;
  617  		vma->vm_page_prot = drm_dma_prot(map->type, vma);
  618  		fallthrough;	/* to _DRM_SHM */
  619  	case _DRM_SHM:
  620  		vma->vm_ops = &drm_vm_shm_ops;
  621  		vma->vm_private_data = (void *)map;
  622  		break;
  623  	case _DRM_SCATTER_GATHER:
  624  		vma->vm_ops = &drm_vm_sg_ops;
  625  		vma->vm_private_data = (void *)map;
  626  		vma->vm_page_prot = drm_dma_prot(map->type, vma);
  627  		break;
  628  	default:
  629  		return -EINVAL;	/* This should never happen. */
  630  	}
  631  	vma->vm_flags |= VM_DONTEXPAND | VM_DONTDUMP;
  632  
  633  	drm_vm_open_locked(dev, vma);
  634  	return 0;
  635  }
```

调用者（继承来的，只列一层）：

- `drivers/gpu/drm/drm_vm.c:638:drm_legacy_mmap` 第 647 行：`ret = drm_mmap_locked(filp, vma);`

## M26  kernel/sched/fair.c:12447:sched_balance_find_dst_group（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：kernel/sched/fair.c
候选值：p
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 12447 行：sched_balance_find_dst_group(struct sched_domain *sd, struct task_struct *p, int this_cpu)
#2 [条件] 第 12566 行：if (cpu_to_node(this_cpu) == p->numa_preferred_nid)
#3 [出口] 第 12566 行：return NULL;
#4 [调用者传值] 第 8531 行：group = sched_balance_find_dst_group(sd, p, cpu);
#5 [使用] 第 12570 行：if (cpu_to_node(idlest_cpu) == p->numa_preferred_nid) return idlest;
#6 [使用] 第 12572 行：#endif if (p->nr_cpus_allowed != NR_CPUS) {
#7 [使用] 第 12583 行：unsigned int w = cpumask_weight_and(p->cpus_ptr, sched_group_span(local));
判断语句是 #2。
可以点名要定义的函数：cpu_to_node, cpumask_weight_and, sched_balance_find_dst_group
```

函数源码（第 12446～12565 行，已截断）：

```c
12446  sched_balance_find_dst_group(struct sched_domain *sd, struct task_struct *p, int this_cpu)
12447  {
12448  	struct sched_group *idlest = NULL, *local = NULL, *group = sd->groups;
12449  	struct sg_lb_stats local_sgs, tmp_sgs;
12450  	struct sg_lb_stats *sgs;
12451  	unsigned long imbalance;
12452  	struct sg_lb_stats idlest_sgs = {
12453  			.avg_load = UINT_MAX,
12454  			.group_type = group_overloaded,
12455  	};
12456  
12457  	do {
12458  		int local_group;
12459  
12460  		/* Skip over this group if it has no CPUs allowed */
12461  		if (!cpumask_intersects(sched_group_span(group),
12462  					p->cpus_ptr))
12463  			continue;
12464  
12465  		/* Skip over this group if no cookie matched */
12466  		if (!sched_group_cookie_match(cpu_rq(this_cpu), p, group))
12467  			continue;
12468  
12469  		local_group = cpumask_test_cpu(this_cpu,
12470  					       sched_group_span(group));
12471  
12472  		if (local_group) {
12473  			sgs = &local_sgs;
12474  			local = group;
12475  		} else {
12476  			sgs = &tmp_sgs;
12477  		}
12478  
12479  		update_sg_wakeup_stats(sd, group, sgs, p);
12480  
12481  		if (!local_group && update_pick_idlest(idlest, &idlest_sgs, group, sgs)) {
12482  			idlest = group;
12483  			idlest_sgs = *sgs;
12484  		}
12485  
12486  	} while (group = group->next, group != sd->groups);
12487  
12488  
12489  	/* There is no idlest group to push tasks to */
12490  	if (!idlest)
12491  		return NULL;
12492  
12493  	/* The local group has been skipped because of CPU affinity */
12494  	if (!local)
12495  		return idlest;
12496  
12497  	/*
12498  	 * If the local group is idler than the selected idlest group
12499  	 * don't try and push the task.
12500  	 */
12501  	if (local_sgs.group_type < idlest_sgs.group_type)
12502  		return NULL;
12503  
12504  	/*
12505  	 * If the local group is busier than the selected idlest group
12506  	 * try and push the task.
12507  	 */
12508  	if (local_sgs.group_type > idlest_sgs.group_type)
12509  		return idlest;
12510  
12511  	switch (local_sgs.group_type) {
12512  	case group_overloaded:
12513  	case group_fully_busy:
12514  
12515  		/* Calculate allowed imbalance based on load */
12516  		imbalance = scale_load_down(NICE_0_LOAD) *
12517  				(sd->imbalance_pct-100) / 100;
12518  
12519  		/*
12520  		 * When comparing groups across NUMA domains, it's possible for
12521  		 * the local domain to be very lightly loaded relative to the
12522  		 * remote domains but "imbalance" skews the comparison making
12523  		 * remote CPUs look much more favourable. When considering
12524  		 * cross-domain, add imbalance to the load on the remote node
12525  		 * and consider staying local.
12526  		 */
12527  
12528  		if ((sd->flags & SD_NUMA) &&
12529  		    ((idlest_sgs.avg_load + imbalance) >= local_sgs.avg_load))
12530  			return NULL;
12531  
12532  		/*
12533  		 * If the local group is less loaded than the selected
12534  		 * idlest group don't try and push any tasks.
12535  		 */
12536  		if (idlest_sgs.avg_load >= (local_sgs.avg_load + imbalance))
12537  			return NULL;
12538  
12539  		if (100 * local_sgs.avg_load <= sd->imbalance_pct * idlest_sgs.avg_load)
12540  			return NULL;
12541  		break;
12542  
12543  	case group_llc_balance:
12544  	case group_imbalanced:
12545  	case group_asym_packing:
12546  	case group_smt_balance:
12547  		/* Those type are not used in the slow wakeup path */
12548  		return NULL;
12549  
12550  	case group_misfit_task:
12551  		/* Select group with the highest max capacity */
12552  		if (local->sgc->max_capacity >= idlest->sgc->max_capacity)
12553  			return NULL;
12554  		break;
12555  
12556  	case group_has_spare:
12557  #ifdef CONFIG_NUMA
12558  		if (sd->flags & SD_NUMA) {
12559  			int imb_numa_nr = sd->imb_numa_nr;
12560  #ifdef CONFIG_NUMA_BALANCING
12561  			int idlest_cpu;
12562  			/*
12563  			 * If there is spare capacity at NUMA, try to select
12564  			 * the preferred node
12565  			 */
```

调用者（继承来的，只列一层）：

- `kernel/sched/fair.c:8508:sched_balance_find_dst_cpu` 第 8531 行：`group = sched_balance_find_dst_group(sd, p, cpu);`
- `kernel/sched/fair.c:8508:sched_balance_find_dst_cpu` 第 8531 行：`group = sched_balance_find_dst_group(sd, p, cpu);`

## M27  arch/x86/kernel/cpu/mce/amd.c:137:smca_get_long_name（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/cpu/mce/amd.c
候选值：t
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 137 行：const char *smca_get_long_name(enum smca_bank_types t)
#2 [条件] 第 138 行：if (t >= N_SMCA_BANK_TYPES)
#3 [出口] 第 138 行：return NULL;
#4 [使用] 第 141 行：return smca_names[t].long_name;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 136～142 行）：

```c
  136  const char *smca_get_long_name(enum smca_bank_types t)
  137  {
  138  	if (t >= N_SMCA_BANK_TYPES)
  139  		return NULL;
  140  
  141  	return smca_names[t].long_name;
  142  }
```

## M28  drivers/watchdog/ar7_wdt.c:203:ar7_wdt_ioctl（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/watchdog/ar7_wdt.c
候选值：arg
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 203 行：static long ar7_wdt_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
#2 [条件] 第 220 行：if (put_user(0, (int *)arg))
#3 [出口] 第 220 行：return -EFAULT;
#4 [使用] 第 226 行：case WDIOC_SETTIMEOUT: if (get_user(new_margin, (int *)arg)) return -EFAULT;
#5 [使用] 第 237 行：case WDIOC_GETTIMEOUT: if (put_user(margin, (int *)arg)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 201～244 行）：

```c
  201  static long ar7_wdt_ioctl(struct file *file,
  202  					unsigned int cmd, unsigned long arg)
  203  {
  204  	static const struct watchdog_info ident = {
  205  		.identity = LONGNAME,
  206  		.firmware_version = 1,
  207  		.options = (WDIOF_SETTIMEOUT | WDIOF_KEEPALIVEPING |
  208  						WDIOF_MAGICCLOSE),
  209  	};
  210  	int new_margin;
  211  
  212  	switch (cmd) {
  213  	case WDIOC_GETSUPPORT:
  214  		if (copy_to_user((struct watchdog_info *)arg, &ident,
  215  				sizeof(ident)))
  216  			return -EFAULT;
  217  		return 0;
  218  	case WDIOC_GETSTATUS:
  219  	case WDIOC_GETBOOTSTATUS:
  220  		if (put_user(0, (int *)arg))
  221  			return -EFAULT;
  222  		return 0;
  223  	case WDIOC_KEEPALIVE:
  224  		ar7_wdt_kick(1);
  225  		return 0;
  226  	case WDIOC_SETTIMEOUT:
  227  		if (get_user(new_margin, (int *)arg))
  228  			return -EFAULT;
  229  		if (new_margin < 1)
  230  			return -EINVAL;
  231  
  232  		spin_lock(&wdt_lock);
  233  		ar7_wdt_update_margin(new_margin);
  234  		ar7_wdt_kick(1);
  235  		spin_unlock(&wdt_lock);
  236  		fallthrough;
  237  	case WDIOC_GETTIMEOUT:
  238  		if (put_user(margin, (int *)arg))
  239  			return -EFAULT;
  240  		return 0;
  241  	default:
  242  		return -ENOTTY;
  243  	}
  244  }
```

## M29  arch/powerpc/kernel/hw_breakpoint.c:321:arch_reserve_bp_slot（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/hw_breakpoint.c
候选值：bp
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 321 行：int arch_reserve_bp_slot(struct perf_event *bp)
#2 [条件] 第 326 行：if (all_cpu_bps_check(bp))
#3 [出口] 第 326 行：return -ENOSPC;
#4 [调用者传值] 第 616 行：ret = arch_reserve_bp_slot(bp);
#5 [使用] 第 329 行：if (same_task_bps_check(bp)) return -ENOSPC;
#6 [使用] 第 332 行：return task_bps_add(bp);
#7 [使用] 第 336 行：if (is_kernel_addr(bp->attr.bp_addr)) return 0;
#8 [使用] 第 339 行：if (bp->hw.target && bp->cpu == -1) {
#9 [使用] 第 340 行：if (same_task_bps_check(bp)) return -ENOSPC;
#10 [使用] 第 343 行：return task_bps_add(bp);
#11 [使用] 第 344 行：else if (!bp->hw.target && bp->cpu != -1) {
#12 [使用] 第 345 行：if (all_task_bps_check(bp)) return -ENOSPC;
判断语句是 #2。
可以点名要定义的函数：all_cpu_bps_check, all_task_bps_check, arch_reserve_bp_slot, same_task_bps_check, task_bps_add
```

函数源码（第 320～362 行）：

```c
  320  int arch_reserve_bp_slot(struct perf_event *bp)
  321  {
  322  	int ret;
  323  
  324  	/* ptrace breakpoint */
  325  	if (is_ptrace_bp(bp)) {
  326  		if (all_cpu_bps_check(bp))
  327  			return -ENOSPC;
  328  
  329  		if (same_task_bps_check(bp))
  330  			return -ENOSPC;
  331  
  332  		return task_bps_add(bp);
  333  	}
  334  
  335  	/* perf breakpoint */
  336  	if (is_kernel_addr(bp->attr.bp_addr))
  337  		return 0;
  338  
  339  	if (bp->hw.target && bp->cpu == -1) {
  340  		if (same_task_bps_check(bp))
  341  			return -ENOSPC;
  342  
  343  		return task_bps_add(bp);
  344  	} else if (!bp->hw.target && bp->cpu != -1) {
  345  		if (all_task_bps_check(bp))
  346  			return -ENOSPC;
  347  
  348  		return cpu_bps_add(bp);
  349  	}
  350  
  351  	if (same_task_bps_check(bp))
  352  		return -ENOSPC;
  353  
  354  	ret = cpu_bps_add(bp);
  355  	if (ret)
  356  		return ret;
  357  	ret = task_bps_add(bp);
  358  	if (ret)
  359  		cpu_bps_remove(bp);
  360  
  361  	return ret;
  362  }
```

调用者（继承来的，只列一层）：

- `kernel/events/hw_breakpoint.c:593:__reserve_bp_slot` 第 616 行：`ret = arch_reserve_bp_slot(bp);`

## M30  mm/page_table_check.c:200:page_table_check_pte_flags（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：mm/page_table_check.c
候选值：pte
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 200 行：static void page_table_check_pte_flags(pte_t pte)
#2 [条件] 第 202 行：WARN_ON_ONCE(pte_uffd(pte) && pte_write(pte))
#3 [调用者传值] 第 218 行：page_table_check_pte_flags(pte);
#4 [使用] 第 203 行：else if (pte_swp_uffd(pte)) {
#5 [使用] 第 204 行：const softleaf_t entry = softleaf_from_pte(pte);
判断语句是 #2。
可以点名要定义的函数：page_table_check_pte_flags, pte_swp_uffd, pte_uffd, pte_write, softleaf_from_pte
```

函数源码（第 199～208 行）：

```c
  199  static void page_table_check_pte_flags(pte_t pte)
  200  {
  201  	if (pte_present(pte)) {
  202  		WARN_ON_ONCE(pte_uffd(pte) && pte_write(pte));
  203  	} else if (pte_swp_uffd(pte)) {
  204  		const softleaf_t entry = softleaf_from_pte(pte);
  205  
  206  		WARN_ON_ONCE(softleaf_cached_writable(entry));
  207  	}
  208  }
```

调用者（继承来的，只列一层）：

- `mm/page_table_check.c:212:__page_table_check_ptes_set` 第 218 行：`page_table_check_pte_flags(pte);`
