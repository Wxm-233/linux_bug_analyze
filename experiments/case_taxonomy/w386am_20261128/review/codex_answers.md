按所贴实现审查：**#1、#3、#4、#5、#6、#7、#8 可排除此处的截断告警；#2、#10、#11、#12 有条件成立；#9 仍需补充所报调用的可达性证据。**“有条件成立”指存在未校验的窄化路径，不代表已在真实硬件复现漏洞。未提供目标 commit，以下结合片段和上游相关定义判断。

首先必须区分这些类型：

| 内核配置 | `unsigned long`、`size_t` | `phys_addr_t`、`resource_size_t` |
|---|---:|---:|
| i386，非 PAE | 32 位 | 通常 32 位 |
| i386，PAE | 32 位 | 64 位 |
| x86_64 | 64 位 | 64 位 |

`resource_size_t` 是 `phys_addr_t` 的别名；`CONFIG_X86_PAE` 会选择 `CONFIG_PHYS_ADDR_T_64BIT`。因此不能统一假设 i386 的物理地址形参只有 32 位。[类型定义](https://raw.githubusercontent.com/torvalds/linux/master/include/linux/types.h)、[x86 Kconfig](https://raw.githubusercontent.com/torvalds/linux/master/arch/x86/Kconfig)

x86 的这些 `ioremap*()` 接口，地址参数是 `resource_size_t`，长度参数是 `unsigned long`。下面分别审查报告指向的参数。[接口定义](https://raw.githubusercontent.com/torvalds/linux/master/arch/x86/include/asm/io.h)

| # | 结论 | 依据与成立条件 |
|---|---|---|
| **1** | **误报：地址值受来源限制** | `reg->addr` 来自 `res->start`。非 PAE 下来源已经是 32 位，扩展到 `u64` 后再传回不会丢失有效位；PAE 下形参是 64 位。[初始化路径](https://raw.githubusercontent.com/torvalds/linux/master/drivers/vfio/platform/vfio_platform_common.c) |
| **2** | **有条件成立：非 PAE** | `GET_TRIGGER_TABLE` 的输出保存在 `u64 trigger_paddr` 中，没有发现调用前检查其能否由 `resource_size_t` 表示。固件返回地址 **`> U32_MAX`**，且前面的资源申请成功时，传入 `ioremap_cache()` 的地址会丢失高位。[EINJ 数据流](https://raw.githubusercontent.com/torvalds/linux/master/drivers/acpi/apei/einj-core.c) |
| **3** | **误报：地址来自同宽资源字段** | `db_phys_addr = pci_resource_start(...)`，而该宏读取资源的 `start`。非 PAE 下这里得到的是 32 位值；PAE 下 `ioremap_wc()` 地址形参为 64 位。`dma_set_mask_and_coherent(...64)` 不会改变这一类型关系。[PCI 资源接口](https://raw.githubusercontent.com/torvalds/linux/master/include/linux/pci.h) |
| **4** | **误报：商不可能超过 32 位** | `clk_freq` 本身是 `unsigned long`。对于非零 `spi_freq`，`floor(clk_freq / spi_freq) ≤ clk_freq ≤ ULONG_MAX`，返回类型为 `u64` 不代表返回值需要 64 位。向上取整也不会溢出：商达到 `ULONG_MAX` 时除数只能为 1，此时余数为 0。`rem` 是独立的输出，不受商赋值影响。[变量声明及计算](https://raw.githubusercontent.com/torvalds/linux/master/drivers/iio/adc/stm32-dfsdm-core.c) |
| **5** | **确有窄化，但所列条件不受影响** | i386 下赋给 `val` 会丢弃 MSR 高 32 位，但 `MSR_GX_GLD_MSR_CONFIG_FP` 是 **`1 << 3`**。比较只依赖 bit 3，截断前后结果相同。[位定义](https://kernel.googlesource.com/pub/scm/linux/kernel/git/rric/linux/+/fba69f042ad99f68c0268ef1c012f3199f898fac/drivers/video/fbdev/geode/gxfb.h) |
| **6** | **误报：长度已有上界** | `GET_CSUMS_BUF_MAX = SZ_16M`，所以 `buf_limit ≤ 16 MiB`，转换为 32 位 `unsigned long` 不丢失任何位。用户传入更大的 `args.buf_size` 也无法突破这个上界。[常量及调用](https://raw.githubusercontent.com/torvalds/linux/master/fs/btrfs/ioctl.c) |
| **7** | **误报：此调用没有新的截断损失** | `pci->agp.size = info.aper_size * 1024 * 1024`，其中 `aper_size` 是 `size_t`。i386 下整个乘法表达式按 32 位无符号类型计算，随后才扩展为 `u64`，因此该字段的高 32 位为零。若乘法本身溢出，应另审乘法位置，不能归为这里的调用截断。[字段类型](https://raw.githubusercontent.com/torvalds/linux/master/include/linux/agp_backend.h)、[赋值路径](https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/nouveau/nvkm/subdev/pci/agp.c) |
| **8** | **误报：与 #3 相同** | `mmio_start` 紧邻调用前直接取自 `pci_resource_start()`。非 PAE 下来源只有 32 位；PAE 下地址形参保持 64 位。此结论只覆盖报告中的 **offset**。[赋值与调用](https://raw.githubusercontent.com/torvalds/linux/master/drivers/net/ethernet/brocade/bna/bnad.c) |
| **9** | **存在截断缺口；所报调用可达性待证** | `xhci_start` 来自直接读取并拼接的原始 PCI BAR，确实可能保留高 32 位，不能套用 #3/#8 的来源证明。但调用前必须已有 `XDBC_FLAGS_INITIALIZED`，并通过控制台条件；更早的 `early_ioremap(val64, ...)` 在非 PAE 下已经发生同类窄化。需要证明高地址情况下早期初始化仍能成功，才能确认第 982 行可达。[完整初始化路径](https://raw.githubusercontent.com/torvalds/linux/master/drivers/usb/early/xhci-dbc.c) |
| **10** | **有条件成立：非 PAE** | `minimum` 是直接从固件返回的缓冲区读取的 `u64`，检查 `space_id` 不会限制地址宽度。若 **`minimum > U32_MAX`**，地址在进入 `ioremap()` 前被截断。[结构与调用](https://raw.githubusercontent.com/torvalds/linux/master/drivers/cpufreq/pcc-cpufreq.c) |
| **11** | **有条件成立：非 PAE、LPIT 分支** | LPIT 成功时，`u64` 地址减去 `slp_s0_offset` 后存入 `u64 base_addr`，没有可表示性检查。若最终基址 **`> U32_MAX`**，传参时截断。默认基址 `0xFE000000` 分支不满足这一条件。[基址计算](https://raw.githubusercontent.com/torvalds/linux/master/drivers/platform/x86/intel/pmc/core.c)、[LPIT 地址来源](https://raw.githubusercontent.com/torvalds/linux/master/drivers/acpi/acpi_lpit.c) |
| **12** | **有条件成立：非 PAE** | `erst_erange.base` 保留 APEI 执行结果的 64 位值，没有发现上界检查。固件返回 **`base > U32_MAX`**，且资源申请成功时，地址会在传入 `ioremap_cache()` 时截断。[ERST 数据流](https://raw.githubusercontent.com/torvalds/linux/master/drivers/acpi/apei/erst.c) |

这里还有两个会改变判定的细节：

- **不能把 APEI、PCC、PMC 一概排除为仅支持 x86_64。** 核对到的相关配置允许 i386；是否有实际设备、固件及所需返回值，仍是运行时条件。[APEI 配置](https://raw.githubusercontent.com/torvalds/linux/master/drivers/acpi/apei/Kconfig)、[PCC 配置](https://raw.githubusercontent.com/torvalds/linux/master/drivers/cpufreq/Kconfig.x86)、[PMC 配置](https://raw.githubusercontent.com/torvalds/linux/v6.18/drivers/platform/x86/intel/pmc/Kconfig)
- **#2/#12 前面的 `request_mem_region()` 不是防截断检查。** 它最终接收的地址也是 `resource_size_t`；非 PAE 下会先截断，再检查低地址资源是否冲突。`ioremap()` 内部的地址检查同样只能看到转换后的值，因此不能保证拒绝原始高地址。[资源接口](https://github.com/torvalds/linux/blob/master/include/linux/ioport.h)、[映射检查](https://raw.githubusercontent.com/torvalds/linux/master/arch/x86/mm/ioremap.c)

如果修复这些条件性缺口，地址可表示性检查应放在**第一次接收窄类型的调用之前**：#2/#12 在 `request_mem_region()` 前，#9 在早期 `early_ioremap()` 前；显式强转不会修复问题。