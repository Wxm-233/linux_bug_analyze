# 32 位整数截断线索：请判断能不能造成错误行为

背景：这是 Linux 内核正确性研究（静态分析，只读源码）。目标是找出同一段公共代码在不同架构上行为不同而导致的功能性错误；确认的问题由研究者按内核社区的正常流程，把修复补丁发给维护者。
下面每一条，都是分析器在 32 位 x86（i386，不开 PAE：`unsigned long`、`phys_addr_t`、`resource_size_t`、`size_t` 都是 32 位）上发现的“64 位的值存进 32 位类型”，而在 x86_64 上同一处不截断（标“推断”的是按类型推断，标“实测”的是在 x86_64 构建上实际核对过）。
请对每一条独立判断：**在真实硬件、合法输入下运行的 i386 内核上，这个截断有没有可能让结果出错**（例如用错地址、长度或比较结果）。
只根据下面附的源码片段作答，不要读取其他文件。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。

## 1. `drivers/vfio/platform/reset/vfio_platform_calxedaxgmac.c:vfio_platform_calxedaxgmac_reset` 第 57 行，被调函数 `ioremap`（T-down，宽侧推断）

- 截断：`reg -> addr`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/vfio/platform/reset/vfio_platform_calxedaxgmac.c:57` 作为 offset 传给 ioremap() 

```c
   27  #define XGMAC_DMA_INTR_ENA      0x00000f1c      /* Interrupt Enable */
   28  
   29  /* DMA Control register defines */
   30  #define DMA_CONTROL_ST          0x00002000      /* Start/Stop Transmission */
   31  #define DMA_CONTROL_SR          0x00000002      /* Start/Stop Receive */
   32  
   33  /* Common MAC defines */
   34  #define MAC_ENABLE_TX           0x00000008      /* Transmitter Enable */
   35  #define MAC_ENABLE_RX           0x00000004      /* Receiver Enable */
   36  
   37  static inline void xgmac_mac_disable(void __iomem *ioaddr)
   38  {
   39  	u32 value = readl(ioaddr + XGMAC_DMA_CONTROL);
   40  
   41  	value &= ~(DMA_CONTROL_ST | DMA_CONTROL_SR);
   42  	writel(value, ioaddr + XGMAC_DMA_CONTROL);
   43  
   44  	value = readl(ioaddr + XGMAC_CONTROL);
   45  	value &= ~(MAC_ENABLE_TX | MAC_ENABLE_RX);
   46  	writel(value, ioaddr + XGMAC_CONTROL);
   47  }
   48  
   49  static int vfio_platform_calxedaxgmac_reset(struct vfio_platform_device *vdev)
   50  {
   51  	struct vfio_platform_region *reg = &vdev->regions[0];
   52  
   53  	dev_err_once(vdev->device, "DEPRECATION: VFIO Calxeda xgmac platform reset is deprecated and will be removed in a future kernel release\n");
   54  
   55  	if (!reg->ioaddr) {
   56  		reg->ioaddr =
   57  			ioremap(reg->addr, reg->size);
   58  		if (!reg->ioaddr)
   59  			return -ENOMEM;
   60  	}
   61  
   62  	/* disable IRQ */
   63  	writel(0, reg->ioaddr + XGMAC_DMA_INTR_ENA);
   64  
   65  	/* Disable the MAC core */
   66  	xgmac_mac_disable(reg->ioaddr);
   67  
   68  	return 0;
   69  }
```

## 2. `drivers/acpi/apei/einj-core.c:__einj_error_trigger` 第 438 行，被调函数 `ioremap_cache`（T-down，宽侧推断）

- 截断：`trigger_paddr`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/acpi/apei/einj-core.c:438` 作为 offset 传给 ioremap_cache() 

```c
  408  		return !!(type & ACPI_EINJV2_MEMORY);
  409  	if (type & ACPI5_VENDOR_BIT)
  410  		return !!(vendor_flags & SETWA_FLAGS_MEM);
  411  	return !!(type & MEM_ERROR_MASK) || !!(flags & SETWA_FLAGS_MEM);
  412  }
  413  
  414  /* Execute instructions in trigger error action table */
  415  static int __einj_error_trigger(u64 trigger_paddr, u32 type, u32 flags,
  416  				u64 param1, u64 param2)
  417  {
  418  	struct acpi_einj_trigger trigger_tab;
  419  	struct acpi_einj_trigger *full_trigger_tab;
  420  	struct apei_exec_context trigger_ctx;
  421  	struct apei_resources trigger_resources;
  422  	struct acpi_whea_header *trigger_entry;
  423  	struct resource *r;
  424  	u32 table_size;
  425  	int rc = -EIO;
  426  	struct acpi_generic_address *trigger_param_region = NULL;
  427  	struct acpi_einj_trigger __iomem *p = NULL;
  428  
  429  	r = request_mem_region(trigger_paddr, sizeof(trigger_tab),
  430  			       "APEI EINJ Trigger Table");
  431  	if (!r) {
  432  		pr_err("Can not request [mem %#010llx-%#010llx] for Trigger table\n",
  433  		       (unsigned long long)trigger_paddr,
  434  		       (unsigned long long)trigger_paddr +
  435  			    sizeof(trigger_tab) - 1);
  436  		goto out;
  437  	}
  438  	p = ioremap_cache(trigger_paddr, sizeof(*p));
  439  	if (!p) {
  440  		pr_err("Failed to map trigger table!\n");
  441  		goto out_rel_header;
  442  	}
  443  	memcpy_fromio(&trigger_tab, p, sizeof(trigger_tab));
  444  	rc = einj_check_trigger_header(&trigger_tab);
  445  	if (rc) {
  446  		pr_warn(FW_BUG "Invalid trigger error action table.\n");
  447  		goto out_rel_header;
  448  	}
  449  
  450  	/* No action structures in the TRIGGER_ERROR table, nothing to do */
```

## 3. `drivers/net/ethernet/qlogic/qed/qed_main.c:qed_init_pci` 第 358 行，被调函数 `ioremap_wc`（T-down，宽侧推断）

- 截断：`cdev -> db_phys_addr`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/net/ethernet/qlogic/qed/qed_main.c:358` 作为 offset 传给 ioremap_wc() 

```c
  328  
  329  	rc = dma_set_mask_and_coherent(&cdev->pdev->dev, DMA_BIT_MASK(64));
  330  	if (rc) {
  331  		DP_NOTICE(cdev, "Can't request DMA addresses\n");
  332  		rc = -EIO;
  333  		goto err2;
  334  	}
  335  
  336  	cdev->pci_params.mem_start = pci_resource_start(pdev, 0);
  337  	cdev->pci_params.mem_end = pci_resource_end(pdev, 0);
  338  	cdev->pci_params.irq = pdev->irq;
  339  
  340  	cdev->regview = pci_ioremap_bar(pdev, 0);
  341  	if (!cdev->regview) {
  342  		DP_NOTICE(cdev, "Cannot map register space, aborting\n");
  343  		rc = -ENOMEM;
  344  		goto err2;
  345  	}
  346  
  347  	cdev->db_phys_addr = pci_resource_start(cdev->pdev, 2);
  348  	cdev->db_size = pci_resource_len(cdev->pdev, 2);
  349  	if (!cdev->db_size) {
  350  		if (IS_PF(cdev)) {
  351  			DP_NOTICE(cdev, "No Doorbell bar available\n");
  352  			return -EINVAL;
  353  		} else {
  354  			return 0;
  355  		}
  356  	}
  357  
  358  	cdev->doorbells = ioremap_wc(cdev->db_phys_addr, cdev->db_size);
  359  
  360  	if (!cdev->doorbells) {
  361  		DP_NOTICE(cdev, "Cannot map doorbell space\n");
  362  		return -ENOMEM;
  363  	}
  364  
  365  	return 0;
  366  
  367  err2:
  368  	pci_release_regions(pdev);
  369  err1:
  370  	pci_disable_device(pdev);
```

## 4. `drivers/iio/adc/stm32-dfsdm-core.c:stm32_dfsdm_parse_of` 第 270 行，被调函数 `div_u64_rem`（T-up，宽侧推断）

- 截断：``（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：断点 `drivers/iio/adc/stm32-dfsdm-core.c:272` 语句 IF_STMT 
- 之后的使用：比较 `drivers/iio/adc/stm32-dfsdm-core.c:276` divider < 2 
- 之后的使用：比较 `drivers/iio/adc/stm32-dfsdm-core.c:276` divider > 256 

```c
  240  	priv->dfsdm.phys_base = res->start;
  241  
  242  	/*
  243  	 * "dfsdm" clock is mandatory for DFSDM peripheral clocking.
  244  	 * "dfsdm" or "audio" clocks can be used as source clock for
  245  	 * the SPI clock out signal and internal processing, depending
  246  	 * on use case.
  247  	 */
  248  	priv->clk = devm_clk_get(&pdev->dev, "dfsdm");
  249  	if (IS_ERR(priv->clk))
  250  		return dev_err_probe(&pdev->dev, PTR_ERR(priv->clk),
  251  				     "Failed to get clock\n");
  252  
  253  	priv->aclk = devm_clk_get(&pdev->dev, "audio");
  254  	if (IS_ERR(priv->aclk))
  255  		priv->aclk = NULL;
  256  
  257  	if (priv->aclk)
  258  		clk_freq = clk_get_rate(priv->aclk);
  259  	else
  260  		clk_freq = clk_get_rate(priv->clk);
  261  
  262  	/* SPI clock out frequency */
  263  	ret = of_property_read_u32(pdev->dev.of_node, "spi-max-frequency",
  264  				   &spi_freq);
  265  	if (ret < 0) {
  266  		/* No SPI master mode */
  267  		return 0;
  268  	}
  269  
  270  	divider = div_u64_rem(clk_freq, spi_freq, &rem);
  271  	/* Round up divider when ckout isn't precise, not to exceed spi_freq */
  272  	if (rem)
  273  		divider++;
  274  
  275  	/* programmable divider is in range of [2:256] */
  276  	if (divider < 2 || divider > 256) {
  277  		dev_err(&pdev->dev, "spi-max-frequency not achievable\n");
  278  		return -EINVAL;
  279  	}
  280  
  281  	/* SPI clock output divider is: divider = CKOUTDIV + 1 */
  282  	priv->spi_clk_out_div = divider - 1;
```

## 5. `drivers/video/fbdev/geode/gxfb_core.c:gxfb_probe` 第 381 行，被调函数 `native_read_msr`（T-up，宽侧推断）

- 截断：``（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：比较 `drivers/video/fbdev/geode/gxfb_core.c:383` ( val & MSR_GX_GLD_MSR_CONFIG_FP ) == MSR_GX_GLD_MSR_CONFIG_FP 

```c
  351  	console_unlock();
  352  	return 0;
  353  }
  354  
  355  static int gxfb_probe(struct pci_dev *pdev, const struct pci_device_id *id)
  356  {
  357  	struct gxfb_par *par;
  358  	struct fb_info *info;
  359  	int ret;
  360  	unsigned long val;
  361  
  362  	struct fb_videomode *modedb_ptr;
  363  	unsigned int modedb_size;
  364  
  365  	ret = aperture_remove_conflicting_pci_devices(pdev, "gxfb");
  366  	if (ret)
  367  		return ret;
  368  
  369  	info = gxfb_init_fbinfo(&pdev->dev);
  370  	if (!info)
  371  		return -ENOMEM;
  372  	par = info->par;
  373  
  374  	if ((ret = gxfb_map_video_memory(info, pdev)) < 0) {
  375  		dev_err(&pdev->dev, "failed to map frame buffer or controller registers\n");
  376  		goto err;
  377  	}
  378  
  379  	/* Figure out if this is a TFT or CRT part */
  380  
  381  	rdmsrq(MSR_GX_GLD_MSR_CONFIG, val);
  382  
  383  	if ((val & MSR_GX_GLD_MSR_CONFIG_FP) == MSR_GX_GLD_MSR_CONFIG_FP)
  384  		par->enable_crt = 0;
  385  	else
  386  		par->enable_crt = 1;
  387  
  388  	get_modedb(&modedb_ptr, &modedb_size);
  389  	ret = fb_find_mode(&info->var, info, mode_option,
  390  			   modedb_ptr, modedb_size, NULL, 16);
  391  	if (ret == 0 || ret == 4) {
  392  		dev_err(&pdev->dev, "could not find valid video mode\n");
  393  		ret = -EINVAL;
```

## 6. `fs/btrfs/ioctl.c:btrfs_ioctl_get_csums` 第 5294 行，被调函数 `clear_user`（T-down，宽侧推断）

- 截断：`buf_limit`（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `fs/btrfs/ioctl.c:5294` 作为 len 传给 clear_user() 

```c
 5264  	u64 cur_offset;
 5265  	u64 end_offset;
 5266  	u64 prev_extent_end;
 5267  	struct btrfs_key key;
 5268  	int ret;
 5269  
 5270  	if (!(file->f_mode & FMODE_READ))
 5271  		return -EBADF;
 5272  
 5273  	if (!S_ISREG(vfs_inode->i_mode))
 5274  		return -EINVAL;
 5275  
 5276  	if (copy_from_user(&args, argp, sizeof(args)))
 5277  		return -EFAULT;
 5278  
 5279  	if (!IS_ALIGNED(args.offset, fs_info->sectorsize) ||
 5280  	    !IS_ALIGNED(args.length, fs_info->sectorsize))
 5281  		return -EINVAL;
 5282  	if (args.length == 0)
 5283  		return -EINVAL;
 5284  	if (args.offset + args.length < args.offset)
 5285  		return -EOVERFLOW;
 5286  	if (args.flags != 0)
 5287  		return -EINVAL;
 5288  	if (args.buf_size < sizeof(struct btrfs_ioctl_get_csums_entry))
 5289  		return -EINVAL;
 5290  
 5291  	buf_limit = min_t(u64, args.buf_size, GET_CSUMS_BUF_MAX);
 5292  	ubuf = (u8 __user *)(argp + offsetof(struct btrfs_ioctl_get_csums_args, buf));
 5293  
 5294  	if (clear_user(ubuf, buf_limit))
 5295  		return -EFAULT;
 5296  
 5297  	cur_offset = args.offset;
 5298  	end_offset = args.offset + args.length;
 5299  
 5300  	path = btrfs_alloc_path();
 5301  	if (!path)
 5302  		return -ENOMEM;
 5303  
 5304  	ret = btrfs_wait_ordered_range(inode, cur_offset, args.length);
 5305  	if (ret)
 5306  		return ret;
```

## 7. `drivers/gpu/drm/nouveau/nvkm/subdev/pci/agp.c:nvkm_agp_ctor` 第 173 行，被调函数 `arch_phys_wc_add`（T-down，宽侧推断）

- 截断：`pci -> agp . size`（u64，64 位）→ unsigned long（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/gpu/drm/nouveau/nvkm/subdev/pci/agp.c:173` 作为 size 传给 arch_phys_wc_add() 

```c
  143  		    pci->pdev->vendor == quirk->chip_vendor) &&
  144  		    (quirk->chip_device == (u16)PCI_ANY_ID ||
  145  		    pci->pdev->device == quirk->chip_device)) {
  146  			nvkm_info(subdev, "forcing default agp mode to %dX, "
  147  					  "use NvAGP=<mode> to override\n",
  148  				  quirk->mode);
  149  			mode = quirk->mode;
  150  			break;
  151  		}
  152  		quirk++;
  153  	}
  154  
  155  	/* apply quirk / user-specified mode */
  156  	if (mode >= 1) {
  157  		if (pci->agp.mode & 0x00000008)
  158  			mode /= 4; /* AGPv3 */
  159  		pci->agp.mode &= ~0x00000007;
  160  		pci->agp.mode |= (mode & 0x7);
  161  	} else
  162  	if (mode == 0) {
  163  		pci->agp.bridge = NULL;
  164  		return;
  165  	}
  166  
  167  	/* fast writes appear to be broken on nv18, they make the card
  168  	 * lock up randomly.
  169  	 */
  170  	if (device->chipset == 0x18)
  171  		pci->agp.mode &= ~PCI_AGP_COMMAND_FW;
  172  
  173  	pci->agp.mtrr = arch_phys_wc_add(pci->agp.base, pci->agp.size);
  174  }
  175  #endif
  176  
```

## 8. `drivers/net/ethernet/brocade/bna/bnad.c:bnad_init` 第 3467 行，被调函数 `ioremap`（T-down，宽侧推断）

- 截断：`bnad -> mmio_start`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/net/ethernet/brocade/bna/bnad.c:3467` 作为 offset 传给 ioremap() 

```c
 3437  	netdev->mem_start = bnad->mmio_start;
 3438  	netdev->mem_end = bnad->mmio_start + bnad->mmio_len - 1;
 3439  
 3440  	/* MTU range: 46 - 9000 */
 3441  	netdev->min_mtu = ETH_ZLEN - ETH_HLEN;
 3442  	netdev->max_mtu = BNAD_JUMBO_MTU;
 3443  
 3444  	netdev->netdev_ops = &bnad_netdev_ops;
 3445  	bnad_set_ethtool_ops(netdev);
 3446  }
 3447  
 3448  /*
 3449   * 1. Initialize the bnad structure
 3450   * 2. Setup netdev pointer in pci_dev
 3451   * 3. Initialize no. of TxQ & CQs & MSIX vectors
 3452   * 4. Initialize work queue.
 3453   */
 3454  static int
 3455  bnad_init(struct bnad *bnad,
 3456  	  struct pci_dev *pdev, struct net_device *netdev)
 3457  {
 3458  	unsigned long flags;
 3459  
 3460  	SET_NETDEV_DEV(netdev, &pdev->dev);
 3461  	pci_set_drvdata(pdev, netdev);
 3462  
 3463  	bnad->netdev = netdev;
 3464  	bnad->pcidev = pdev;
 3465  	bnad->mmio_start = pci_resource_start(pdev, 0);
 3466  	bnad->mmio_len = pci_resource_len(pdev, 0);
 3467  	bnad->bar0 = ioremap(bnad->mmio_start, bnad->mmio_len);
 3468  	if (!bnad->bar0) {
 3469  		dev_err(&pdev->dev, "ioremap for bar0 failed\n");
 3470  		return -ENOMEM;
 3471  	}
 3472  	dev_info(&pdev->dev, "bar0 mapped to %p, len %llu\n", bnad->bar0,
 3473  		 (unsigned long long) bnad->mmio_len);
 3474  
 3475  	spin_lock_irqsave(&bnad->bna_lock, flags);
 3476  	if (!bnad_msix_disable)
 3477  		bnad->cfg_flags = BNAD_CF_MSIX;
 3478  
 3479  	bnad->cfg_flags |= BNAD_CF_DIM_ENABLED;
```

## 9. `drivers/usb/early/xhci-dbc.c:xdbc_init` 第 982 行，被调函数 `ioremap`（T-down，宽侧推断）

- 截断：`xdbc . xhci_start`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/usb/early/xhci-dbc.c:982` 作为 offset 传给 ioremap() 

```c
  952  		schedule_timeout_interruptible(1);
  953  	}
  954  
  955  	xdbc_unregister_console();
  956  	writel(0, &xdbc.xdbc_reg->control);
  957  	xdbc_trace("dbc scrub function exits\n");
  958  
  959  	return 0;
  960  }
  961  
  962  static int __init xdbc_init(void)
  963  {
  964  	unsigned long flags;
  965  	void __iomem *base;
  966  	int ret = 0;
  967  	u32 offset;
  968  
  969  	if (!(xdbc.flags & XDBC_FLAGS_INITIALIZED))
  970  		return 0;
  971  
  972  	/*
  973  	 * It's time to shut down the DbC, so that the debug
  974  	 * port can be reused by the host controller:
  975  	 */
  976  	if (early_xdbc_console.index == -1 ||
  977  	    (early_xdbc_console.flags & CON_BOOT)) {
  978  		xdbc_trace("hardware not used anymore\n");
  979  		goto free_and_quit;
  980  	}
  981  
  982  	base = ioremap(xdbc.xhci_start, xdbc.xhci_length);
  983  	if (!base) {
  984  		xdbc_trace("failed to remap the io address\n");
  985  		ret = -ENOMEM;
  986  		goto free_and_quit;
  987  	}
  988  
  989  	raw_spin_lock_irqsave(&xdbc.lock, flags);
  990  	early_iounmap(xdbc.xhci_base, xdbc.xhci_length);
  991  	xdbc.xhci_base = base;
  992  	offset = xhci_find_next_ext_cap(xdbc.xhci_base, 0, XHCI_EXT_CAPS_DEBUG);
  993  	xdbc.xdbc_reg = (struct xdbc_regs __iomem *)(xdbc.xhci_base + offset);
  994  	raw_spin_unlock_irqrestore(&xdbc.lock, flags);
```

## 10. `drivers/cpufreq/pcc-cpufreq.c:pcc_cpufreq_evaluate` 第 451 行，被调函数 `ioremap`（T-down，宽侧推断）

- 截断：`mem_resource -> minimum`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/cpufreq/pcc-cpufreq.c:451` 作为 offset 传给 ioremap() 

```c
  421  	if (out_obj->type != ACPI_TYPE_PACKAGE) {
  422  		ret = -ENODEV;
  423  		goto out_free;
  424  	}
  425  
  426  	member = &out_obj->package.elements[0];
  427  	if (member->type != ACPI_TYPE_BUFFER) {
  428  		ret = -ENODEV;
  429  		goto out_free;
  430  	}
  431  
  432  	mem_resource = (struct pcc_memory_resource *)member->buffer.pointer;
  433  
  434  	pr_debug("probe: mem_resource descriptor: 0x%x,"
  435  		" length: %d, space_id: %d, resource_usage: %d,"
  436  		" type_specific: %d, granularity: 0x%llx,"
  437  		" minimum: 0x%llx, maximum: 0x%llx,"
  438  		" translation_offset: 0x%llx, address_length: 0x%llx\n",
  439  		mem_resource->descriptor, mem_resource->length,
  440  		mem_resource->space_id, mem_resource->resource_usage,
  441  		mem_resource->type_specific, mem_resource->granularity,
  442  		mem_resource->minimum, mem_resource->maximum,
  443  		mem_resource->translation_offset,
  444  		mem_resource->address_length);
  445  
  446  	if (mem_resource->space_id != ACPI_ADR_SPACE_SYSTEM_MEMORY) {
  447  		ret = -ENODEV;
  448  		goto out_free;
  449  	}
  450  
  451  	pcch_virt_addr = ioremap(mem_resource->minimum,
  452  					mem_resource->address_length);
  453  	if (pcch_virt_addr == NULL) {
  454  		pr_debug("probe: could not map shared mem region\n");
  455  		ret = -ENOMEM;
  456  		goto out_free;
  457  	}
  458  	pcch_hdr = pcch_virt_addr;
  459  
  460  	pr_debug("probe: PCCH header (virtual) addr: 0x%p\n", pcch_hdr);
  461  	pr_debug("probe: PCCH header is at physical address: 0x%llx,"
  462  		" signature: 0x%x, length: %d bytes, major: %d, minor: %d,"
  463  		" supported features: 0x%x, command field: 0x%x,"
```

## 11. `drivers/platform/x86/intel/pmc/core.c:get_primary_reg_base` 第 1345 行，被调函数 `ioremap`（T-down，宽侧推断）

- 截断：`pmc -> base_addr`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/platform/x86/intel/pmc/core.c:1345` 作为 offset 传给 ioremap() 

```c
 1315  }
 1316  
 1317  static void pmc_core_get_low_power_modes(struct pmc_dev *pmcdev)
 1318  {
 1319  	unsigned int pmc_idx;
 1320  
 1321  	for (pmc_idx = 0; pmc_idx < ARRAY_SIZE(pmcdev->pmcs); pmc_idx++) {
 1322  		struct pmc *pmc;
 1323  
 1324  		pmc = pmcdev->pmcs[pmc_idx];
 1325  		if (!pmc)
 1326  			continue;
 1327  
 1328  		pmc_core_pmc_get_low_power_modes(pmcdev, pmc);
 1329  	}
 1330  }
 1331  
 1332  int get_primary_reg_base(struct pmc *pmc)
 1333  {
 1334  	u64 slp_s0_addr;
 1335  
 1336  	if (lpit_read_residency_count_address(&slp_s0_addr)) {
 1337  		pmc->base_addr = PMC_BASE_ADDR_DEFAULT;
 1338  
 1339  		if (page_is_ram(PHYS_PFN(pmc->base_addr)))
 1340  			return -ENODEV;
 1341  	} else {
 1342  		pmc->base_addr = slp_s0_addr - pmc->map->slp_s0_offset;
 1343  	}
 1344  
 1345  	pmc->regbase = ioremap(pmc->base_addr, pmc->map->regmap_length);
 1346  	if (!pmc->regbase)
 1347  		return -ENOMEM;
 1348  	return 0;
 1349  }
 1350  
 1351  static struct telem_endpoint *pmc_core_register_endpoint(struct pci_dev *pcidev, u32 *guids)
 1352  {
 1353  	struct telem_endpoint *ep;
 1354  	unsigned int i;
 1355  
 1356  	for (i = 0; guids[i]; i++) {
 1357  		ep = pmt_telem_find_and_register_endpoint(&pcidev->dev, guids[i], 0);
```

## 12. `drivers/acpi/apei/erst.c:erst_init` 第 1253 行，被调函数 `ioremap_cache`（T-down，宽侧推断）

- 截断：`erst_erange . base`（u64，64 位）→ resource_size_t（32 位）
- 值域：只有类型上界（64 位 > 32 位）
- 之后的使用：传出 `drivers/acpi/apei/erst.c:1253` 作为 offset 传给 ioremap_cache() 

```c
 1223  	erst_exec_ctx_init(&ctx);
 1224  	rc = apei_exec_collect_resources(&ctx, &erst_resources);
 1225  	if (rc)
 1226  		goto err_fini;
 1227  	rc = apei_resources_request(&erst_resources, "APEI ERST");
 1228  	if (rc)
 1229  		goto err_fini;
 1230  	rc = apei_exec_pre_map_gars(&ctx);
 1231  	if (rc)
 1232  		goto err_release;
 1233  	rc = erst_get_erange(&erst_erange);
 1234  	if (rc) {
 1235  		if (rc == -ENODEV)
 1236  			pr_info(
 1237  	"The corresponding hardware device or firmware implementation "
 1238  	"is not available.\n");
 1239  		else
 1240  			pr_err("Failed to get Error Log Address Range.\n");
 1241  		goto err_unmap_reg;
 1242  	}
 1243  
 1244  	r = request_mem_region(erst_erange.base, erst_erange.size, "APEI ERST");
 1245  	if (!r) {
 1246  		pr_err("Can not request [mem %#010llx-%#010llx] for ERST.\n",
 1247  		       (unsigned long long)erst_erange.base,
 1248  		       (unsigned long long)erst_erange.base + erst_erange.size - 1);
 1249  		rc = -EIO;
 1250  		goto err_unmap_reg;
 1251  	}
 1252  	rc = -ENOMEM;
 1253  	erst_erange.vaddr = ioremap_cache(erst_erange.base,
 1254  					  erst_erange.size);
 1255  	if (!erst_erange.vaddr)
 1256  		goto err_release_erange;
 1257  
 1258  	pr_info(
 1259  	"Error Record Serialization Table (ERST) support is initialized.\n");
 1260  
 1261  	buf = kmalloc(erst_erange.size, GFP_KERNEL);
 1262  	if (buf) {
 1263  		erst_info.buf = buf + sizeof(struct cper_pstore_record);
 1264  		erst_info.bufsize = erst_erange.size -
 1265  				    sizeof(struct cper_pstore_record);
```
