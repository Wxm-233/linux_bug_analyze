# 审查包

每一簇是静态分析器在 Linux df2908090cda（v7.3-rc2）上报出的一组候选。请判断它是不是真实缺陷。


## Q01

- 涉及构建：powerpc, x86_64
- 候选：`include/linux/filter.h:775` 函数 `__bpf_prog_run`，架构 `-`，检查 `类型一致性检查`，特征 `A|arg:u64_stats_add#1|duration`
  - 资源：传给 u64_stats_add() 第 2 个参数的值 `duration`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 x86_64，include/linux/filter.h:756 __bpf_prog_run 第 770 行，调用 `sched_clock` → arch/x86/kernel/tsc.c:293；守卫 ['包住（then）：static_branch_unlikely(&bpf_stats_enabled_key)']；配置 ['__LINUX_FILTER_H__']
  - 证据：构建 powerpc，include/linux/filter.h:756 __bpf_prog_run 第 770 行，调用 `sched_clock` → arch/powerpc/kernel/time.c:680；守卫 ['包住（then）：static_branch_unlikely(&bpf_stats_enabled_key)']；配置 ['__LINUX_FILTER_H__']

```c
// include/linux/filter.h
  757   					  const void *ctx,
  758   					  bpf_dispatcher_fn dfunc)
  759   {
  760   	u32 ret;
  761   
  762   	cant_migrate();
  763   	if (static_branch_unlikely(&bpf_stats_enabled_key)) {
  764   		struct bpf_prog_stats *stats;
  765   		u64 duration, start = sched_clock();
  766   		unsigned long flags;
  767   
  768   		ret = dfunc(ctx, prog->insnsi, prog->bpf_func);
  769   
  770   		duration = sched_clock() - start;
  771   		if (likely(prog->stats)) {
  772   			stats = this_cpu_ptr(prog->stats);
  773   			flags = u64_stats_update_begin_irqsave(&stats->syncp);
  774   			u64_stats_inc(&stats->cnt);
  775>> 			u64_stats_add(&stats->nsecs, duration);
  776   			u64_stats_update_end_irqrestore(&stats->syncp, flags);
  777   		}
  778   	} else {
  779   		ret = dfunc(ctx, prog->insnsi, prog->bpf_func);
  780   	}
  781   	return ret;
  782   }
  783   
  784   static __always_inline u32 bpf_prog_run(const struct bpf_prog *prog, const void *ctx)
  785   {
  786   	return __bpf_prog_run(prog, ctx, bpf_dispatcher_nop_func);
  787   }
```
- 候选：`kernel/bpf/trampoline.c:1321` 函数 `__update_prog_stats`，架构 `-`，检查 `类型一致性检查`，特征 `A|arg:u64_stats_add#1|duration`
  - 资源：传给 u64_stats_add() 第 2 个参数的值 `duration`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 powerpc，kernel/bpf/trampoline.c:1304 __update_prog_stats 第 1317 行，调用 `sched_clock` → arch/powerpc/kernel/time.c:680；守卫 ['提前返回：start <= NO_START_TIME']；配置 []

```c
// kernel/bpf/trampoline.c
 1303   
 1304   static void notrace __update_prog_stats(struct bpf_prog *prog, u64 start)
 1305   {
 1306   	struct bpf_prog_stats *stats;
 1307   	unsigned long flags;
 1308   	u64 duration;
 1309   
 1310   	/*
 1311   	 * static_key could be enabled in __bpf_prog_enter* and disabled in
 1312   	 * __bpf_prog_exit*. And vice versa. Check that 'start' is valid.
 1313   	 */
 1314   	if (start <= NO_START_TIME)
 1315   		return;
 1316   
 1317   	duration = sched_clock() - start;
 1318   	stats = this_cpu_ptr(prog->stats);
 1319   	flags = u64_stats_update_begin_irqsave(&stats->syncp);
 1320   	u64_stats_inc(&stats->cnt);
 1321>> 	u64_stats_add(&stats->nsecs, duration);
 1322   	u64_stats_update_end_irqrestore(&stats->syncp, flags);
 1323   }
 1324   
 1325   static __always_inline void notrace update_prog_stats(struct bpf_prog *prog,
 1326   						      u64 start)
 1327   {
 1328   	if (static_branch_unlikely(&bpf_stats_enabled_key))
 1329   		__update_prog_stats(prog, start);
 1330   }
 1331   
 1332   static void notrace __bpf_prog_exit_recur(struct bpf_prog *prog, u64 start,
 1333   					  struct bpf_tramp_run_ctx *run_ctx)
```

## Q02

- 涉及构建：powerpc
- 候选：`kernel/watchdog.c:664` 函数 `get_timestamp`，架构 `-`，检查 `类型一致性检查`，特征 `A|return:return|running_clock()>>30LL`
  - 资源：返回值 `running_clock()>>30LL`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 powerpc，kernel/watchdog.c:662 get_timestamp 第 664 行，调用 `running_clock` → arch/powerpc/kernel/time.c:699；守卫 []；配置 ['CONFIG_SOFTLOCKUP_DETECTOR']

```c
// kernel/watchdog.c
  646    * Hard-lockup warnings should be triggered after just a few seconds. Soft-
  647    * lockups can have false positives under extreme conditions. So we generally
  648    * want a higher threshold for soft lockups than for hard lockups. So we couple
  649    * the thresholds with a factor: we make the soft threshold twice the amount of
  650    * time the hard threshold is.
  651    */
  652   static int get_softlockup_thresh(void)
  653   {
  654   	return watchdog_thresh * 2;
  655   }
  656   
  657   /*
  658    * Returns seconds, approximately.  We don't need nanosecond
  659    * resolution, and we don't need to waste time with a big divide when
  660    * 2^30ns == 1.074s.
  661    */
  662   static unsigned long get_timestamp(void)
  663   {
  664>> 	return running_clock() >> 30LL;  /* 2^30 ~= 10^9 */
  665   }
  666   
  667   static void set_sample_period(void)
  668   {
  669   	/*
  670   	 * convert watchdog_thresh from seconds to ns
  671   	 * the divide by 5 is to give hrtimer several chances (two
  672   	 * or three with the current relation between the soft
  673   	 * and hard thresholds) to increment before the
  674   	 * hardlockup detector generates a warning
  675   	 */
  676   	sample_period = get_softlockup_thresh() * ((u64)NSEC_PER_SEC / NUM_SAMPLE_PERIODS);
```

## Q03

- 涉及构建：arm, arm64, powerpc, riscv, x86_64
- 候选：`mm/huge_memory.c:1840` 函数 `touch_pmd`，架构 `-`，检查 `实现一致性检查`，特征 `dom|pmd_mkyoung|*pmd`
  - 资源：页表项 `*pmd`（交给 pmd_mkyoung()）；要观察的性质：调用 pmd_mkyoung() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）；不算问题的情况：调用前已确认是 present 项
  - 证据：构建 riscv，mm/huge_memory.c:1835 touch_pmd 第 1840 行，调用 `pmd_mkyoung` → arch/riscv/include/asm/pgtable.h:851；守卫 []；配置 []
  - 证据：构建 arm64，mm/huge_memory.c:1835 touch_pmd 第 1840 行，宏 `pmd_mkyoung` → arch/arm64/include/asm/pgtable.h:593；守卫 []；配置 []
  - 证据：构建 x86_64，mm/huge_memory.c:1835 touch_pmd 第 1840 行，调用 `pmd_mkyoung` → arch/x86/include/asm/pgtable.h:574；守卫 []；配置 []
  - 证据：构建 arm，mm/huge_memory.c:1835 touch_pmd 第 1840 行，调用 `pmd_mkyoung` → arch/arm/include/asm/pgtable-3level.h:206；守卫 []；配置 []
  - 证据：构建 powerpc，mm/huge_memory.c:1835 touch_pmd 第 1840 行，宏 `pmd_mkyoung` → arch/powerpc/include/asm/book3s/64/pgtable.h:1055；守卫 []；配置 []

```c
// mm/huge_memory.c
 1822   }
 1823   EXPORT_SYMBOL_GPL(vmf_insert_folio_pud);
 1824   #endif /* CONFIG_HAVE_ARCH_TRANSPARENT_HUGEPAGE_PUD */
 1825   
 1826   /**
 1827    * touch_pmd - Mark page table pmd entry as accessed and dirty (for write)
 1828    * @vma: The VMA covering @addr
 1829    * @addr: The virtual address
 1830    * @pmd: pmd pointer into the page table mapping @addr
 1831    * @write: Whether it's a write access
 1832    *
 1833    * Return: whether the pmd entry is changed
 1834    */
 1835   bool touch_pmd(struct vm_area_struct *vma, unsigned long addr,
 1836   	       pmd_t *pmd, bool write)
 1837   {
 1838   	pmd_t entry;
 1839   
 1840>> 	entry = pmd_mkyoung(*pmd);
 1841   	if (write)
 1842   		entry = pmd_mkdirty(entry);
 1843   	if (pmdp_set_access_flags(vma, addr & HPAGE_PMD_MASK,
 1844   				  pmd, entry, write)) {
 1845   		update_mmu_cache_pmd(vma, addr, pmd);
 1846   		return true;
 1847   	}
 1848   
 1849   	return false;
 1850   }
 1851   
 1852   static void copy_huge_non_present_pmd(
```

## Q04

- 涉及构建：arm, x86_64
- 候选：`fs/proc/vmcore.c:616` 函数 `mmap_vmcore`，架构 `-`，检查 `类型一致性检查`，特征 `A|arg:remap_pfn_range#2|pfn`
  - 资源：传给 remap_pfn_range() 第 3 个参数的值 `pfn`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 x86_64，fs/proc/vmcore.c:591 mmap_vmcore 第 615 行，调用 `__phys_addr_nodebug` → arch/x86/include/asm/page_64.h:23；守卫 ['包住（then）：start < elfcorebuf_sz', '提前返回：size > vmcore_size || end > vmcore_size', '提前返回：vma->vm_flags & (VM_WRITE | VM_EXEC)']；配置 ['CONFIG_MMU']
  - 证据：构建 arm，fs/proc/vmcore.c:591 mmap_vmcore 第 615 行，调用 `__virt_to_phys_nodebug` → arch/arm/include/asm/memory.h:247；守卫 ['包住（then）：start < elfcorebuf_sz', '提前返回：size > vmcore_size || end > vmcore_size', '提前返回：vma->vm_flags & (VM_WRITE | VM_EXEC)']；配置 ['CONFIG_MMU']

```c
// fs/proc/vmcore.c
  598   	end = start + size;
  599   
  600   	if (size > vmcore_size || end > vmcore_size)
  601   		return -EINVAL;
  602   
  603   	if (vma->vm_flags & (VM_WRITE | VM_EXEC))
  604   		return -EPERM;
  605   
  606   	vm_flags_mod(vma, VM_MIXEDMAP, VM_MAYWRITE | VM_MAYEXEC);
  607   	vma->vm_ops = &vmcore_mmap_ops;
  608   
  609   	len = 0;
  610   
  611   	if (start < elfcorebuf_sz) {
  612   		u64 pfn;
  613   
  614   		tsz = min(elfcorebuf_sz - (size_t)start, size);
  615   		pfn = __pa(elfcorebuf + start) >> PAGE_SHIFT;
  616>> 		if (remap_pfn_range(vma, vma->vm_start, pfn, tsz,
  617   				    vma->vm_page_prot))
  618   			return -EAGAIN;
  619   		size -= tsz;
  620   		start += tsz;
  621   		len += tsz;
  622   
  623   		if (size == 0)
  624   			return 0;
  625   	}
  626   
  627   	if (start < elfcorebuf_sz + elfnotes_sz) {
  628   		void *kaddr;
```

## Q05

- 涉及构建：arm64, x86_64
- 候选：`kernel/power/snapshot.c:71` 函数 `set_memory_rw`，架构 `loongarch`，检查 `调用上下文检查`，特征 `set_memory_rw|loongarch|sleep|调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page`
  - 资源：架构钩子 set_memory_rw() 的 loongarch 实现（调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page）；要观察的性质：在调用点的上下文（原子/持锁）里调用它不会睡眠；不算问题的情况：调用点实际不在原子上下文，或这种调用走不到睡眠路径
  - 证据：构建 arm64，kernel/power/snapshot.c:68 hibernate_restore_unprotect_page 第 71 行，调用 `set_memory_rw` → arch/arm64/mm/pageattr.c:221；守卫 ['包住（then）：hibernate_restore_protection_active']；配置 ['defined(CONFIG_STRICT_KERNEL_RWX) && defined(CONFIG_ARCH_HAS_SET_MEMORY)']
  - 证据：构建 x86_64，kernel/power/snapshot.c:68 hibernate_restore_unprotect_page 第 71 行，调用 `set_memory_rw` → arch/x86/mm/pat/set_memory.c:2349；守卫 ['包住（then）：hibernate_restore_protection_active']；配置 ['defined(CONFIG_STRICT_KERNEL_RWX) && defined(CONFIG_ARCH_HAS_SET_MEMORY)']

```c
// kernel/power/snapshot.c
   53   	hibernate_restore_protection_active = hibernate_restore_protection;
   54   }
   55   
   56   static inline void hibernate_restore_protection_end(void)
   57   {
   58   	hibernate_restore_protection_active = false;
   59   }
   60   
   61   static inline int __must_check hibernate_restore_protect_page(void *page_address)
   62   {
   63   	if (hibernate_restore_protection_active)
   64   		return set_memory_ro((unsigned long)page_address, 1);
   65   	return 0;
   66   }
   67   
   68   static inline int hibernate_restore_unprotect_page(void *page_address)
   69   {
   70   	if (hibernate_restore_protection_active)
   71>> 		return set_memory_rw((unsigned long)page_address, 1);
   72   	return 0;
   73   }
   74   #else
   75   static inline void hibernate_restore_protection_begin(void) {}
   76   static inline void hibernate_restore_protection_end(void) {}
   77   static inline int __must_check hibernate_restore_protect_page(void *page_address) {return 0; }
   78   static inline int hibernate_restore_unprotect_page(void *page_address) {return 0; }
   79   #endif /* CONFIG_STRICT_KERNEL_RWX  && CONFIG_ARCH_HAS_SET_MEMORY */
   80   
   81   
   82   /*
   83    * The calls to set_direct_map_*() should not fail because remapping a page
```

## Q06

- 涉及构建：powerpc
- 候选：`kernel/rcu/tree.c:2621` 函数 `rcu_do_batch`，架构 `-`，检查 `类型一致性检查`，特征 `A|assign:tlimit|local_clock()+rrn`
  - 资源：赋给 `tlimit` 的值 `local_clock()+rrn`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 powerpc，kernel/rcu/tree.c:2573 rcu_do_batch 第 2621 行，包装一层 `local_clock` → include/linux/sched/clock.h:67；守卫 ['包住（then）：(in_serving_softirq() || rdp->rcu_cpu_kthread_status == RCU_', '提前返回：!rcu_segcblist_ready_cbs(&rdp->cblist)']；配置 []

```c
// kernel/rcu/tree.c
 2603   	 * Callbacks execution is fully ordered against preceding grace period
 2604   	 * completion (materialized by rnp->gp_seq update) thanks to the
 2605   	 * smp_mb__after_unlock_lock() upon node locking required for callbacks
 2606   	 * advancing. In NOCB mode this ordering is then further relayed through
 2607   	 * the nocb locking that protects both callbacks advancing and extraction.
 2608   	 */
 2609   	rcu_nocb_lock_irqsave(rdp, flags);
 2610   	WARN_ON_ONCE(cpu_is_offline(smp_processor_id()));
 2611   	pending = rcu_segcblist_get_seglen(&rdp->cblist, RCU_DONE_TAIL);
 2612   	div = READ_ONCE(rcu_divisor);
 2613   	div = div < 0 ? 7 : div > sizeof(long) * 8 - 2 ? sizeof(long) * 8 - 2 : div;
 2614   	bl = max(rdp->blimit, pending >> div);
 2615   	if ((in_serving_softirq() || rdp->rcu_cpu_kthread_status == RCU_KTHREAD_RUNNING) &&
 2616   	    (IS_ENABLED(CONFIG_RCU_DOUBLE_CHECK_CB_TIME) || unlikely(bl > 100))) {
 2617   		const long npj = NSEC_PER_SEC / HZ;
 2618   		long rrn = READ_ONCE(rcu_resched_ns);
 2619   
 2620   		rrn = clamp(rrn, NSEC_PER_MSEC, NSEC_PER_SEC);
 2621>> 		tlimit = local_clock() + rrn;
 2622   		jlimit = jiffies + (rrn + npj + 1) / npj;
 2623   		jlimit_check = true;
 2624   	}
 2625   	trace_rcu_batch_start(rcu_state.name,
 2626   			      rcu_segcblist_n_cbs(&rdp->cblist), bl);
 2627   	rcu_segcblist_extract_done_cbs(&rdp->cblist, &rcl);
 2628   	if (rcu_rdp_is_offloaded(rdp))
 2629   		rdp->qlen_last_fqs_check = rcu_segcblist_n_cbs(&rdp->cblist);
 2630   
 2631   	trace_rcu_segcb_stats(&rdp->cblist, TPS("SegCbDequeued"));
 2632   	rcu_nocb_unlock_irqrestore(rdp, flags);
 2633   
```

## Q07

- 涉及构建：riscv
- 候选：`include/linux/of.h:248` 函数 `of_read_ulong`，架构 `-`，检查 `类型一致性检查`，特征 `A|return:return|of_read_number(cell,size)`
  - 资源：返回值 `of_read_number(cell,size)`；要观察的性质：在 32 位架构上，这个值放得下目标类型，高位不被截掉；不算问题的情况：在所有架构上它的取值都不超过目标类型的范围
  - 证据：构建 riscv，include/linux/of.h:245 of_read_ulong 第 248 行，包装一层 `of_read_number` → include/linux/of.h:236；守卫 []；配置 ['_LINUX_OF_H', 'CONFIG_OF']

```c
// include/linux/of.h
  230   
  231   /*
  232    * OF address retrieval & translation
  233    */
  234   
  235   /* Helper to read a big number; size is in cells (not bytes) */
  236   static inline u64 of_read_number(const __be32 *cell, int size)
  237   {
  238   	u64 r = 0;
  239   	for (; size--; cell++)
  240   		r = (r << 32) | be32_to_cpu(*cell);
  241   	return r;
  242   }
  243   
  244   /* Like of_read_number, but we want an unsigned long result */
  245   static inline unsigned long of_read_ulong(const __be32 *cell, int size)
  246   {
  247   	/* toss away upper bits if unsigned long is smaller than u64 */
  248>> 	return of_read_number(cell, size);
  249   }
  250   
  251   #if defined(CONFIG_SPARC)
  252   #include <asm/prom.h>
  253   #endif
  254   
  255   #define OF_IS_DYNAMIC(x) test_bit(OF_DYNAMIC, &x->_flags)
  256   #define OF_MARK_DYNAMIC(x) set_bit(OF_DYNAMIC, &x->_flags)
  257   
  258   extern bool of_node_name_eq(const struct device_node *np, const char *name);
  259   extern bool of_node_name_prefix(const struct device_node *np, const char *prefix);
  260   
```

## Q08

- 涉及构建：arm, arm64, powerpc, riscv, x86_64
- 候选：`mm/vmscan.c:1062` 函数 `shrink_folio_list`，架构 `-`，检查 `类型一致性检查`，特征 `HPAGE_PMD_NR`
  - 资源：由页大小派生的阶数/大小 HPAGE_PMD_NR；要观察的性质：在每种“架构 × 页大小”下都不超过页缓存上限 MAX_PAGECACHE_ORDER；不算问题的情况：所有组合下都不超过上限，或使用前已和上限比较
  - 证据：构建 riscv，mm/vmscan.c:1058 shrink_folio_list 第 1289 行，常量 `HPAGE_PMD_NR` → PMD_SHIFT（arch/riscv/include/asm/pgtable-64.h:39）；守卫 []；配置 ['CONFIG_TRANSPARENT_HUGEPAGE']
  - 证据：构建 arm64，mm/vmscan.c:1058 shrink_folio_list 第 1289 行，常量 `HPAGE_PMD_NR` → PMD_SHIFT（arch/arm64/include/asm/pgtable-hwdef.h:55）；守卫 []；配置 ['CONFIG_TRANSPARENT_HUGEPAGE']
  - 证据：构建 x86_64，mm/vmscan.c:1058 shrink_folio_list 第 1289 行，常量 `HPAGE_PMD_NR` → PMD_SHIFT（arch/x86/include/asm/pgtable_64_types.h:74）；守卫 []；配置 ['CONFIG_TRANSPARENT_HUGEPAGE']
  - 证据：构建 arm，mm/vmscan.c:1058 shrink_folio_list 第 1289 行，常量 `HPAGE_PMD_NR` → PMD_SHIFT（arch/arm/include/asm/pgtable-3level.h:38）；守卫 []；配置 ['CONFIG_TRANSPARENT_HUGEPAGE']
  - 证据：构建 powerpc，mm/vmscan.c:1058 shrink_folio_list 第 1289 行，常量 `HPAGE_PMD_NR` → PMD_SHIFT（arch/powerpc/include/asm/book3s/64/pgtable.h:208）；守卫 []；配置 ['CONFIG_TRANSPARENT_HUGEPAGE']

```c
// mm/vmscan.c
 1044   	/*
 1045   	 * We can "enter_fs" for swap-cache with only __GFP_IO unless backed by
 1046   	 * a swapfile that requires GFP_NOFS I/O.
 1047   	 */
 1048   	if (folio_test_swapcache(folio) && (gfp_mask & __GFP_IO) &&
 1049   	    !(__swap_entry_to_info(folio->swap)->ops->flags &
 1050   			SWAP_OPS_F_REQUIRE_NOFS))
 1051   		return true;
 1052   	return false;
 1053   }
 1054   
 1055   /*
 1056    * shrink_folio_list() returns the number of reclaimed pages
 1057    */
 1058   static unsigned int shrink_folio_list(struct list_head *folio_list,
 1059   		struct pglist_data *pgdat, struct scan_control *sc,
 1060   		struct reclaim_stat *stat, bool ignore_references,
 1061   		struct mem_cgroup *memcg)
 1062>> {
 1063   	struct folio_batch free_folios;
 1064   	LIST_HEAD(ret_folios);
 1065   	LIST_HEAD(demote_folios);
 1066   	unsigned int nr_reclaimed = 0, nr_demoted = 0;
 1067   	unsigned int pgactivate = 0;
 1068   	bool do_demote_pass;
 1069   	struct swap_io_ctx ctx = {};
 1070   
 1071   	folio_batch_init(&free_folios);
 1072   	memset(stat, 0, sizeof(*stat));
 1073   	cond_resched();
 1074   	do_demote_pass = can_demote(pgdat->node_id, sc, memcg);
```

## Q09

- 涉及构建：arm64, x86_64
- 候选：`kernel/power/snapshot.c:71` 函数 `set_memory_rw`，架构 `riscv`，检查 `调用上下文检查`，特征 `set_memory_rw|riscv|sleep|调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page`
  - 资源：架构钩子 set_memory_rw() 的 riscv 实现（调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page）；要观察的性质：在调用点的上下文（原子/持锁）里调用它不会睡眠；不算问题的情况：调用点实际不在原子上下文，或这种调用走不到睡眠路径
  - 证据：构建 arm64，kernel/power/snapshot.c:68 hibernate_restore_unprotect_page 第 71 行，调用 `set_memory_rw` → arch/arm64/mm/pageattr.c:221；守卫 ['包住（then）：hibernate_restore_protection_active']；配置 ['defined(CONFIG_STRICT_KERNEL_RWX) && defined(CONFIG_ARCH_HAS_SET_MEMORY)']
  - 证据：构建 x86_64，kernel/power/snapshot.c:68 hibernate_restore_unprotect_page 第 71 行，调用 `set_memory_rw` → arch/x86/mm/pat/set_memory.c:2349；守卫 ['包住（then）：hibernate_restore_protection_active']；配置 ['defined(CONFIG_STRICT_KERNEL_RWX) && defined(CONFIG_ARCH_HAS_SET_MEMORY)']

```c
// kernel/power/snapshot.c
   53   	hibernate_restore_protection_active = hibernate_restore_protection;
   54   }
   55   
   56   static inline void hibernate_restore_protection_end(void)
   57   {
   58   	hibernate_restore_protection_active = false;
   59   }
   60   
   61   static inline int __must_check hibernate_restore_protect_page(void *page_address)
   62   {
   63   	if (hibernate_restore_protection_active)
   64   		return set_memory_ro((unsigned long)page_address, 1);
   65   	return 0;
   66   }
   67   
   68   static inline int hibernate_restore_unprotect_page(void *page_address)
   69   {
   70   	if (hibernate_restore_protection_active)
   71>> 		return set_memory_rw((unsigned long)page_address, 1);
   72   	return 0;
   73   }
   74   #else
   75   static inline void hibernate_restore_protection_begin(void) {}
   76   static inline void hibernate_restore_protection_end(void) {}
   77   static inline int __must_check hibernate_restore_protect_page(void *page_address) {return 0; }
   78   static inline int hibernate_restore_unprotect_page(void *page_address) {return 0; }
   79   #endif /* CONFIG_STRICT_KERNEL_RWX  && CONFIG_ARCH_HAS_SET_MEMORY */
   80   
   81   
   82   /*
   83    * The calls to set_direct_map_*() should not fail because remapping a page
```

## Q10

- 涉及构建：arm, arm64, powerpc, riscv, x86_64
- 候选：`arch/mips/mm/init.c:499` 函数 `free_initmem`，架构 `mips`，检查 `实现一致性检查`，特征 `WK|free_initmem|mips|free_initmem_default|conditional-effect|!(free_init_pages_eva)`
  - 资源：弱定义 free_initmem() 默认实现的效果：调用 free_initmem_default()；要观察的性质：mips 的覆盖实现在所有路径上都完成这项效果（它只在 `!(free_init_pages_eva)` 成立时才做）；不算问题的情况：条件不满足的情形在该架构上本就不需要这项效果
  - 证据：构建 riscv，init/main.c:1549 kernel_init 第 1569 行，调用 `free_initmem` → arch/riscv/kernel/setup.c:376；守卫 []；配置 []
  - 证据：构建 arm64，init/main.c:1549 kernel_init 第 1569 行，调用 `free_initmem` → arch/arm64/mm/init.c:389；守卫 []；配置 []
  - 证据：构建 x86_64，init/main.c:1549 kernel_init 第 1569 行，调用 `free_initmem` → arch/x86/mm/init.c:973；守卫 []；配置 []
  - 证据：构建 arm，init/main.c:1549 kernel_init 第 1569 行，调用 `free_initmem` → arch/arm/mm/init.c:413；守卫 []；配置 []
  - 证据：构建 powerpc，init/main.c:1549 kernel_init 第 1569 行，调用 `free_initmem` → arch/powerpc/mm/mem.c:313；守卫 []；配置 []

```c
// arch/mips/mm/init.c
  481   void (*free_init_pages_eva)(void *begin, void *end) = NULL;
  482   
  483   void __weak __init prom_free_prom_memory(void)
  484   {
  485   	/* nothing to do */
  486   }
  487   
  488   void __ref free_initmem(void)
  489   {
  490   	prom_free_prom_memory();
  491   	/*
  492   	 * Let the platform define a specific function to free the
  493   	 * init section since EVA may have used any possible mapping
  494   	 * between virtual and physical addresses.
  495   	 */
  496   	if (free_init_pages_eva)
  497   		free_init_pages_eva((void *)&__init_begin, (void *)&__init_end);
  498   	else
  499>> 		free_initmem_default(POISON_FREE_INITMEM);
  500   }
  501   
  502   #ifdef CONFIG_HAVE_SETUP_PER_CPU_AREA
  503   unsigned long __per_cpu_offset[NR_CPUS] __read_mostly;
  504   EXPORT_SYMBOL(__per_cpu_offset);
  505   
  506   static int __init pcpu_cpu_distance(unsigned int from, unsigned int to)
  507   {
  508   	return node_distance(cpu_to_node(from), cpu_to_node(to));
  509   }
  510   
  511   static int __init pcpu_cpu_to_node(int cpu)
```