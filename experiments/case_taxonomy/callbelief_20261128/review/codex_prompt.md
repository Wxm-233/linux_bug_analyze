# 公共调用方 ↔ 架构实现 返回值约定 盲审

背景：Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。
分析器在 5 个构建（riscv、arm64、x86_64、arm LPAE、powerpc64）上，比较公共代码对某个架构接口返回值的处理方式，和该构建实际选中的架构实现会返回什么。
请对每一条独立判断：**在合法输入、真实运行的内核上，这里有没有可能因为返回值约定不一致（或返回值没被检查）而出现可观察的错误行为**。
只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `drivers/clk/hisilicon/clk-hi3559a.c:678`（hi3559av100_shub_default_clk_set），接口 `__ioremap_prot`

- 来源：S1；公共调用方的处理方式：未检查（第一次使用不是检查：第 681 行：作为实参传给 readl_relaxed()）
- 编入这个调用点的构建：arm64
- 同一接口其他公共调用点：已处理 49 个、未检查 0 个

```c
  658  	{
  659  		HI3559AV100_SHUB_UART5_CLK, "clk_shub_uart5", "shub_uart_source_clk",
  660  		0, 0x1c, 21, 0,
  661  	},
  662  	{
  663  		HI3559AV100_SHUB_UART6_CLK, "clk_shub_uart6", "shub_uart_source_clk",
  664  		0, 0x1c, 25, 0,
  665  	},
  666  
  667  	{
  668  		HI3559AV100_SHUB_EDMAC_CLK, "clk_shub_dmac", "shub_clk",
  669  		0, 0x24, 4, 0,
  670  	},
  671  };
  672  
  673  static int hi3559av100_shub_default_clk_set(void)
  674  {
  675  	void __iomem *crg_base;
  676  	unsigned int val;
  677  
  678  	crg_base = ioremap(CRG_BASE_ADDR, SZ_4K);
  679  
  680  	/* SSP: 192M/2 */
  681  	val = readl_relaxed(crg_base + 0x20);
  682  	val |= (0x2 << 24);
  683  	writel_relaxed(val, crg_base + 0x20);
  684  
  685  	/* UART: 192M/8 */
  686  	val = readl_relaxed(crg_base + 0x1C);
  687  	val |= (0x1 << 28);
  688  	writel_relaxed(val, crg_base + 0x1C);
  689  
  690  	iounmap(crg_base);
```

arm64 上选中的实现 `arch/arm64/mm/ioremap.c:17`（返回类别：NULL, 其他）：
```c
   15  }
   16  
   17  void __iomem *__ioremap_prot(phys_addr_t phys_addr, size_t size,
   18  			     pgprot_t pgprot)
   19  {
   20  	unsigned long last_addr = phys_addr + size - 1;
   21  
   22  	/* Don't allow outside PHYS_MASK */
   23  	if (last_addr & ~PHYS_MASK)
   24  		return NULL;
   25  
   26  	/* Don't allow RAM to be mapped. */
   27  	if (WARN_ONCE(pfn_is_map_memory(__phys_to_pfn(phys_addr)),
   28  		      "ioremap attempted on RAM pfn\n"))
   29  		return NULL;
   30  
   31  	/*
   32  	 * If a hook is registered (e.g. for confidential computing
   33  	 * purposes), call that now and barf if it fails.
   34  	 */
   35  	if (unlikely(ioremap_prot_hook) &&
   36  	    WARN_ON(ioremap_prot_hook(phys_addr, size, &pgprot))) {
   37  		return NULL;
   38  	}
   39  
   40  	return generic_ioremap_prot(phys_addr, size, pgprot);
   41  }
   42  EXPORT_SYMBOL(__ioremap_prot);
   43  
   44  /*
   45   * Must be called after early_fixmap_init
   46   */
   47  void __init early_ioremap_init(void)
```

## 2. `include/linux/ftrace.h:1180`（get_lock_parent_ip），接口 `return_address`

- 来源：S1；公共调用方的处理方式：未检查（第一次使用不是检查：第 1181 行：作为实参传给 in_lock_functions()）
- 编入这个调用点的构建：arm, riscv
- 同一接口其他公共调用点：已处理 1 个、未检查 0 个

```c
 1160  #  define ftrace_return_address(n) __builtin_return_address(n)
 1161  # else
 1162  #  define ftrace_return_address(n) 0UL
 1163  # endif
 1164  #endif
 1165  
 1166  #define CALLER_ADDR0 ((unsigned long)ftrace_return_address0)
 1167  #define CALLER_ADDR1 ((unsigned long)ftrace_return_address(1))
 1168  #define CALLER_ADDR2 ((unsigned long)ftrace_return_address(2))
 1169  #define CALLER_ADDR3 ((unsigned long)ftrace_return_address(3))
 1170  #define CALLER_ADDR4 ((unsigned long)ftrace_return_address(4))
 1171  #define CALLER_ADDR5 ((unsigned long)ftrace_return_address(5))
 1172  #define CALLER_ADDR6 ((unsigned long)ftrace_return_address(6))
 1173  
 1174  static __always_inline unsigned long get_lock_parent_ip(void)
 1175  {
 1176  	unsigned long addr = CALLER_ADDR0;
 1177  
 1178  	if (!in_lock_functions(addr))
 1179  		return addr;
 1180  	addr = CALLER_ADDR1;
 1181  	if (!in_lock_functions(addr))
 1182  		return addr;
 1183  	return CALLER_ADDR2;
 1184  }
 1185  
 1186  #ifdef CONFIG_TRACE_PREEMPT_TOGGLE
 1187    extern void trace_preempt_on(unsigned long a0, unsigned long a1);
 1188    extern void trace_preempt_off(unsigned long a0, unsigned long a1);
 1189  #else
 1190  /*
 1191   * Use defines instead of static inlines because some arches will make code out
 1192   * of the CALLER_ADDR, when we really want these to be a real nop.
```

riscv 上选中的实现 `arch/riscv/kernel/return_address.c:32`（返回类别：其他, NULL）：
```c
   30  NOKPROBE_SYMBOL(save_return_addr);
   31  
   32  noinline void *return_address(unsigned int level)
   33  {
   34  	struct return_address_data data;
   35  
   36  	data.level = level + 3;
   37  	data.addr = NULL;
   38  
   39  	arch_stack_walk(save_return_addr, &data, current, NULL);
   40  
   41  	if (!data.level)
   42  		return data.addr;
   43  	else
   44  		return NULL;
   45  
   46  }
   47  EXPORT_SYMBOL_GPL(return_address);
   48  NOKPROBE_SYMBOL(return_address);
   49  
```

arm 上选中的实现 `arch/arm/include/asm/ftrace.h:51`（返回类别：NULL）：
```c
   49  #else
   50  
   51  static inline void *return_address(unsigned int level)
   52  {
   53         return NULL;
   54  }
   55  
   56  #endif
   57  
   58  #define ftrace_return_address(n) return_address(n)
   59  
   60  #define ARCH_HAS_SYSCALL_MATCH_SYM_NAME
   61  
   62  static inline bool arch_syscall_match_sym_name(const char *sym,
   63  					       const char *name)
   64  {
   65  	if (!strcmp(sym, "sys_mmap2"))
   66  		sym = "sys_mmap_pgoff";
   67  	else if (!strcmp(sym, "sys_statfs64_wrapper"))
   68  		sym = "sys_statfs64";
   69  	else if (!strcmp(sym, "sys_fstatfs64_wrapper"))
   70  		sym = "sys_fstatfs64";
   71  	else if (!strcmp(sym, "sys_arm_fadvise64_64"))
   72  		sym = "sys_fadvise64_64";
   73  
   74  	/* Ignore case since sym may start with "SyS" instead of "sys" */
   75  	return !strcasecmp(sym, name);
   76  }
   77  
   78  void prepare_ftrace_return(unsigned long *parent, unsigned long self,
   79  			   unsigned long frame_pointer,
   80  			   unsigned long stack_pointer);
   81  
```
