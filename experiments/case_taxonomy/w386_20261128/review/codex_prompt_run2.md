# 32 位截断线索盲审（i386 不开 PAE）

背景：我们在做 Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。分析器在 32 位 x86（i386，不开 PAE：`unsigned long`、`long`、`phys_addr_t`、`resource_size_t` 都是 32 位）上，发现下面这些地方把一个 64 位的值存进了 32 位类型，而在 x86_64 上同一处不截断。
请对每一条独立判断：**在合法输入、真实运行的 i386 内核上，这个截断有没有可能造成可观察的错误行为**。
只用下面附的源码片段，**不要另读源码，也不要读取仓库里的任何文件（包括交接文档、日志、实验目录和已有的判定）**；这是独立盲审。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `drivers/char/hpet.c:hpet_resources` 第 930 行，接口 `ioremap`（T-down）

- 截断：`addr . address . minimum`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/char/hpet.c:930` 作为 offset 传给 ioremap() 

```c
  900  
  901  		/*
  902  		 * If the timer was reserved by platform code,
  903  		 * then make timer unavailable for opens.
  904  		 */
  905  		if (hdp->hd_state & (1 << i)) {
  906  			devp->hd_flags = HPET_OPEN;
  907  			continue;
  908  		}
  909  
  910  		init_waitqueue_head(&devp->hd_waitqueue);
  911  	}
  912  
  913  	hpetp->hp_delta = hpet_calibrate(hpetp);
  914  
  915  	return 0;
  916  }
  917  
  918  static acpi_status hpet_resources(struct acpi_resource *res, void *data)
  919  {
  920  	struct hpet_data *hdp;
  921  	acpi_status status;
  922  	struct acpi_resource_address64 addr;
  923  
  924  	hdp = data;
  925  
  926  	status = acpi_resource_to_address64(res, &addr);
  927  
  928  	if (ACPI_SUCCESS(status)) {
  929  		hdp->hd_phys_address = addr.address.minimum;
  930  		hdp->hd_address = ioremap(addr.address.minimum, addr.address.address_length);
  931  		if (!hdp->hd_address)
  932  			return AE_ERROR;
  933  
  934  		if (hpet_is_known(hdp)) {
  935  			iounmap(hdp->hd_address);
  936  			return AE_ALREADY_EXISTS;
  937  		}
  938  	} else if (res->type == ACPI_RESOURCE_TYPE_FIXED_MEMORY32) {
  939  		struct acpi_resource_fixed_memory32 *fixmem32;
  940  
  941  		fixmem32 = &res->data.fixed_memory32;
  942  
```

## 2. `drivers/gpu/drm/i915/gt/intel_ggtt.c:ggtt_probe_common` 第 1214 行，接口 `ioremap_wc`（T-down）

- 截断：`size`（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/gpu/drm/i915/gt/intel_ggtt.c:1214` 作为 size 传给 ioremap_wc() 

```c
 1184  	 * GEN8: GTTMMADR size is 16MB and GTTADR starts at 8MB offset
 1185  	 */
 1186  	GEM_BUG_ON(GRAPHICS_VER(i915) < 6);
 1187  	return (GRAPHICS_VER(i915) < 8) ? SZ_4M : SZ_16M;
 1188  }
 1189  
 1190  static unsigned int gen6_gttadr_offset(struct drm_i915_private *i915)
 1191  {
 1192  	return gen6_gttmmadr_size(i915) / 2;
 1193  }
 1194  
 1195  static int ggtt_probe_common(struct i915_ggtt *ggtt, u64 size)
 1196  {
 1197  	struct drm_i915_private *i915 = ggtt->vm.i915;
 1198  	struct intel_uncore *uncore = ggtt->vm.gt->uncore;
 1199  	struct pci_dev *pdev = to_pci_dev(i915->drm.dev);
 1200  	phys_addr_t phys_addr;
 1201  	u32 pte_flags;
 1202  	int ret;
 1203  
 1204  	GEM_WARN_ON(pci_resource_len(pdev, GEN4_GTTMMADR_BAR) != gen6_gttmmadr_size(i915));
 1205  
 1206  	if (i915_direct_stolen_access(i915)) {
 1207  		drm_dbg(&i915->drm, "Using direct GSM access\n");
 1208  		phys_addr = intel_uncore_read64(uncore, GEN6_GSMBASE) & GEN11_BDSM_MASK;
 1209  	} else {
 1210  		phys_addr = pci_resource_start(pdev, GEN4_GTTMMADR_BAR) + gen6_gttadr_offset(i915);
 1211  	}
 1212  
 1213  	if (needs_wc_ggtt_mapping(i915))
 1214  		ggtt->gsm = ioremap_wc(phys_addr, size);
 1215  	else
 1216  		ggtt->gsm = ioremap(phys_addr, size);
 1217  
 1218  	if (!ggtt->gsm) {
 1219  		drm_err(&i915->drm, "Failed to map the ggtt page table\n");
 1220  		return -ENOMEM;
 1221  	}
 1222  
 1223  	kref_init(&ggtt->vm.resv_ref);
 1224  	ret = setup_scratch_page(&ggtt->vm);
 1225  	if (ret) {
 1226  		drm_err(&i915->drm, "Scratch setup failed\n");
```

## 3. `drivers/pnp/quirks.c:quirk_amd_mmconfig_area` 第 301 行，接口 `amd_get_mmconfig_range`（T-wb）

- 截断：`base`（64 位，64 位）→ resource_size_t（32 位），写回位置 arch/x86/kernel/amd_nb.c:166
- 值域：只有类型上界（48 位 > 32 位）
- 之后的使用：比较 `drivers/pnp/quirks.c:307` res -> end < mmconfig -> start 经返回的指针 mmconfig 读 start
- 之后的使用：比较 `drivers/pnp/quirks.c:308` res -> start == mmconfig -> start 经返回的指针 mmconfig 读 start
- 之后的使用：比较 `drivers/pnp/quirks.c:314` mmconfig -> start < res -> start 经返回的指针 mmconfig 读 start

```c
  271  				 * behind it.
  272  				 */
  273  				if (res->start <= r->start && res->end >= r->end)
  274  					continue;
  275  
  276  				/*
  277  				 * Otherwise, the PNP region overlaps *part* of
  278  				 * the PCI region, and that might prevent a PCI
  279  				 * driver from requesting its resources.
  280  				 */
  281  				dev_warn(&dev->dev,
  282  					 "disabling %pR because it overlaps %s BAR %d %pR\n",
  283  					 res, pci_name(pdev), i, r);
  284  				res->flags |= IORESOURCE_DISABLED;
  285  			}
  286  		}
  287  	}
  288  }
  289  
  290  #ifdef CONFIG_AMD_NB
  291  
  292  #include <asm/amd/nb.h>
  293  
  294  static void quirk_amd_mmconfig_area(struct pnp_dev *dev)
  295  {
  296  	resource_size_t start, end;
  297  	struct pnp_resource *pnp_res;
  298  	struct resource *res;
  299  	struct resource mmconfig_res, *mmconfig;
  300  
  301  	mmconfig = amd_get_mmconfig_range(&mmconfig_res);
  302  	if (!mmconfig)
  303  		return;
  304  
  305  	list_for_each_entry(pnp_res, &dev->resources, list) {
  306  		res = &pnp_res->res;
  307  		if (res->end < mmconfig->start || res->start > mmconfig->end ||
  308  		    (res->start == mmconfig->start && res->end == mmconfig->end))
  309  			continue;
  310  
  311  		dev_info(&dev->dev, FW_BUG
  312  			 "%pR covers only part of AMD MMCONFIG area %pR; adding more reservations\n",
  313  			 res, mmconfig);
```

写回处 `arch/x86/kernel/amd_nb.c:166`：
```c
  146  
  147  	if (boot_cpu_data.x86_vendor != X86_VENDOR_AMD &&
  148  	    boot_cpu_data.x86_vendor != X86_VENDOR_HYGON)
  149  		return NULL;
  150  
  151  	/* Assume CPUs from Fam10h have mmconfig, although not all VMs do */
  152  	if (boot_cpu_data.x86 < 0x10 ||
  153  	    rdmsrq_safe(MSR_FAM10H_MMIO_CONF_BASE, &msr))
  154  		return NULL;
  155  
  156  	/* mmconfig is not enabled */
  157  	if (!(msr & FAM10H_MMIO_CONF_ENABLE))
  158  		return NULL;
  159  
  160  	base = msr & (FAM10H_MMIO_CONF_BASE_MASK<<FAM10H_MMIO_CONF_BASE_SHIFT);
  161  
  162  	segn_busn_bits = (msr >> FAM10H_MMIO_CONF_BUSRANGE_SHIFT) &
  163  			 FAM10H_MMIO_CONF_BUSRANGE_MASK;
  164  
  165  	res->flags = IORESOURCE_MEM;
  166  	res->start = base;
  167  	res->end = base + (1ULL<<(segn_busn_bits + 20)) - 1;
  168  	return res;
  169  }
  170  
  171  int amd_get_subcaches(int cpu)
  172  {
  173  	struct pci_dev *link = node_to_amd_nb(topology_amd_node_id(cpu))->link;
  174  	unsigned int mask;
```

## 4. `include/acpi/acpi_io.h:acpi_os_ioremap` 第 13 行，接口 `ioremap_cache`（T-down）

- 截断：`phys`（acpi_physical_address，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `include/acpi/acpi_io.h:13` 作为 offset 传给 ioremap_cache() 

```c
    1  /* SPDX-License-Identifier: GPL-2.0 */
    2  #ifndef _ACPI_IO_H_
    3  #define _ACPI_IO_H_
    4  
    5  #include <linux/io.h>
    6  
    7  #include <asm/acpi.h>
    8  
    9  #ifndef acpi_os_ioremap
   10  static inline void __iomem *acpi_os_ioremap(acpi_physical_address phys,
   11  					    acpi_size size)
   12  {
   13         return ioremap_cache(phys, size);
   14  }
   15  #endif
   16  
   17  extern bool acpi_permanent_mmap;
   18  
   19  void __iomem __ref
   20  *acpi_os_map_iomem(acpi_physical_address phys, acpi_size size);
   21  void __ref acpi_os_unmap_iomem(void __iomem *virt, acpi_size size);
   22  void __iomem *acpi_os_get_iomem(acpi_physical_address phys, unsigned int size);
   23  
   24  void __iomem *acpi_os_map_generic_address(struct acpi_generic_address *addr);
   25  void acpi_os_unmap_generic_address(struct acpi_generic_address *addr);
```

调用 `acpi_os_ioremap` 的地方 `drivers/acpi/osl.c:302`：
```c
  272  static struct acpi_ioremap *
  273  acpi_map_lookup_virt(void __iomem *virt, acpi_size size)
  274  {
  275  	struct acpi_ioremap *map;
  276  
  277  	list_for_each_entry_rcu(map, &acpi_ioremaps, list, acpi_ioremap_lock_held())
  278  		if (map->virt <= virt &&
  279  		    virt + size <= map->virt + map->size)
  280  			return map;
  281  
  282  	return NULL;
  283  }
  284  
  285  #if defined(CONFIG_ARM64) || defined(CONFIG_RISCV)
  286  /* ioremap will take care of cache attributes */
  287  #define should_use_kmap(pfn)   0
  288  #else
  289  #define should_use_kmap(pfn)   page_is_ram(pfn)
  290  #endif
  291  
  292  static void __iomem *acpi_map(acpi_physical_address pg_off, unsigned long pg_sz)
  293  {
  294  	unsigned long pfn;
  295  
  296  	pfn = pg_off >> PAGE_SHIFT;
  297  	if (should_use_kmap(pfn)) {
  298  		if (pg_sz > PAGE_SIZE)
  299  			return NULL;
  300  		return (void __iomem __force *)kmap(pfn_to_page(pfn));
  301  	} else
  302  		return acpi_os_ioremap(pg_off, pg_sz);
  303  }
  304  
  305  static void acpi_unmap(acpi_physical_address pg_off, void __iomem *vaddr)
```

调用 `acpi_os_ioremap` 的地方 `drivers/acpi/osl.c:758`：
```c
  745  acpi_status
  746  acpi_os_read_memory(acpi_physical_address phys_addr, u64 *value, u32 width)
  747  {
  748  	void __iomem *virt_addr;
  749  	unsigned int size = width / 8;
  750  	bool unmap = false;
  751  	u64 dummy;
  752  	int error;
  753  
  754  	rcu_read_lock();
  755  	virt_addr = acpi_map_vaddr_lookup(phys_addr, size);
  756  	if (!virt_addr) {
  757  		rcu_read_unlock();
  758  		virt_addr = acpi_os_ioremap(phys_addr, size);
  759  		if (!virt_addr)
  760  			return AE_BAD_ADDRESS;
  761  		unmap = true;
  762  	}
  763  
  764  	if (!value)
  765  		value = &dummy;
  766  
  767  	error = acpi_os_read_iomem(virt_addr, value, width);
  768  	BUG_ON(error);
  769  
  770  	if (unmap)
  771  		iounmap(virt_addr);
  772  	else
  773  		rcu_read_unlock();
  774  
  775  	return AE_OK;
  776  }
```

调用 `acpi_os_ioremap` 的地方 `drivers/acpi/osl.c:789`：
```c
  780  {
  781  	void __iomem *virt_addr;
  782  	unsigned int size = width / 8;
  783  	bool unmap = false;
  784  
  785  	rcu_read_lock();
  786  	virt_addr = acpi_map_vaddr_lookup(phys_addr, size);
  787  	if (!virt_addr) {
  788  		rcu_read_unlock();
  789  		virt_addr = acpi_os_ioremap(phys_addr, size);
  790  		if (!virt_addr)
  791  			return AE_BAD_ADDRESS;
  792  		unmap = true;
  793  	}
```

## 5. `drivers/gpu/drm/i915/gt/intel_ggtt.c:ggtt_probe_common` 第 1216 行，接口 `ioremap`（T-down）

- 截断：`size`（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/gpu/drm/i915/gt/intel_ggtt.c:1216` 作为 size 传给 ioremap() 

```c
 1186  	GEM_BUG_ON(GRAPHICS_VER(i915) < 6);
 1187  	return (GRAPHICS_VER(i915) < 8) ? SZ_4M : SZ_16M;
 1188  }
 1189  
 1190  static unsigned int gen6_gttadr_offset(struct drm_i915_private *i915)
 1191  {
 1192  	return gen6_gttmmadr_size(i915) / 2;
 1193  }
 1194  
 1195  static int ggtt_probe_common(struct i915_ggtt *ggtt, u64 size)
 1196  {
 1197  	struct drm_i915_private *i915 = ggtt->vm.i915;
 1198  	struct intel_uncore *uncore = ggtt->vm.gt->uncore;
 1199  	struct pci_dev *pdev = to_pci_dev(i915->drm.dev);
 1200  	phys_addr_t phys_addr;
 1201  	u32 pte_flags;
 1202  	int ret;
 1203  
 1204  	GEM_WARN_ON(pci_resource_len(pdev, GEN4_GTTMMADR_BAR) != gen6_gttmmadr_size(i915));
 1205  
 1206  	if (i915_direct_stolen_access(i915)) {
 1207  		drm_dbg(&i915->drm, "Using direct GSM access\n");
 1208  		phys_addr = intel_uncore_read64(uncore, GEN6_GSMBASE) & GEN11_BDSM_MASK;
 1209  	} else {
 1210  		phys_addr = pci_resource_start(pdev, GEN4_GTTMMADR_BAR) + gen6_gttadr_offset(i915);
 1211  	}
 1212  
 1213  	if (needs_wc_ggtt_mapping(i915))
 1214  		ggtt->gsm = ioremap_wc(phys_addr, size);
 1215  	else
 1216  		ggtt->gsm = ioremap(phys_addr, size);
 1217  
 1218  	if (!ggtt->gsm) {
 1219  		drm_err(&i915->drm, "Failed to map the ggtt page table\n");
 1220  		return -ENOMEM;
 1221  	}
 1222  
 1223  	kref_init(&ggtt->vm.resv_ref);
 1224  	ret = setup_scratch_page(&ggtt->vm);
 1225  	if (ret) {
 1226  		drm_err(&i915->drm, "Scratch setup failed\n");
 1227  		/* iounmap will also get called at remove, but meh */
 1228  		iounmap(ggtt->gsm);
```
