# 主表（6617da8fb565，289 行，anyverec3 任意版本）

| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |
|---|---|---|---|---|---|---|---|
| 1 | 类型或位宽失配 | WT | `fs/libfs.c:37` | `simple_getattr` | 未知 |  | 有 |
| 2 | 类型或位宽失配 | WT | `fs/proc/meminfo.c:28` | `show_val_kb` | 未知 |  | 有 |
| 3 | 类型或位宽失配 | WT | `mm/zsmalloc.c:426` | `zs_zpool_total_size` | 未知 |  | 有 |
| 4 | 资源状态失配 | ORD | `mm/filemap.c:2984` | `do_sync_mmap_readahead` | 未知 |  | 有 |
| 5 | 资源状态失配 | ORD | `mm/huge_memory.c:654` | `__do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 6 | 资源状态失配 | ORD | `mm/huge_memory.c:780` | `do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 7 | 资源状态失配 | ORD | `mm/huge_memory.c:1638` | `zap_huge_pmd` | 未知 |  | 有 |
| 8 | 资源状态失配 | ORD | `mm/huge_memory.c:2038` | `__split_huge_pmd_locked` | 未知 |  | 有 |
| 9 | 资源状态失配 | ORD | `mm/khugepaged.c:538` | `__collapse_huge_page_isolate` | 未知 |  | 有 |
| 10 | 资源状态失配 | ORD | `mm/khugepaged.c:678` | `__collapse_huge_page_copy` | 未知 |  | 有 |
| 11 | 资源状态失配 | ORD | `mm/khugepaged.c:1411` | `collapse_pte_mapped_thp` | 未知 |  | 有 |
| 12 | 资源状态失配 | ORD | `mm/khugepaged.c:1697` | `collapse_file` | 未知 |  | 有 |
| 13 | 资源状态失配 | ORD | `mm/khugepaged.c:2064` | `hpage_collapse_scan_file` | 未知 |  | 有 |
| 14 | 资源状态失配 | ORD | `mm/khugepaged.c:2182` | `khugepaged_scan_mm_slot` | 未知 |  | 有 |
| 15 | 资源状态失配 | ORD | `mm/memfd.c:32` | `memfd_tag_pins` | 未知 |  | 有 |
| 16 | 资源状态失配 | ORD | `mm/memfd.c:75` | `memfd_wait_for_pins` | 未知 |  | 有 |
| 17 | 资源状态失配 | ORD | `mm/memory.c:4247` | `do_set_pmd` | 未知 |  | 有 |
| 18 | 资源状态失配 | ORD | `mm/mprotect.c:352` | `change_pmd_range` | 未知 |  | 有 |
| 19 | 资源状态失配 | ORD | `mm/shmem.c:467` | `shmem_is_huge` | 未知 |  | 有 |
| 20 | 资源状态失配 | ORD | `mm/shmem.c:1535` | `shmem_alloc_hugefolio` | 未知 |  | 有 |
| 21 | 资源状态失配 | ORD | `mm/shmem.c:1569` | `shmem_alloc_and_acct_folio` | 未知 |  | 有 |
| 22 | 资源状态失配 | ORD | `mm/shmem.c:2551` | `shmem_write_end` | 未知 |  | 有 |
| 23 | 资源状态失配 | ORD | `mm/swapfile.c:357` | `lock_cluster` | 未知 |  | 有 |
| 24 | 资源状态失配 | ORD | `mm/swapfile.c:459` | `swap_cluster_schedule_discard` | 未知 |  | 有 |
| 25 | 资源状态失配 | ORD | `mm/swapfile.c:487` | `swap_do_scheduled_discard` | 未知 |  | 有 |
| 26 | 资源状态失配 | ORD | `mm/swapfile.c:562` | `inc_cluster_info_page` | 未知 |  | 有 |
| 27 | 资源状态失配 | ORD | `mm/swapfile.c:582` | `dec_cluster_info_page` | 未知 |  | 有 |
| 28 | 资源状态失配 | ORD | `mm/swapfile.c:603` | `scan_swap_map_ssd_cluster_conflict` | 未知 |  | 有 |
| 29 | 资源状态失配 | ORD | `mm/swapfile.c:626` | `scan_swap_map_try_ssd_cluster` | 未知 |  | 有 |
| 30 | 资源状态失配 | ORD | `mm/swapfile.c:802` | `scan_swap_map_slots` | 未知 |  | 有 |
| 31 | 资源状态失配 | ORD | `mm/swapfile.c:1003` | `swap_alloc_cluster` | 未知 |  | 有 |
| 32 | 资源状态失配 | ORD | `mm/swapfile.c:1035` | `swap_free_cluster` | 未知 |  | 有 |
| 33 | 资源状态失配 | ORD | `mm/swapfile.c:1048` | `get_swap_pages` | 未知 |  | 有 |
| 34 | 资源状态失配 | ORD | `mm/swapfile.c:1336` | `put_swap_folio` | 未知 |  | 有 |
| 35 | 资源状态失配 | ORD | `mm/swapfile.c:1531` | `swap_page_trans_huge_swapped` | 未知 |  | 有 |
| 36 | 资源状态失配 | ORD | `mm/swapfile.c:2901` | `setup_swap_map_and_extents` | 未知 |  | 有 |
| 37 | 资源状态失配 | P1 | `drivers/vfio/vfio_iommu_type1.c:532` | `follow_fault_pfn` | 未找到保护 | 0 | 部分 |
| 38 | 资源状态失配 | P1 | `drivers/vfio/vfio_iommu_type1.c:535` | `follow_fault_pfn` | 未找到保护 | 1 | 部分 |
| 39 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:603` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 40 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:603` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 41 | 资源状态失配 | P1 | `fs/userfaultfd.c:343` | `userfaultfd_must_wait` | 未找到保护 | 2 | 有 |
| 42 | 资源状态失配 | P1 | `include/linux/huge_mm.h:238` | `pmd_trans_huge_lock` | 未知 | 0 | 部分 |
| 43 | 资源状态失配 | P1 | `include/linux/pgtable.h:1441` | `pmd_devmap_trans_unstable` | 未知 | 0 | 部分 |
| 44 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:132` | `userfaultfd_pte_wp` | 未知 | 1 | 部分 |
| 45 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:138` | `userfaultfd_huge_pmd_wp` | 未找到保护 | 0 | 部分 |
| 46 | 资源状态失配 | P1 | `kernel/events/uprobes.c:196` | `__replace_page` | 未找到保护 | 2 | 有 |
| 47 | 资源状态失配 | P1 | `mm/damon/ops-common.c:39` | `damon_ptep_mkold` | 未找到保护 | 4 | 有 |
| 48 | 资源状态失配 | P1 | `mm/damon/ops-common.c:44` | `damon_ptep_mkold` | 未找到保护 | 2 | 有 |
| 49 | 资源状态失配 | P1 | `mm/damon/ops-common.c:65` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 50 | 资源状态失配 | P1 | `mm/damon/ops-common.c:70` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 51 | 资源状态失配 | P1 | `mm/damon/paddr.c:100` | `__damon_pa_young` | 未找到保护 | 2 | 有 |
| 52 | 资源状态失配 | P1 | `mm/damon/paddr.c:105` | `__damon_pa_young` | 未找到保护 | 0 | 部分 |
| 53 | 资源状态失配 | P1 | `mm/gup.c:959` | `get_gate_page` | 未知 | 4 | 有 |
| 54 | 资源状态失配 | P1 | `mm/gup.c:2558` | `__gup_device_huge_pmd` | 已证明满足 | 0 | 部分 |
| 55 | 资源状态失配 | P1 | `mm/hmm.c:181` | `pmd_to_hmm_pfn_flags` | 未知 | 0 | 部分 |
| 56 | 资源状态失配 | P1 | `mm/hmm.c:204` | `hmm_vma_handle_pmd` | 未找到保护 | 0 | 部分 |
| 57 | 资源状态失配 | P1 | `mm/hmm.c:500` | `hmm_vma_walk_hugetlb_entry` | 未知 | 2 | 有 |
| 58 | 资源状态失配 | P1 | `mm/huge_memory.c:851` | `insert_pfn_pmd` | 未知 | 0 | 部分 |
| 59 | 资源状态失配 | P1 | `mm/huge_memory.c:1035` | `follow_devmap_pmd` | 未知 | 0 | 部分 |
| 60 | 资源状态失配 | P1 | `mm/huge_memory.c:1046` | `follow_devmap_pmd` | 未知 | 0 | 部分 |
| 61 | 资源状态失配 | P1 | `mm/huge_memory.c:1801` | `change_huge_pmd` | 未找到保护 | 0 | 部分 |
| 62 | 资源状态失配 | P1 | `mm/huge_memory.c:1919` | `__pmd_trans_huge_lock` | 未知 | 0 | 部分 |
| 63 | 资源状态失配 | P1 | `mm/huge_memory.c:2052` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 64 | 资源状态失配 | P1 | `mm/huge_memory.c:2134` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 65 | 资源状态失配 | P1 | `mm/huge_memory.c:2138` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 66 | 资源状态失配 | P1 | `mm/huge_memory.c:2139` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 67 | 资源状态失配 | P1 | `mm/huge_memory.c:2140` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 68 | 资源状态失配 | P1 | `mm/huge_memory.c:2141` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 69 | 资源状态失配 | P1 | `mm/huge_memory.c:2286` | `__split_huge_pmd` | 未知 | 0 | 部分 |
| 70 | 资源状态失配 | P1 | `mm/huge_memory.c:3216` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 71 | 资源状态失配 | P1 | `mm/huge_memory.c:3218` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 72 | 资源状态失配 | P1 | `mm/huge_memory.c:3224` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 73 | 资源状态失配 | P1 | `mm/huge_memory.c:3226` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 74 | 资源状态失配 | P1 | `mm/huge_memory.c:3229` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 75 | 资源状态失配 | P1 | `mm/khugepaged.c:511` | `release_pte_pages` | 未找到保护 | 4 | 有 |
| 76 | 资源状态失配 | P1 | `mm/khugepaged.c:685` | `__collapse_huge_page_copy` | 未找到保护 | 4 | 有 |
| 77 | 资源状态失配 | P1 | `mm/khugepaged.c:688` | `__collapse_huge_page_copy` | 未找到保护 | 4 | 有 |
| 78 | 资源状态失配 | P1 | `mm/khugepaged.c:1166` | `hpage_collapse_scan_pmd` | 未找到保护 | 4 | 有 |
| 79 | 资源状态失配 | P1 | `mm/khugepaged.c:1178` | `hpage_collapse_scan_pmd` | 未找到保护 | 1 | 部分 |
| 80 | 资源状态失配 | P1 | `mm/khugepaged.c:1191` | `hpage_collapse_scan_pmd` | 未知 | 2 | 有 |
| 81 | 资源状态失配 | P1 | `mm/khugepaged.c:1264` | `hpage_collapse_scan_pmd` | 未知 | 2 | 有 |
| 82 | 资源状态失配 | P1 | `mm/ksm.c:1043` | `write_protect_page` | 未找到保护 | 1 | 部分 |
| 83 | 资源状态失配 | P1 | `mm/ksm.c:1043` | `write_protect_page` | 未找到保护 | 0 | 部分 |
| 84 | 资源状态失配 | P1 | `mm/ksm.c:1080` | `write_protect_page` | 未找到保护 | 0 | 部分 |
| 85 | 资源状态失配 | P1 | `mm/ksm.c:1172` | `replace_page` | 未知 | 1 | 有 |
| 86 | 资源状态失配 | P1 | `mm/memory.c:615` | `vm_normal_page` | 未知 | 4 | 有 |
| 87 | 资源状态失配 | P1 | `mm/memory.c:618` | `vm_normal_page` | 未知 | 1 | 有 |
| 88 | 资源状态失配 | P1 | `mm/memory.c:626` | `vm_normal_page` | 未知 | 1 | 部分 |
| 89 | 资源状态失配 | P1 | `mm/memory.c:679` | `vm_normal_page_pmd` | 未找到保护 | 0 | 部分 |
| 90 | 资源状态失配 | P1 | `mm/memory.c:701` | `vm_normal_page_pmd` | 未找到保护 | 0 | 部分 |
| 91 | 资源状态失配 | P1 | `mm/memory.c:1158` | `copy_pmd_range` | 未找到保护 | 0 | 部分 |
| 92 | 资源状态失配 | P1 | `mm/memory.c:1541` | `zap_pmd_range` | 未找到保护 | 0 | 部分 |
| 93 | 资源状态失配 | P1 | `mm/memory.c:2160` | `insert_pfn` | 未知 | 4 | 有 |
| 94 | 资源状态失配 | P1 | `mm/memory.c:2161` | `insert_pfn` | 未知 | 4 | 有 |
| 95 | 资源状态失配 | P1 | `mm/memory.c:2676` | `apply_to_pmd_range` | 未找到保护 | 0 | 部分 |
| 96 | 资源状态失配 | P1 | `mm/memory.c:5396` | `follow_pfn` | 未找到保护 | 4 | 有 |
| 97 | 资源状态失配 | P1 | `mm/memory.c:5418` | `follow_phys` | 未找到保护 | 1 | 有 |
| 98 | 资源状态失配 | P1 | `mm/memory.c:5422` | `follow_phys` | 未找到保护 | 2 | 有 |
| 99 | 资源状态失配 | P1 | `mm/memory.c:5464` | `generic_access_phys` | 未找到保护 | 2 | 有 |
| 100 | 资源状态失配 | P1 | `mm/memory.c:5466` | `generic_access_phys` | 未找到保护 | 1 | 有 |
| 101 | 资源状态失配 | P1 | `mm/migrate_device.c:204` | `migrate_vma_collect_pmd` | 未知 | 2 | 有 |
| 102 | 资源状态失配 | P1 | `mm/migrate_device.c:223` | `migrate_vma_collect_pmd` | 未找到保护 | 0 | 部分 |
| 103 | 资源状态失配 | P1 | `mm/migrate_device.c:599` | `migrate_vma_insert_page` | 未找到保护 | 0 | 部分 |
| 104 | 资源状态失配 | P1 | `mm/migrate_device.c:680` | `migrate_vma_insert_page` | 未知 | 2 | 有 |
| 105 | 资源状态失配 | P1 | `mm/mprotect.c:47` | `can_change_pte_writable` | 未找到保护 | 2 | 有 |
| 106 | 资源状态失配 | P1 | `mm/mprotect.c:49` | `can_change_pte_writable` | 未找到保护 | 1 | 有 |
| 107 | 资源状态失配 | P1 | `mm/mprotect.c:53` | `can_change_pte_writable` | 未知 | 0 | 部分 |
| 108 | 资源状态失配 | P1 | `mm/mprotect.c:376` | `change_pmd_range` | 未找到保护 | 0 | 部分 |
| 109 | 资源状态失配 | P1 | `mm/mprotect.c:388` | `change_pmd_range` | 未找到保护 | 0 | 部分 |
| 110 | 资源状态失配 | P1 | `mm/mprotect.c:523` | `prot_none_pte_entry` | 未知 | 4 | 有 |
| 111 | 资源状态失配 | P1 | `mm/mprotect.c:531` | `prot_none_hugetlb_entry` | 未知 | 4 | 有 |
| 112 | 资源状态失配 | P1 | `mm/mremap.c:541` | `move_page_tables` | 未找到保护 | 0 | 部分 |
| 113 | 资源状态失配 | P1 | `mm/page_table_check.c:153` | `__page_table_check_pte_clear` | 未知 | 3 | 有 |
| 114 | 资源状态失配 | P1 | `mm/page_table_check.c:166` | `__page_table_check_pmd_clear` | 未知 | 0 | 部分 |
| 115 | 资源状态失配 | P1 | `mm/page_table_check.c:193` | `__page_table_check_pte_set` | 未知 | 3 | 有 |
| 116 | 资源状态失配 | P1 | `mm/page_table_check.c:195` | `__page_table_check_pte_set` | 未知 | 0 | 部分 |
| 117 | 资源状态失配 | P1 | `mm/page_table_check.c:208` | `__page_table_check_pmd_set` | 未知 | 0 | 部分 |
| 118 | 资源状态失配 | P1 | `mm/page_table_check.c:210` | `__page_table_check_pmd_set` | 未知 | 0 | 部分 |
| 119 | 资源状态失配 | P1 | `mm/page_table_check.c:237` | `__page_table_check_pte_clear_range` | 未找到保护 | 0 | 部分 |
| 120 | 资源状态失配 | P1 | `mm/pagewalk.c:139` | `walk_pmd_range` | 未知 | 0 | 部分 |
| 121 | 资源状态失配 | P1 | `mm/rmap.c:826` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 122 | 资源状态失配 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | 未找到保护 | 2 | 有 |
| 123 | 资源状态失配 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | 未找到保护 | 1 | 有 |
| 124 | 资源状态失配 | P1 | `mm/rmap.c:969` | `page_vma_mkclean_one` | 未找到保护 | 4 | 有 |
| 125 | 资源状态失配 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 126 | 资源状态失配 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 127 | 资源状态失配 | P1 | `mm/rmap.c:1531` | `try_to_unmap_one` | 未找到保护 | 2 | 有 |
| 128 | 资源状态失配 | P1 | `mm/rmap.c:1593` | `try_to_unmap_one` | 未找到保护 | 4 | 有 |
| 129 | 资源状态失配 | P1 | `mm/rmap.c:1606` | `try_to_unmap_one` | 未找到保护 | 1 | 有 |
| 130 | 资源状态失配 | P1 | `mm/rmap.c:1620` | `try_to_unmap_one` | 未找到保护 | 1 | 有 |
| 131 | 资源状态失配 | P1 | `mm/rmap.c:1894` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 132 | 资源状态失配 | P1 | `mm/rmap.c:1925` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 133 | 资源状态失配 | P1 | `mm/rmap.c:1985` | `try_to_migrate_one` | 未找到保护 | 4 | 有 |
| 134 | 资源状态失配 | P1 | `mm/rmap.c:1991` | `try_to_migrate_one` | 未找到保护 | 1 | 有 |
| 135 | 资源状态失配 | P1 | `mm/vmscan.c:3808` | `get_pte_pfn` | 未找到保护 | 4 | 有 |
| 136 | 资源状态失配 | P1 | `mm/vmscan.c:3827` | `get_pmd_pfn` | 未找到保护 | 0 | 部分 |
| 137 | 资源状态失配 | P1 | `mm/vmscan.c:3889` | `walk_pte_range` | 未找到保护 | 0 | 部分 |
| 138 | 资源状态失配 | XV | `fs/proc/task_mmu.c:540` | `smaps_pte_entry` | 已证明满足 | 0 | 部分 |
| 139 | 资源状态失配 | XV | `fs/proc/task_mmu.c:585` | `smaps_pmd_entry` | 已证明满足 | 0 | 部分 |
| 140 | 资源状态失配 | XV | `fs/proc/task_mmu.c:734` | `smaps_hugetlb_range` | 已证明满足 | 0 | 部分 |
| 142 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1428` | `pte_to_pagemap_entry` | 已证明满足 | 0 | 部分 |
| 143 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1494` | `pagemap_pmd_range` | 已证明满足 | 0 | 部分 |
| 145 | 资源状态失配 | XV | `fs/proc/task_mmu.c:1594` | `pagemap_hugetlb_range` | 未知 | 0 | 部分 |
| 146 | 资源状态失配 | XV | `include/linux/swapops.h:72` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 147 | 资源状态失配 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 148 | 资源状态失配 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 149 | 资源状态失配 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 150 | 资源状态失配 | XV | `include/linux/swapops.h:531` | `pmd_to_swp_entry` | 未知 | 0 | 部分 |
| 151 | 资源状态失配 | XV | `include/linux/swapops.h:532` | `pmd_to_swp_entry` | 未找到保护 | 0 | 部分 |
| 152 | 资源状态失配 | XV | `mm/damon/ops-common.c:46` | `damon_ptep_mkold` | 未找到保护 | 2 | 有 |
| 153 | 资源状态失配 | XV | `mm/damon/ops-common.c:72` | `damon_pmdp_mkold` | 未找到保护 | 0 | 部分 |
| 154 | 资源状态失配 | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | 未找到保护 | 0 | 部分 |
| 155 | 资源状态失配 | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | 未知 | 0 | 部分 |
| 156 | 资源状态失配 | XV | `mm/huge_memory.c:855` | `insert_pfn_pmd` | 未知 | 0 | 部分 |
| 157 | 资源状态失配 | XV | `mm/huge_memory.c:1024` | `touch_pmd` | 未知 | 0 | 部分 |
| 158 | 资源状态失配 | XV | `mm/huge_memory.c:1102` | `copy_huge_pmd` | 已证明满足 | 0 | 部分 |
| 159 | 资源状态失配 | XV | `mm/huge_memory.c:1109` | `copy_huge_pmd` | 未找到保护 | 0 | 部分 |
| 160 | 资源状态失配 | XV | `mm/huge_memory.c:1162` | `copy_huge_pmd` | 已证明满足 | 0 | 部分 |
| 161 | 资源状态失配 | XV | `mm/huge_memory.c:1676` | `zap_huge_pmd` | 未找到保护 | 0 | 部分 |
| 162 | 资源状态失配 | XV | `mm/huge_memory.c:1806` | `change_huge_pmd` | 已证明满足 | 0 | 部分 |
| 164 | 资源状态失配 | XV | `mm/huge_memory.c:2123` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 165 | 资源状态失配 | XV | `mm/huge_memory.c:2130` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 166 | 资源状态失配 | XV | `mm/huge_memory.c:3251` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 167 | 资源状态失配 | XV | `mm/huge_memory.c:3254` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 168 | 资源状态失配 | XV | `mm/hugetlb.c:4752` | `is_hugetlb_entry_migration` | 未知 | 0 | 部分 |
| 169 | 资源状态失配 | XV | `mm/hugetlb.c:4765` | `is_hugetlb_entry_hwpoisoned` | 未知 | 0 | 部分 |
| 170 | 资源状态失配 | XV | `mm/hugetlb.c:5127` | `__unmap_hugepage_range` | 未找到保护 | 0 | 部分 |
| 171 | 资源状态失配 | XV | `mm/hugetlb.c:6463` | `hugetlb_change_protection` | 未找到保护 | 0 | 部分 |
| 172 | 资源状态失配 | XV | `mm/madvise.c:219` | `swapin_walk_pmd_entry` | 已证明满足 | 0 | 部分 |
| 173 | 资源状态失配 | XV | `mm/memcontrol.c:5612` | `mc_handle_swap_pte` | 已证明满足 | 0 | 部分 |
| 174 | 资源状态失配 | XV | `mm/memcontrol.c:5821` | `get_mctgt_type` | 未知 | 0 | 有 |
| 175 | 资源状态失配 | XV | `mm/memory.c:725` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 176 | 资源状态失配 | XV | `mm/memory.c:728` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 177 | 资源状态失配 | XV | `mm/memory.c:2164` | `insert_pfn` | 未知 | 4 | 有 |
| 178 | 资源状态失配 | XV | `mm/migrate.c:203` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 179 | 资源状态失配 | XV | `mm/migrate.c:209` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 180 | 资源状态失配 | XV | `mm/migrate.c:230` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 181 | 资源状态失配 | XV | `mm/migrate.c:304` | `__migration_entry_wait` | 已证明满足 | 0 | 部分 |
| 182 | 资源状态失配 | XV | `mm/migrate.c:333` | `__migration_entry_wait_huge` | 未找到保护 | 0 | 部分 |
| 183 | 资源状态失配 | XV | `mm/migrate.c:352` | `pmd_migration_entry_wait` | 未知 | 0 | 部分 |
| 184 | 资源状态失配 | XV | `mm/mincore.c:126` | `mincore_pte_range` | 未找到保护 | 0 | 有 |
| 185 | 资源状态失配 | XV | `mm/mincore.c:132` | `mincore_pte_range` | 未知 | 0 | 部分 |
| 186 | 资源状态失配 | XV | `mm/mprotect.c:205` | `change_pte_range` | 已证明满足 | 0 | 部分 |
| 189 | 资源状态失配 | XV | `mm/page_vma_mapped.c:43` | `map_pte` | 已证明满足 | 0 | 部分 |
| 190 | 资源状态失配 | XV | `mm/page_vma_mapped.c:83` | `check_pte` | 已证明满足 | 0 | 部分 |
| 191 | 资源状态失配 | XV | `mm/page_vma_mapped.c:94` | `check_pte` | 已证明满足 | 0 | 部分 |
| 192 | 资源状态失配 | XV | `mm/page_vma_mapped.c:222` | `page_vma_mapped_walk` | 未知 | 0 | 部分 |
| 193 | 资源状态失配 | XV | `mm/rmap.c:832` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 194 | 资源状态失配 | XV | `mm/rmap.c:846` | `folio_referenced_one` | 未找到保护 | 0 | 部分 |
| 195 | 资源状态失配 | XV | `mm/rmap.c:971` | `page_vma_mkclean_one` | 未找到保护 | 3 | 有 |
| 196 | 资源状态失配 | XV | `mm/rmap.c:986` | `page_vma_mkclean_one` | 未找到保护 | 0 | 部分 |
| 197 | 资源状态失配 | XV | `mm/rmap.c:2010` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 198 | 资源状态失配 | XV | `mm/rmap.c:2023` | `try_to_migrate_one` | 未找到保护 | 0 | 部分 |
| 199 | 资源状态失配 | XV | `mm/swap_state.c:813` | `swap_vma_readahead` | 已证明满足 | 0 | 部分 |
| 200 | 资源状态失配 | XV | `mm/swapfile.c:1752` | `pte_same_as_swp` | 未找到保护 | 0 | 有 |
| 201 | 资源状态失配 | XV | `mm/swapfile.c:1807` | `unuse_pte` | 未知 | 0 | 有 |
| 202 | 资源状态失配 | XV | `mm/swapfile.c:1816` | `unuse_pte` | 未知 | 0 | 部分 |
| 203 | 资源状态失配 | XV | `mm/swapfile.c:1850` | `unuse_pte_range` | 已证明满足 | 0 | 部分 |
| 204 | 资源状态失配 | XV | `mm/userfaultfd.c:113` | `mfill_atomic_install_pte` | 未找到保护 | 0 | 有 |
| 205 | 资源状态失配 | XV | `mm/vmscan.c:3919` | `walk_pte_range` | 未找到保护 | 1 | 部分 |
| 206 | 资源状态失配 | XV | `mm/vmscan.c:3992` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 207 | 资源状态失配 | XV | `mm/vmscan.c:4000` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 208 | 资源状态失配 | XV | `mm/vmscan.c:4648` | `lru_gen_look_around` | 未找到保护 | 1 | 部分 |
| 209 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:125` | `pte_dirty` | 未知 |  | 有 |
| 210 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | 未知 |  | 有 |
| 211 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | 未知 |  | 有 |
| 212 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:479` | `pmd_dirty` | 未知 |  | 有 |
| 213 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:485` | `pmd_wrprotect` | 未知 |  | 有 |
| 214 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | 未知 |  | 有 |
| 215 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | 未知 |  | 有 |
| 216 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:502` | `pmd_write` | 未知 |  | 有 |
| 217 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:509` | `pmd_mkdevmap` | 未知 |  | 有 |
| 218 | 资源状态失配 | EC | `arch/arm64/include/asm/pgtable.h:517` | `pfn_pmd` | 未知 |  | 有 |
| 219 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite` | 未知 |  | 有 |
| 220 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | 未知 |  | 有 |
| 221 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 222 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 223 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 224 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:257` | `pte_mkspecial` | 未知 |  | 有 |
| 225 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:281` | `pte_write` | 未知 |  | 有 |
| 226 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:294` | `pte_mkclean` | 未知 |  | 有 |
| 227 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:303` | `pte_mkold` | 未知 |  | 有 |
| 228 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | 未知 |  | 有 |
| 229 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | 未知 |  | 有 |
| 230 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | 未知 |  | 有 |
| 231 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | 未知 |  | 有 |
| 232 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:334` | `pte_mkyoung` | 未知 |  | 有 |
| 233 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:56` | `pte_user` | 未知 |  | 有 |
| 234 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:378` | `pte_write` | 未知 |  | 有 |
| 235 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:432` | `pfn_pte` | 未知 |  | 有 |
| 236 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:444` | `pte_wrprotect` | 未知 |  | 有 |
| 237 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:449` | `pte_exprotect` | 未知 |  | 有 |
| 238 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:449` | `pte_exprotect` | 未知 |  | 有 |
| 239 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:474` | `pte_mkwrite` | 未知 |  | 有 |
| 240 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1141` | `pmd_mkwrite` | 未知 |  | 有 |
| 241 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:358` | `pte_mkyoung` | 未知 |  | 有 |
| 242 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | 未知 |  | 有 |
| 243 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | 未知 |  | 有 |
| 244 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:127` | `pte_dirty` | 未知 |  | 有 |
| 245 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:158` | `pte_write` | 未知 |  | 有 |
| 246 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:309` | `pte_mkclean` | 未知 |  | 有 |
| 247 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:319` | `pte_wrprotect` | 未知 |  | 有 |
| 248 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:319` | `pte_wrprotect` | 未知 |  | 有 |
| 249 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:339` | `pte_mkwrite` | 未知 |  | 有 |
| 250 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:410` | `pmd_mkclean` | 未知 |  | 有 |
| 251 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:415` | `pmd_wrprotect` | 未知 |  | 有 |
| 252 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:578` | `pfn_pte` | 未知 |  | 有 |
| 253 | 资源状态失配 | TLB | `arch/riscv:0` | `flush_cache_vmap` | 未知 |  | 部分 |
| 254 | 资源状态失配 | TLB | `mm/highmem.c:693` | `__kmap_local_sched_in` | 未知 |  | 部分 |
| 255 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:253` | `vmemmap_remap_pte` | 未知 |  | 部分 |
| 256 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:295` | `vmemmap_restore_pte` | 未知 |  | 部分 |
| 257 | 资源状态失配 | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | 未知 |  | 部分 |
| 258 | 资源状态失配 | WK | `arch/arm/mm/init.c:474` | `free_initmem` | 未知 |  | 部分 |
| 259 | 资源状态失配 | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | 未知 |  | 部分 |
| 260 | 资源状态失配 | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | 未知 |  | 部分 |
| 261 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:137` | `pmdp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 262 | 资源状态失配 | CTX | `fs/aio.c:1138` | `flush_dcache_page` | 未知 |  | 有 |
| 263 | 资源状态失配 | CTX | `include/linux/mm.h:3199` | `__kernel_map_pages` | 未知 |  | 有 |
| 264 | 资源状态失配 | CTX | `include/linux/mm.h:3199` | `__kernel_map_pages` | 未知 |  | 有 |
| 265 | 资源状态失配 | CTX | `mm/highmem.c:693` | `set_pte_at` | 未知 |  | 有 |
| 266 | 类型或位宽失配 | WT | `fs/buffer.c:996` | `grow_buffers` | 未知 |  | 有 |
| 267 | 类型或位宽失配 | WT | `fs/ext4/inode.c:2763` | `ext4_writepages` | 未知 |  | 有 |
| 268 | 类型或位宽失配 | WT | `fs/ext4/inode.c:2764` | `ext4_writepages` | 未知 |  | 有 |
| 269 | 类型或位宽失配 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | 未知 |  | 部分 |
| 270 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1557` | `journal_reset` | 未知 |  | 有 |
| 271 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1558` | `journal_reset` | 未知 |  | 有 |
| 272 | 类型或位宽失配 | WT | `fs/nfs/direct.c:352` | `nfs_direct_read_schedule_iovec` | 未知 |  | 有 |
| 273 | 类型或位宽失配 | WT | `fs/nfs/direct.c:819` | `nfs_direct_write_schedule_iovec` | 未知 |  | 有 |
| 274 | 类型或位宽失配 | WT | `fs/proc/vmcore.c:596` | `mmap_vmcore` | 未知 |  | 部分 |
| 275 | 类型或位宽失配 | WT | `include/linux/filter.h:597` | `__bpf_prog_run` | 未知 |  | 有 |
| 276 | 类型或位宽失配 | WT | `include/linux/of.h:246` | `of_read_ulong` | 未知 |  | 有 |
| 277 | 类型或位宽失配 | WT | `kernel/bpf/trampoline.c:899` | `update_prog_stats` | 未知 |  | 部分 |
| 278 | 类型或位宽失配 | WT | `kernel/events/ring_buffer.c:224` | `__perf_output_begin` | 未知 |  | 有 |
| 279 | 类型或位宽失配 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | 未知 |  | 有 |
| 280 | 类型或位宽失配 | WT | `kernel/events/uprobes.c:964` | `build_map_info` | 未知 |  | 有 |
| 281 | 类型或位宽失配 | WT | `kernel/power/user.c:154` | `snapshot_read` | 未知 |  | 部分 |
| 282 | 类型或位宽失配 | WT | `kernel/rcu/tree.c:2224` | `rcu_do_batch` | 可能不满足 |  | 有 |
| 283 | 类型或位宽失配 | WT | `kernel/resource.c:461` | `walk_system_ram_range` | 未知 |  | 有 |
| 284 | 类型或位宽失配 | WT | `kernel/watchdog.c:228` | `get_timestamp` | 未知 |  | 部分 |
| 285 | 类型或位宽失配 | WT | `mm/filemap.c:2914` | `mapping_seek_hole_data` | 未知 |  | 有 |
| 286 | 类型或位宽失配 | WT | `mm/shmem.c:2750` | `shmem_fallocate` | 未知 |  | 有 |
| 287 | 类型或位宽失配 | WT | `mm/swapfile.c:2875` | `read_swap_header` | 未知 |  | 有 |
| 288 | 资源状态失配 | WK | `arch/mips/mm/init.c:510` | `free_initmem` | 未知 |  | 部分 |
| 289 | 资源状态失配 | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | 未知 |  | 部分 |
| 290 | 资源状态失配 | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | 未知 |  | 有 |
| 291 | 资源状态失配 | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | 未知 |  | 有 |
| 292 | 资源状态失配 | CTX | `mm/memory.c:4276` | `pte_alloc_one` | 未知 |  | 有 |
| 293 | 资源状态失配 | CTX | `mm/memory.c:4276` | `pte_alloc_one` | 未知 |  | 有 |
| 294 | 资源状态失配 | CTX | `mm/memory.c:4276` | `pte_alloc_one` | 未知 |  | 有 |

优先清单（未找到保护且 n_need > 0，36 行）：38, 41, 46, 47, 48, 51, 75, 76, 77, 78, 79, 82, 96, 97, 98, 99, 100, 105, 106, 121, 122, 123, 124, 127, 128, 129, 130, 132, 133, 134, 135, 152, 193, 195, 205, 208
