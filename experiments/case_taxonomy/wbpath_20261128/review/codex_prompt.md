# 架构实现写回出参 ↔ 公共调用方使用 盲审

背景：Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。
分析器在 5 个构建（riscv、arm64、x86_64、arm LPAE、powerpc64）上，看公共代码把自己的局部变量地址传给架构实现之后，架构实现在每条返回路径上有没有写这个变量，以及公共代码在使用这个变量之前，对返回值的检查能不能挡住“没写”的路径。
下面每一条：至少一个构建上判为“没写的路径能到达使用处”，另一个构建上的实现判为没问题。
请对每一条独立判断：**在合法输入、真实运行的内核上，公共代码有没有可能读到架构实现没写过（未初始化）的值**。
只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `init/calibrate.c:78`（calibrate_delay_direct）调用 `delay_read_timer`，出参是第 0 个实参 `start`（位置 `*`）

- 各构建判定：{'arm': '候选', 'riscv': '满足', 'x86_64': '候选'}
- arm：实现 `arch/arm/lib/delay.c:29`；候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 100 行 比较
- riscv：实现 `arch/riscv/lib/delay.c:112`；满足（所有返回路径都写了）；调用前初始化：None；返回值检查：无；使用处：第 100 行 比较
- x86_64：实现 `arch/x86/lib/delay.c:190`；候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 100 行 比较

公共调用方：
```c
   58  	 * happened first or timer_value was read first. And some asynchronous
   59  	 * event can happen between these two events introducing errors in lpj.
   60  	 *
   61  	 * So, we do
   62  	 * 1. pre_start <- When we are sure that jiffy switch hasn't happened
   63  	 * 2. check jiffy switch
   64  	 * 3. start <- timer value before or after jiffy switch
   65  	 * 4. post_start <- When we are sure that jiffy switch has happened
   66  	 *
   67  	 * Note, we don't know anything about order of 2 and 3.
   68  	 * Now, by looking at post_start and pre_start difference, we can
   69  	 * check whether any asynchronous event happened or not
   70  	 */
   71  
   72  	for (i = 0; i < MAX_DIRECT_CALIBRATION_RETRIES; i++) {
   73  		pre_start = 0;
   74  		delay_read_timer(&start);
   75  		start_jiffies = jiffies;
   76  		while (time_before_eq(jiffies, start_jiffies + 1)) {
   77  			pre_start = start;
   78  			delay_read_timer(&start);
   79  		}
   80  		delay_read_timer(&post_start);
   81  
   82  		pre_end = 0;
   83  		end = post_start;
   84  		while (time_before_eq(jiffies, start_jiffies + 1 +
   85  					       DELAY_CALIBRATION_TICKS)) {
   86  			pre_end = end;
   87  			delay_read_timer(&end);
   88  		}
   89  		delay_read_timer(&post_end);
   90  
```

arm 上选中的实现 `arch/arm/lib/delay.c:29`：
```c
   27  static u64 delay_res;
   28  
   29  bool delay_read_timer(unsigned long *timer_val)
   30  {
   31  	if (!delay_timer)
   32  		return false;
   33  	*timer_val = delay_timer->read_current_timer();
   34  	return true;
   35  }
   36  EXPORT_SYMBOL_GPL(delay_read_timer);
   37  
   38  static inline u64 cyc_to_ns(u64 cyc, u32 mult, u32 shift)
   39  {
   40  	return (cyc * mult) >> shift;
   41  }
   42  
   43  static void __timer_delay(unsigned long cycles)
   44  {
   45  	cycles_t start = get_cycles();
   46  
   47  	while ((get_cycles() - start) < cycles)
   48  		cpu_relax();
   49  }
   50  
   51  static void __timer_const_udelay(unsigned long xloops)
   52  {
   53  	unsigned long long loops = xloops;
   54  	loops *= arm_delay_ops.ticks_per_jiffy;
   55  	__timer_delay(loops >> UDELAY_SHIFT);
   56  }
   57  
   58  static void __timer_udelay(unsigned long usecs)
   59  {
   60  	__timer_const_udelay(usecs * UDELAY_MULT);
   61  }
   62  
   63  void __init register_current_timer_delay(const struct delay_timer *timer)
   64  {
   65  	u32 new_mult, new_shift;
   66  	u64 res;
   67  
   68  	clocks_calc_mult_shift(&new_mult, &new_shift, timer->freq,
   69  			       NSEC_PER_SEC, 3600);
```

riscv 上选中的实现 `arch/riscv/lib/delay.c:112`：
```c
  110  EXPORT_SYMBOL(ndelay);
  111  
  112  bool delay_read_timer(unsigned long *timer_val)
  113  {
  114  	*timer_val = get_cycles();
  115  	return true;
  116  }
  117  
```

x86_64 上选中的实现 `arch/x86/lib/delay.c:190`：
```c
  188  }
  189  
  190  bool delay_read_timer(unsigned long *timer_val)
  191  {
  192  	if (delay_fn == delay_tsc) {
  193  		*timer_val = rdtsc();
  194  		return true;
  195  	}
  196  	return false;
  197  }
  198  
  199  void __delay(unsigned long loops)
  200  {
  201  	delay_fn(loops);
  202  }
  203  EXPORT_SYMBOL(__delay);
  204  
  205  noinline void __const_udelay(unsigned long xloops)
  206  {
  207  	unsigned long lpj = this_cpu_read(cpu_info.loops_per_jiffy) ? : loops_per_jiffy;
  208  	int d0;
  209  
  210  	xloops *= 4;
  211  	asm("mull %%edx"
  212  		:"=d" (xloops), "=&a" (d0)
  213  		:"1" (xloops), "0" (lpj * (HZ / 4)));
  214  
  215  	__delay(++xloops);
  216  }
  217  EXPORT_SYMBOL(__const_udelay);
  218  
  219  void __udelay(unsigned long usecs)
  220  {
  221  	__const_udelay(usecs * 0x000010c7); /* 2**32 / 1000000 (rounded up) */
  222  }
  223  EXPORT_SYMBOL(__udelay);
  224  
  225  void __ndelay(unsigned long nsecs)
  226  {
  227  	__const_udelay(nsecs * 0x00005); /* 2**32 / 1000000000 (rounded up) */
  228  }
  229  EXPORT_SYMBOL(__ndelay);
  230  
```

## 2. `init/calibrate.c:80`（calibrate_delay_direct）调用 `delay_read_timer`，出参是第 0 个实参 `post_start`（位置 `*`）

- 各构建判定：{'arm': '候选', 'riscv': '满足', 'x86_64': '候选'}
- arm：实现 `arch/arm/lib/delay.c:29`；候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 83 行 断点
- riscv：实现 `arch/riscv/lib/delay.c:112`；满足（所有返回路径都写了）；调用前初始化：None；返回值检查：无；使用处：第 83 行 断点
- x86_64：实现 `arch/x86/lib/delay.c:190`；候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 83 行 断点

公共调用方：
```c
   60  	 *
   61  	 * So, we do
   62  	 * 1. pre_start <- When we are sure that jiffy switch hasn't happened
   63  	 * 2. check jiffy switch
   64  	 * 3. start <- timer value before or after jiffy switch
   65  	 * 4. post_start <- When we are sure that jiffy switch has happened
   66  	 *
   67  	 * Note, we don't know anything about order of 2 and 3.
   68  	 * Now, by looking at post_start and pre_start difference, we can
   69  	 * check whether any asynchronous event happened or not
   70  	 */
   71  
   72  	for (i = 0; i < MAX_DIRECT_CALIBRATION_RETRIES; i++) {
   73  		pre_start = 0;
   74  		delay_read_timer(&start);
   75  		start_jiffies = jiffies;
   76  		while (time_before_eq(jiffies, start_jiffies + 1)) {
   77  			pre_start = start;
   78  			delay_read_timer(&start);
   79  		}
   80  		delay_read_timer(&post_start);
   81  
   82  		pre_end = 0;
   83  		end = post_start;
   84  		while (time_before_eq(jiffies, start_jiffies + 1 +
   85  					       DELAY_CALIBRATION_TICKS)) {
   86  			pre_end = end;
   87  			delay_read_timer(&end);
   88  		}
   89  		delay_read_timer(&post_end);
   90  
   91  		timer_rate_max = (post_end - pre_start) /
   92  					DELAY_CALIBRATION_TICKS;
```

arm 上选中的实现 `arch/arm/lib/delay.c:29`：
```c
   27  static u64 delay_res;
   28  
   29  bool delay_read_timer(unsigned long *timer_val)
   30  {
   31  	if (!delay_timer)
   32  		return false;
   33  	*timer_val = delay_timer->read_current_timer();
   34  	return true;
   35  }
   36  EXPORT_SYMBOL_GPL(delay_read_timer);
   37  
   38  static inline u64 cyc_to_ns(u64 cyc, u32 mult, u32 shift)
   39  {
   40  	return (cyc * mult) >> shift;
   41  }
   42  
   43  static void __timer_delay(unsigned long cycles)
   44  {
   45  	cycles_t start = get_cycles();
   46  
   47  	while ((get_cycles() - start) < cycles)
   48  		cpu_relax();
   49  }
   50  
   51  static void __timer_const_udelay(unsigned long xloops)
   52  {
   53  	unsigned long long loops = xloops;
   54  	loops *= arm_delay_ops.ticks_per_jiffy;
   55  	__timer_delay(loops >> UDELAY_SHIFT);
   56  }
   57  
   58  static void __timer_udelay(unsigned long usecs)
   59  {
   60  	__timer_const_udelay(usecs * UDELAY_MULT);
   61  }
   62  
   63  void __init register_current_timer_delay(const struct delay_timer *timer)
   64  {
   65  	u32 new_mult, new_shift;
   66  	u64 res;
   67  
   68  	clocks_calc_mult_shift(&new_mult, &new_shift, timer->freq,
   69  			       NSEC_PER_SEC, 3600);
```

riscv 上选中的实现 `arch/riscv/lib/delay.c:112`：
```c
  110  EXPORT_SYMBOL(ndelay);
  111  
  112  bool delay_read_timer(unsigned long *timer_val)
  113  {
  114  	*timer_val = get_cycles();
  115  	return true;
  116  }
  117  
```

x86_64 上选中的实现 `arch/x86/lib/delay.c:190`：
```c
  188  }
  189  
  190  bool delay_read_timer(unsigned long *timer_val)
  191  {
  192  	if (delay_fn == delay_tsc) {
  193  		*timer_val = rdtsc();
  194  		return true;
  195  	}
  196  	return false;
  197  }
  198  
  199  void __delay(unsigned long loops)
  200  {
  201  	delay_fn(loops);
  202  }
  203  EXPORT_SYMBOL(__delay);
  204  
  205  noinline void __const_udelay(unsigned long xloops)
  206  {
  207  	unsigned long lpj = this_cpu_read(cpu_info.loops_per_jiffy) ? : loops_per_jiffy;
  208  	int d0;
  209  
  210  	xloops *= 4;
  211  	asm("mull %%edx"
  212  		:"=d" (xloops), "=&a" (d0)
  213  		:"1" (xloops), "0" (lpj * (HZ / 4)));
  214  
  215  	__delay(++xloops);
  216  }
  217  EXPORT_SYMBOL(__const_udelay);
  218  
  219  void __udelay(unsigned long usecs)
  220  {
  221  	__const_udelay(usecs * 0x000010c7); /* 2**32 / 1000000 (rounded up) */
  222  }
  223  EXPORT_SYMBOL(__udelay);
  224  
  225  void __ndelay(unsigned long nsecs)
  226  {
  227  	__const_udelay(nsecs * 0x00005); /* 2**32 / 1000000000 (rounded up) */
  228  }
  229  EXPORT_SYMBOL(__ndelay);
  230  
```

## 3. `init/calibrate.c:74`（calibrate_delay_direct）调用 `delay_read_timer`，出参是第 0 个实参 `start`（位置 `*`）

- 各构建判定：{'arm': '候选', 'riscv': '满足', 'x86_64': '候选'}
- arm：实现 `arch/arm/lib/delay.c:29`；候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 77 行 断点
- riscv：实现 `arch/riscv/lib/delay.c:112`；满足（所有返回路径都写了）；调用前初始化：None；返回值检查：无；使用处：第 77 行 断点
- x86_64：实现 `arch/x86/lib/delay.c:190`；候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 77 行 断点

公共调用方：
```c
   54  	 * A simple loop like
   55  	 *	while ( jiffies < start_jiffies+1)
   56  	 *		start = delay_read_timer();
   57  	 * will not do. As we don't really know whether jiffy switch
   58  	 * happened first or timer_value was read first. And some asynchronous
   59  	 * event can happen between these two events introducing errors in lpj.
   60  	 *
   61  	 * So, we do
   62  	 * 1. pre_start <- When we are sure that jiffy switch hasn't happened
   63  	 * 2. check jiffy switch
   64  	 * 3. start <- timer value before or after jiffy switch
   65  	 * 4. post_start <- When we are sure that jiffy switch has happened
   66  	 *
   67  	 * Note, we don't know anything about order of 2 and 3.
   68  	 * Now, by looking at post_start and pre_start difference, we can
   69  	 * check whether any asynchronous event happened or not
   70  	 */
   71  
   72  	for (i = 0; i < MAX_DIRECT_CALIBRATION_RETRIES; i++) {
   73  		pre_start = 0;
   74  		delay_read_timer(&start);
   75  		start_jiffies = jiffies;
   76  		while (time_before_eq(jiffies, start_jiffies + 1)) {
   77  			pre_start = start;
   78  			delay_read_timer(&start);
   79  		}
   80  		delay_read_timer(&post_start);
   81  
   82  		pre_end = 0;
   83  		end = post_start;
   84  		while (time_before_eq(jiffies, start_jiffies + 1 +
   85  					       DELAY_CALIBRATION_TICKS)) {
   86  			pre_end = end;
```

arm 上选中的实现 `arch/arm/lib/delay.c:29`：
```c
   27  static u64 delay_res;
   28  
   29  bool delay_read_timer(unsigned long *timer_val)
   30  {
   31  	if (!delay_timer)
   32  		return false;
   33  	*timer_val = delay_timer->read_current_timer();
   34  	return true;
   35  }
   36  EXPORT_SYMBOL_GPL(delay_read_timer);
   37  
   38  static inline u64 cyc_to_ns(u64 cyc, u32 mult, u32 shift)
   39  {
   40  	return (cyc * mult) >> shift;
   41  }
   42  
   43  static void __timer_delay(unsigned long cycles)
   44  {
   45  	cycles_t start = get_cycles();
   46  
   47  	while ((get_cycles() - start) < cycles)
   48  		cpu_relax();
   49  }
   50  
   51  static void __timer_const_udelay(unsigned long xloops)
   52  {
   53  	unsigned long long loops = xloops;
   54  	loops *= arm_delay_ops.ticks_per_jiffy;
   55  	__timer_delay(loops >> UDELAY_SHIFT);
   56  }
   57  
   58  static void __timer_udelay(unsigned long usecs)
   59  {
   60  	__timer_const_udelay(usecs * UDELAY_MULT);
   61  }
   62  
   63  void __init register_current_timer_delay(const struct delay_timer *timer)
   64  {
   65  	u32 new_mult, new_shift;
   66  	u64 res;
   67  
   68  	clocks_calc_mult_shift(&new_mult, &new_shift, timer->freq,
   69  			       NSEC_PER_SEC, 3600);
```

riscv 上选中的实现 `arch/riscv/lib/delay.c:112`：
```c
  110  EXPORT_SYMBOL(ndelay);
  111  
  112  bool delay_read_timer(unsigned long *timer_val)
  113  {
  114  	*timer_val = get_cycles();
  115  	return true;
  116  }
  117  
```

x86_64 上选中的实现 `arch/x86/lib/delay.c:190`：
```c
  188  }
  189  
  190  bool delay_read_timer(unsigned long *timer_val)
  191  {
  192  	if (delay_fn == delay_tsc) {
  193  		*timer_val = rdtsc();
  194  		return true;
  195  	}
  196  	return false;
  197  }
  198  
  199  void __delay(unsigned long loops)
  200  {
  201  	delay_fn(loops);
  202  }
  203  EXPORT_SYMBOL(__delay);
  204  
  205  noinline void __const_udelay(unsigned long xloops)
  206  {
  207  	unsigned long lpj = this_cpu_read(cpu_info.loops_per_jiffy) ? : loops_per_jiffy;
  208  	int d0;
  209  
  210  	xloops *= 4;
  211  	asm("mull %%edx"
  212  		:"=d" (xloops), "=&a" (d0)
  213  		:"1" (xloops), "0" (lpj * (HZ / 4)));
  214  
  215  	__delay(++xloops);
  216  }
  217  EXPORT_SYMBOL(__const_udelay);
  218  
  219  void __udelay(unsigned long usecs)
  220  {
  221  	__const_udelay(usecs * 0x000010c7); /* 2**32 / 1000000 (rounded up) */
  222  }
  223  EXPORT_SYMBOL(__udelay);
  224  
  225  void __ndelay(unsigned long nsecs)
  226  {
  227  	__const_udelay(nsecs * 0x00005); /* 2**32 / 1000000000 (rounded up) */
  228  }
  229  EXPORT_SYMBOL(__ndelay);
  230  
```

## 4. `init/calibrate.c:89`（calibrate_delay_direct）调用 `delay_read_timer`，出参是第 0 个实参 `post_end`（位置 `*`）

- 各构建判定：{'arm': '候选', 'riscv': '满足', 'x86_64': '候选'}
- arm：实现 `arch/arm/lib/delay.c:29`；候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 91 行 断点
- riscv：实现 `arch/riscv/lib/delay.c:112`；满足（所有返回路径都写了）；调用前初始化：None；返回值检查：无；使用处：第 91 行 断点
- x86_64：实现 `arch/x86/lib/delay.c:190`；候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）；调用前初始化：None；返回值检查：无；使用处：第 91 行 断点

公共调用方：
```c
   69  	 * check whether any asynchronous event happened or not
   70  	 */
   71  
   72  	for (i = 0; i < MAX_DIRECT_CALIBRATION_RETRIES; i++) {
   73  		pre_start = 0;
   74  		delay_read_timer(&start);
   75  		start_jiffies = jiffies;
   76  		while (time_before_eq(jiffies, start_jiffies + 1)) {
   77  			pre_start = start;
   78  			delay_read_timer(&start);
   79  		}
   80  		delay_read_timer(&post_start);
   81  
   82  		pre_end = 0;
   83  		end = post_start;
   84  		while (time_before_eq(jiffies, start_jiffies + 1 +
   85  					       DELAY_CALIBRATION_TICKS)) {
   86  			pre_end = end;
   87  			delay_read_timer(&end);
   88  		}
   89  		delay_read_timer(&post_end);
   90  
   91  		timer_rate_max = (post_end - pre_start) /
   92  					DELAY_CALIBRATION_TICKS;
   93  		timer_rate_min = (pre_end - post_start) /
   94  					DELAY_CALIBRATION_TICKS;
   95  
   96  		/*
   97  		 * If the upper limit and lower limit of the timer_rate is
   98  		 * >= 12.5% apart, redo calibration.
   99  		 */
  100  		if (start >= post_end)
  101  			printk(KERN_NOTICE "calibrate_delay_direct() ignoring "
```

arm 上选中的实现 `arch/arm/lib/delay.c:29`：
```c
   27  static u64 delay_res;
   28  
   29  bool delay_read_timer(unsigned long *timer_val)
   30  {
   31  	if (!delay_timer)
   32  		return false;
   33  	*timer_val = delay_timer->read_current_timer();
   34  	return true;
   35  }
   36  EXPORT_SYMBOL_GPL(delay_read_timer);
   37  
   38  static inline u64 cyc_to_ns(u64 cyc, u32 mult, u32 shift)
   39  {
   40  	return (cyc * mult) >> shift;
   41  }
   42  
   43  static void __timer_delay(unsigned long cycles)
   44  {
   45  	cycles_t start = get_cycles();
   46  
   47  	while ((get_cycles() - start) < cycles)
   48  		cpu_relax();
   49  }
   50  
   51  static void __timer_const_udelay(unsigned long xloops)
   52  {
   53  	unsigned long long loops = xloops;
   54  	loops *= arm_delay_ops.ticks_per_jiffy;
   55  	__timer_delay(loops >> UDELAY_SHIFT);
   56  }
   57  
   58  static void __timer_udelay(unsigned long usecs)
   59  {
   60  	__timer_const_udelay(usecs * UDELAY_MULT);
   61  }
   62  
   63  void __init register_current_timer_delay(const struct delay_timer *timer)
   64  {
   65  	u32 new_mult, new_shift;
   66  	u64 res;
   67  
   68  	clocks_calc_mult_shift(&new_mult, &new_shift, timer->freq,
   69  			       NSEC_PER_SEC, 3600);
```

riscv 上选中的实现 `arch/riscv/lib/delay.c:112`：
```c
  110  EXPORT_SYMBOL(ndelay);
  111  
  112  bool delay_read_timer(unsigned long *timer_val)
  113  {
  114  	*timer_val = get_cycles();
  115  	return true;
  116  }
  117  
```

x86_64 上选中的实现 `arch/x86/lib/delay.c:190`：
```c
  188  }
  189  
  190  bool delay_read_timer(unsigned long *timer_val)
  191  {
  192  	if (delay_fn == delay_tsc) {
  193  		*timer_val = rdtsc();
  194  		return true;
  195  	}
  196  	return false;
  197  }
  198  
  199  void __delay(unsigned long loops)
  200  {
  201  	delay_fn(loops);
  202  }
  203  EXPORT_SYMBOL(__delay);
  204  
  205  noinline void __const_udelay(unsigned long xloops)
  206  {
  207  	unsigned long lpj = this_cpu_read(cpu_info.loops_per_jiffy) ? : loops_per_jiffy;
  208  	int d0;
  209  
  210  	xloops *= 4;
  211  	asm("mull %%edx"
  212  		:"=d" (xloops), "=&a" (d0)
  213  		:"1" (xloops), "0" (lpj * (HZ / 4)));
  214  
  215  	__delay(++xloops);
  216  }
  217  EXPORT_SYMBOL(__const_udelay);
  218  
  219  void __udelay(unsigned long usecs)
  220  {
  221  	__const_udelay(usecs * 0x000010c7); /* 2**32 / 1000000 (rounded up) */
  222  }
  223  EXPORT_SYMBOL(__udelay);
  224  
  225  void __ndelay(unsigned long nsecs)
  226  {
  227  	__const_udelay(nsecs * 0x00005); /* 2**32 / 1000000000 (rounded up) */
  228  }
  229  EXPORT_SYMBOL(__ndelay);
  230  
```
