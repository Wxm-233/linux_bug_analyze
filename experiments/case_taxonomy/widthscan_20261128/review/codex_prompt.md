# 32 位截断线索盲审

背景：我们在做 Linux 内核跨架构缺陷的静态分析研究（只读源码，不对外报告）。分析器在 32 位 arm 构建（ARM LPAE，`unsigned long`/`long` 为 32 位，`phys_addr_t` 为 64 位，物理地址最多 36 位）上，发现下面这些地方把一个 64 位的值存进了 32 位类型，而在 64 位构建上同一处不截断。
请对每一条独立判断：**在合法输入、真实运行的 32 位 arm 内核上，这个截断有没有可能造成可观察的错误行为**。
只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `lib/devres.c:__devm_ioremap` 第 42 行，接口 `ioremap`（T-down）

- 截断：`size`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `lib/devres.c:42` 作为 size 传给 ioremap() 

```c
   12  enum devm_ioremap_type {
   13  	DEVM_IOREMAP = 0,
   14  	DEVM_IOREMAP_UC,
   15  	DEVM_IOREMAP_WC,
   16  	DEVM_IOREMAP_NP,
   17  };
   18  
   19  void devm_ioremap_release(struct device *dev, void *res)
   20  {
   21  	iounmap(*(void __iomem **)res);
   22  }
   23  
   24  static int devm_ioremap_match(struct device *dev, void *res, void *match_data)
   25  {
   26  	return *(void **)res == match_data;
   27  }
   28  
   29  static void __iomem *__devm_ioremap(struct device *dev, resource_size_t offset,
   30  				    resource_size_t size,
   31  				    enum devm_ioremap_type type)
   32  {
   33  	void __iomem **ptr, *addr = NULL;
   34  
   35  	ptr = devres_alloc_node(devm_ioremap_release, sizeof(*ptr), GFP_KERNEL,
   36  				dev_to_node(dev));
   37  	if (!ptr)
   38  		return NULL;
   39  
   40  	switch (type) {
   41  	case DEVM_IOREMAP:
   42  		addr = ioremap(offset, size);
   43  		break;
   44  	case DEVM_IOREMAP_UC:
   45  		addr = ioremap_uc(offset, size);
   46  		break;
   47  	case DEVM_IOREMAP_WC:
   48  		addr = ioremap_wc(offset, size);
   49  		break;
   50  	case DEVM_IOREMAP_NP:
   51  		addr = ioremap_np(offset, size);
   52  		break;
   53  	}
   54  
```

架构实现 `arch/arm/include/asm/io.h:379`：
```c
  377   * will provide a write allocate mapping instead.
  378   */
  379  void __iomem *ioremap(resource_size_t res_cookie, size_t size);
  380  #define ioremap ioremap
  381  
  382  /*
  383   * Do not use ioremap_cache for mapping memory. Use memremap instead.
  384   */
  385  void __iomem *ioremap_cache(resource_size_t res_cookie, size_t size);
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
```

## 2. `drivers/pci/devres.c:devm_pci_remap_cfgspace` 第 193 行，接口 `pci_remap_cfgspace`（T-down）

- 截断：`size`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/pci/devres.c:193` 作为 size 传给 pci_remap_cfgspace() 

```c
  163  	if (error) {
  164  		devres_free(ptr);
  165  	} else	{
  166  		*ptr = res;
  167  		devres_add(dev, ptr);
  168  	}
  169  
  170  	return error;
  171  }
  172  EXPORT_SYMBOL(devm_pci_remap_iospace);
  173  
  174  /**
  175   * devm_pci_remap_cfgspace - Managed pci_remap_cfgspace()
  176   * @dev: Generic device to remap IO address for
  177   * @offset: Resource address to map
  178   * @size: Size of map
  179   *
  180   * Managed pci_remap_cfgspace().  Map is automatically unmapped on driver
  181   * detach.
  182   */
  183  void __iomem *devm_pci_remap_cfgspace(struct device *dev,
  184  				      resource_size_t offset,
  185  				      resource_size_t size)
  186  {
  187  	void __iomem **ptr, *addr;
  188  
  189  	ptr = devres_alloc(devm_ioremap_release, sizeof(*ptr), GFP_KERNEL);
  190  	if (!ptr)
  191  		return NULL;
  192  
  193  	addr = pci_remap_cfgspace(offset, size);
  194  	if (addr) {
  195  		*ptr = addr;
  196  		devres_add(dev, ptr);
  197  	} else
  198  		devres_free(ptr);
  199  
  200  	return addr;
  201  }
  202  EXPORT_SYMBOL(devm_pci_remap_cfgspace);
  203  
  204  /**
  205   * devm_pci_remap_cfg_resource - check, request region and ioremap cfg resource
```

架构实现 `arch/arm/include/asm/io.h:206`：
```c
  204   */
  205  #define pci_remap_cfgspace pci_remap_cfgspace
  206  void __iomem *pci_remap_cfgspace(resource_size_t res_cookie, size_t size);
  207  /*
  208   * Now, pick up the machine-defined IO definitions
  209   */
  210  #ifdef CONFIG_NEED_MACH_IO_H
  211  #include <mach/io.h>
  212  #else
  213  #if IS_ENABLED(CONFIG_PCMCIA) || defined(CONFIG_PCI)
  214  #define IO_SPACE_LIMIT	((resource_size_t)0xfffff)
  215  #else
  216  #define IO_SPACE_LIMIT ((resource_size_t)0)
  217  #endif
  218  #define __io(a)		__typesafe_io(PCI_IO_VIRT_BASE + ((a) & IO_SPACE_LIMIT))
  219  #endif
  220  
  221  /*
  222   *  IO port access primitives
  223   *  -------------------------
  224   *
```

## 3. `drivers/pci/pci.c:__pci_ioremap_resource` 第 234 行，接口 `ioremap_wc`（T-down）

- 截断：`size`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/pci/pci.c:234` 作为 size 传给 ioremap_wc() 

```c
  204  
  205  	ret = pci_read_config_word(pdev, PCI_STATUS, &status);
  206  	if (ret != PCIBIOS_SUCCESSFUL)
  207  		return -EIO;
  208  
  209  	status &= PCI_STATUS_ERROR_BITS;
  210  	if (status)
  211  		pci_write_config_word(pdev, PCI_STATUS, status);
  212  
  213  	return status;
  214  }
  215  EXPORT_SYMBOL_GPL(pci_status_get_and_clear_errors);
  216  
  217  #ifdef CONFIG_HAS_IOMEM
  218  static void __iomem *__pci_ioremap_resource(struct pci_dev *pdev, int bar,
  219  					    bool write_combine)
  220  {
  221  	struct resource *res = &pdev->resource[bar];
  222  	resource_size_t start = res->start;
  223  	resource_size_t size = resource_size(res);
  224  
  225  	/*
  226  	 * Make sure the BAR is actually a memory resource, not an IO resource
  227  	 */
  228  	if (res->flags & IORESOURCE_UNSET || !(res->flags & IORESOURCE_MEM)) {
  229  		pci_err(pdev, "can't ioremap BAR %d: %pR\n", bar, res);
  230  		return NULL;
  231  	}
  232  
  233  	if (write_combine)
  234  		return ioremap_wc(start, size);
  235  
  236  	return ioremap(start, size);
  237  }
  238  
  239  void __iomem *pci_ioremap_bar(struct pci_dev *pdev, int bar)
  240  {
  241  	return __pci_ioremap_resource(pdev, bar, false);
  242  }
  243  EXPORT_SYMBOL_GPL(pci_ioremap_bar);
  244  
  245  void __iomem *pci_ioremap_wc_bar(struct pci_dev *pdev, int bar)
  246  {
```

架构实现 `arch/arm/include/asm/io.h:388`：
```c
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
  398  /*
  399   * io{read,write}{16,32}be() macros
  400   */
  401  #define ioread16be(p)		({ __u16 __v = be16_to_cpu((__force __be16)__raw_readw(p)); __iormb(); __v; })
  402  #define ioread32be(p)		({ __u32 __v = be32_to_cpu((__force __be32)__raw_readl(p)); __iormb(); __v; })
  403  
  404  #define iowrite16be(v,p)	({ __iowmb(); __raw_writew((__force __u16)cpu_to_be16(v), p); })
  405  #define iowrite32be(v,p)	({ __iowmb(); __raw_writel((__force __u32)cpu_to_be32(v), p); })
  406  
```

## 4. `fs/proc/task_mmu.c:pagemap_scan_get_args` 第 3153 行，接口 `__access_ok`（T-down）

- 截断：`arg -> end - arg -> start`（__u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：比较 `include/asm-generic/access_ok.h:40` size <= limit 传给 __access_ok() 的形参 size
- 之后的使用：比较 `include/asm-generic/access_ok.h:40` addr <= ( limit - size ) 传给 __access_ok() 的形参 size

```c
 3123  static const struct mm_walk_ops pagemap_scan_ops = {
 3124  	.test_walk = pagemap_scan_test_walk,
 3125  	.pmd_entry = pagemap_scan_pmd_entry,
 3126  	.pte_hole = pagemap_scan_pte_hole,
 3127  	.hugetlb_entry = pagemap_scan_hugetlb_entry,
 3128  };
 3129  
 3130  static int pagemap_scan_get_args(struct pm_scan_arg *arg,
 3131  				 unsigned long uarg)
 3132  {
 3133  	if (copy_from_user(arg, (void __user *)uarg, sizeof(*arg)))
 3134  		return -EFAULT;
 3135  
 3136  	if (arg->size != sizeof(struct pm_scan_arg))
 3137  		return -EINVAL;
 3138  
 3139  	/* Validate requested features */
 3140  	if (arg->flags & ~PM_SCAN_FLAGS)
 3141  		return -EINVAL;
 3142  	if ((arg->category_inverted | arg->category_mask |
 3143  	     arg->category_anyof_mask | arg->return_mask) & ~PM_SCAN_CATEGORIES)
 3144  		return -EINVAL;
 3145  
 3146  	arg->start = untagged_addr((unsigned long)arg->start);
 3147  	arg->end = untagged_addr((unsigned long)arg->end);
 3148  	arg->vec = untagged_addr((unsigned long)arg->vec);
 3149  
 3150  	/* Validate memory pointers */
 3151  	if (!IS_ALIGNED(arg->start, PAGE_SIZE))
 3152  		return -EINVAL;
 3153  	if (!access_ok((void __user *)(long)arg->start, arg->end - arg->start))
 3154  		return -EFAULT;
 3155  	if (!arg->vec && arg->vec_len)
 3156  		return -EINVAL;
 3157  	if (UINT_MAX == SIZE_MAX && arg->vec_len > SIZE_MAX)
 3158  		return -EINVAL;
 3159  	if (arg->vec && !access_ok((void __user *)(long)arg->vec,
 3160  				   size_mul(arg->vec_len, sizeof(struct page_region))))
 3161  		return -EFAULT;
 3162  
 3163  	/* Fixup default values */
 3164  	arg->end = ALIGN(arg->end, PAGE_SIZE);
 3165  	arg->walk_end = 0;
```

架构实现 `include/asm-generic/access_ok.h:31`：
```c
   29   * for constant 'size' and 'limit' values.
   30   */
   31  static inline int __access_ok(const void __user *ptr, unsigned long size)
   32  {
   33  	unsigned long limit = TASK_SIZE_MAX;
   34  	unsigned long addr = (unsigned long)ptr;
   35  
   36  	if (IS_ENABLED(CONFIG_ALTERNATE_USER_ADDRESS_SPACE) ||
   37  	    !IS_ENABLED(CONFIG_MMU))
   38  		return true;
   39  
   40  	return (size <= limit) && (addr <= (limit - size));
   41  }
   42  #endif
   43  
   44  #ifndef access_ok
   45  #define access_ok(addr, size) likely(__access_ok(addr, size))
   46  #endif
   47  
   48  #endif
   49  
```

使用处 `include/asm-generic/access_ok.h:40`：
```c
   32  {
   33  	unsigned long limit = TASK_SIZE_MAX;
   34  	unsigned long addr = (unsigned long)ptr;
   35  
   36  	if (IS_ENABLED(CONFIG_ALTERNATE_USER_ADDRESS_SPACE) ||
   37  	    !IS_ENABLED(CONFIG_MMU))
   38  		return true;
   39  
   40  	return (size <= limit) && (addr <= (limit - size));
   41  }
   42  #endif
   43  
   44  #ifndef access_ok
```

使用处 `include/asm-generic/access_ok.h:40`：
```c
   32  {
   33  	unsigned long limit = TASK_SIZE_MAX;
   34  	unsigned long addr = (unsigned long)ptr;
   35  
   36  	if (IS_ENABLED(CONFIG_ALTERNATE_USER_ADDRESS_SPACE) ||
   37  	    !IS_ENABLED(CONFIG_MMU))
   38  		return true;
   39  
   40  	return (size <= limit) && (addr <= (limit - size));
   41  }
   42  #endif
   43  
   44  #ifndef access_ok
```

## 5. `kernel/crash_core.c:__crash_shrink_memory` 第 469 行，接口 `crash_free_reserved_phys_range`（T-down）

- 截断：`ram_res -> end`（resource_size_t，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：比较 `include/linux/kexec.h:505` addr < end 传给 crash_free_reserved_phys_range() 的形参 end

```c
  439  
  440  	size += crash_resource_size(&crashk_res);
  441  	size += crash_resource_size(&crashk_low_res);
  442  
  443  	kexec_unlock();
  444  	return size;
  445  }
  446  
  447  static int __crash_shrink_memory(struct resource *old_res,
  448  				 unsigned long new_size)
  449  {
  450  	struct resource *ram_res;
  451  
  452  	ram_res = kzalloc_obj(*ram_res);
  453  	if (!ram_res)
  454  		return -ENOMEM;
  455  
  456  	ram_res->start = old_res->start + new_size;
  457  	ram_res->end   = old_res->end;
  458  	ram_res->flags = IORESOURCE_BUSY | IORESOURCE_SYSTEM_RAM;
  459  	ram_res->name  = "System RAM";
  460  
  461  	if (!new_size) {
  462  		release_resource(old_res);
  463  		old_res->start = 0;
  464  		old_res->end   = 0;
  465  	} else {
  466  		old_res->end = ram_res->start - 1;
  467  	}
  468  
  469  	crash_free_reserved_phys_range(ram_res->start, ram_res->end);
  470  	insert_resource(&iomem_resource, ram_res);
  471  
  472  	return 0;
  473  }
  474  
  475  int crash_shrink_memory(unsigned long new_size)
  476  {
  477  	int ret = 0;
  478  	unsigned long old_size, low_size;
  479  
  480  	if (!kexec_trylock())
  481  		return -EBUSY;
```

架构实现 `include/linux/kexec.h:501`：
```c
  499  
  500  #ifndef crash_free_reserved_phys_range
  501  static inline void crash_free_reserved_phys_range(unsigned long begin, unsigned long end)
  502  {
  503  	unsigned long addr;
  504  
  505  	for (addr = begin; addr < end; addr += PAGE_SIZE)
  506  		free_reserved_page(boot_pfn_to_page(addr >> PAGE_SHIFT));
  507  }
  508  #endif
  509  
  510  static inline unsigned long virt_to_boot_phys(void *addr)
  511  {
  512  	return phys_to_boot_phys(__pa((unsigned long)addr));
  513  }
  514  
  515  static inline void *boot_phys_to_virt(unsigned long entry)
  516  {
  517  	return phys_to_virt(boot_phys_to_phys(entry));
  518  }
  519  
```

使用处 `include/linux/kexec.h:505`：
```c
  497  }
  498  #endif
  499  
  500  #ifndef crash_free_reserved_phys_range
  501  static inline void crash_free_reserved_phys_range(unsigned long begin, unsigned long end)
  502  {
  503  	unsigned long addr;
  504  
  505  	for (addr = begin; addr < end; addr += PAGE_SIZE)
  506  		free_reserved_page(boot_pfn_to_page(addr >> PAGE_SHIFT));
  507  }
  508  #endif
  509  
```

## 6. `drivers/pci/iomap.c:pci_iomap_range` 第 54 行，接口 `ioremap`（T-down）

- 截断：`len`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/pci/iomap.c:54` 作为 size 传给 ioremap() 

```c
   24   * you expect from them in the correct way.
   25   *
   26   * @maxlen specifies the maximum length to map. If you want to get access to
   27   * the complete BAR from offset to the end, pass %0 here.
   28   * */
   29  void __iomem *pci_iomap_range(struct pci_dev *dev,
   30  			      int bar,
   31  			      unsigned long offset,
   32  			      unsigned long maxlen)
   33  {
   34  	resource_size_t start, len;
   35  	unsigned long flags;
   36  
   37  	if (!pci_bar_index_is_valid(bar))
   38  		return NULL;
   39  
   40  	start = pci_resource_start(dev, bar);
   41  	len = pci_resource_len(dev, bar);
   42  	flags = pci_resource_flags(dev, bar);
   43  
   44  	if (len <= offset || !start)
   45  		return NULL;
   46  
   47  	len -= offset;
   48  	start += offset;
   49  	if (maxlen && len > maxlen)
   50  		len = maxlen;
   51  	if (flags & IORESOURCE_IO)
   52  		return __pci_ioport_map(dev, start, len);
   53  	if (flags & IORESOURCE_MEM)
   54  		return ioremap(start, len);
   55  	/* What? */
   56  	return NULL;
   57  }
   58  EXPORT_SYMBOL(pci_iomap_range);
   59  
   60  /**
   61   * pci_iomap_wc_range - create a virtual WC mapping cookie for a PCI BAR
   62   * @dev: PCI device that owns the BAR
   63   * @bar: BAR number
   64   * @offset: map memory at the given offset in BAR
   65   * @maxlen: max length of the memory to map
   66   *
```

架构实现 `arch/arm/include/asm/io.h:379`：
```c
  377   * will provide a write allocate mapping instead.
  378   */
  379  void __iomem *ioremap(resource_size_t res_cookie, size_t size);
  380  #define ioremap ioremap
  381  
  382  /*
  383   * Do not use ioremap_cache for mapping memory. Use memremap instead.
  384   */
  385  void __iomem *ioremap_cache(resource_size_t res_cookie, size_t size);
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
```

## 7. `drivers/pci/pci.c:__pci_ioremap_resource` 第 236 行，接口 `ioremap`（T-down）

- 截断：`size`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/pci/pci.c:236` 作为 size 传给 ioremap() 

```c
  206  	if (ret != PCIBIOS_SUCCESSFUL)
  207  		return -EIO;
  208  
  209  	status &= PCI_STATUS_ERROR_BITS;
  210  	if (status)
  211  		pci_write_config_word(pdev, PCI_STATUS, status);
  212  
  213  	return status;
  214  }
  215  EXPORT_SYMBOL_GPL(pci_status_get_and_clear_errors);
  216  
  217  #ifdef CONFIG_HAS_IOMEM
  218  static void __iomem *__pci_ioremap_resource(struct pci_dev *pdev, int bar,
  219  					    bool write_combine)
  220  {
  221  	struct resource *res = &pdev->resource[bar];
  222  	resource_size_t start = res->start;
  223  	resource_size_t size = resource_size(res);
  224  
  225  	/*
  226  	 * Make sure the BAR is actually a memory resource, not an IO resource
  227  	 */
  228  	if (res->flags & IORESOURCE_UNSET || !(res->flags & IORESOURCE_MEM)) {
  229  		pci_err(pdev, "can't ioremap BAR %d: %pR\n", bar, res);
  230  		return NULL;
  231  	}
  232  
  233  	if (write_combine)
  234  		return ioremap_wc(start, size);
  235  
  236  	return ioremap(start, size);
  237  }
  238  
  239  void __iomem *pci_ioremap_bar(struct pci_dev *pdev, int bar)
  240  {
  241  	return __pci_ioremap_resource(pdev, bar, false);
  242  }
  243  EXPORT_SYMBOL_GPL(pci_ioremap_bar);
  244  
  245  void __iomem *pci_ioremap_wc_bar(struct pci_dev *pdev, int bar)
  246  {
  247  	return __pci_ioremap_resource(pdev, bar, true);
  248  }
```

架构实现 `arch/arm/include/asm/io.h:379`：
```c
  377   * will provide a write allocate mapping instead.
  378   */
  379  void __iomem *ioremap(resource_size_t res_cookie, size_t size);
  380  #define ioremap ioremap
  381  
  382  /*
  383   * Do not use ioremap_cache for mapping memory. Use memremap instead.
  384   */
  385  void __iomem *ioremap_cache(resource_size_t res_cookie, size_t size);
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
```

## 8. `drivers/pci/iomap.c:pci_iomap_wc_range` 第 102 行，接口 `ioremap_wc`（T-down）

- 截断：`len`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/pci/iomap.c:102` 作为 size 传给 ioremap_wc() 

```c
   72   *
   73   * @maxlen specifies the maximum length to map. If you want to get access to
   74   * the complete BAR from offset to the end, pass %0 here.
   75   * */
   76  void __iomem *pci_iomap_wc_range(struct pci_dev *dev,
   77  				 int bar,
   78  				 unsigned long offset,
   79  				 unsigned long maxlen)
   80  {
   81  	resource_size_t start, len;
   82  	unsigned long flags;
   83  
   84  	if (!pci_bar_index_is_valid(bar))
   85  		return NULL;
   86  
   87  	start = pci_resource_start(dev, bar);
   88  	len = pci_resource_len(dev, bar);
   89  	flags = pci_resource_flags(dev, bar);
   90  
   91  	if (len <= offset || !start)
   92  		return NULL;
   93  	if (flags & IORESOURCE_IO)
   94  		return NULL;
   95  
   96  	len -= offset;
   97  	start += offset;
   98  	if (maxlen && len > maxlen)
   99  		len = maxlen;
  100  
  101  	if (flags & IORESOURCE_MEM)
  102  		return ioremap_wc(start, len);
  103  
  104  	/* What? */
  105  	return NULL;
  106  }
  107  EXPORT_SYMBOL_GPL(pci_iomap_wc_range);
  108  
  109  /**
  110   * pci_iomap - create a virtual mapping cookie for a PCI BAR
  111   * @dev: PCI device that owns the BAR
  112   * @bar: BAR number
  113   * @maxlen: length of the memory to map
  114   *
```

架构实现 `arch/arm/include/asm/io.h:388`：
```c
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
  398  /*
  399   * io{read,write}{16,32}be() macros
  400   */
  401  #define ioread16be(p)		({ __u16 __v = be16_to_cpu((__force __be16)__raw_readw(p)); __iormb(); __v; })
  402  #define ioread32be(p)		({ __u32 __v = be32_to_cpu((__force __be32)__raw_readl(p)); __iormb(); __v; })
  403  
  404  #define iowrite16be(v,p)	({ __iowmb(); __raw_writew((__force __u16)cpu_to_be16(v), p); })
  405  #define iowrite32be(v,p)	({ __iowmb(); __raw_writel((__force __u32)cpu_to_be32(v), p); })
  406  
```

## 9. `lib/devres.c:__devm_ioremap` 第 48 行，接口 `ioremap_wc`（T-down）

- 截断：`size`（resource_size_t，64 位）→ size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `lib/devres.c:48` 作为 size 传给 ioremap_wc() 

```c
   18  
   19  void devm_ioremap_release(struct device *dev, void *res)
   20  {
   21  	iounmap(*(void __iomem **)res);
   22  }
   23  
   24  static int devm_ioremap_match(struct device *dev, void *res, void *match_data)
   25  {
   26  	return *(void **)res == match_data;
   27  }
   28  
   29  static void __iomem *__devm_ioremap(struct device *dev, resource_size_t offset,
   30  				    resource_size_t size,
   31  				    enum devm_ioremap_type type)
   32  {
   33  	void __iomem **ptr, *addr = NULL;
   34  
   35  	ptr = devres_alloc_node(devm_ioremap_release, sizeof(*ptr), GFP_KERNEL,
   36  				dev_to_node(dev));
   37  	if (!ptr)
   38  		return NULL;
   39  
   40  	switch (type) {
   41  	case DEVM_IOREMAP:
   42  		addr = ioremap(offset, size);
   43  		break;
   44  	case DEVM_IOREMAP_UC:
   45  		addr = ioremap_uc(offset, size);
   46  		break;
   47  	case DEVM_IOREMAP_WC:
   48  		addr = ioremap_wc(offset, size);
   49  		break;
   50  	case DEVM_IOREMAP_NP:
   51  		addr = ioremap_np(offset, size);
   52  		break;
   53  	}
   54  
   55  	if (addr) {
   56  		*ptr = addr;
   57  		devres_add(dev, ptr);
   58  	} else
   59  		devres_free(ptr);
   60  
```

架构实现 `arch/arm/include/asm/io.h:388`：
```c
  386  #define ioremap_cache ioremap_cache
  387  
  388  void __iomem *ioremap_wc(resource_size_t res_cookie, size_t size);
  389  #define ioremap_wc ioremap_wc
  390  #define ioremap_wt ioremap_wc
  391  
  392  void iounmap(volatile void __iomem *io_addr);
  393  #define iounmap iounmap
  394  
  395  void *arch_memremap_wb(phys_addr_t phys_addr, size_t size, unsigned long flags);
  396  #define arch_memremap_wb arch_memremap_wb
  397  
  398  /*
  399   * io{read,write}{16,32}be() macros
  400   */
  401  #define ioread16be(p)		({ __u16 __v = be16_to_cpu((__force __be16)__raw_readw(p)); __iormb(); __v; })
  402  #define ioread32be(p)		({ __u32 __v = be32_to_cpu((__force __be32)__raw_readl(p)); __iormb(); __v; })
  403  
  404  #define iowrite16be(v,p)	({ __iowmb(); __raw_writew((__force __u16)cpu_to_be16(v), p); })
  405  #define iowrite32be(v,p)	({ __iowmb(); __raw_writel((__force __u32)cpu_to_be32(v), p); })
  406  
```
