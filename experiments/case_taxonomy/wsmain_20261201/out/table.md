# 正式主表（wsmain_20261201：原 223 行 + WS 截断扫描）

共 301 行；WS 新增 78 行（`no` 225～302，优先级二）。

| 类别 | 引擎 | 行数 |
|---|---|---|
| 类型或位宽失配 | EC | 4 |
| 类型或位宽失配 | WS | 78 |
| 类型或位宽失配 | WT | 8 |
| 资源状态失配 | CTX | 3 |
| 资源状态失配 | EC | 36 |
| 资源状态失配 | ORD | 58 |
| 资源状态失配 | P1 | 51 |
| 资源状态失配 | TLB | 4 |
| 资源状态失配 | WK | 4 |
| 资源状态失配 | XA | 1 |
| 资源状态失配 | XV | 54 |

## WS 新行

| no | 方向 | 文件:行 | 函数 | 接口 | 类型 | 构建 | 依赖操作 |
|---|---|---|---|---|---|---|---|
| 225 | 下行（T-down） | drivers/acpi/apei/bert.c:157 | bert_init | ioremap_cache | u64 → resource_size_t | i386am | 部分 |
| 226 | 下行（T-down） | drivers/acpi/apei/einj-core.c:438 | __einj_error_trigger | ioremap_cache | u64 → resource_size_t | i386am | 部分 |
| 227 | 下行（T-down） | drivers/acpi/apei/einj-core.c:469 | __einj_error_trigger | ioremap_cache | u64 → resource_size_t | i386am | 部分 |
| 228 | 下行（T-down） | drivers/acpi/apei/erst.c:292 | erst_exec_move_data | ioremap | u64 → resource_size_t | i386am | 部分 |
| 229 | 下行（T-down） | drivers/acpi/apei/erst.c:292 | erst_exec_move_data | ioremap | u64 → unsigned long | i386am | 部分 |
| 230 | 下行（T-down） | drivers/acpi/apei/erst.c:295 | erst_exec_move_data | ioremap | u64 → resource_size_t | i386am | 部分 |
| 231 | 下行（T-down） | drivers/acpi/apei/erst.c:295 | erst_exec_move_data | ioremap | u64 → unsigned long | i386am | 部分 |
| 232 | 下行（T-down） | drivers/acpi/apei/erst.c:1253 | erst_init | ioremap_cache | u64 → resource_size_t | i386am | 部分 |
| 233 | 下行（T-down） | drivers/acpi/apei/erst.c:1253 | erst_init | ioremap_cache | u64 → unsigned long | i386am | 部分 |
| 234 | 下行（T-down） | drivers/char/hpet.c:930 | hpet_resources | ioremap | u64 → resource_size_t | i386,i386am | 部分 |
| 235 | 下行（T-down） | drivers/char/hpet.c:930 | hpet_resources | ioremap | u64 → unsigned long | i386,i386am | 部分 |
| 236 | 下行（T-down） | drivers/cpufreq/pcc-cpufreq.c:451 | pcc_cpufreq_evaluate | ioremap | u64 → resource_size_t | i386am | 部分 |
| 237 | 下行（T-down） | drivers/cpufreq/pcc-cpufreq.c:451 | pcc_cpufreq_evaluate | ioremap | u64 → unsigned long | i386am | 部分 |
| 238 | 下行（T-down） | drivers/gpu/drm/nouveau/nouveau_nvif.c:48 | nvkm_client_map | ioremap | u64 → resource_size_t | i386am | 部分 |
| 239 | 下行（T-down） | drivers/gpu/drm/nouveau/nvkm/subdev/pci/agp.c:173 | nvkm_agp_ctor | arch_phys_wc_add | u64 → unsigned long | i386am | 部分 |
| 240 | 上行（T-up） | drivers/iio/adc/stm32-dfsdm-core.c:270 | stm32_dfsdm_parse_of | div_u64_rem | u64 → unsigned long | i386am | 有 |
| 241 | 下行（T-down） | drivers/infiniband/hw/mthca/mthca_av.c:347 | mthca_init_av_table | ioremap | u64 → resource_size_t | i386am | 部分 |
| 242 | 下行（T-down） | drivers/iommu/intel/dmar.c:894 | dmar_validate_one_drhd | ioremap | u64 → resource_size_t | i386am | 部分 |
| 243 | 下行（T-down） | drivers/iommu/intel/dmar.c:1053 | map_iommu | ioremap | u64 → resource_size_t | i386am | 部分 |
| 244 | 下行（T-down） | drivers/iommu/intel/dmar.c:1053 | map_iommu | ioremap | u64 → unsigned long | i386am | 部分 |
| 245 | 下行（T-down） | drivers/iommu/intel/dmar.c:1083 | map_iommu | ioremap | u64 → resource_size_t | i386am | 部分 |
| 246 | 下行（T-down） | drivers/iommu/intel/dmar.c:1083 | map_iommu | ioremap | u64 → unsigned long | i386am | 部分 |
| 247 | 下行（T-down） | drivers/md/raid5.c:5974 | add_all_stripe_bios | clear_bit | sector_t → unsigned long | mips32 | 有 |
| 248 | 下行（T-down） | drivers/net/ethernet/brocade/bna/bnad.c:3467 | bnad_init | ioremap | u64 → resource_size_t | i386am | 部分 |
| 249 | 下行（T-down） | drivers/net/ethernet/brocade/bna/bnad.c:3467 | bnad_init | ioremap | u64 → unsigned long | i386am | 部分 |
| 250 | 下行（T-down） | drivers/net/ethernet/mellanox/mlx4/cmd.c:2354 | mlx4_multi_func_init | ioremap | u64 → resource_size_t | i386am | 部分 |
| 251 | 下行（T-down） | drivers/net/ethernet/mellanox/mlx4/eq.c:1138 | mlx4_map_clr_int | ioremap | u64 → resource_size_t | i386am | 部分 |
| 252 | 下行（T-down） | drivers/net/ethernet/mellanox/mlx4/main.c:1951 | map_internal_clock | ioremap | u64 → resource_size_t | i386am | 部分 |
| 253 | 下行（T-down） | drivers/net/ethernet/qlogic/qed/qed_main.c:358 | qed_init_pci | ioremap_wc | u64 → resource_size_t | i386am | 部分 |
| 254 | 下行（T-down） | drivers/net/ethernet/sfc/efx_cxl.c:83 | efx_cxl_init | ioremap_wc | u64 → resource_size_t | i386am | 部分 |
| 255 | 下行（T-down） | drivers/net/ethernet/sfc/efx_cxl.c:83 | efx_cxl_init | ioremap_wc | u64 → unsigned long | i386am | 部分 |
| 256 | 下行（T-down） | drivers/net/ethernet/socionext/netsec.c:1362 | netsec_netdev_load_ucode_region | ioremap | u64 → resource_size_t | i386am | 部分 |
| 257 | 下行（T-down） | drivers/net/fjes/fjes_hw.c:43 | fjes_hw_iomap | ioremap | u64 → resource_size_t | i386am | 部分 |
| 258 | 下行（T-down） | drivers/net/fjes/fjes_hw.c:43 | fjes_hw_iomap | ioremap | u64 → unsigned long | i386am | 部分 |
| 259 | 下行（T-down） | drivers/of/address.c:234 | of_pci_range_to_resource | pci_address_to_pio | const u64 → phys_addr_t | mips32,ppc32 | 部分 |
| 260 | 下行（T-down） | drivers/of/address.c:874 | of_translate_ioport | pci_address_to_pio | u64 → phys_addr_t | mips32,ppc32 | 部分 |
| 261 | 下行（T-down） | drivers/pci/devres.c:193 | devm_pci_remap_cfgspace | pci_remap_cfgspace | resource_size_t → size_t | arm | 部分 |
| 262 | 下行（T-down） | drivers/pci/iomap.c:54 | pci_iomap_range | ioremap | resource_size_t → size_t | arm | 部分 |
| 263 | 下行（T-down） | drivers/pci/iomap.c:102 | pci_iomap_wc_range | ioremap_wc | resource_size_t → size_t | arm | 部分 |
| 264 | 下行（T-down） | drivers/pci/pci.c:234 | __pci_ioremap_resource | ioremap_wc | resource_size_t → size_t | arm | 部分 |
| 265 | 下行（T-down） | drivers/pci/pci.c:236 | __pci_ioremap_resource | ioremap | resource_size_t → size_t | arm | 部分 |
| 266 | 下行（T-down） | drivers/platform/x86/intel/pmc/core.c:1345 | get_primary_reg_base | ioremap | u64 → resource_size_t | i386am | 部分 |
| 267 | 下行（T-down） | drivers/platform/x86/intel/pmc/core.c:1726 | pmc_core_pmc_add | ioremap | u64 → resource_size_t | i386am | 部分 |
| 268 | 下行（T-down） | drivers/platform/x86/intel/pmc/ssram_telemetry.c:148 | pmc_ssram_telemetry_add_pmt | ioremap | u64 → resource_size_t | i386am | 部分 |
| 269 | 下行（T-down） | drivers/platform/x86/intel/pmc/ssram_telemetry.c:184 | pmc_ssram_telemetry_get_pmc_pci | ioremap | u64 → resource_size_t | i386am | 部分 |
| 270 | 下行（T-down） | drivers/platform/x86/intel/pmc/ssram_telemetry.c:198 | pmc_ssram_telemetry_get_pmc_pci | ioremap | u64 → resource_size_t | i386am | 部分 |
| 271 | 上行（T-wb） | drivers/pnp/quirks.c:301 | quirk_amd_mmconfig_area | amd_get_mmconfig_range | 64 位 → resource_size_t | i386,i386am | 有 |
| 272 | 下行（T-down） | drivers/scsi/aacraid/nark.c:41 | aac_nark_ioremap | ioremap | u64 → resource_size_t | i386am | 部分 |
| 273 | 下行（T-down） | drivers/scsi/aacraid/nark.c:41 | aac_nark_ioremap | ioremap_prot | u64 → phys_addr_t | mips32 | 部分 |
| 274 | 下行（T-down） | drivers/scsi/pm8001/pm8001_init.c:503 | pm8001_ioremap | ioremap | u64 → resource_size_t | i386am | 部分 |
| 275 | 下行（T-down） | drivers/soc/fsl/dpaa2-console.c:124 | dpaa2_generic_console_open | ioremap | u64 → resource_size_t | i386am | 部分 |
| 276 | 下行（T-down） | drivers/staging/vme_user/vme_tsi148.c:764 | tsi148_alloc_resource | ioremap | unsigned long long → unsigned long | i386am | 部分 |
| 277 | 下行（T-down） | drivers/tty/serial/jsm/jsm_driver.c:155 | jsm_probe_one | ioremap | u64 → resource_size_t | i386am | 部分 |
| 278 | 下行（T-down） | drivers/tty/serial/jsm/jsm_driver.c:203 | jsm_probe_one | ioremap | u64 → resource_size_t | i386am | 部分 |
| 279 | 下行（T-down） | drivers/usb/early/xhci-dbc.c:982 | xdbc_init | ioremap | u64 → resource_size_t | i386am | 部分 |
| 280 | 下行（T-down） | drivers/vdpa/mlx5/core/resources.c:289 | mlx5_vdpa_alloc_resources | ioremap | u64 → resource_size_t | i386am | 部分 |
| 281 | 下行（T-down） | drivers/vfio/fsl-mc/vfio_fsl_mc.c:255 | vfio_fsl_mc_read | ioremap | u64 → resource_size_t | i386am | 部分 |
| 282 | 下行（T-down） | drivers/vfio/fsl-mc/vfio_fsl_mc.c:334 | vfio_fsl_mc_write | ioremap | u64 → resource_size_t | i386am | 部分 |
| 283 | 下行（T-down） | drivers/vfio/platform/reset/vfio_platform_amdxgbe.c:59 | vfio_platform_amdxgbe_reset | ioremap | u64 → resource_size_t | i386am | 部分 |
| 284 | 下行（T-down） | drivers/vfio/platform/reset/vfio_platform_amdxgbe.c:65 | vfio_platform_amdxgbe_reset | ioremap | u64 → resource_size_t | i386am | 部分 |
| 285 | 下行（T-down） | drivers/vfio/platform/reset/vfio_platform_bcmflexrm.c:79 | vfio_platform_bcmflexrm_reset | ioremap | u64 → resource_size_t | i386am | 部分 |
| 286 | 下行（T-down） | drivers/vfio/platform/reset/vfio_platform_calxedaxgmac.c:57 | vfio_platform_calxedaxgmac_reset | ioremap | u64 → resource_size_t | i386am | 部分 |
| 287 | 下行（T-down） | drivers/vfio/platform/vfio_platform_common.c:394 | vfio_platform_read_mmio | ioremap | u64 → resource_size_t | i386am | 部分 |
| 288 | 下行（T-down） | drivers/vfio/platform/vfio_platform_common.c:478 | vfio_platform_write_mmio | ioremap | u64 → resource_size_t | i386am | 部分 |
| 289 | 上行（T-up） | drivers/video/fbdev/geode/gxfb_core.c:381 | gxfb_probe | native_read_msr | u64 → unsigned long | i386am | 有 |
| 290 | 上行（T-up） | drivers/video/fbdev/geode/video_gx.c:183 | gx_configure_tft | native_read_msr | u64 → unsigned long | i386am | 有 |
| 291 | 下行（T-down） | drivers/video/fbdev/offb.c:322 | offb_map_reg | ioremap | u64 → phys_addr_t | ppc32 | 部分 |
| 292 | 下行（T-down） | drivers/video/fbdev/offb.c:380 | offb_init_palette_hacks | ioremap | u64 → phys_addr_t | ppc32 | 部分 |
| 293 | 下行（T-down） | fs/btrfs/ioctl.c:5294 | btrfs_ioctl_get_csums | clear_user | u64 → unsigned long | i386am,rv32 | 部分 |
| 294 | 下行（T-down） | fs/ntfs/bitmap.c:68 | ntfs_trim_fs | _find_next_zero_bit_le | u64 → unsigned long | arm32 | 部分 |
| 295 | 下行（T-down） | fs/ntfs/bitmap.c:68 | ntfs_trim_fs | _find_next_zero_bit_le | u64 → unsigned long | arm32 | 部分 |
| 296 | 下行（T-down） | fs/ntfs/bitmap.c:73 | ntfs_trim_fs | _find_next_bit_le | u64 → unsigned long | arm32 | 部分 |
| 297 | 下行（T-down） | fs/ntfs/bitmap.c:73 | ntfs_trim_fs | _find_next_bit_le | u64 → unsigned long | arm32 | 部分 |
| 298 | 下行（T-down） | fs/proc/task_mmu.c:3153 | pagemap_scan_get_args | __access_ok | __u64 → unsigned long | arm,ppc32 | 有 |
| 299 | 下行（T-down） | include/acpi/acpi_io.h:13 | acpi_os_ioremap | ioremap_cache | acpi_physical_address → resource_size_t | i386,i386am | 部分 |
| 300 | 下行（T-down） | kernel/crash_core.c:469 | __crash_shrink_memory | crash_free_reserved_phys_range | resource_size_t → unsigned long | arm | 有 |
| 301 | 下行（T-down） | lib/devres.c:42 | __devm_ioremap | ioremap | resource_size_t → size_t | arm | 部分 |
| 302 | 下行（T-down） | lib/devres.c:48 | __devm_ioremap | ioremap_wc | resource_size_t → size_t | arm | 部分 |
