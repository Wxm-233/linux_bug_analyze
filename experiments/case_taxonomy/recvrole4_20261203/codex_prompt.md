# 静态分析结果的独立复核（学术研究，第二标注人）

你好。我们在做一项 Linux 内核静态分析研究：程序在内核函数里找到“一个判断语句用到了函数的某个形参”，想知道这个判断在代码里起什么作用。我们需要一位独立的审查者给下面 30 个样本（和上次不是同一批）打标签，作为评测的标准答案。样本都来自公开的内核源码（Linux 主线及其两个旧版本），不涉及任何漏洞利用。

**请只依据下面给的材料作答：不要读本地文件、不要运行命令、不要上网查源码。** 材料不够就标“不能裁定”。

每个样本给了：程序挑出的编号语句（“证据包”，签名、判断、出口、判断之后用到该形参的语句），以及该函数的源码（带行号）。请回答：

1. **value**：这个判断约束的是哪个值，从“候选值”里选一个名字。约定：判断约束的是该形参所指的对象或它的字段（如 `*p`、`p->x`）时，value 仍填这个形参；判断检查一次操作是否失败时，value 填传给那次操作的形参。如果判断真正约束的是另一个形参或局部量、和候选值无关，role 标“不能裁定”。
2. **role**（五选一，或“不能裁定”）：
   - 使用前提：这个值必须满足某个条件，后面的某次使用才正确，判断就是在使用前把不满足的情况挡掉（或用断言报错）。例如 `if (!p) return -EINVAL;` 之后 `p->x`。
   - 前一步失败处理：判断检查的是一次操作（分配、复制、映射、查找、调用钩子等）有没有失败，失败就退出；它说明那次操作可能失败，不是在要求这个值满足什么。例如 `if (get_user(len, optlen)) return -EFAULT;`。
   - 正常查询结果：函数本来就是查找 / 转换类，值不合适时返回“没有”（NULL、0、false）是正常的答案，不是错误。
   - 正常分派：按值选择不同的处理（解析命令行、按类型分支），匹配上就走某一支，不是在挡错误输入。
   - 证据不足 / 不能裁定：材料不够；或真正被约束的值不在候选值里；或证据包里没有任何“使用”语句依赖这个判断（判断后的使用都在别的路径上）。
3. 如果是使用前提：
   - **predicates**：请写出**所有**说得通的条件说法（会和另一位审查者取并集），可以多选：非空、非错误指针、范围内、对齐、用户地址可访问、线性映射地址、有效页帧、谓词为真（判断里调用了一个谓词函数）、其他；
   - **uses**：证据包里**所有**说得通的、依赖这个判断的“使用”语句编号（只写标“使用”的编号；只是打印、或者在别的分支里的不算）。

只输出一个 JSON 对象，不要别的文字：
{"labels": [{"uid": "H01", "value": "pe", "role": "使用前提", "predicates": ["非空"], "uses": [4], "why": "不超过 40 字"}, ...]}
30 个样本都要有。非使用前提时 predicates、uses 填空数组。

---

## N01  arch/x86/kernel/cpu/topology.c:373:topology_hotplug_apic（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/cpu/topology.c
候选值：apic_id
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 373 行：int topology_hotplug_apic(u32 apic_id, u32 acpi_id)
#2 [条件] 第 376 行：if (apic_id >= MAX_LOCAL_APIC)
#3 [出口] 第 376 行：return -EINVAL;
#4 [调用者传值] 第 787 行：int cpu = topology_hotplug_apic(physid, acpi_id);
#5 [使用] 第 380 行：if (!test_bit(apic_id, apic_maps[TOPO_SMT_DOMAIN].map)) return -ENODEV;
#6 [使用] 第 383 行：cpu = topo_lookup_cpuid(apic_id);
#7 [使用] 第 387 行：set_bit(apic_id, phys_cpu_present_map);
#8 [使用] 第 388 行：topo_set_cpuids(cpu, apic_id, acpi_id);
#9 [使用] 第 389 行：cpu_mark_primary_thread(cpu, apic_id);
判断语句是 #2。
可以点名要定义的函数：cpu_mark_primary_thread, set_bit, topo_lookup_cpuid, topo_set_cpuids, topology_hotplug_apic
```

函数源码（第 372～391 行）：

```c
  372  int topology_hotplug_apic(u32 apic_id, u32 acpi_id)
  373  {
  374  	int cpu;
  375  
  376  	if (apic_id >= MAX_LOCAL_APIC)
  377  		return -EINVAL;
  378  
  379  	/* Reject if the APIC ID was not registered during enumeration. */
  380  	if (!test_bit(apic_id, apic_maps[TOPO_SMT_DOMAIN].map))
  381  		return -ENODEV;
  382  
  383  	cpu = topo_lookup_cpuid(apic_id);
  384  	if (cpu < 0)
  385  		return -ENOSPC;
  386  
  387  	set_bit(apic_id, phys_cpu_present_map);
  388  	topo_set_cpuids(cpu, apic_id, acpi_id);
  389  	cpu_mark_primary_thread(cpu, apic_id);
  390  	return cpu;
  391  }
```

调用者（继承来的，只列一层）：

- `arch/x86/kernel/acpi/boot.c:786:acpi_map_cpu` 第 787 行：`int cpu = topology_hotplug_apic(physid, acpi_id);`

## N02  arch/arm/mach-omap2/omap_hwmod.c:2278:_init_mpu_rt_base（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/mach-omap2/omap_hwmod.c
候选值：oh
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 2278 行：static int __init _init_mpu_rt_base(struct omap_hwmod *oh, void *data, int index, struct device_node *np)
#2 [条件] 第 2283 行：if (!oh)
#3 [出口] 第 2283 行：return -EINVAL;
#4 [调用者传值] 第 2366 行：r = _init_mpu_rt_base(oh, NULL, index, np);
#5 [使用] 第 2286 行：_save_mpu_port_index(oh);
#6 [使用] 第 2289 行：if (!oh->class->sysc) return 0;
#7 [使用] 第 2293 行：if (oh->_int_flags & _HWMOD_NO_MPU_PORT) return -ENXIO;
#8 [使用] 第 2297 行：pr_err("omap_hwmod: %s: no dt node\n", oh->name);
#9 [使用] 第 2302 行：error = omap_hwmod_parse_module_range(oh, np, &res);
#10 [使用] 第 2307 行：if (!va_start) va_start = of_iomap(np, index + oh->mpu_rt_idx);
#11 [使用] 第 2310 行：pr_err("omap_hwmod: %s: Missing dt reg%i for %pOF\n", oh->name, index, np);
#12 [使用] 第 2315 行：pr_debug("omap_hwmod: %s: MPU register target at va %p\n", oh->name, va_start);
判断语句是 #2。
可以点名要定义的函数：_init_mpu_rt_base, _save_mpu_port_index, of_iomap, omap_hwmod_parse_module_range
```

函数源码（第 2276～2320 行）：

```c
 2276  static int __init _init_mpu_rt_base(struct omap_hwmod *oh, void *data,
 2277  				    int index, struct device_node *np)
 2278  {
 2279  	void __iomem *va_start = NULL;
 2280  	struct resource res;
 2281  	int error;
 2282  
 2283  	if (!oh)
 2284  		return -EINVAL;
 2285  
 2286  	_save_mpu_port_index(oh);
 2287  
 2288  	/* if we don't need sysc access we don't need to ioremap */
 2289  	if (!oh->class->sysc)
 2290  		return 0;
 2291  
 2292  	/* we can't continue without MPU PORT if we need sysc access */
 2293  	if (oh->_int_flags & _HWMOD_NO_MPU_PORT)
 2294  		return -ENXIO;
 2295  
 2296  	if (!np) {
 2297  		pr_err("omap_hwmod: %s: no dt node\n", oh->name);
 2298  		return -ENXIO;
 2299  	}
 2300  
 2301  	/* Do we have a dts range for the interconnect target module? */
 2302  	error = omap_hwmod_parse_module_range(oh, np, &res);
 2303  	if (!error)
 2304  		va_start = ioremap(res.start, resource_size(&res));
 2305  
 2306  	/* No ranges, rely on device reg entry */
 2307  	if (!va_start)
 2308  		va_start = of_iomap(np, index + oh->mpu_rt_idx);
 2309  	if (!va_start) {
 2310  		pr_err("omap_hwmod: %s: Missing dt reg%i for %pOF\n",
 2311  		       oh->name, index, np);
 2312  		return -ENXIO;
 2313  	}
 2314  
 2315  	pr_debug("omap_hwmod: %s: MPU register target at va %p\n",
 2316  		 oh->name, va_start);
 2317  
 2318  	oh->_mpu_rt_va = va_start;
 2319  	return 0;
 2320  }
```

调用者（继承来的，只列一层）：

- `arch/arm/mach-omap2/omap_hwmod.c:2347:_init` 第 2366 行：`r = _init_mpu_rt_base(oh, NULL, index, np);`

## N03  arch/arm/mm/ioremap.c:460:pci_remap_iospace（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm/mm/ioremap.c
候选值：res
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 460 行：int pci_remap_iospace(const struct resource *res, phys_addr_t phys_addr)
#2 [条件] 第 466 行：if (res->end > IO_SPACE_LIMIT)
#3 [出口] 第 466 行：return -EINVAL;
#4 [调用者传值] 第 4276 行：error = pci_remap_iospace(res, phys_addr);
#5 [使用] 第 469 行：return ioremap_page_range(vaddr, vaddr + resource_size(res), phys_addr, __pgprot(get_mem_type(pci_ioremap_mem_type)->prot_pte));
判断语句是 #2。
可以点名要定义的函数：get_mem_type, ioremap_page_range, pci_remap_iospace, resource_size
```

函数源码（第 459～471 行）：

```c
  459  int pci_remap_iospace(const struct resource *res, phys_addr_t phys_addr)
  460  {
  461  	unsigned long vaddr = (unsigned long)PCI_IOBASE + res->start;
  462  
  463  	if (!(res->flags & IORESOURCE_IO))
  464  		return -EINVAL;
  465  
  466  	if (res->end > IO_SPACE_LIMIT)
  467  		return -EINVAL;
  468  
  469  	return ioremap_page_range(vaddr, vaddr + resource_size(res), phys_addr,
  470  				  __pgprot(get_mem_type(pci_ioremap_mem_type)->prot_pte));
  471  }
```

调用者（继承来的，只列一层）：

- `drivers/pci/pci.c:4268:devm_pci_remap_iospace` 第 4276 行：`error = pci_remap_iospace(res, phys_addr);`

## N04  arch/x86/kernel/cpu/mce/severity.c:419:s_next（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/cpu/mce/severity.c
候选值：pos
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 419 行：static void *s_next(struct seq_file *f, void *data, loff_t *pos)
#2 [条件] 第 420 行：if (++(*pos) >= ARRAY_SIZE(severities))
#3 [出口] 第 420 行：return NULL;
#4 [使用] 第 422 行：return &severities[*pos];
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 418～423 行）：

```c
  418  static void *s_next(struct seq_file *f, void *data, loff_t *pos)
  419  {
  420  	if (++(*pos) >= ARRAY_SIZE(severities))
  421  		return NULL;
  422  	return &severities[*pos];
  423  }
```

## N05  arch/powerpc/kernel/module_32.c:324:module_finalize_ftrace（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/module_32.c
候选值：module
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 324 行：int module_finalize_ftrace(struct module *module, const Elf_Shdr *sechdrs)
#2 [条件] 第 328 行：if (!module->arch.tramp)
#3 [出口] 第 328 行：return -ENOENT;
#4 [调用者传值] 第 42 行：rc = module_finalize_ftrace(me, sechdrs);
#5 [使用] 第 331 行：#ifdef CONFIG_DYNAMIC_FTRACE_WITH_REGS module->arch.tramp_regs = do_plt_call(module->core_layout.base, (unsigned long)ftrace_regs_caller, sechdrs, module);
#6 [使用] 第 335 行：if (!module->arch.tramp_regs) return -ENOENT;
判断语句是 #2。
可以点名要定义的函数：do_plt_call, module_finalize_ftrace
```

函数源码（第 323～340 行）：

```c
  323  int module_finalize_ftrace(struct module *module, const Elf_Shdr *sechdrs)
  324  {
  325  	module->arch.tramp = do_plt_call(module->core_layout.base,
  326  					 (unsigned long)ftrace_caller,
  327  					 sechdrs, module);
  328  	if (!module->arch.tramp)
  329  		return -ENOENT;
  330  
  331  #ifdef CONFIG_DYNAMIC_FTRACE_WITH_REGS
  332  	module->arch.tramp_regs = do_plt_call(module->core_layout.base,
  333  					      (unsigned long)ftrace_regs_caller,
  334  					      sechdrs, module);
  335  	if (!module->arch.tramp_regs)
  336  		return -ENOENT;
  337  #endif
  338  
  339  	return 0;
  340  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/kernel/module.c:38:module_finalize` 第 42 行：`rc = module_finalize_ftrace(me, sechdrs);`

## N06  arch/x86/kvm/lapic.c:3024:kvm_apic_accept_events（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kvm/lapic.c
候选值：vcpu
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 3024 行：int kvm_apic_accept_events(struct kvm_vcpu *vcpu)
#2 [条件] 第 3049 行：WARN_ON_ONCE(vcpu->arch.mp_state == KVM_MP_STATE_INIT_RECEIVED)
#3 [调用者传值] 第 11120 行：if (kvm_apic_accept_events(vcpu) < 0) {
#4 [使用] 第 3055 行：kvm_vcpu_reset(vcpu, true);
#5 [使用] 第 3056 行：if (kvm_vcpu_is_bsp(apic->vcpu)) vcpu->arch.mp_state = KVM_MP_STATE_RUNNABLE;
#6 [使用] 第 3058 行：else vcpu->arch.mp_state = KVM_MP_STATE_INIT_RECEIVED;
#7 [使用] 第 3062 行：if (vcpu->arch.mp_state == KVM_MP_STATE_INIT_RECEIVED) {
#8 [使用] 第 3066 行：static_call(kvm_x86_vcpu_deliver_sipi_vector)(vcpu, sipi_vector);
#9 [使用] 第 3067 行：vcpu->arch.mp_state = KVM_MP_STATE_RUNNABLE;
判断语句是 #2。
可以点名要定义的函数：kvm_apic_accept_events, kvm_vcpu_is_bsp, kvm_vcpu_reset
```

函数源码（第 3023～3071 行）：

```c
 3023  int kvm_apic_accept_events(struct kvm_vcpu *vcpu)
 3024  {
 3025  	struct kvm_lapic *apic = vcpu->arch.apic;
 3026  	u8 sipi_vector;
 3027  	int r;
 3028  
 3029  	if (!kvm_apic_has_pending_init_or_sipi(vcpu))
 3030  		return 0;
 3031  
 3032  	if (is_guest_mode(vcpu)) {
 3033  		r = kvm_check_nested_events(vcpu);
 3034  		if (r < 0)
 3035  			return r == -EBUSY ? 0 : r;
 3036  		/*
 3037  		 * Continue processing INIT/SIPI even if a nested VM-Exit
 3038  		 * occurred, e.g. pending SIPIs should be dropped if INIT+SIPI
 3039  		 * are blocked as a result of transitioning to VMX root mode.
 3040  		 */
 3041  	}
 3042  
 3043  	/*
 3044  	 * INITs are blocked while CPU is in specific states (SMM, VMX root
 3045  	 * mode, SVM with GIF=0), while SIPIs are dropped if the CPU isn't in
 3046  	 * wait-for-SIPI (WFS).
 3047  	 */
 3048  	if (!kvm_apic_init_sipi_allowed(vcpu)) {
 3049  		WARN_ON_ONCE(vcpu->arch.mp_state == KVM_MP_STATE_INIT_RECEIVED);
 3050  		clear_bit(KVM_APIC_SIPI, &apic->pending_events);
 3051  		return 0;
 3052  	}
 3053  
 3054  	if (test_and_clear_bit(KVM_APIC_INIT, &apic->pending_events)) {
 3055  		kvm_vcpu_reset(vcpu, true);
 3056  		if (kvm_vcpu_is_bsp(apic->vcpu))
 3057  			vcpu->arch.mp_state = KVM_MP_STATE_RUNNABLE;
 3058  		else
 3059  			vcpu->arch.mp_state = KVM_MP_STATE_INIT_RECEIVED;
 3060  	}
 3061  	if (test_and_clear_bit(KVM_APIC_SIPI, &apic->pending_events)) {
 3062  		if (vcpu->arch.mp_state == KVM_MP_STATE_INIT_RECEIVED) {
 3063  			/* evaluate pending_events before reading the vector */
 3064  			smp_rmb();
 3065  			sipi_vector = apic->sipi_vector;
 3066  			static_call(kvm_x86_vcpu_deliver_sipi_vector)(vcpu, sipi_vector);
 3067  			vcpu->arch.mp_state = KVM_MP_STATE_RUNNABLE;
 3068  		}
 3069  	}
 3070  	return 0;
 3071  }
```

调用者（继承来的，只列一层）：

- `arch/x86/kvm/x86.c:11094:kvm_arch_vcpu_ioctl_run` 第 11120 行：`if (kvm_apic_accept_events(vcpu) < 0) {`
- `arch/x86/kvm/x86.c:11361:kvm_arch_vcpu_ioctl_get_mpstate` 第 11368 行：`r = kvm_apic_accept_events(vcpu);`

## N07  arch/powerpc/mm/pageattr.c:71:change_memory_attr（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/mm/pageattr.c
候选值：addr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 71 行：int change_memory_attr(unsigned long addr, int numpages, long action)
#2 [条件] 第 78 行：if (WARN_ON_ONCE(is_vmalloc_or_module_addr((void *)addr) && is_vm_area_hugepages((void *)addr)))
#3 [出口] 第 79 行：return -EINVAL;
#4 [调用者传值] 第 16 行：return change_memory_attr(addr, numpages, SET_MEMORY_RO);
#5 [使用] 第 90 行：int region = get_region_id(addr);
判断语句是 #2。
可以点名要定义的函数：change_memory_attr, get_region_id, is_vm_area_hugepages, is_vmalloc_or_module_addr
```

函数源码（第 70～99 行）：

```c
   70  int change_memory_attr(unsigned long addr, int numpages, long action)
   71  {
   72  	unsigned long start = ALIGN_DOWN(addr, PAGE_SIZE);
   73  	unsigned long size = numpages * PAGE_SIZE;
   74  
   75  	if (!numpages)
   76  		return 0;
   77  
   78  	if (WARN_ON_ONCE(is_vmalloc_or_module_addr((void *)addr) &&
   79  			 is_vm_area_hugepages((void *)addr)))
   80  		return -EINVAL;
   81  
   82  #ifdef CONFIG_PPC_BOOK3S_64
   83  	/*
   84  	 * On hash, the linear mapping is not in the Linux page table so
   85  	 * apply_to_existing_page_range() will have no effect. If in the future
   86  	 * the set_memory_* functions are used on the linear map this will need
   87  	 * to be updated.
   88  	 */
   89  	if (!radix_enabled()) {
   90  		int region = get_region_id(addr);
   91  
   92  		if (WARN_ON_ONCE(region != VMALLOC_REGION_ID && region != IO_REGION_ID))
   93  			return -EINVAL;
   94  	}
   95  #endif
   96  
   97  	return apply_to_existing_page_range(&init_mm, start, size,
   98  					    change_page_attr, (void *)action);
   99  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/include/asm/set_memory.h:15:set_memory_ro` 第 16 行：`return change_memory_attr(addr, numpages, SET_MEMORY_RO);`
- `arch/powerpc/include/asm/set_memory.h:20:set_memory_rw` 第 21 行：`return change_memory_attr(addr, numpages, SET_MEMORY_RW);`
- `arch/powerpc/include/asm/set_memory.h:25:set_memory_nx` 第 26 行：`return change_memory_attr(addr, numpages, SET_MEMORY_NX);`

## N08  drivers/macintosh/ans-lcd.c:59:anslcd_write（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/macintosh/ans-lcd.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 59 行：anslcd_write( struct file * file, const char __user * buf, size_t count, loff_t *ppos )
#2 [条件] 第 67 行：if (!access_ok(buf, count))
#3 [出口] 第 67 行：return -EFAULT;
#4 [使用] 第 79 行：return p - buf;
判断语句是 #2。
可以点名要定义的函数：access_ok
```

函数源码（第 57～80 行）：

```c
   57  anslcd_write( struct file * file, const char __user * buf, 
   58  				size_t count, loff_t *ppos )
   59  {
   60  	const char __user *p = buf;
   61  	int i;
   62  
   63  #ifdef DEBUG
   64  	printk(KERN_DEBUG "LCD: write\n");
   65  #endif
   66  
   67  	if (!access_ok(buf, count))
   68  		return -EFAULT;
   69  
   70  	mutex_lock(&anslcd_mutex);
   71  	for ( i = *ppos; count > 0; ++i, ++p, --count ) 
   72  	{
   73  		char c;
   74  		__get_user(c, p);
   75  		anslcd_write_byte_data( c );
   76  	}
   77  	mutex_unlock(&anslcd_mutex);
   78  	*ppos = i;
   79  	return p - buf;
   80  }
```

## N09  arch/powerpc/platforms/pseries/svm.c:54:set_memory_decrypted（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/pseries/svm.c
候选值：addr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 54 行：int set_memory_decrypted(unsigned long addr, int numpages)
#2 [条件] 第 58 行：if (!PAGE_ALIGNED(addr))
#3 [出口] 第 58 行：return -EINVAL;
#4 [调用者传值] 第 478 行：ret = set_memory_decrypted((unsigned long)kbuffer,
#5 [使用] 第 61 行：uv_share_page(PHYS_PFN(__pa(addr)), numpages);
判断语句是 #2。
可以点名要定义的函数：set_memory_decrypted, uv_share_page
```

函数源码（第 53～64 行）：

```c
   53  int set_memory_decrypted(unsigned long addr, int numpages)
   54  {
   55  	if (!cc_platform_has(CC_ATTR_MEM_ENCRYPT))
   56  		return 0;
   57  
   58  	if (!PAGE_ALIGNED(addr))
   59  		return -EINVAL;
   60  
   61  	uv_share_page(PHYS_PFN(__pa(addr)), numpages);
   62  
   63  	return 0;
   64  }
```

调用者（继承来的，只列一层）：

- `drivers/hv/channel.c:461:__vmbus_establish_gpadl` 第 478 行：`ret = set_memory_decrypted((unsigned long)kbuffer,`
- `kernel/dma/direct.c:79:dma_set_decrypted` 第 82 行：`return set_memory_decrypted((unsigned long)vaddr, PFN_UP(size));`

## N10  arch/powerpc/kernel/uprobes.c:40:arch_uprobe_analyze_insn（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/uprobes.c
候选值：auprobe
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 40 行：int arch_uprobe_analyze_insn(struct arch_uprobe *auprobe, struct mm_struct *mm, unsigned long addr)
#2 [条件] 第 44 行：if (cpu_has_feature(CPU_FTR_ARCH_31) && ppc_inst_prefixed(ppc_inst_read(auprobe->insn)) && (addr & 0x3f) == 60)
#3 [出口] 第 46 行：{ pr_info_ratelimited("Cannot register a uprobe on 64 byte unaligned prefixed instruction\n"); return -EINVAL; }
#4 [调用者传值] 第 1120 行：ret = arch_uprobe_analyze_insn(&uprobe->arch, mm, vaddr);
#5 [使用] 第 51 行：if (!can_single_step(ppc_inst_val(ppc_inst_read(auprobe->insn)))) {
判断语句是 #2。
可以点名要定义的函数：arch_uprobe_analyze_insn, can_single_step, cpu_has_feature, ppc_inst_prefixed, ppc_inst_read, ppc_inst_val
```

函数源码（第 38～57 行）：

```c
   38  int arch_uprobe_analyze_insn(struct arch_uprobe *auprobe,
   39  		struct mm_struct *mm, unsigned long addr)
   40  {
   41  	if (addr & 0x03)
   42  		return -EINVAL;
   43  
   44  	if (cpu_has_feature(CPU_FTR_ARCH_31) &&
   45  	    ppc_inst_prefixed(ppc_inst_read(auprobe->insn)) &&
   46  	    (addr & 0x3f) == 60) {
   47  		pr_info_ratelimited("Cannot register a uprobe on 64 byte unaligned prefixed instruction\n");
   48  		return -EINVAL;
   49  	}
   50  
   51  	if (!can_single_step(ppc_inst_val(ppc_inst_read(auprobe->insn)))) {
   52  		pr_info_ratelimited("Cannot register a uprobe on instructions that can't be single stepped\n");
   53  		return -ENOTSUPP;
   54  	}
   55  
   56  	return 0;
   57  }
```

调用者（继承来的，只列一层）：

- `kernel/events/uprobes.c:1101:prepare_uprobe` 第 1120 行：`ret = arch_uprobe_analyze_insn(&uprobe->arch, mm, vaddr);`

## N11  arch/powerpc/platforms/pasemi/dma_lib.c:397:pasemi_dma_free_flag（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/pasemi/dma_lib.c
候选值：flag
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 397 行：void pasemi_dma_free_flag(int flag)
#2 [条件] 第 399 行：BUG_ON(flag >= MAX_FLAGS)
#3 [使用] 第 400 行：set_bit(flag, flags_free);
判断语句是 #2。
可以点名要定义的函数：set_bit
```

函数源码（第 396～401 行）：

```c
  396  void pasemi_dma_free_flag(int flag)
  397  {
  398  	BUG_ON(test_bit(flag, flags_free));
  399  	BUG_ON(flag >= MAX_FLAGS);
  400  	set_bit(flag, flags_free);
  401  }
```

## N12  arch/arm64/mm/mmu.c:464:create_pgd_mapping（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/arm64/mm/mmu.c
候选值：mm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 464 行：void __init create_pgd_mapping(struct mm_struct *mm, phys_addr_t phys, unsigned long virt, phys_addr_t size, pgprot_t prot, bool page_mappings_only)
#2 [条件] 第 467 行：BUG_ON(mm == &init_mm)
#3 [调用者传值] 第 81 行：create_pgd_mapping(mm, md->phys_addr, md->virt_addr,
#4 [使用] 第 472 行：__create_pgd_mapping(mm->pgd, phys, virt, size, prot, pgd_pgtable_alloc, flags);
判断语句是 #2。
可以点名要定义的函数：__create_pgd_mapping, create_pgd_mapping
```

函数源码（第 461～474 行）：

```c
  461  void __init create_pgd_mapping(struct mm_struct *mm, phys_addr_t phys,
  462  			       unsigned long virt, phys_addr_t size,
  463  			       pgprot_t prot, bool page_mappings_only)
  464  {
  465  	int flags = 0;
  466  
  467  	BUG_ON(mm == &init_mm);
  468  
  469  	if (page_mappings_only)
  470  		flags = NO_BLOCK_MAPPINGS | NO_CONT_MAPPINGS;
  471  
  472  	__create_pgd_mapping(mm->pgd, phys, virt, size, prot,
  473  			     pgd_pgtable_alloc, flags);
  474  }
```

调用者（继承来的，只列一层）：

- `arch/arm64/kernel/efi.c:62:efi_create_mapping` 第 81 行：`create_pgd_mapping(mm, md->phys_addr, md->virt_addr,`

## N13  arch/x86/kernel/cpu/resctrl/monitor.c:245:resctrl_arch_rmid_read（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/x86/kernel/cpu/resctrl/monitor.c
候选值：hdr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 245 行：int resctrl_arch_rmid_read(struct rdt_resource *r, struct rdt_domain_hdr *hdr, u32 unused, u32 rmid, enum resctrl_event_id eventid, void *arch_priv, u64 *val, void *ignored)
#2 [条件] 第 262 行：if (cpumask_empty(&hdr->cpu_mask))
#3 [出口] 第 262 行：{ pr_warn_once("Domain %d has no CPUs\n", hdr->id); return -EINVAL; }
#4 [使用] 第 267 行：d = container_of(hdr, struct rdt_l3_mon_domain, hdr);
#5 [使用] 第 269 行：cpu = cpumask_any(&hdr->cpu_mask);
判断语句是 #2。
可以点名要定义的函数：cpumask_empty
```

函数源码（第 242～282 行）：

```c
  242  int resctrl_arch_rmid_read(struct rdt_resource *r, struct rdt_domain_hdr *hdr,
  243  			   u32 unused, u32 rmid, enum resctrl_event_id eventid,
  244  			   void *arch_priv, u64 *val, void *ignored)
  245  {
  246  	struct rdt_hw_l3_mon_domain *hw_dom;
  247  	struct rdt_l3_mon_domain *d;
  248  	struct arch_mbm_state *am;
  249  	u64 msr_val;
  250  	u32 prmid;
  251  	int cpu;
  252  	int ret;
  253  
  254  	resctrl_arch_rmid_read_context_check();
  255  
  256  	if (r->rid == RDT_RESOURCE_PERF_PKG)
  257  		return intel_aet_read_event(hdr->id, rmid, arch_priv, val);
  258  
  259  	if (!domain_header_is_valid(hdr, RESCTRL_MON_DOMAIN, RDT_RESOURCE_L3))
  260  		return -EINVAL;
  261  
  262  	if (cpumask_empty(&hdr->cpu_mask)) {
  263  		pr_warn_once("Domain %d has no CPUs\n", hdr->id);
  264  		return -EINVAL;
  265  	}
  266  
  267  	d = container_of(hdr, struct rdt_l3_mon_domain, hdr);
  268  	hw_dom = resctrl_to_arch_mon_dom(d);
  269  	cpu = cpumask_any(&hdr->cpu_mask);
  270  	prmid = logical_rmid_to_physical_rmid(cpu, rmid);
  271  	ret = __rmid_read_phys(prmid, eventid, &msr_val);
  272  
  273  	if (!ret) {
  274  		*val = get_corrected_val(r, d, rmid, eventid, msr_val);
  275  	} else if (ret == -EINVAL) {
  276  		am = get_arch_mbm_state(hw_dom, rmid, eventid);
  277  		if (am)
  278  			am->prev_msr = 0;
  279  	}
  280  
  281  	return ret;
  282  }
```

## N14  drivers/pci/proc.c:30:proc_bus_pci_read（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/pci/proc.c
候选值：buf
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 30 行：static ssize_t proc_bus_pci_read(struct file *file, char __user *buf, size_t nbytes, loff_t *ppos)
#2 [条件] 第 56 行：if (!access_ok(buf, cnt))
#3 [出口] 第 56 行：return -EINVAL;
#4 [使用] 第 64 行：__put_user(val, buf);
#5 [使用] 第 65 行：buf++;
#6 [使用] 第 73 行：__put_user(cpu_to_le16(val), (__le16 __user *) buf);
#7 [使用] 第 74 行：buf += 2;
#8 [使用] 第 82 行：__put_user(cpu_to_le32(val), (__le32 __user *) buf);
#9 [使用] 第 83 行：buf += 4;
#10 [使用] 第 92 行：__put_user(cpu_to_le16(val), (__le16 __user *) buf);
#11 [使用] 第 93 行：buf += 2;
#12 [使用] 第 101 行：__put_user(val, buf);
判断语句是 #2。
可以点名要定义的函数：access_ok
```

函数源码（第 28～109 行）：

```c
   28  static ssize_t proc_bus_pci_read(struct file *file, char __user *buf,
   29  				 size_t nbytes, loff_t *ppos)
   30  {
   31  	struct pci_dev *dev = pde_data(file_inode(file));
   32  	unsigned int pos = *ppos;
   33  	unsigned int cnt, size;
   34  
   35  	/*
   36  	 * Normal users can read only the standardized portion of the
   37  	 * configuration space as several chips lock up when trying to read
   38  	 * undefined locations (think of Intel PIIX4 as a typical example).
   39  	 */
   40  
   41  	if (capable(CAP_SYS_ADMIN))
   42  		size = dev->cfg_size;
   43  	else if (dev->hdr_type == PCI_HEADER_TYPE_CARDBUS)
   44  		size = 128;
   45  	else
   46  		size = 64;
   47  
   48  	if (pos >= size)
   49  		return 0;
   50  	if (nbytes >= size)
   51  		nbytes = size;
   52  	if (pos + nbytes > size)
   53  		nbytes = size - pos;
   54  	cnt = nbytes;
   55  
   56  	if (!access_ok(buf, cnt))
   57  		return -EINVAL;
   58  
   59  	pci_config_pm_runtime_get(dev);
   60  
   61  	if ((pos & 1) && cnt) {
   62  		unsigned char val;
   63  		pci_user_read_config_byte(dev, pos, &val);
   64  		__put_user(val, buf);
   65  		buf++;
   66  		pos++;
   67  		cnt--;
   68  	}
   69  
   70  	if ((pos & 3) && cnt > 2) {
   71  		unsigned short val;
   72  		pci_user_read_config_word(dev, pos, &val);
   73  		__put_user(cpu_to_le16(val), (__le16 __user *) buf);
   74  		buf += 2;
   75  		pos += 2;
   76  		cnt -= 2;
   77  	}
   78  
   79  	while (cnt >= 4) {
   80  		unsigned int val;
   81  		pci_user_read_config_dword(dev, pos, &val);
   82  		__put_user(cpu_to_le32(val), (__le32 __user *) buf);
   83  		buf += 4;
   84  		pos += 4;
   85  		cnt -= 4;
   86  		cond_resched();
   87  	}
   88  
   89  	if (cnt >= 2) {
   90  		unsigned short val;
   91  		pci_user_read_config_word(dev, pos, &val);
   92  		__put_user(cpu_to_le16(val), (__le16 __user *) buf);
   93  		buf += 2;
   94  		pos += 2;
   95  		cnt -= 2;
   96  	}
   97  
   98  	if (cnt) {
   99  		unsigned char val;
  100  		pci_user_read_config_byte(dev, pos, &val);
  101  		__put_user(val, buf);
  102  		pos++;
  103  	}
  104  
  105  	pci_config_pm_runtime_put(dev);
  106  
  107  	*ppos = pos;
  108  	return nbytes;
  109  }
```

## N15  virt/kvm/pfncache.c:440:kvm_gpc_activate_hva（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：virt/kvm/pfncache.c
候选值：uhva
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 440 行：int kvm_gpc_activate_hva(struct gfn_to_pfn_cache *gpc, unsigned long uhva, unsigned long len)
#2 [条件] 第 441 行：if (!access_ok((void __user *)uhva, len))
#3 [出口] 第 441 行：return -EINVAL;
#4 [使用] 第 444 行：return __kvm_gpc_activate(gpc, INVALID_GPA, uhva, len);
判断语句是 #2。
可以点名要定义的函数：__kvm_gpc_activate, access_ok
```

函数源码（第 439～445 行）：

```c
  439  int kvm_gpc_activate_hva(struct gfn_to_pfn_cache *gpc, unsigned long uhva, unsigned long len)
  440  {
  441  	if (!access_ok((void __user *)uhva, len))
  442  		return -EINVAL;
  443  
  444  	return __kvm_gpc_activate(gpc, INVALID_GPA, uhva, len);
  445  }
```

## N16  drivers/vdpa/vdpa_user/iova_domain.c:504:vduse_domain_alloc_coherent（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/vdpa/vdpa_user/iova_domain.c
候选值：domain
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 504 行：dma_addr_t vduse_domain_alloc_coherent(struct vduse_iova_domain *domain, size_t size, void *orig)
#2 [条件] 第 513 行：if (vduse_iotlb_add_range(domain, (u64)iova, (u64)iova + size - 1, virt_to_phys(orig), VHOST_MAP_RW, domain->file, (u64)iova))
#3 [出口] 第 515 行：{ spin_unlock(&domain->iotlb_lock); goto err; }
#4 [调用者传值] 第 1110 行：*dma_addr = vduse_domain_alloc_coherent(domain, size, addr);
#5 [使用] 第 519 行：spin_unlock(&domain->iotlb_lock);
判断语句是 #2。
可以点名要定义的函数：spin_unlock, vduse_domain_alloc_coherent, vduse_iotlb_add_range, virt_to_phys
```

函数源码（第 502～527 行）：

```c
  502  dma_addr_t vduse_domain_alloc_coherent(struct vduse_iova_domain *domain,
  503  				       size_t size, void *orig)
  504  {
  505  	struct iova_domain *iovad = &domain->consistent_iovad;
  506  	unsigned long limit = domain->iova_limit;
  507  	dma_addr_t iova = vduse_domain_alloc_iova(iovad, size, limit);
  508  
  509  	if (!iova)
  510  		return DMA_MAPPING_ERROR;
  511  
  512  	spin_lock(&domain->iotlb_lock);
  513  	if (vduse_iotlb_add_range(domain, (u64)iova, (u64)iova + size - 1,
  514  				  virt_to_phys(orig), VHOST_MAP_RW,
  515  				  domain->file, (u64)iova)) {
  516  		spin_unlock(&domain->iotlb_lock);
  517  		goto err;
  518  	}
  519  	spin_unlock(&domain->iotlb_lock);
  520  
  521  	return iova;
  522  
  523  err:
  524  	vduse_domain_free_iova(iovad, iova, size);
  525  
  526  	return DMA_MAPPING_ERROR;
  527  }
```

调用者（继承来的，只列一层）：

- `drivers/vdpa/vdpa_user/vduse_dev.c:1094:vduse_dev_alloc_coherent` 第 1110 行：`*dma_addr = vduse_domain_alloc_coherent(domain, size, addr);`

## N17  kernel/futex/core.c:974:handle_futex_death（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：kernel/futex/core.c
候选值：uaddr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 974 行：static int handle_futex_death(u32 __user *uaddr, struct task_struct *curr, unsigned int mod, bool pending_op)
#2 [条件] 第 985 行：if (get_user(uval, uaddr))
#3 [出口] 第 985 行：return -1;
#4 [使用] 第 1060 行：futex_wake(uaddr, FLAGS_SIZE_32 | FLAGS_SHARED, NULL, 1, FUTEX_BITSET_MATCH_ANY);
#5 [使用] 第 1087 行：if ((err = futex_cmpxchg_value_locked(&nval, uaddr, uval, mval))) {
#6 [使用] 第 1089 行：case -EFAULT: if (fault_in_user_writeable(uaddr)) return -1;
#7 [使用] 第 1112 行：futex_wake(uaddr, FLAGS_SIZE_32 | FLAGS_SHARED, NULL, 1, FUTEX_BITSET_MATCH_ANY);
判断语句是 #2。
可以点名要定义的函数：fault_in_user_writeable, futex_cmpxchg_value_locked, futex_wake
```

函数源码（第 972～1091 行，已截断）：

```c
  972  static int handle_futex_death(u32 __user *uaddr, struct task_struct *curr,
  973  			      unsigned int mod, bool pending_op)
  974  {
  975  	bool pi = !!(mod & FUTEX_ROBUST_MOD_PI);
  976  	u32 uval, nval, mval;
  977  	pid_t owner;
  978  	int err;
  979  
  980  	/* Futex address must be 32bit aligned */
  981  	if ((((unsigned long)uaddr) % sizeof(*uaddr)) != 0)
  982  		return -1;
  983  
  984  retry:
  985  	if (get_user(uval, uaddr))
  986  		return -1;
  987  
  988  	/*
  989  	 * Special case for regular (non PI) futexes. Ordinarily, we do
  990  	 * not perform any processing here unless the current thread was
  991  	 * the owner of the futex (by the TID check below).
  992  	 *
  993  	 * However, the unlock path has three race scenarios:
  994  	 *
  995  	 * 1. The unlock path releases the user space futex value and
  996  	 *    before it can execute the futex() syscall to wake up
  997  	 *    waiters it is killed.
  998  	 *
  999  	 * 2. A woken up waiter is killed before it can acquire the
 1000  	 *    futex in user space.
 1001  	 *
 1002  	 * 3. A woken up waiter is killed in user space after another
 1003  	 *    thread has acquired the futex, but before it can set
 1004  	 *    FUTEX_WAITERS.
 1005  	 *
 1006  	 * Note that, if userspace uses the FUTEX_ROBUST_UNLOCK flag, we
 1007  	 * will not see case 1 here.
 1008  	 *
 1009  	 * In the second and third case, the wake up notification could
 1010  	 * be generated from any of:
 1011  	 *
 1012  	 *    i.   An ordinary futex wakeup after unlock (with or
 1013  	 *         without FUTEX_ROBUST_UNLOCK)
 1014  	 *    ii.  A robust wakeup from another thread's death
 1015  	 *    iii. A previous round through this special case
 1016  	 *
 1017  	 * As a result, the futex world will be in one of four states:
 1018  	 *
 1019  	 *    A. The futex word is 0 (unlocked)
 1020  	 *    B. The futex word is owned by another thread
 1021  	 *       (FUTEX_WAITERS is not set)
 1022  	 *    C. The futex word is owned by another thread
 1023  	 *       (FUTEX_WAITERS set)
 1024  	 *    D. The futex's owner died and OWNER_DIED is set
 1025  	 *       (the owner part of the word is 0)
 1026  	 *
 1027  	 * The key issue is that the kernel usually (at least from
 1028  	 * sources ii. and iii. or when so requested by userspace from
 1029  	 * source i.) only ever wakes *one* waiter at a time. If this
 1030  	 * waiter dies before acquiring the futex (or setting the
 1031  	 * FUTEX_WAITERS bit), the kernel *must* still wake the next
 1032  	 * waiter down the line to uphold the futex invariants and
 1033  	 * avoid lost wakeups. Note we do not need to handle state C,
 1034  	 * as it does not matter to us whether *we* successfully set
 1035  	 * the bit or a third thread did so in the meantime.
 1036  	 *
 1037  	 * Therefore, in these cases we must issue an additional
 1038  	 * futex_wake(). Note however that we *must not* set OWNER_DIED
 1039  	 * here. Our thread is *not* the owner of the futex.
 1040  	 *
 1041  	 * Thus to summarize, the conditions for needing the additional
 1042  	 * futex_wake() are:
 1043  	 *
 1044  	 *	1) @pending_op == true (the thread has not finished the
 1045  	 *	   mutex operation)
 1046  	 *	2) The futex word is in one of the states A, B or D
 1047  	 *	3) Regular futex: @pi == false
 1048  	 *
 1049  	 * Note in particular that in all of the states A-D the owner
 1050  	 * portion of the futex word differs from our thread's TID
 1051  	 * (unless the actual owner has the same TID in another PID
 1052  	 * namespace, but we cannot currently distinguish that
 1053  	 * scenario), so this can be a special-case wakeup in the bail
 1054  	 * path of the ordinary TID check.
 1055  	 */
 1056  	owner = uval & FUTEX_TID_MASK;
 1057  
 1058  	if (owner != task_pid_vnr(curr)) {
 1059  		if (pending_op && !pi && (!owner || !(uval & FUTEX_WAITERS))) {
 1060  			futex_wake(uaddr, FLAGS_SIZE_32 | FLAGS_SHARED, NULL, 1,
 1061  				   FUTEX_BITSET_MATCH_ANY);
 1062  		}
 1063  		return 0;
 1064  	}
 1065  
 1066  	/*
 1067  	 * Ok, this dying thread is truly holding a futex
 1068  	 * of interest. Set the OWNER_DIED bit atomically
 1069  	 * via cmpxchg, and if the value had FUTEX_WAITERS
 1070  	 * set, wake up a waiter (if any). (We have to do a
 1071  	 * futex_wake() even if OWNER_DIED is already set -
 1072  	 * to handle the rare but possible case of recursive
 1073  	 * thread-death.) The rest of the cleanup is done in
 1074  	 * userspace.
 1075  	 */
 1076  	mval = (uval & FUTEX_WAITERS) | FUTEX_OWNER_DIED;
 1077  
 1078  	/*
 1079  	 * We are not holding a lock here, but we want to have
 1080  	 * the pagefault_disable/enable() protection because
 1081  	 * we want to handle the fault gracefully. If the
 1082  	 * access fails we try to fault in the futex with R/W
 1083  	 * verification via get_user_pages. get_user() above
 1084  	 * does not guarantee R/W access. If that fails we
 1085  	 * give up and leave the futex locked.
 1086  	 */
 1087  	if ((err = futex_cmpxchg_value_locked(&nval, uaddr, uval, mval))) {
 1088  		switch (err) {
 1089  		case -EFAULT:
 1090  			if (fault_in_user_writeable(uaddr))
 1091  				return -1;
```

## N18  net/phonet/pep.c:1045:pep_getsockopt（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：net/phonet/pep.c
候选值：optlen
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1045 行：static int pep_getsockopt(struct sock *sk, int level, int optname, char __user *optval, int __user *optlen)
#2 [条件] 第 1051 行：if (get_user(len, optlen))
#3 [出口] 第 1051 行：return -EFAULT;
#4 [使用] 第 1078 行：if (put_user(len, optlen)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 1043～1083 行）：

```c
 1043  static int pep_getsockopt(struct sock *sk, int level, int optname,
 1044  				char __user *optval, int __user *optlen)
 1045  {
 1046  	struct pep_sock *pn = pep_sk(sk);
 1047  	int len, val;
 1048  
 1049  	if (level != SOL_PNPIPE)
 1050  		return -ENOPROTOOPT;
 1051  	if (get_user(len, optlen))
 1052  		return -EFAULT;
 1053  
 1054  	switch (optname) {
 1055  	case PNPIPE_ENCAP:
 1056  		val = pn->ifindex ? PNPIPE_ENCAP_IP : PNPIPE_ENCAP_NONE;
 1057  		break;
 1058  
 1059  	case PNPIPE_IFINDEX:
 1060  		val = pn->ifindex;
 1061  		break;
 1062  
 1063  	case PNPIPE_HANDLE:
 1064  		val = pn->pipe_handle;
 1065  		if (val == PN_PIPE_INVALID_HANDLE)
 1066  			return -EINVAL;
 1067  		break;
 1068  
 1069  	case PNPIPE_INITSTATE:
 1070  		val = pn->init_enable;
 1071  		break;
 1072  
 1073  	default:
 1074  		return -ENOPROTOOPT;
 1075  	}
 1076  
 1077  	len = min_t(unsigned int, sizeof(int), len);
 1078  	if (put_user(len, optlen))
 1079  		return -EFAULT;
 1080  	if (put_user(val, (int __user *) optval))
 1081  		return -EFAULT;
 1082  	return 0;
 1083  }
```

## N19  arch/powerpc/kernel/cacheinfo.c:275:cache_associativity（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/cacheinfo.c
候选值：cache
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 275 行：static int cache_associativity(const struct cache *cache, unsigned int *ret)
#2 [条件] 第 280 行：if (cache_nr_sets(cache, &nr_sets))
#3 [出口] 第 280 行：goto err;
#4 [使用] 第 291 行：if (cache_get_line_size(cache, &line_size)) goto err;
#5 [使用] 第 293 行：if (cache_size(cache, &size)) goto err;
判断语句是 #2。
可以点名要定义的函数：cache_get_line_size, cache_nr_sets, cache_size
```

函数源码（第 274～303 行）：

```c
  274  static int cache_associativity(const struct cache *cache, unsigned int *ret)
  275  {
  276  	unsigned int line_size;
  277  	unsigned int nr_sets;
  278  	unsigned int size;
  279  
  280  	if (cache_nr_sets(cache, &nr_sets))
  281  		goto err;
  282  
  283  	/* If the cache is fully associative, there is no need to
  284  	 * check the other properties.
  285  	 */
  286  	if (nr_sets == 1) {
  287  		*ret = 0;
  288  		return 0;
  289  	}
  290  
  291  	if (cache_get_line_size(cache, &line_size))
  292  		goto err;
  293  	if (cache_size(cache, &size))
  294  		goto err;
  295  
  296  	if (!(nr_sets > 0 && size > 0 && line_size > 0))
  297  		goto err;
  298  
  299  	*ret = (size / nr_sets) / line_size;
  300  	return 0;
  301  err:
  302  	return -ENODEV;
  303  }
```

## N20  kernel/cpu.c:968:clear_tasks_mm_cpumask（版本 6617da8fb565）

证据包（模型看到的就是这些）：

```
函数所在文件：kernel/cpu.c
候选值：cpu
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 968 行：void clear_tasks_mm_cpumask(int cpu)
#2 [条件] 第 978 行：WARN_ON(cpu_online(cpu))
#3 [调用者传值] 第 303 行：clear_tasks_mm_cpumask(cpu);
#4 [使用] 第 990 行：arch_clear_mm_cpumask_cpu(cpu, t->mm);
判断语句是 #2。
可以点名要定义的函数：clear_tasks_mm_cpumask, cpu_online
```

函数源码（第 967～994 行）：

```c
  967  void clear_tasks_mm_cpumask(int cpu)
  968  {
  969  	struct task_struct *p;
  970  
  971  	/*
  972  	 * This function is called after the cpu is taken down and marked
  973  	 * offline, so its not like new tasks will ever get this cpu set in
  974  	 * their mm mask. -- Peter Zijlstra
  975  	 * Thus, we may use rcu_read_lock() here, instead of grabbing
  976  	 * full-fledged tasklist_lock.
  977  	 */
  978  	WARN_ON(cpu_online(cpu));
  979  	rcu_read_lock();
  980  	for_each_process(p) {
  981  		struct task_struct *t;
  982  
  983  		/*
  984  		 * Main thread might exit, but other threads may still have
  985  		 * a valid mm. Find one.
  986  		 */
  987  		t = find_lock_task_mm(p);
  988  		if (!t)
  989  			continue;
  990  		arch_clear_mm_cpumask_cpu(cpu, t->mm);
  991  		task_unlock(t);
  992  	}
  993  	rcu_read_unlock();
  994  }
```

调用者（继承来的，只列一层）：

- `arch/arm/kernel/smp.c:296:__cpu_die` 第 303 行：`clear_tasks_mm_cpumask(cpu);`

## N21  include/asm-generic/futex.h:103:futex_atomic_cmpxchg_inatomic_local（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：include/asm-generic/futex.h
候选值：uaddr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 103 行：futex_atomic_cmpxchg_inatomic_local(u32 *uval, u32 __user *uaddr, u32 oldval, u32 newval)
#2 [条件] 第 107 行：if (unlikely(get_user(val, uaddr) != 0))
#3 [出口] 第 107 行：{ preempt_enable(); return -EFAULT; }
#4 [调用者传值] 第 16 行：#define futex_atomic_cmpxchg_inatomic(uval, uaddr, oldval, newval) \
#5 [使用] 第 112 行：if (val == oldval && unlikely(put_user(newval, uaddr) != 0)) {
判断语句是 #2。
可以点名要定义的函数：futex_atomic_cmpxchg_inatomic
```

函数源码（第 101～121 行）：

```c
  101  futex_atomic_cmpxchg_inatomic_local(u32 *uval, u32 __user *uaddr,
  102  			      u32 oldval, u32 newval)
  103  {
  104  	u32 val;
  105  
  106  	preempt_disable();
  107  	if (unlikely(get_user(val, uaddr) != 0)) {
  108  		preempt_enable();
  109  		return -EFAULT;
  110  	}
  111  
  112  	if (val == oldval && unlikely(put_user(newval, uaddr) != 0)) {
  113  		preempt_enable();
  114  		return -EFAULT;
  115  	}
  116  
  117  	*uval = val;
  118  	preempt_enable();
  119  
  120  	return 0;
  121  }
```

调用者（继承来的，只列一层）：

- `include/asm-generic/futex.h:16:futex_atomic_cmpxchg_inatomic` 第 16 行：`#define futex_atomic_cmpxchg_inatomic(uval, uaddr, oldval, newval) \`

## N22  arch/powerpc/include/asm/mmu_context.h:126:dec_mm_active_cpus（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/include/asm/mmu_context.h
候选值：mm
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 126 行：static inline void dec_mm_active_cpus(struct mm_struct *mm)
#2 [条件] 第 127 行：VM_WARN_ON_ONCE(atomic_read(&mm->context.active_cpus) <= 0)
#3 [调用者传值] 第 172 行：dec_mm_active_cpus(mm);
#4 [使用] 第 128 行：atomic_dec(&mm->context.active_cpus);
判断语句是 #2。
可以点名要定义的函数：atomic_dec, atomic_read, dec_mm_active_cpus
```

函数源码（第 125～129 行）：

```c
  125  static inline void dec_mm_active_cpus(struct mm_struct *mm)
  126  {
  127  	VM_WARN_ON_ONCE(atomic_read(&mm->context.active_cpus) <= 0);
  128  	atomic_dec(&mm->context.active_cpus);
  129  }
```

调用者（继承来的，只列一层）：

- `arch/powerpc/include/asm/mmu_context.h:143:mm_context_remove_copro` 第 172 行：`dec_mm_active_cpus(mm);`

## N23  net/packet/af_packet.c:4020:packet_getsockopt（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：net/packet/af_packet.c
候选值：optlen
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 4020 行：static int packet_getsockopt(struct socket *sock, int level, int optname, char __user *optval, int __user *optlen)
#2 [条件] 第 4033 行：if (get_user(len, optlen))
#3 [出口] 第 4033 行：return -EFAULT;
#4 [使用] 第 4133 行：if (put_user(len, optlen)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 4018～4137 行，已截断）：

```c
 4018  static int packet_getsockopt(struct socket *sock, int level, int optname,
 4019  			     char __user *optval, int __user *optlen)
 4020  {
 4021  	int len;
 4022  	int val, lv = sizeof(val);
 4023  	struct sock *sk = sock->sk;
 4024  	struct packet_sock *po = pkt_sk(sk);
 4025  	void *data = &val;
 4026  	union tpacket_stats_u st;
 4027  	struct tpacket_rollover_stats rstats;
 4028  	int drops;
 4029  
 4030  	if (level != SOL_PACKET)
 4031  		return -ENOPROTOOPT;
 4032  
 4033  	if (get_user(len, optlen))
 4034  		return -EFAULT;
 4035  
 4036  	if (len < 0)
 4037  		return -EINVAL;
 4038  
 4039  	switch (optname) {
 4040  	case PACKET_STATISTICS:
 4041  		spin_lock_bh(&sk->sk_receive_queue.lock);
 4042  		memcpy(&st, &po->stats, sizeof(st));
 4043  		memset(&po->stats, 0, sizeof(po->stats));
 4044  		spin_unlock_bh(&sk->sk_receive_queue.lock);
 4045  		drops = atomic_xchg(&po->tp_drops, 0);
 4046  
 4047  		if (po->tp_version == TPACKET_V3) {
 4048  			lv = sizeof(struct tpacket_stats_v3);
 4049  			st.stats3.tp_drops = drops;
 4050  			st.stats3.tp_packets += drops;
 4051  			data = &st.stats3;
 4052  		} else {
 4053  			lv = sizeof(struct tpacket_stats);
 4054  			st.stats1.tp_drops = drops;
 4055  			st.stats1.tp_packets += drops;
 4056  			data = &st.stats1;
 4057  		}
 4058  
 4059  		break;
 4060  	case PACKET_AUXDATA:
 4061  		val = po->auxdata;
 4062  		break;
 4063  	case PACKET_ORIGDEV:
 4064  		val = po->origdev;
 4065  		break;
 4066  	case PACKET_VNET_HDR:
 4067  		val = po->has_vnet_hdr;
 4068  		break;
 4069  	case PACKET_VERSION:
 4070  		val = po->tp_version;
 4071  		break;
 4072  	case PACKET_HDRLEN:
 4073  		if (len > sizeof(int))
 4074  			len = sizeof(int);
 4075  		if (len < sizeof(int))
 4076  			return -EINVAL;
 4077  		if (copy_from_user(&val, optval, len))
 4078  			return -EFAULT;
 4079  		switch (val) {
 4080  		case TPACKET_V1:
 4081  			val = sizeof(struct tpacket_hdr);
 4082  			break;
 4083  		case TPACKET_V2:
 4084  			val = sizeof(struct tpacket2_hdr);
 4085  			break;
 4086  		case TPACKET_V3:
 4087  			val = sizeof(struct tpacket3_hdr);
 4088  			break;
 4089  		default:
 4090  			return -EINVAL;
 4091  		}
 4092  		break;
 4093  	case PACKET_RESERVE:
 4094  		val = po->tp_reserve;
 4095  		break;
 4096  	case PACKET_LOSS:
 4097  		val = po->tp_loss;
 4098  		break;
 4099  	case PACKET_TIMESTAMP:
 4100  		val = po->tp_tstamp;
 4101  		break;
 4102  	case PACKET_FANOUT:
 4103  		val = (po->fanout ?
 4104  		       ((u32)po->fanout->id |
 4105  			((u32)po->fanout->type << 16) |
 4106  			((u32)po->fanout->flags << 24)) :
 4107  		       0);
 4108  		break;
 4109  	case PACKET_IGNORE_OUTGOING:
 4110  		val = po->prot_hook.ignore_outgoing;
 4111  		break;
 4112  	case PACKET_ROLLOVER_STATS:
 4113  		if (!po->rollover)
 4114  			return -EINVAL;
 4115  		rstats.tp_all = atomic_long_read(&po->rollover->num);
 4116  		rstats.tp_huge = atomic_long_read(&po->rollover->num_huge);
 4117  		rstats.tp_failed = atomic_long_read(&po->rollover->num_failed);
 4118  		data = &rstats;
 4119  		lv = sizeof(rstats);
 4120  		break;
 4121  	case PACKET_TX_HAS_OFF:
 4122  		val = po->tp_tx_has_off;
 4123  		break;
 4124  	case PACKET_QDISC_BYPASS:
 4125  		val = packet_use_direct_xmit(po);
 4126  		break;
 4127  	default:
 4128  		return -ENOPROTOOPT;
 4129  	}
 4130  
 4131  	if (len > lv)
 4132  		len = lv;
 4133  	if (put_user(len, optlen))
 4134  		return -EFAULT;
 4135  	if (copy_to_user(optval, data, len))
 4136  		return -EFAULT;
 4137  	return 0;
```

## N24  arch/powerpc/kernel/smp.c:1800:__cpu_die（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/kernel/smp.c
候选值：cpu
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1800 行：void __cpu_die(unsigned int cpu)
#2 [条件] 第 1805 行：VM_WARN_ON_ONCE(!cpumask_test_cpu(cpu, mm_cpumask(&init_mm)))
#3 [调用者传值] 第 1341 行：__cpu_die(cpu);
#4 [使用] 第 1807 行：cpumask_clear_cpu(cpu, mm_cpumask(&init_mm));
#5 [使用] 第 1809 行：if (smp_ops->cpu_die) smp_ops->cpu_die(cpu);
判断语句是 #2。
可以点名要定义的函数：__cpu_die, cpu_die, cpumask_clear_cpu, cpumask_test_cpu, mm_cpumask
```

函数源码（第 1799～1811 行）：

```c
 1799  void __cpu_die(unsigned int cpu)
 1800  {
 1801  	/*
 1802  	 * This could perhaps be a generic call in idlea_task_dead(), but
 1803  	 * that requires testing from all archs, so first put it here to
 1804  	 */
 1805  	VM_WARN_ON_ONCE(!cpumask_test_cpu(cpu, mm_cpumask(&init_mm)));
 1806  	dec_mm_active_cpus(&init_mm);
 1807  	cpumask_clear_cpu(cpu, mm_cpumask(&init_mm));
 1808  
 1809  	if (smp_ops->cpu_die)
 1810  		smp_ops->cpu_die(cpu);
 1811  }
```

调用者（继承来的，只列一层）：

- `kernel/cpu.c:1303:takedown_cpu` 第 1341 行：`__cpu_die(cpu);`

## N25  sound/hda/core/hdmi_chmap.c:669:hdmi_chmap_ctl_tlv（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：sound/hda/core/hdmi_chmap.c
候选值：tlv
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 669 行：static int hdmi_chmap_ctl_tlv(struct snd_kcontrol *kcontrol, int op_flag, unsigned int size, unsigned int __user *tlv)
#2 [条件] 第 681 行：if (put_user(SNDRV_CTL_TLVT_CONTAINER, tlv))
#3 [出口] 第 681 行：return -EFAULT;
#4 [使用] 第 684 行：dst = tlv + 2;
#5 [使用] 第 735 行：if (put_user(count, tlv + 1)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 667～739 行）：

```c
  667  static int hdmi_chmap_ctl_tlv(struct snd_kcontrol *kcontrol, int op_flag,
  668  			      unsigned int size, unsigned int __user *tlv)
  669  {
  670  	struct snd_pcm_chmap *info = snd_kcontrol_chip(kcontrol);
  671  	struct hdac_chmap *chmap = info->private_data;
  672  	int pcm_idx = kcontrol->private_value;
  673  	unsigned int __user *dst;
  674  	int chs, count = 0;
  675  	unsigned long max_chs;
  676  	int type;
  677  	int spk_alloc, spk_mask;
  678  
  679  	if (size < 8)
  680  		return -ENOMEM;
  681  	if (put_user(SNDRV_CTL_TLVT_CONTAINER, tlv))
  682  		return -EFAULT;
  683  	size -= 8;
  684  	dst = tlv + 2;
  685  
  686  	spk_alloc = chmap->ops.get_spk_alloc(chmap->hdac, pcm_idx);
  687  	spk_mask = spk_mask_from_spk_alloc(spk_alloc);
  688  
  689  	max_chs = hweight_long(spk_mask);
  690  
  691  	for (chs = 2; chs <= max_chs; chs++) {
  692  		int i;
  693  		struct hdac_cea_channel_speaker_allocation *cap;
  694  
  695  		cap = channel_allocations;
  696  		for (i = 0; i < ARRAY_SIZE(channel_allocations); i++, cap++) {
  697  			int chs_bytes = chs * 4;
  698  			unsigned int tlv_chmap[8];
  699  
  700  			if (cap->channels != chs)
  701  				continue;
  702  
  703  			if (!(cap->spk_mask == (spk_mask & cap->spk_mask)))
  704  				continue;
  705  
  706  			type = chmap->ops.chmap_cea_alloc_validate_get_type(
  707  							chmap, cap, chs);
  708  			if (type < 0)
  709  				return -ENODEV;
  710  			if (size < 8)
  711  				return -ENOMEM;
  712  
  713  			if (put_user(type, dst) ||
  714  			    put_user(chs_bytes, dst + 1))
  715  				return -EFAULT;
  716  
  717  			dst += 2;
  718  			size -= 8;
  719  			count += 8;
  720  
  721  			if (size < chs_bytes)
  722  				return -ENOMEM;
  723  
  724  			size -= chs_bytes;
  725  			count += chs_bytes;
  726  			chmap->ops.cea_alloc_to_tlv_chmap(chmap, cap,
  727  						tlv_chmap, chs);
  728  
  729  			if (copy_to_user(dst, tlv_chmap, chs_bytes))
  730  				return -EFAULT;
  731  			dst += chs;
  732  		}
  733  	}
  734  
  735  	if (put_user(count, tlv + 1))
  736  		return -EFAULT;
  737  
  738  	return 0;
  739  }
```

## N26  mm/slab_common.c:1280:bpf_get_kmem_cache（版本 df2908090cda）

证据包（模型看到的就是这些）：

```
函数所在文件：mm/slab_common.c
候选值：addr
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1280 行：__bpf_kfunc struct kmem_cache *bpf_get_kmem_cache(u64 addr)
#2 [条件] 第 1283 行：if (!virt_addr_valid((void *)(long)addr))
#3 [出口] 第 1283 行：return NULL;
#4 [使用] 第 1286 行：slab = virt_to_slab((void *)(long)addr);
判断语句是 #2。
可以点名要定义的函数：virt_to_slab
```

函数源码（第 1279～1288 行）：

```c
 1279  __bpf_kfunc struct kmem_cache *bpf_get_kmem_cache(u64 addr)
 1280  {
 1281  	struct slab *slab;
 1282  
 1283  	if (!virt_addr_valid((void *)(long)addr))
 1284  		return NULL;
 1285  
 1286  	slab = virt_to_slab((void *)(long)addr);
 1287  	return slab ? slab->slab_cache : NULL;
 1288  }
```

## N27  net/can/raw.c:701:raw_getsockopt（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：net/can/raw.c
候选值：optlen
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 701 行：static int raw_getsockopt(struct socket *sock, int level, int optname, char __user *optval, int __user *optlen)
#2 [条件] 第 710 行：if (get_user(len, optlen))
#3 [出口] 第 710 行：return -EFAULT;
#4 [使用] 第 725 行：if (put_user(fsize, optlen)) err = -EFAULT;
#5 [使用] 第 738 行：if (!err) err = put_user(len, optlen);
#6 [使用] 第 782 行：if (put_user(len, optlen)) return -EFAULT;
判断语句是 #2。
可以点名要定义的函数：（无）
```

函数源码（第 699～787 行）：

```c
  699  static int raw_getsockopt(struct socket *sock, int level, int optname,
  700  			  char __user *optval, int __user *optlen)
  701  {
  702  	struct sock *sk = sock->sk;
  703  	struct raw_sock *ro = raw_sk(sk);
  704  	int len;
  705  	void *val;
  706  	int err = 0;
  707  
  708  	if (level != SOL_CAN_RAW)
  709  		return -EINVAL;
  710  	if (get_user(len, optlen))
  711  		return -EFAULT;
  712  	if (len < 0)
  713  		return -EINVAL;
  714  
  715  	switch (optname) {
  716  	case CAN_RAW_FILTER:
  717  		lock_sock(sk);
  718  		if (ro->count > 0) {
  719  			int fsize = ro->count * sizeof(struct can_filter);
  720  
  721  			/* user space buffer to small for filter list? */
  722  			if (len < fsize) {
  723  				/* return -ERANGE and needed space in optlen */
  724  				err = -ERANGE;
  725  				if (put_user(fsize, optlen))
  726  					err = -EFAULT;
  727  			} else {
  728  				if (len > fsize)
  729  					len = fsize;
  730  				if (copy_to_user(optval, ro->filter, len))
  731  					err = -EFAULT;
  732  			}
  733  		} else {
  734  			len = 0;
  735  		}
  736  		release_sock(sk);
  737  
  738  		if (!err)
  739  			err = put_user(len, optlen);
  740  		return err;
  741  
  742  	case CAN_RAW_ERR_FILTER:
  743  		if (len > sizeof(can_err_mask_t))
  744  			len = sizeof(can_err_mask_t);
  745  		val = &ro->err_mask;
  746  		break;
  747  
  748  	case CAN_RAW_LOOPBACK:
  749  		if (len > sizeof(int))
  750  			len = sizeof(int);
  751  		val = &ro->loopback;
  752  		break;
  753  
  754  	case CAN_RAW_RECV_OWN_MSGS:
  755  		if (len > sizeof(int))
  756  			len = sizeof(int);
  757  		val = &ro->recv_own_msgs;
  758  		break;
  759  
  760  	case CAN_RAW_FD_FRAMES:
  761  		if (len > sizeof(int))
  762  			len = sizeof(int);
  763  		val = &ro->fd_frames;
  764  		break;
  765  
  766  	case CAN_RAW_XL_FRAMES:
  767  		if (len > sizeof(int))
  768  			len = sizeof(int);
  769  		val = &ro->xl_frames;
  770  		break;
  771  
  772  	case CAN_RAW_JOIN_FILTERS:
  773  		if (len > sizeof(int))
  774  			len = sizeof(int);
  775  		val = &ro->join_filters;
  776  		break;
  777  
  778  	default:
  779  		return -ENOPROTOOPT;
  780  	}
  781  
  782  	if (put_user(len, optlen))
  783  		return -EFAULT;
  784  	if (copy_to_user(optval, val, len))
  785  		return -EFAULT;
  786  	return 0;
  787  }
```

## N28  drivers/isdn/capi/capi.c:959:capi_compat_ioctl（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/isdn/capi/capi.c
候选值：arg
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 959 行：capi_compat_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
#2 [条件] 第 970 行：if (copy_from_user(&mcmd32, compat_ptr(arg), sizeof(mcmd32)))
#3 [出口] 第 970 行：return -EFAULT;
#4 [使用] 第 980 行：return capi_unlocked_ioctl(file, cmd, (unsigned long)compat_ptr(arg));
判断语句是 #2。
可以点名要定义的函数：capi_unlocked_ioctl, compat_ptr, copy_from_user
```

函数源码（第 958～981 行）：

```c
  958  capi_compat_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
  959  {
  960  	int ret;
  961  
  962  	if (cmd == CAPI_MANUFACTURER_CMD) {
  963  		struct {
  964  			compat_ulong_t cmd;
  965  			compat_uptr_t data;
  966  		} mcmd32;
  967  
  968  		if (!capable(CAP_SYS_ADMIN))
  969  			return -EPERM;
  970  		if (copy_from_user(&mcmd32, compat_ptr(arg), sizeof(mcmd32)))
  971  			return -EFAULT;
  972  
  973  		mutex_lock(&capi_mutex);
  974  		ret = capi20_manufacturer(mcmd32.cmd, compat_ptr(mcmd32.data));
  975  		mutex_unlock(&capi_mutex);
  976  
  977  		return ret;
  978  	}
  979  
  980  	return capi_unlocked_ioctl(file, cmd, (unsigned long)compat_ptr(arg));
  981  }
```

## N29  drivers/s390/cio/itcw.c:181:itcw_init（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：drivers/s390/cio/itcw.c
候选值：buffer
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 181 行：struct itcw *itcw_init(void *buffer, size_t size, int op, int intrg, int max_tidaws, int intrg_max_tidaws)
#2 [条件] 第 191 行：if ((virt_to_phys(buffer) + size) > (1 << 31))
#3 [出口] 第 191 行：return ERR_PTR(-EINVAL);
#4 [使用] 第 193 行：memset(buffer, 0, size);
判断语句是 #2。
可以点名要定义的函数：memset, virt_to_phys
```

函数源码（第 179～274 行）：

```c
  179  struct itcw *itcw_init(void *buffer, size_t size, int op, int intrg,
  180  		       int max_tidaws, int intrg_max_tidaws)
  181  {
  182  	struct itcw *itcw;
  183  	void *chunk;
  184  	addr_t start;
  185  	addr_t end;
  186  	int cross_count;
  187  
  188  	/* Check for 2G limit. */
  189  	start = (addr_t) buffer;
  190  	end = start + size;
  191  	if ((virt_to_phys(buffer) + size) > (1 << 31))
  192  		return ERR_PTR(-EINVAL);
  193  	memset(buffer, 0, size);
  194  	/* ITCW. */
  195  	chunk = fit_chunk(&start, end, sizeof(struct itcw), 1, 0);
  196  	if (IS_ERR(chunk))
  197  		return chunk;
  198  	itcw = chunk;
  199  	/* allow for TTIC tidaws that may be needed to cross a page boundary */
  200  	cross_count = 0;
  201  	if (max_tidaws)
  202  		cross_count = 1 + ((max_tidaws * sizeof(struct tidaw) - 1)
  203  				   >> PAGE_SHIFT);
  204  	itcw->max_tidaws = max_tidaws + cross_count;
  205  	cross_count = 0;
  206  	if (intrg_max_tidaws)
  207  		cross_count = 1 + ((intrg_max_tidaws * sizeof(struct tidaw) - 1)
  208  				   >> PAGE_SHIFT);
  209  	itcw->intrg_max_tidaws = intrg_max_tidaws + cross_count;
  210  	/* Main TCW. */
  211  	chunk = fit_chunk(&start, end, sizeof(struct tcw), 64, 0);
  212  	if (IS_ERR(chunk))
  213  		return chunk;
  214  	itcw->tcw = chunk;
  215  	tcw_init(itcw->tcw, (op == ITCW_OP_READ) ? 1 : 0,
  216  		 (op == ITCW_OP_WRITE) ? 1 : 0);
  217  	/* Interrogate TCW. */
  218  	if (intrg) {
  219  		chunk = fit_chunk(&start, end, sizeof(struct tcw), 64, 0);
  220  		if (IS_ERR(chunk))
  221  			return chunk;
  222  		itcw->intrg_tcw = chunk;
  223  		tcw_init(itcw->intrg_tcw, 1, 0);
  224  		tcw_set_intrg(itcw->tcw, itcw->intrg_tcw);
  225  	}
  226  	/* Data TIDAL. */
  227  	if (max_tidaws > 0) {
  228  		chunk = fit_chunk(&start, end, sizeof(struct tidaw) *
  229  				  itcw->max_tidaws, 16, 0);
  230  		if (IS_ERR(chunk))
  231  			return chunk;
  232  		tcw_set_data(itcw->tcw, chunk, 1);
  233  	}
  234  	/* Interrogate data TIDAL. */
  235  	if (intrg && (intrg_max_tidaws > 0)) {
  236  		chunk = fit_chunk(&start, end, sizeof(struct tidaw) *
  237  				  itcw->intrg_max_tidaws, 16, 0);
  238  		if (IS_ERR(chunk))
  239  			return chunk;
  240  		tcw_set_data(itcw->intrg_tcw, chunk, 1);
  241  	}
  242  	/* TSB. */
  243  	chunk = fit_chunk(&start, end, sizeof(struct tsb), 8, 0);
  244  	if (IS_ERR(chunk))
  245  		return chunk;
  246  	tsb_init(chunk);
  247  	tcw_set_tsb(itcw->tcw, chunk);
  248  	/* Interrogate TSB. */
  249  	if (intrg) {
  250  		chunk = fit_chunk(&start, end, sizeof(struct tsb), 8, 0);
  251  		if (IS_ERR(chunk))
  252  			return chunk;
  253  		tsb_init(chunk);
  254  		tcw_set_tsb(itcw->intrg_tcw, chunk);
  255  	}
  256  	/* TCCB. */
  257  	chunk = fit_chunk(&start, end, TCCB_MAX_SIZE, 8, 0);
  258  	if (IS_ERR(chunk))
  259  		return chunk;
  260  	tccb_init(chunk, TCCB_MAX_SIZE, TCCB_SAC_DEFAULT);
  261  	tcw_set_tccb(itcw->tcw, chunk);
  262  	/* Interrogate TCCB. */
  263  	if (intrg) {
  264  		chunk = fit_chunk(&start, end, TCCB_MAX_SIZE, 8, 0);
  265  		if (IS_ERR(chunk))
  266  			return chunk;
  267  		tccb_init(chunk, TCCB_MAX_SIZE, TCCB_SAC_INTRG);
  268  		tcw_set_tccb(itcw->intrg_tcw, chunk);
  269  		tccb_add_dcw(chunk, TCCB_MAX_SIZE, DCW_CMD_INTRG, 0, NULL,
  270  			     sizeof(struct dcw_intrg_data), 0);
  271  		tcw_finalize(itcw->intrg_tcw, 0);
  272  	}
  273  	return itcw;
  274  }
```

## N30  arch/powerpc/platforms/pseries/vio.c:1352:vio_register_device_node（版本 5c7388bcd59d）

证据包（模型看到的就是这些）：

```
函数所在文件：arch/powerpc/platforms/pseries/vio.c
候选值：of_node
编号语句（程序挑出，按出现顺序）：
#1 [签名] 第 1352 行：struct vio_dev *vio_register_device_node(struct device_node *of_node)
#2 [条件] 第 1384 行：if (of_get_property(of_node, "interrupt-controller", NULL))
#3 [出口] 第 1384 行：{ pr_debug("%s: Skipping the interrupt controller %pOFn.\n", __func__, of_node); return NULL; }
#4 [调用者传值] 第 264 行：if (!vio_register_device_node(dn)) {
#5 [使用] 第 1403 行：viodev->type = of_node_get_device_type(of_node);
#6 [使用] 第 1405 行：pr_warn("%s: node %pOFn is missing the 'device_type' " "property.\n", __func__, of_node);
#7 [使用] 第 1410 行：prop = of_get_property(of_node, "reg", NULL);
#8 [使用] 第 1412 行：pr_warn("%s: node %pOFn missing 'reg'\n", __func__, of_node);
#9 [使用] 第 1418 行：viodev->irq = irq_of_parse_and_map(of_node, 0);
#10 [使用] 第 1424 行：prop = of_get_property(of_node, "ibm,resource-id", NULL);
#11 [使用] 第 1428 行：dev_set_name(&viodev->dev, "%pOFn", of_node);
#12 [使用] 第 1433 行：viodev->name = of_node->name;
判断语句是 #2。
可以点名要定义的函数：dev_set_name, irq_of_parse_and_map, of_get_property, of_node_get_device_type, pr_warn, vio_register_device_node
```

函数源码（第 1351～1470 行，已截断）：

```c
 1351  struct vio_dev *vio_register_device_node(struct device_node *of_node)
 1352  {
 1353  	struct vio_dev *viodev;
 1354  	struct device_node *parent_node;
 1355  	const __be32 *prop;
 1356  	enum vio_dev_family family;
 1357  
 1358  	/*
 1359  	 * Determine if this node is a under the /vdevice node or under the
 1360  	 * /ibm,platform-facilities node.  This decides the device's family.
 1361  	 */
 1362  	parent_node = of_get_parent(of_node);
 1363  	if (parent_node) {
 1364  		if (of_node_is_type(parent_node, "ibm,platform-facilities"))
 1365  			family = PFO;
 1366  		else if (of_node_is_type(parent_node, "vdevice"))
 1367  			family = VDEVICE;
 1368  		else {
 1369  			pr_warn("%s: parent(%pOF) of %pOFn not recognized.\n",
 1370  					__func__,
 1371  					parent_node,
 1372  					of_node);
 1373  			of_node_put(parent_node);
 1374  			return NULL;
 1375  		}
 1376  		of_node_put(parent_node);
 1377  	} else {
 1378  		pr_warn("%s: could not determine the parent of node %pOFn.\n",
 1379  				__func__, of_node);
 1380  		return NULL;
 1381  	}
 1382  
 1383  	if (family == PFO) {
 1384  		if (of_get_property(of_node, "interrupt-controller", NULL)) {
 1385  			pr_debug("%s: Skipping the interrupt controller %pOFn.\n",
 1386  					__func__, of_node);
 1387  			return NULL;
 1388  		}
 1389  	}
 1390  
 1391  	/* allocate a vio_dev for this node */
 1392  	viodev = kzalloc(sizeof(struct vio_dev), GFP_KERNEL);
 1393  	if (viodev == NULL) {
 1394  		pr_warn("%s: allocation failure for VIO device.\n", __func__);
 1395  		return NULL;
 1396  	}
 1397  
 1398  	/* we need the 'device_type' property, in order to match with drivers */
 1399  	viodev->family = family;
 1400  	if (viodev->family == VDEVICE) {
 1401  		unsigned int unit_address;
 1402  
 1403  		viodev->type = of_node_get_device_type(of_node);
 1404  		if (!viodev->type) {
 1405  			pr_warn("%s: node %pOFn is missing the 'device_type' "
 1406  					"property.\n", __func__, of_node);
 1407  			goto out;
 1408  		}
 1409  
 1410  		prop = of_get_property(of_node, "reg", NULL);
 1411  		if (prop == NULL) {
 1412  			pr_warn("%s: node %pOFn missing 'reg'\n",
 1413  					__func__, of_node);
 1414  			goto out;
 1415  		}
 1416  		unit_address = of_read_number(prop, 1);
 1417  		dev_set_name(&viodev->dev, "%x", unit_address);
 1418  		viodev->irq = irq_of_parse_and_map(of_node, 0);
 1419  		viodev->unit_address = unit_address;
 1420  	} else {
 1421  		/* PFO devices need their resource_id for submitting COP_OPs
 1422  		 * This is an optional field for devices, but is required when
 1423  		 * performing synchronous ops */
 1424  		prop = of_get_property(of_node, "ibm,resource-id", NULL);
 1425  		if (prop != NULL)
 1426  			viodev->resource_id = of_read_number(prop, 1);
 1427  
 1428  		dev_set_name(&viodev->dev, "%pOFn", of_node);
 1429  		viodev->type = dev_name(&viodev->dev);
 1430  		viodev->irq = 0;
 1431  	}
 1432  
 1433  	viodev->name = of_node->name;
 1434  	viodev->dev.of_node = of_node_get(of_node);
 1435  
 1436  	set_dev_node(&viodev->dev, of_node_to_nid(of_node));
 1437  
 1438  	/* init generic 'struct device' fields: */
 1439  	viodev->dev.parent = &vio_bus_device.dev;
 1440  	viodev->dev.bus = &vio_bus_type;
 1441  	viodev->dev.release = vio_dev_release;
 1442  
 1443  	if (of_get_property(viodev->dev.of_node, "ibm,my-dma-window", NULL)) {
 1444  		if (firmware_has_feature(FW_FEATURE_CMO))
 1445  			vio_cmo_set_dma_ops(viodev);
 1446  		else
 1447  			set_dma_ops(&viodev->dev, &dma_iommu_ops);
 1448  
 1449  		set_iommu_table_base(&viodev->dev,
 1450  				     vio_build_iommu_table(viodev));
 1451  
 1452  		/* needed to ensure proper operation of coherent allocations
 1453  		 * later, in case driver doesn't set it explicitly */
 1454  		viodev->dev.coherent_dma_mask = DMA_BIT_MASK(64);
 1455  		viodev->dev.dma_mask = &viodev->dev.coherent_dma_mask;
 1456  	}
 1457  
 1458  	/* register with generic device framework */
 1459  	if (device_register(&viodev->dev)) {
 1460  		printk(KERN_ERR "%s: failed to register device %s\n",
 1461  				__func__, dev_name(&viodev->dev));
 1462  		put_device(&viodev->dev);
 1463  		return NULL;
 1464  	}
 1465  
 1466  	return viodev;
 1467  
 1468  out:	/* Use this exit point for any return prior to device_register */
 1469  	kfree(viodev);
 1470  
```

调用者（继承来的，只列一层）：

- `drivers/pci/hotplug/rpadlpar_core.c:255:dlpar_add_vio_slot` 第 264 行：`if (!vio_register_device_node(dn)) {`
