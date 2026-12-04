# 主表（5c7388bcd59d，265 行，anyverec3 任意版本）

| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |
|---|---|---|---|---|---|---|---|
| 1 | 类型或位宽失配 | WT | `fs/iomap/buffered-io.c:914` | `iomap_write_delalloc_scan` | 未知 |  | 有 |
| 2 | 类型或位宽失配 | WT | `fs/libfs.c:37` | `simple_getattr` | 未知 |  | 有 |
| 3 | 类型或位宽失配 | WT | `fs/proc/meminfo.c:28` | `show_val_kb` | 未知 |  | 有 |
| 4 | 类型或位宽失配 | WT | `mm/zsmalloc.c:483` | `zs_zpool_total_size` | 未知 |  | 有 |
| 5 | 资源状态失配 | ORD | `mm/filemap.c:3004` | `do_sync_mmap_readahead` | 未知 |  | 有 |
| 6 | 资源状态失配 | ORD | `mm/huge_memory.c:654` | `__do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 7 | 资源状态失配 | ORD | `mm/huge_memory.c:780` | `do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 8 | 资源状态失配 | ORD | `mm/huge_memory.c:1682` | `zap_huge_pmd` | 未知 |  | 有 |
| 9 | 资源状态失配 | ORD | `mm/huge_memory.c:2080` | `__split_huge_pmd_locked` | 未知 |  | 有 |
| 10 | 资源状态失配 | ORD | `mm/khugepaged.c:538` | `__collapse_huge_page_isolate` | 未知 |  | 有 |
| 11 | 资源状态失配 | ORD | `mm/khugepaged.c:678` | `__collapse_huge_page_copy` | 未知 |  | 有 |
| 12 | 资源状态失配 | ORD | `mm/khugepaged.c:1440` | `collapse_pte_mapped_thp` | 未知 |  | 有 |
| 13 | 资源状态失配 | ORD | `mm/khugepaged.c:1762` | `collapse_file` | 未知 |  | 有 |
| 14 | 资源状态失配 | ORD | `mm/khugepaged.c:2134` | `hpage_collapse_scan_file` | 未知 |  | 有 |
| 15 | 资源状态失配 | ORD | `mm/khugepaged.c:2252` | `khugepaged_scan_mm_slot` | 未知 |  | 有 |
| 16 | 资源状态失配 | ORD | `mm/memfd.c:32` | `memfd_tag_pins` | 未知 |  | 有 |
| 17 | 资源状态失配 | ORD | `mm/memfd.c:75` | `memfd_wait_for_pins` | 未知 |  | 有 |
| 18 | 资源状态失配 | ORD | `mm/memory.c:4211` | `do_set_pmd` | 未知 |  | 有 |
| 19 | 资源状态失配 | ORD | `mm/mprotect.c:361` | `change_pmd_range` | 未知 |  | 有 |
| 20 | 资源状态失配 | ORD | `mm/shmem.c:473` | `shmem_is_huge` | 未知 |  | 有 |
| 21 | 资源状态失配 | ORD | `mm/shmem.c:1543` | `shmem_alloc_hugefolio` | 未知 |  | 有 |
| 22 | 资源状态失配 | ORD | `mm/shmem.c:1577` | `shmem_alloc_and_acct_folio` | 未知 |  | 有 |
| 23 | 资源状态失配 | ORD | `mm/shmem.c:2563` | `shmem_write_end` | 未知 |  | 有 |
| 24 | 资源状态失配 | ORD | `mm/swapfile.c:357` | `lock_cluster` | 未知 |  | 有 |
| 25 | 资源状态失配 | ORD | `mm/swapfile.c:459` | `swap_cluster_schedule_discard` | 未知 |  | 有 |
| 26 | 资源状态失配 | ORD | `mm/swapfile.c:487` | `swap_do_scheduled_discard` | 未知 |  | 有 |
| 27 | 资源状态失配 | ORD | `mm/swapfile.c:562` | `inc_cluster_info_page` | 未知 |  | 有 |
| 28 | 资源状态失配 | ORD | `mm/swapfile.c:582` | `dec_cluster_info_page` | 未知 |  | 有 |
| 29 | 资源状态失配 | ORD | `mm/swapfile.c:603` | `scan_swap_map_ssd_cluster_conflict` | 未知 |  | 有 |
| 30 | 资源状态失配 | ORD | `mm/swapfile.c:626` | `scan_swap_map_try_ssd_cluster` | 未知 |  | 有 |
| 31 | 资源状态失配 | ORD | `mm/swapfile.c:801` | `scan_swap_map_slots` | 未知 |  | 有 |
| 32 | 资源状态失配 | ORD | `mm/swapfile.c:1002` | `swap_alloc_cluster` | 未知 |  | 有 |
| 33 | 资源状态失配 | ORD | `mm/swapfile.c:1034` | `swap_free_cluster` | 未知 |  | 有 |
| 34 | 资源状态失配 | ORD | `mm/swapfile.c:1047` | `get_swap_pages` | 未知 |  | 有 |
| 35 | 资源状态失配 | ORD | `mm/swapfile.c:1336` | `put_swap_folio` | 未知 |  | 有 |
| 36 | 资源状态失配 | ORD | `mm/swapfile.c:1531` | `swap_page_trans_huge_swapped` | 未知 |  | 有 |
| 37 | 资源状态失配 | ORD | `mm/swapfile.c:2909` | `setup_swap_map_and_extents` | 未知 |  | 有 |
| 38 | 资源状态失配 | P1 | `drivers/vfio/vfio_iommu_type1.c:532` | `follow_fault_pfn` | 未找到保护 | 0 | 部分 |
| 39 | 资源状态失配 | P1 | `drivers/vfio/vfio_iommu_type1.c:535` | `follow_fault_pfn` | 未找到保护 | 1 | 部分 |
| 40 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:610` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 41 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:610` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 42 | 资源状态失配 | P1 | `fs/userfaultfd.c:358` | `userfaultfd_must_wait` | 未找到保护 | 2 | 有 |
| 43 | 资源状态失配 | P1 | `include/linux/huge_mm.h:238` | `pmd_trans_huge_lock` | 未知 | 0 | 部分 |
| 44 | 资源状态失配 | P1 | `include/linux/pgtable.h:1445` | `pmd_devmap_trans_unstable` | 未知 | 0 | 部分 |
| 45 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:132` | `userfaultfd_pte_wp` | 未知 | 1 | 部分 |
| 46 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:138` | `userfaultfd_huge_pmd_wp` | 未知 | 0 | 部分 |
| 47 | 资源状态失配 | P1 | `kernel/events/uprobes.c:196` | `__replace_page` | 未找到保护 | 2 | 有 |
| 48 | 资源状态失配 | P1 | `mm/damon/ops-common.c:39` | `damon_ptep_mkold` | 未找到保护 | 4 | 有 |
| 49 | 资源状态失配 | P1 | `mm/damon/ops-common.c:44` | `damon_ptep_mkold` | 未找到保护 | 2 | 有 |
| 50 | 资源状态失配 | P1 | `mm/damon/ops-common.c:65` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 51 | 资源状态失配 | P1 | `mm/damon/ops-common.c:70` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 52 | 资源状态失配 | P1 | `mm/damon/paddr.c:100` | `__damon_pa_young` | 未找到保护 | 2 | 有 |
| 53 | 资源状态失配 | P1 | `mm/damon/paddr.c:105` | `__damon_pa_young` | 未找到保护 | 0 | 部分 |
| 54 | 资源状态失配 | P1 | `mm/gup.c:868` | `get_gate_page` | 未知 | 4 | 有 |
| 55 | 资源状态失配 | P1 | `mm/gup.c:2471` | `__gup_device_huge_pmd` | 已证明满足 | 0 | 部分 |
| 56 | 资源状态失配 | P1 | `mm/hmm.c:499` | `hmm_vma_walk_hugetlb_entry` | 未知 | 2 | 有 |
| 57 | 资源状态失配 | P1 | `mm/huge_memory.c:851` | `insert_pfn_pmd` | 未知 | 0 | 部分 |
| 58 | 资源状态失配 | P1 | `mm/huge_memory.c:1035` | `follow_devmap_pmd` | 已证明满足 | 0 | 部分 |
| 59 | 资源状态失配 | P1 | `mm/huge_memory.c:1047` | `follow_devmap_pmd` | 已证明满足 | 0 | 部分 |
| 60 | 资源状态失配 | P1 | `mm/huge_memory.c:1408` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 61 | 资源状态失配 | P1 | `mm/huge_memory.c:1422` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 62 | 资源状态失配 | P1 | `mm/huge_memory.c:1961` | `__pmd_trans_huge_lock` | 未知 | 0 | 部分 |
| 63 | 资源状态失配 | P1 | `mm/huge_memory.c:2094` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 64 | 资源状态失配 | P1 | `mm/huge_memory.c:2176` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 65 | 资源状态失配 | P1 | `mm/huge_memory.c:2180` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 66 | 资源状态失配 | P1 | `mm/huge_memory.c:2181` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 67 | 资源状态失配 | P1 | `mm/huge_memory.c:2182` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 68 | 资源状态失配 | P1 | `mm/huge_memory.c:2183` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 69 | 资源状态失配 | P1 | `mm/huge_memory.c:2300` | `__split_huge_pmd` | 未知 | 0 | 部分 |
| 70 | 资源状态失配 | P1 | `mm/huge_memory.c:3235` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 71 | 资源状态失配 | P1 | `mm/huge_memory.c:3237` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 72 | 资源状态失配 | P1 | `mm/huge_memory.c:3243` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 73 | 资源状态失配 | P1 | `mm/huge_memory.c:3245` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 74 | 资源状态失配 | P1 | `mm/huge_memory.c:3248` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 75 | 资源状态失配 | P1 | `mm/khugepaged.c:511` | `release_pte_pages` | 未找到保护 | 4 | 有 |
| 76 | 资源状态失配 | P1 | `mm/khugepaged.c:685` | `__collapse_huge_page_copy` | 未找到保护 | 4 | 有 |
| 77 | 资源状态失配 | P1 | `mm/khugepaged.c:688` | `__collapse_huge_page_copy` | 未找到保护 | 4 | 有 |
| 78 | 资源状态失配 | P1 | `mm/khugepaged.c:1175` | `hpage_collapse_scan_pmd` | 未找到保护 | 4 | 有 |
| 79 | 资源状态失配 | P1 | `mm/khugepaged.c:1187` | `hpage_collapse_scan_pmd` | 未找到保护 | 1 | 部分 |
| 80 | 资源状态失配 | P1 | `mm/khugepaged.c:1200` | `hpage_collapse_scan_pmd` | 未知 | 2 | 有 |
| 81 | 资源状态失配 | P1 | `mm/khugepaged.c:1266` | `hpage_collapse_scan_pmd` | 未知 | 2 | 有 |
| 82 | 资源状态失配 | P1 | `mm/ksm.c:431` | `break_ksm_pmd_entry` | 未知 | 0 | 部分 |
| 83 | 资源状态失配 | P1 | `mm/ksm.c:1071` | `write_protect_page` | 未找到保护 | 1 | 有 |
| 84 | 资源状态失配 | P1 | `mm/ksm.c:1071` | `write_protect_page` | 未找到保护 | 0 | 有 |
| 85 | 资源状态失配 | P1 | `mm/ksm.c:1107` | `write_protect_page` | 未找到保护 | 0 | 有 |
| 86 | 资源状态失配 | P1 | `mm/ksm.c:1199` | `replace_page` | 未知 | 1 | 有 |
| 87 | 资源状态失配 | P1 | `mm/memory.c:568` | `vm_normal_page` | 未知 | 4 | 有 |
| 88 | 资源状态失配 | P1 | `mm/memory.c:571` | `vm_normal_page` | 未知 | 1 | 有 |
| 89 | 资源状态失配 | P1 | `mm/memory.c:579` | `vm_normal_page` | 未知 | 1 | 有 |
| 90 | 资源状态失配 | P1 | `mm/memory.c:632` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 91 | 资源状态失配 | P1 | `mm/memory.c:654` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 92 | 资源状态失配 | P1 | `mm/memory.c:1107` | `copy_pmd_range` | 未找到保护 | 0 | 部分 |
| 93 | 资源状态失配 | P1 | `mm/memory.c:1498` | `zap_pmd_range` | 未找到保护 | 0 | 部分 |
| 94 | 资源状态失配 | P1 | `mm/memory.c:2117` | `insert_pfn` | 未知 | 4 | 有 |
| 95 | 资源状态失配 | P1 | `mm/memory.c:2118` | `insert_pfn` | 未知 | 4 | 有 |
| 96 | 资源状态失配 | P1 | `mm/memory.c:2633` | `apply_to_pmd_range` | 未找到保护 | 0 | 部分 |
| 97 | 资源状态失配 | P1 | `mm/memory.c:5401` | `follow_pfn` | 未找到保护 | 4 | 有 |
| 98 | 资源状态失配 | P1 | `mm/memory.c:5423` | `follow_phys` | 未找到保护 | 1 | 有 |
| 99 | 资源状态失配 | P1 | `mm/memory.c:5427` | `follow_phys` | 未找到保护 | 2 | 有 |
| 100 | 资源状态失配 | P1 | `mm/memory.c:5469` | `generic_access_phys` | 未找到保护 | 2 | 有 |
| 101 | 资源状态失配 | P1 | `mm/memory.c:5471` | `generic_access_phys` | 未找到保护 | 1 | 有 |
| 102 | 资源状态失配 | P1 | `mm/migrate_device.c:204` | `migrate_vma_collect_pmd` | 未知 | 2 | 有 |
| 103 | 资源状态失配 | P1 | `mm/migrate_device.c:223` | `migrate_vma_collect_pmd` | 未找到保护 | 0 | 有 |
| 104 | 资源状态失配 | P1 | `mm/migrate_device.c:599` | `migrate_vma_insert_page` | 未找到保护 | 0 | 部分 |
| 105 | 资源状态失配 | P1 | `mm/migrate_device.c:680` | `migrate_vma_insert_page` | 未知 | 2 | 有 |
| 106 | 资源状态失配 | P1 | `mm/mprotect.c:55` | `can_change_pte_writable` | 未知 | 0 | 有 |
| 107 | 资源状态失配 | P1 | `mm/mprotect.c:80` | `can_change_pte_writable` | 未知 | 1 | 有 |
| 108 | 资源状态失配 | P1 | `mm/mprotect.c:385` | `change_pmd_range` | 未找到保护 | 0 | 部分 |
| 109 | 资源状态失配 | P1 | `mm/mprotect.c:397` | `change_pmd_range` | 未找到保护 | 0 | 部分 |
| 110 | 资源状态失配 | P1 | `mm/mprotect.c:532` | `prot_none_pte_entry` | 未知 | 4 | 有 |
| 111 | 资源状态失配 | P1 | `mm/mprotect.c:540` | `prot_none_hugetlb_entry` | 未知 | 4 | 有 |
| 112 | 资源状态失配 | P1 | `mm/mremap.c:541` | `move_page_tables` | 未找到保护 | 0 | 部分 |
| 113 | 资源状态失配 | P1 | `mm/page_table_check.c:154` | `__page_table_check_pte_clear` | 未知 | 3 | 有 |
| 114 | 资源状态失配 | P1 | `mm/page_table_check.c:167` | `__page_table_check_pmd_clear` | 未知 | 0 | 部分 |
| 115 | 资源状态失配 | P1 | `mm/page_table_check.c:194` | `__page_table_check_pte_set` | 未知 | 3 | 有 |
| 116 | 资源状态失配 | P1 | `mm/page_table_check.c:196` | `__page_table_check_pte_set` | 未知 | 0 | 有 |
| 117 | 资源状态失配 | P1 | `mm/page_table_check.c:209` | `__page_table_check_pmd_set` | 未知 | 0 | 部分 |
| 118 | 资源状态失配 | P1 | `mm/page_table_check.c:211` | `__page_table_check_pmd_set` | 未知 | 0 | 部分 |
| 119 | 资源状态失配 | P1 | `mm/page_table_check.c:238` | `__page_table_check_pte_clear_range` | 未找到保护 | 0 | 部分 |
| 120 | 资源状态失配 | P1 | `mm/pagewalk.c:139` | `walk_pmd_range` | 未知 | 0 | 部分 |
| 121 | 资源状态失配 | P1 | `mm/rmap.c:826` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 122 | 资源状态失配 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | 未找到保护 | 2 | 有 |
| 123 | 资源状态失配 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | 未找到保护 | 1 | 有 |
| 124 | 资源状态失配 | P1 | `mm/rmap.c:969` | `page_vma_mkclean_one` | 未找到保护 | 4 | 有 |
| 125 | 资源状态失配 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 126 | 资源状态失配 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 127 | 资源状态失配 | P1 | `mm/rmap.c:1523` | `try_to_unmap_one` | 未找到保护 | 2 | 有 |
| 128 | 资源状态失配 | P1 | `mm/rmap.c:1585` | `try_to_unmap_one` | 未找到保护 | 4 | 有 |
| 129 | 资源状态失配 | P1 | `mm/rmap.c:1598` | `try_to_unmap_one` | 未找到保护 | 1 | 有 |
| 130 | 资源状态失配 | P1 | `mm/rmap.c:1612` | `try_to_unmap_one` | 未找到保护 | 1 | 有 |
| 131 | 资源状态失配 | P1 | `mm/rmap.c:1886` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 132 | 资源状态失配 | P1 | `mm/rmap.c:1917` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 133 | 资源状态失配 | P1 | `mm/rmap.c:1977` | `try_to_migrate_one` | 未找到保护 | 4 | 有 |
| 134 | 资源状态失配 | P1 | `mm/rmap.c:1983` | `try_to_migrate_one` | 未找到保护 | 1 | 有 |
| 135 | 资源状态失配 | P1 | `mm/vmscan.c:3848` | `get_pte_pfn` | 未找到保护 | 4 | 有 |
| 136 | 资源状态失配 | P1 | `mm/vmscan.c:3867` | `get_pmd_pfn` | 未找到保护 | 0 | 部分 |
| 137 | 资源状态失配 | P1 | `mm/vmscan.c:3929` | `walk_pte_range` | 未找到保护 | 0 | 部分 |
| 138 | 资源状态失配 | XV | `fs/proc/task_mmu.c:547` | `smaps_pte_entry` | 已证明满足 | 0 | 部分 |
| 139 | 资源状态失配 | XV | `fs/proc/task_mmu.c:592` | `smaps_pmd_entry` | 已证明满足 | 0 | 部分 |
| 140 | 资源状态失配 | XV | `fs/proc/task_mmu.c:742` | `smaps_hugetlb_range` | 已证明满足 | 0 | 部分 |
| 142 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1434` | `pte_to_pagemap_entry` | 已证明满足 | 0 | 部分 |
| 143 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1500` | `pagemap_pmd_range` | 已证明满足 | 0 | 部分 |
| 145 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1600` | `pagemap_hugetlb_range` | 未知 | 0 | 部分 |
| 146 | 资源状态失配 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 147 | 资源状态失配 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 148 | 资源状态失配 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 149 | 资源状态失配 | XV | `include/linux/swapops.h:77` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 150 | 资源状态失配 | XV | `include/linux/swapops.h:504` | `pmd_to_swp_entry` | 未知 | 0 | 部分 |
| 151 | 资源状态失配 | XV | `include/linux/swapops.h:505` | `pmd_to_swp_entry` | 未找到保护 | 0 | 部分 |
| 152 | 资源状态失配 | XV | `mm/damon/ops-common.c:46` | `damon_ptep_mkold` | 未找到保护 | 2 | 有 |
| 153 | 资源状态失配 | XV | `mm/damon/ops-common.c:72` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 154 | 资源状态失配 | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | 未找到保护 | 0 | 部分 |
| 155 | 资源状态失配 | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | 未知 | 0 | 部分 |
| 156 | 资源状态失配 | XV | `mm/huge_memory.c:855` | `insert_pfn_pmd` | 未知 | 0 | 部分 |
| 157 | 资源状态失配 | XV | `mm/huge_memory.c:1024` | `touch_pmd` | 未知 | 0 | 部分 |
| 158 | 资源状态失配 | XV | `mm/huge_memory.c:1104` | `copy_huge_pmd` | 已证明满足 | 0 | 部分 |
| 159 | 资源状态失配 | XV | `mm/huge_memory.c:1111` | `copy_huge_pmd` | 未找到保护 | 0 | 部分 |
| 160 | 资源状态失配 | XV | `mm/huge_memory.c:1164` | `copy_huge_pmd` | 已证明满足 | 0 | 部分 |
| 161 | 资源状态失配 | XV | `mm/huge_memory.c:1720` | `zap_huge_pmd` | 未找到保护 | 0 | 部分 |
| 162 | 资源状态失配 | XV | `mm/huge_memory.c:1846` | `change_huge_pmd` | 已证明满足 | 0 | 部分 |
| 164 | 资源状态失配 | XV | `mm/huge_memory.c:2165` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 165 | 资源状态失配 | XV | `mm/huge_memory.c:2172` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 166 | 资源状态失配 | XV | `mm/huge_memory.c:3270` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 167 | 资源状态失配 | XV | `mm/huge_memory.c:3273` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 168 | 资源状态失配 | XV | `mm/hugetlb.c:4928` | `is_hugetlb_entry_migration` | 未知 | 0 | 部分 |
| 169 | 资源状态失配 | XV | `mm/hugetlb.c:4941` | `is_hugetlb_entry_hwpoisoned` | 未知 | 0 | 部分 |
| 170 | 资源状态失配 | XV | `mm/hugetlb.c:5296` | `__unmap_hugepage_range` | 未找到保护 | 0 | 部分 |
| 171 | 资源状态失配 | XV | `mm/hugetlb.c:6696` | `hugetlb_change_protection` | 未找到保护 | 0 | 部分 |
| 172 | 资源状态失配 | XV | `mm/ksm.c:1109` | `write_protect_page` | 未找到保护 | 1 | 有 |
| 173 | 资源状态失配 | XV | `mm/madvise.c:216` | `swapin_walk_pmd_entry` | 已证明满足 | 0 | 部分 |
| 174 | 资源状态失配 | XV | `mm/memcontrol.c:5627` | `mc_handle_swap_pte` | 已证明满足 | 0 | 部分 |
| 175 | 资源状态失配 | XV | `mm/memcontrol.c:5848` | `get_mctgt_type` | 未知 | 0 | 有 |
| 176 | 资源状态失配 | XV | `mm/memory.c:678` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 177 | 资源状态失配 | XV | `mm/memory.c:681` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 178 | 资源状态失配 | XV | `mm/memory.c:2121` | `insert_pfn` | 未知 | 5 | 有 |
| 179 | 资源状态失配 | XV | `mm/migrate.c:212` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 180 | 资源状态失配 | XV | `mm/migrate.c:218` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 181 | 资源状态失配 | XV | `mm/migrate.c:239` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 182 | 资源状态失配 | XV | `mm/migrate.c:313` | `__migration_entry_wait` | 已证明满足 | 0 | 部分 |
| 183 | 资源状态失配 | XV | `mm/migrate.c:342` | `__migration_entry_wait_huge` | 未找到保护 | 0 | 部分 |
| 184 | 资源状态失配 | XV | `mm/migrate.c:361` | `pmd_migration_entry_wait` | 未知 | 0 | 部分 |
| 185 | 资源状态失配 | XV | `mm/mincore.c:126` | `mincore_pte_range` | 未找到保护 | 0 | 有 |
| 186 | 资源状态失配 | XV | `mm/mincore.c:132` | `mincore_pte_range` | 未知 | 0 | 部分 |
| 187 | 资源状态失配 | XV | `mm/mprotect.c:210` | `change_pte_range` | 已证明满足 | 0 | 部分 |
| 190 | 资源状态失配 | XV | `mm/page_vma_mapped.c:43` | `map_pte` | 已证明满足 | 0 | 部分 |
| 191 | 资源状态失配 | XV | `mm/page_vma_mapped.c:83` | `check_pte` | 已证明满足 | 0 | 部分 |
| 192 | 资源状态失配 | XV | `mm/page_vma_mapped.c:94` | `check_pte` | 已证明满足 | 0 | 部分 |
| 193 | 资源状态失配 | XV | `mm/page_vma_mapped.c:222` | `page_vma_mapped_walk` | 未知 | 0 | 部分 |
| 194 | 资源状态失配 | XV | `mm/rmap.c:832` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 195 | 资源状态失配 | XV | `mm/rmap.c:846` | `folio_referenced_one` | 未找到保护 | 0 | 部分 |
| 196 | 资源状态失配 | XV | `mm/rmap.c:971` | `page_vma_mkclean_one` | 未找到保护 | 3 | 有 |
| 197 | 资源状态失配 | XV | `mm/rmap.c:986` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 198 | 资源状态失配 | XV | `mm/rmap.c:2002` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 199 | 资源状态失配 | XV | `mm/rmap.c:2015` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 200 | 资源状态失配 | XV | `mm/swap_state.c:810` | `swap_vma_readahead` | 已证明满足 | 0 | 部分 |
| 201 | 资源状态失配 | XV | `mm/swapfile.c:1752` | `pte_same_as_swp` | 未找到保护 | 0 | 有 |
| 202 | 资源状态失配 | XV | `mm/swapfile.c:1814` | `unuse_pte` | 未知 | 0 | 有 |
| 203 | 资源状态失配 | XV | `mm/swapfile.c:1823` | `unuse_pte` | 未知 | 0 | 部分 |
| 204 | 资源状态失配 | XV | `mm/swapfile.c:1858` | `unuse_pte_range` | 已证明满足 | 0 | 部分 |
| 205 | 资源状态失配 | XV | `mm/userfaultfd.c:114` | `mfill_atomic_install_pte` | 未找到保护 | 0 | 有 |
| 206 | 资源状态失配 | XV | `mm/vmscan.c:3959` | `walk_pte_range` | 未找到保护 | 1 | 有 |
| 207 | 资源状态失配 | XV | `mm/vmscan.c:4032` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 208 | 资源状态失配 | XV | `mm/vmscan.c:4040` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 209 | 资源状态失配 | XV | `mm/vmscan.c:4685` | `lru_gen_look_around` | 未找到保护 | 1 | 有 |
| 210 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | 未知 |  | 有 |
| 211 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | 未知 |  | 有 |
| 212 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | 未知 |  | 有 |
| 213 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | 未知 |  | 有 |
| 214 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:509` | `pmd_mkdevmap` | 未知 |  | 有 |
| 215 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite` | 未知 |  | 有 |
| 216 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | 未知 |  | 有 |
| 217 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 218 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | 未知 |  | 有 |
| 219 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | 未知 |  | 有 |
| 220 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:358` | `pte_mkyoung` | 未知 |  | 有 |
| 221 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:571` | `pmd_mkinvalid` | 未知 |  | 有 |
| 222 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:571` | `pmd_mkinvalid` | 未知 |  | 有 |
| 223 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:325` | `pte_mkclean` | 未知 |  | 有 |
| 224 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:335` | `pte_wrprotect` | 未知 |  | 有 |
| 225 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:355` | `pte_mkwrite` | 未知 |  | 有 |
| 226 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:426` | `pmd_mkclean` | 未知 |  | 有 |
| 227 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:431` | `pmd_wrprotect` | 未知 |  | 有 |
| 228 | 资源状态失配 | TLB | `arch/riscv:0` | `flush_cache_vmap` | 未知 |  | 部分 |
| 229 | 资源状态失配 | TLB | `mm/highmem.c:693` | `__kmap_local_sched_in` | 未知 |  | 部分 |
| 230 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:260` | `vmemmap_remap_pte` | 未知 |  | 部分 |
| 231 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:302` | `vmemmap_restore_pte` | 未知 |  | 部分 |
| 232 | 资源状态失配 | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | 未知 |  | 部分 |
| 233 | 资源状态失配 | WK | `arch/arm/mm/init.c:474` | `free_initmem` | 未知 |  | 部分 |
| 234 | 资源状态失配 | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | 未知 |  | 部分 |
| 235 | 资源状态失配 | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | 未知 |  | 部分 |
| 236 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:137` | `pmdp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 237 | 资源状态失配 | CTX | `fs/aio.c:1142` | `flush_dcache_page` | 未知 |  | 有 |
| 238 | 资源状态失配 | CTX | `include/linux/mm.h:3336` | `__kernel_map_pages` | 未知 |  | 有 |
| 239 | 资源状态失配 | CTX | `mm/highmem.c:693` | `set_pte_at` | 未知 |  | 有 |
| 240 | 类型或位宽失配 | WT | `fs/buffer.c:996` | `grow_buffers` | 未知 |  | 有 |
| 241 | 类型或位宽失配 | WT | `fs/ext4/inode.c:2806` | `ext4_do_writepages` | 未知 |  | 有 |
| 242 | 类型或位宽失配 | WT | `fs/ext4/inode.c:2807` | `ext4_do_writepages` | 未知 |  | 有 |
| 243 | 类型或位宽失配 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | 未知 |  | 部分 |
| 244 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1557` | `journal_reset` | 未知 |  | 有 |
| 245 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1558` | `journal_reset` | 未知 |  | 有 |
| 246 | 类型或位宽失配 | WT | `fs/nfs/direct.c:352` | `nfs_direct_read_schedule_iovec` | 未知 |  | 有 |
| 247 | 类型或位宽失配 | WT | `fs/nfs/direct.c:819` | `nfs_direct_write_schedule_iovec` | 未知 |  | 有 |
| 248 | 类型或位宽失配 | WT | `fs/proc/vmcore.c:596` | `mmap_vmcore` | 未知 |  | 部分 |
| 249 | 类型或位宽失配 | WT | `include/linux/filter.h:597` | `__bpf_prog_run` | 未知 |  | 有 |
| 250 | 类型或位宽失配 | WT | `include/linux/of.h:246` | `of_read_ulong` | 未知 |  | 有 |
| 251 | 类型或位宽失配 | WT | `kernel/bpf/trampoline.c:902` | `update_prog_stats` | 未知 |  | 部分 |
| 252 | 类型或位宽失配 | WT | `kernel/events/ring_buffer.c:224` | `__perf_output_begin` | 未知 |  | 有 |
| 253 | 类型或位宽失配 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | 未知 |  | 有 |
| 254 | 类型或位宽失配 | WT | `kernel/events/uprobes.c:964` | `build_map_info` | 未知 |  | 有 |
| 255 | 类型或位宽失配 | WT | `kernel/power/user.c:154` | `snapshot_read` | 未知 |  | 部分 |
| 256 | 类型或位宽失配 | WT | `kernel/rcu/tree.c:2220` | `rcu_do_batch` | 可能不满足 |  | 有 |
| 257 | 类型或位宽失配 | WT | `kernel/resource.c:461` | `walk_system_ram_range` | 未知 |  | 有 |
| 258 | 类型或位宽失配 | WT | `kernel/watchdog.c:228` | `get_timestamp` | 未知 |  | 部分 |
| 259 | 类型或位宽失配 | WT | `mm/filemap.c:2934` | `mapping_seek_hole_data` | 未知 |  | 有 |
| 260 | 类型或位宽失配 | WT | `mm/page-writeback.c:768` | `bdi_set_min_bytes` | 未知 |  | 有 |
| 261 | 类型或位宽失配 | WT | `mm/page-writeback.c:787` | `bdi_set_max_bytes` | 未知 |  | 有 |
| 262 | 类型或位宽失配 | WT | `mm/shmem.c:2762` | `shmem_fallocate` | 未知 |  | 有 |
| 263 | 类型或位宽失配 | WT | `mm/swapfile.c:2883` | `read_swap_header` | 未知 |  | 有 |
| 264 | 资源状态失配 | WK | `arch/mips/mm/init.c:510` | `free_initmem` | 未知 |  | 部分 |
| 265 | 资源状态失配 | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | 未知 |  | 部分 |
| 266 | 资源状态失配 | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | 未知 |  | 有 |
| 267 | 资源状态失配 | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | 未知 |  | 有 |
| 268 | 资源状态失配 | CTX | `mm/memory.c:4240` | `pte_alloc_one` | 未知 |  | 有 |
| 269 | 资源状态失配 | CTX | `mm/memory.c:4240` | `pte_alloc_one` | 未知 |  | 有 |
| 270 | 资源状态失配 | CTX | `mm/memory.c:4240` | `pte_alloc_one` | 未知 |  | 有 |

优先清单（未找到保护且 n_need > 0，35 行）：39, 42, 47, 48, 49, 52, 75, 76, 77, 78, 79, 83, 97, 98, 99, 100, 101, 121, 122, 123, 124, 127, 128, 129, 130, 132, 133, 134, 135, 152, 172, 194, 196, 206, 209
