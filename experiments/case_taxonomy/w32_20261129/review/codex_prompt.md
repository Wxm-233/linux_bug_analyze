# 32 位整数截断线索：请判断能不能造成错误行为

背景：这是 Linux 内核正确性研究（静态分析，只读源码）。目标是找出同一段公共代码在不同架构上行为不同而导致的功能性错误；确认的问题由研究者按内核社区的正常流程，把修复补丁发给维护者。
下面每一条，都是分析器在某个 32 位构建（arm32 = arm 不开 LPAE，mips32 = malta，ppc32 = pmac32，rv32 = riscv 32 位；这些构建上 `unsigned long`、`size_t`、`phys_addr_t`、`resource_size_t` 都是 32 位）上发现的“64 位的值存进 32 位类型”，而在 64 位构建上同一处不截断（标“推断”的是按类型推断，标“实测”的是在 64 位构建上实际核对过）。
请对每一条独立判断：**在真实硬件、合法输入下运行的对应 32 位内核上，这个截断有没有可能让结果出错**（例如用错地址、长度或比较结果）。
只根据下面附的源码片段作答，不要读取其他文件。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `drivers/md/raid5.c:add_all_stripe_bios` 第 5974 行，被调函数 `clear_bit`（T-down；构建：mips32；宽侧推断）

- 截断：`( dev -> sector - ctx -> first_sector ) >> RAID5_STRIPE_SHIFT ( conf )`（sector_t，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：下标 `arch/mips/include/asm/bitops.h:119` addr [ BIT_WORD ( nr ) ] 传给 clear_bit() 的形参 nr
- 之后的使用：断点 `arch/mips/include/asm/bitops.h:120` 写入 bit，未继续追 传给 clear_bit() 的形参 nr
- 之后的使用：断点 `arch/mips/include/asm/bitops.h:123` 传给 __mips_clear_bit()（超出深度）的第 0 个实参 传给 clear_bit() 的形参 nr

```c
 5944  		if (dev->sector < ctx->first_sector ||
 5945  		    dev->sector >= ctx->last_sector)
 5946  			continue;
 5947  
 5948  		if (stripe_bio_overlaps(sh, bi, dd_idx, forwrite)) {
 5949  			set_bit(R5_Overlap, &dev->flags);
 5950  			spin_unlock_irq(&sh->stripe_lock);
 5951  			raid5_release_stripe(sh);
 5952  			/* release batch_last before wait to avoid risk of deadlock */
 5953  			if (ctx->batch_last) {
 5954  				raid5_release_stripe(ctx->batch_last);
 5955  				ctx->batch_last = NULL;
 5956  			}
 5957  			md_wakeup_thread(conf->mddev->thread);
 5958  			wait_on_bit(&dev->flags, R5_Overlap, TASK_UNINTERRUPTIBLE);
 5959  			return 0;
 5960  		}
 5961  	}
 5962  
 5963  	for (dd_idx = 0; dd_idx < sh->disks; dd_idx++) {
 5964  		struct r5dev *dev = &sh->dev[dd_idx];
 5965  
 5966  		if (dd_idx == sh->pd_idx || dd_idx == sh->qd_idx)
 5967  			continue;
 5968  
 5969  		if (dev->sector < ctx->first_sector ||
 5970  		    dev->sector >= ctx->last_sector)
 5971  			continue;
 5972  
 5973  		__add_stripe_bio(sh, bi, dd_idx, forwrite, previous);
 5974  		clear_bit((dev->sector - ctx->first_sector) >>
 5975  			  RAID5_STRIPE_SHIFT(conf), ctx->sectors_to_do);
 5976  	}
 5977  
 5978  	spin_unlock_irq(&sh->stripe_lock);
 5979  	return 1;
 5980  }
 5981  
 5982  enum reshape_loc {
 5983  	LOC_NO_RESHAPE,
 5984  	LOC_AHEAD_OF_RESHAPE,
 5985  	LOC_INSIDE_RESHAPE,
 5986  	LOC_BEHIND_RESHAPE,
```

## 2. `drivers/of/address.c:of_translate_ioport` 第 874 行，被调函数 `pci_address_to_pio`（T-down；构建：mips32, ppc32；宽侧实测:arm64）

- 截断：`taddr`（u64，64 位）→ phys_addr_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/of/address.c:874` 作为 addr 传给 pci_address_to_pio() 

```c
  844  
  845  		if (flags != range->flags)
  846  			break;
  847  		if (bus_addr != range->bus_addr + range->size ||
  848  		    cpu_addr != range->cpu_addr + range->size)
  849  			break;
  850  
  851  		range->size += size;
  852  		parser->range += np;
  853  	}
  854  
  855  	return range;
  856  }
  857  EXPORT_SYMBOL_GPL(of_pci_range_parser_one);
  858  
  859  static u64 of_translate_ioport(struct device_node *dev, const __be32 *in_addr,
  860  			u64 size)
  861  {
  862  	u64 taddr;
  863  	unsigned long port;
  864  	struct device_node *host;
  865  
  866  	taddr = __of_translate_address(dev, of_get_parent,
  867  				       in_addr, "ranges", &host);
  868  	if (host) {
  869  		/* host-specific port access */
  870  		port = logic_pio_trans_hwaddr(&host->fwnode, taddr, size);
  871  		of_node_put(host);
  872  	} else {
  873  		/* memory-mapped I/O range */
  874  		port = pci_address_to_pio(taddr);
  875  	}
  876  
  877  	if (port == (unsigned long)-1)
  878  		return OF_BAD_ADDR;
  879  
  880  	return port;
  881  }
  882  
  883  #ifdef CONFIG_HAS_DMA
  884  /**
  885   * of_dma_get_range - Get DMA range info and put it into a map array
  886   * @np:		device node to get DMA range info
```

## 3. `drivers/video/fbdev/offb.c:offb_init_palette_hacks` 第 380 行，被调函数 `ioremap`（T-down；构建：ppc32；宽侧实测:powerpc）

- 截断：`io_addr + 0x3c8`（u64，64 位）→ phys_addr_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/video/fbdev/offb.c:380` 作为 address 传给 ioremap() 

```c
  350  			ioremap(base + 0x7ff000, 0x1000) + 0xcc0;
  351  		par->cmap_data = par->cmap_adr + 1;
  352  		par->cmap_type = cmap_simple;
  353  	} else if (dp && (of_device_is_compatible(dp, "pci1014,b7") ||
  354  			  of_device_is_compatible(dp, "pci1014,21c"))) {
  355  		par->cmap_adr = offb_map_reg(dp, 0, 0x6000, 0x1000);
  356  		if (par->cmap_adr)
  357  			par->cmap_type = cmap_gxt2000;
  358  	} else if (of_node_name_prefix(dp, "vga,Display-")) {
  359  		/* Look for AVIVO initialized by SLOF */
  360  		struct device_node *pciparent __free(device_node) = of_get_parent(dp);
  361  		const u32 *vid, *did;
  362  		vid = of_get_property(pciparent, "vendor-id", NULL);
  363  		did = of_get_property(pciparent, "device-id", NULL);
  364  		/* This will match most R5xx */
  365  		if (vid && did && *vid == 0x1002 &&
  366  		    ((*did >= 0x7100 && *did < 0x7800) ||
  367  		     (*did >= 0x9400))) {
  368  			par->cmap_adr = offb_map_reg(pciparent, 2, 0, 0x10000);
  369  			if (par->cmap_adr)
  370  				par->cmap_type = cmap_avivo;
  371  		}
  372  	} else if (dp && of_device_is_compatible(dp, "qemu,std-vga")) {
  373  #ifdef __BIG_ENDIAN
  374  		const __be32 io_of_addr[3] = { 0x01000000, 0x0, 0x0 };
  375  #else
  376  		const __be32 io_of_addr[3] = { 0x00000001, 0x0, 0x0 };
  377  #endif
  378  		u64 io_addr = of_translate_address(dp, io_of_addr);
  379  		if (io_addr != OF_BAD_ADDR) {
  380  			par->cmap_adr = ioremap(io_addr + 0x3c8, 2);
  381  			if (par->cmap_adr) {
  382  				par->cmap_type = cmap_simple;
  383  				par->cmap_data = par->cmap_adr + 1;
  384  			}
  385  		}
  386  	}
  387  	info->fix.visual = (par->cmap_type != cmap_unknown) ?
  388  		FB_VISUAL_PSEUDOCOLOR : FB_VISUAL_STATIC_PSEUDOCOLOR;
  389  }
  390  
  391  static void offb_init_fb(struct platform_device *parent, const char *name,
  392  			 int width, int height, int depth,
```

## 4. `fs/proc/task_mmu.c:smaps_pte_entry` 第 1062 行，被调函数 `pte_dirty`（T-up；构建：mips32, ppc32, rv32；宽侧实测:x86_64）

- 截断：`pte_dirty ( ptent )`（int，32 位）→ bool（8 位）
- 值域：只有类型上界（32 位 > 8 位）
- 之后的使用：真值判断 `fs/proc/task_mmu.c:963` ! folio_test_swapbacked ( folio ) && ! dirty 传给 smaps_account() 的形参 dirty
- 之后的使用：断点 `fs/proc/task_mmu.c:992` 传给 smaps_page_accumulate()（超出深度）的第 4 个实参 传给 smaps_account() 的形参 dirty
- 之后的使用：断点 `fs/proc/task_mmu.c:1017` 传给 smaps_page_accumulate()（超出深度）的第 4 个实参 传给 smaps_account() 的形参 dirty

```c
 1032  
 1033  	return 0;
 1034  }
 1035  #else
 1036  #define smaps_pte_hole		NULL
 1037  #endif /* CONFIG_SHMEM */
 1038  
 1039  static void smaps_pte_hole_lookup(unsigned long addr, struct mm_walk *walk)
 1040  {
 1041  #ifdef CONFIG_SHMEM
 1042  	if (walk->ops->pte_hole) {
 1043  		/* depth is not used */
 1044  		smaps_pte_hole(addr, addr + PAGE_SIZE, 0, walk);
 1045  	}
 1046  #endif
 1047  }
 1048  
 1049  static void smaps_pte_entry(pte_t *pte, unsigned long addr,
 1050  		struct mm_walk *walk)
 1051  {
 1052  	struct mem_size_stats *mss = walk->private;
 1053  	struct vm_area_struct *vma = walk->vma;
 1054  	bool locked = !!(vma->vm_flags & VM_LOCKED);
 1055  	struct page *page = NULL;
 1056  	bool present = false, young = false, dirty = false;
 1057  	pte_t ptent = ptep_get(pte);
 1058  
 1059  	if (pte_present(ptent)) {
 1060  		page = vm_normal_page(vma, addr, ptent);
 1061  		young = pte_young(ptent);
 1062  		dirty = pte_dirty(ptent);
 1063  		present = true;
 1064  	} else if (pte_none(ptent)) {
 1065  		smaps_pte_hole_lookup(addr, walk);
 1066  	} else {
 1067  		const softleaf_t entry = softleaf_from_pte(ptent);
 1068  
 1069  		if (softleaf_is_swap(entry)) {
 1070  			int mapcount;
 1071  
 1072  			mss->swap += PAGE_SIZE;
 1073  			mapcount = swp_swapcount(entry);
 1074  			if (mapcount >= 2) {
```

## 5. `kernel/time/timer.c:is_timers_nohz_active` 第 342 行，被调函数 `__builtin_expect`（T-up；构建：arm32；宽侧实测:x86_64）

- 截断：``（long，32 位）→ bool（8 位）
- 值域：只有类型上界（32 位 > 8 位）
- 之后的使用：真值判断 `kernel/time/timer.c:589` ! is_timers_nohz_active ( ) || timer -> flags & TIMER_DEFERRABLE trigger_dyntick_cpu() 调用它
- 之后的使用：真值判断 `kernel/time/timer.c:2408` if ( is_timers_nohz_active ( ) ) tmigr_handle_remote ( ) run_timer_softirq() 调用它

```c
  312  		.extra2		= SYSCTL_ONE,
  313  	},
  314  };
  315  
  316  static int __init timer_sysctl_init(void)
  317  {
  318  	register_sysctl("kernel", timer_sysctl);
  319  	return 0;
  320  }
  321  device_initcall(timer_sysctl_init);
  322  #endif /* CONFIG_SYSCTL */
  323  #else /* CONFIG_SMP */
  324  static inline void timers_update_migration(void) { }
  325  #endif /* !CONFIG_SMP */
  326  
  327  static void timer_update_keys(struct work_struct *work)
  328  {
  329  	mutex_lock(&timer_keys_mutex);
  330  	timers_update_migration();
  331  	static_branch_enable(&timers_nohz_active);
  332  	mutex_unlock(&timer_keys_mutex);
  333  }
  334  
  335  void timers_update_nohz(void)
  336  {
  337  	schedule_work(&timer_update_work);
  338  }
  339  
  340  static inline bool is_timers_nohz_active(void)
  341  {
  342  	return static_branch_unlikely(&timers_nohz_active);
  343  }
  344  #else
  345  static inline bool is_timers_nohz_active(void) { return false; }
  346  #endif /* NO_HZ_COMMON */
  347  
  348  static unsigned long round_jiffies_common(unsigned long j, int cpu,
  349  		bool force_up)
  350  {
  351  	int rem;
  352  	unsigned long original = j;
  353  
  354  	/*
```

## 6. `include/asm-generic/bitops/instrumented-lock.h:test_and_set_bit_lock` 第 58 行，被调函数 `arch_test_and_set_bit_lock`（T-up；构建：rv32；宽侧实测:x86_64）

- 截断：`arch_test_and_set_bit_lock ( nr , addr )`（int，32 位）→ bool（8 位）
- 值域：只有类型上界（32 位 > 8 位）
- 之后的使用：真值判断 `include/linux/bit_spinlock.h:40`  bit_spin_lock() 调用它
- 之后的使用：真值判断 `include/linux/bit_spinlock.h:59`  bit_spin_trylock() 调用它

```c
   28  }
   29  
   30  /**
   31   * __clear_bit_unlock - Clears a bit in memory
   32   * @nr: Bit to clear
   33   * @addr: Address to start counting from
   34   *
   35   * This is a non-atomic operation but implies a release barrier before the
   36   * memory operation. It can be used for an unlock if no other CPUs can
   37   * concurrently modify other bits in the word.
   38   */
   39  static inline void __clear_bit_unlock(long nr, volatile unsigned long *addr)
   40  {
   41  	kcsan_release();
   42  	instrument_write(addr + BIT_WORD(nr), sizeof(long));
   43  	arch___clear_bit_unlock(nr, addr);
   44  }
   45  
   46  /**
   47   * test_and_set_bit_lock - Set a bit and return its old value, for lock
   48   * @nr: Bit to set
   49   * @addr: Address to count from
   50   *
   51   * This operation is atomic and provides acquire barrier semantics if
   52   * the returned value is 0.
   53   * It can be used to implement bit locks.
   54   */
   55  static inline bool test_and_set_bit_lock(long nr, volatile unsigned long *addr)
   56  {
   57  	instrument_atomic_read_write(addr + BIT_WORD(nr), sizeof(long));
   58  	return arch_test_and_set_bit_lock(nr, addr);
   59  }
   60  
   61  /**
   62   * xor_unlock_is_negative_byte - XOR a single byte in memory and test if
   63   * it is negative, for unlock.
   64   * @mask: Change the bits which are set in this mask.
   65   * @addr: The address of the word containing the byte to change.
   66   *
   67   * Changes some of bits 0-6 in the word pointed to by @addr.
   68   * This operation is atomic and provides release barrier semantics.
   69   * Used to optimise some folio operations which are commonly paired
   70   * with an unlock or end of writeback.  Bit 7 is used as PG_waiters to
```

## 7. `drivers/video/fbdev/offb.c:offb_map_reg` 第 322 行，被调函数 `ioremap`（T-down；构建：ppc32；宽侧实测:powerpc）

- 截断：`taddr + offset`（u64，64 位）→ phys_addr_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/video/fbdev/offb.c:322` 作为 address 传给 ioremap() 

```c
  292  }
  293  
  294  static const struct fb_ops offb_ops = {
  295  	.owner		= THIS_MODULE,
  296  	FB_DEFAULT_IOMEM_OPS,
  297  	.fb_destroy	= offb_destroy,
  298  	.fb_setcolreg	= offb_setcolreg,
  299  	.fb_set_par	= offb_set_par,
  300  	.fb_blank	= offb_blank,
  301  };
  302  
  303  static void __iomem *offb_map_reg(struct device_node *np, int index,
  304  				  unsigned long offset, unsigned long size)
  305  {
  306  	const __be32 *addrp;
  307  	u64 asize, taddr;
  308  	unsigned int flags;
  309  
  310  	addrp = of_get_pci_address(np, index, &asize, &flags);
  311  	if (addrp == NULL)
  312  		addrp = of_get_address(np, index, &asize, &flags);
  313  	if (addrp == NULL)
  314  		return NULL;
  315  	if ((flags & (IORESOURCE_IO | IORESOURCE_MEM)) == 0)
  316  		return NULL;
  317  	if ((offset + size) > asize)
  318  		return NULL;
  319  	taddr = of_translate_address(np, addrp);
  320  	if (taddr == OF_BAD_ADDR)
  321  		return NULL;
  322  	return ioremap(taddr + offset, size);
  323  }
  324  
  325  static void offb_init_palette_hacks(struct fb_info *info, struct device_node *dp,
  326  				    unsigned long address)
  327  {
  328  	struct offb_par *par = (struct offb_par *) info->par;
  329  
  330  	if (of_node_name_prefix(dp, "ATY,Rage128")) {
  331  		par->cmap_adr = offb_map_reg(dp, 2, 0, 0x1fff);
  332  		if (par->cmap_adr)
  333  			par->cmap_type = cmap_r128;
  334  	} else if (of_node_name_prefix(dp, "ATY,RageM3pA") ||
```

## 8. `drivers/of/address.c:of_pci_range_to_resource` 第 234 行，被调函数 `pci_address_to_pio`（T-down；构建：mips32, ppc32；宽侧实测:arm64）

- 截断：`range -> cpu_addr`（const u64，64 位）→ phys_addr_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/of/address.c:234` 作为 addr 传给 pci_address_to_pio() 

```c
  204  /*
  205   * of_pci_range_to_resource - Create a resource from an of_pci_range
  206   * @range:	the PCI range that describes the resource
  207   * @np:		device node where the range belongs to
  208   * @res:	pointer to a valid resource that will be updated to
  209   *              reflect the values contained in the range.
  210   *
  211   * Returns -EINVAL if the range cannot be converted to resource.
  212   *
  213   * Note that if the range is an IO range, the resource will be converted
  214   * using pci_address_to_pio() which can fail if it is called too early or
  215   * if the range cannot be matched to any host bridge IO space (our case here).
  216   * To guard against that we try to register the IO range first.
  217   * If that fails we know that pci_address_to_pio() will do too.
  218   */
  219  int of_pci_range_to_resource(const struct of_pci_range *range,
  220  			     const struct device_node *np, struct resource *res)
  221  {
  222  	u64 start;
  223  	int err;
  224  	res->flags = range->flags;
  225  	res->parent = res->child = res->sibling = NULL;
  226  	res->name = np->full_name;
  227  
  228  	if (res->flags & IORESOURCE_IO) {
  229  		unsigned long port;
  230  		err = pci_register_io_range(&np->fwnode, range->cpu_addr,
  231  				range->size);
  232  		if (err)
  233  			goto invalid_range;
  234  		port = pci_address_to_pio(range->cpu_addr);
  235  		if (port == (unsigned long)-1) {
  236  			err = -EINVAL;
  237  			goto invalid_range;
  238  		}
  239  		start = port;
  240  	} else {
  241  		start = range->cpu_addr;
  242  	}
  243  	return __of_address_resource_bounds(res, start, range->size);
  244  
  245  invalid_range:
  246  	res->start = (resource_size_t)OF_BAD_ADDR;
```

## 9. `kernel/sched/sched.h:sched_asym_cpucap_active` 第 2247 行，被调函数 `__builtin_expect`（T-up；构建：arm32；宽侧实测:x86_64）

- 截断：``（long，32 位）→ bool（8 位）
- 值域：只有类型上界（32 位 > 8 位）
- 之后的使用：真值判断 `kernel/sched/rt.c:1794` if ( sched_asym_cpucap_active ( ) ) { ret = cpupri_find_fitn find_lowest_rq() 调用它
- 之后的使用：真值判断 `kernel/sched/cpudeadline.c:127` if ( ! sched_asym_cpucap_active ( ) ) return 1 cpudl_find() 调用它
- 之后的使用：真值判断 `kernel/sched/deadline.c:155` ! sched_asym_cpucap_active ( ) && arch_scale_cpu_capacity ( i ) == SCHED_CAPACIT dl_bw_capacity() 调用它

```c
 2217  	return hsd;
 2218  }
 2219  
 2220  static inline struct sched_domain *lowest_flag_domain(int cpu, int flag)
 2221  {
 2222  	struct sched_domain *sd;
 2223  
 2224  	for_each_domain(cpu, sd) {
 2225  		if (sd->flags & flag)
 2226  			break;
 2227  	}
 2228  
 2229  	return sd;
 2230  }
 2231  
 2232  DECLARE_PER_CPU(struct sched_domain __rcu *, sd_llc);
 2233  DECLARE_PER_CPU(int, sd_llc_size);
 2234  DECLARE_PER_CPU(int, sd_llc_id);
 2235  DECLARE_PER_CPU(int, sd_share_id);
 2236  DECLARE_PER_CPU(struct sched_domain_shared __rcu *, sd_llc_shared);
 2237  DECLARE_PER_CPU(struct sched_domain_shared __rcu *, sd_balance_shared);
 2238  DECLARE_PER_CPU(struct sched_domain __rcu *, sd_numa);
 2239  DECLARE_PER_CPU(struct sched_domain __rcu *, sd_asym_packing);
 2240  DECLARE_PER_CPU(struct sched_domain __rcu *, sd_asym_cpucapacity);
 2241  
 2242  extern struct static_key_false sched_asym_cpucapacity;
 2243  extern struct static_key_false sched_cluster_active;
 2244  
 2245  static __always_inline bool sched_asym_cpucap_active(void)
 2246  {
 2247  	return static_branch_unlikely(&sched_asym_cpucapacity);
 2248  }
 2249  
 2250  struct sched_group_capacity {
 2251  	atomic_t		ref;
 2252  	/*
 2253  	 * CPU capacity of this group, SCHED_CAPACITY_SCALE being max capacity
 2254  	 * for a single CPU.
 2255  	 */
 2256  	unsigned long		capacity;
 2257  	unsigned long		min_capacity;		/* Min per-CPU capacity in group */
 2258  	unsigned long		max_capacity;		/* Max per-CPU capacity in group */
 2259  	unsigned long		next_update;
```
