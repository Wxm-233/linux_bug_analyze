# 主表（cd4a3ced4d1c，223 行，anyverec3 任意版本）

| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |
|---|---|---|---|---|---|---|---|
| 1 | 资源状态失配 | ORD | `fs/dax.c:1974` | `dax_iomap_pmd_fault` | 未知 |  | 有 |
| 2 | 资源状态失配 | ORD | `fs/dax.c:2095` | `dax_insert_pfn_mkwrite` | 未知 |  | 有 |
| 3 | 资源状态失配 | ORD | `include/linux/rmap.h:399` | `__folio_rmap_sanity_checks` | 未知 |  | 有 |
| 4 | 资源状态失配 | ORD | `include/linux/rmap.h:625` | `folio_dup_file_rmap_pmd` | 未知 |  | 有 |
| 5 | 资源状态失配 | ORD | `mm/debug_vm_pgtable.c:1147` | `init_args` | 未知 |  | 有 |
| 6 | 资源状态失配 | ORD | `mm/huge_memory.c:1459` | `do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 7 | 资源状态失配 | ORD | `mm/huge_memory.c:1526` | `insert_pmd` | 未知 |  | 有 |
| 8 | 资源状态失配 | ORD | `mm/huge_memory.c:1849` | `copy_huge_pmd` | 未知 |  | 有 |
| 9 | 资源状态失配 | ORD | `mm/huge_memory.c:2343` | `zap_huge_pmd` | 未知 |  | 有 |
| 10 | 资源状态失配 | ORD | `mm/huge_memory.c:2986` | `__split_huge_pmd_locked` | 未知 |  | 有 |
| 11 | 资源状态失配 | ORD | `mm/huge_memory.c:3775` | `__folio_freeze_and_split_unmapped` | 未知 |  | 有 |
| 12 | 资源状态失配 | ORD | `mm/huge_memory.c:3938` | `__folio_split` | 未知 |  | 有 |
| 13 | 资源状态失配 | ORD | `mm/hugetlb.c:4114` | `hugetlb_init` | 未知 |  | 有 |
| 14 | 资源状态失配 | ORD | `mm/khugepaged.c:409` | `hugepage_pmd_enabled` | 未知 |  | 有 |
| 15 | 资源状态失配 | ORD | `mm/khugepaged.c:543` | `__collapse_huge_page_isolate` | 未知 |  | 有 |
| 16 | 资源状态失配 | ORD | `mm/khugepaged.c:683` | `__collapse_huge_page_copy_succeeded` | 未知 |  | 有 |
| 17 | 资源状态失配 | ORD | `mm/khugepaged.c:1492` | `collapse_pte_mapped_thp` | 未知 |  | 有 |
| 18 | 资源状态失配 | ORD | `mm/khugepaged.c:1860` | `collapse_file` | 未知 |  | 有 |
| 19 | 资源状态失配 | ORD | `mm/khugepaged.c:2291` | `hpage_collapse_scan_file` | 未知 |  | 有 |
| 20 | 资源状态失配 | ORD | `mm/khugepaged.c:2399` | `khugepaged_scan_mm_slot` | 未知 |  | 有 |
| 21 | 资源状态失配 | ORD | `mm/khugepaged.c:2763` | `madvise_collapse` | 未知 |  | 有 |
| 22 | 资源状态失配 | ORD | `mm/memory.c:5364` | `do_set_pmd` | 未知 |  | 有 |
| 23 | 资源状态失配 | ORD | `mm/migrate_device.c:798` | `migrate_vma_insert_huge_pmd_page` | 未知 |  | 有 |
| 24 | 资源状态失配 | ORD | `mm/rmap.c:1626` | `folio_add_file_rmap_pmd` | 未知 |  | 有 |
| 25 | 资源状态失配 | ORD | `mm/shmem.c:671` | `shmem_parse_huge` | 未知 |  | 有 |
| 26 | 资源状态失配 | ORD | `mm/shmem.c:1777` | `shmem_hpage_pmd_enabled` | 未知 |  | 有 |
| 27 | 资源状态失配 | ORD | `mm/shmem.c:1899` | `shmem_alloc_and_add_folio` | 未知 |  | 有 |
| 28 | 资源状态失配 | ORD | `mm/shmem.c:5407` | `shmem_init` | 未知 |  | 有 |
| 29 | 资源状态失配 | ORD | `mm/shmem.c:5538` | `thpsize_shmem_enabled_store` | 未知 |  | 有 |
| 30 | 资源状态失配 | ORD | `mm/swap.h:61` | `swp_cluster_offset` | 未知 |  | 有 |
| 31 | 资源状态失配 | ORD | `mm/swap.h:85` | `__swap_offset_to_cluster` | 未知 |  | 有 |
| 32 | 资源状态失配 | ORD | `mm/swap_table.h:87` | `__swap_table_set` | 未知 |  | 有 |
| 33 | 资源状态失配 | ORD | `mm/swap_table.h:97` | `__swap_table_xchg` | 未知 |  | 有 |
| 34 | 资源状态失配 | ORD | `mm/swap_table.h:108` | `__swap_table_get` | 未知 |  | 有 |
| 35 | 资源状态失配 | ORD | `mm/swapfile.c:432` | `cluster_offset` | 未知 |  | 有 |
| 36 | 资源状态失配 | ORD | `mm/swapfile.c:469` | `swap_cluster_free_table` | 未知 |  | 有 |
| 37 | 资源状态失配 | ORD | `mm/swapfile.c:634` | `swap_do_scheduled_discard` | 未知 |  | 有 |
| 38 | 资源状态失配 | ORD | `mm/swapfile.c:715` | `partial_free_cluster` | 未知 |  | 有 |
| 39 | 资源状态失配 | ORD | `mm/swapfile.c:731` | `relocate_cluster` | 未知 |  | 有 |
| 40 | 资源状态失配 | ORD | `mm/swapfile.c:759` | `swap_cluster_setup_bad_slot` | 未知 |  | 有 |
| 41 | 资源状态失配 | ORD | `mm/swapfile.c:853` | `swap_cluster_assert_table_empty` | 未知 |  | 有 |
| 42 | 资源状态失配 | ORD | `mm/swapfile.c:898` | `alloc_swap_scan_cluster` | 未知 |  | 有 |
| 43 | 资源状态失配 | ORD | `mm/swapfile.c:974` | `swap_reclaim_full_clusters` | 未知 |  | 有 |
| 44 | 资源状态失配 | ORD | `mm/swapfile.c:1422` | `folio_alloc_swap` | 未知 |  | 有 |
| 45 | 资源状态失配 | ORD | `mm/swapfile.c:1680` | `swap_entries_put_map_nr` | 未知 |  | 有 |
| 46 | 资源状态失配 | ORD | `mm/swapfile.c:1745` | `swap_free_nr` | 未知 |  | 有 |
| 47 | 资源状态失配 | ORD | `mm/swapfile.c:2769` | `wait_for_allocation` | 未知 |  | 有 |
| 48 | 资源状态失配 | ORD | `mm/swapfile.c:2784` | `free_cluster_info` | 未知 |  | 有 |
| 49 | 资源状态失配 | ORD | `mm/swapfile.c:3317` | `setup_clusters` | 未知 |  | 有 |
| 50 | 资源状态失配 | ORD | `mm/swapfile.c:3673` | `__swap_duplicate` | 未知 |  | 有 |
| 51 | 资源状态失配 | ORD | `mm/vmscan.c:1080` | `shrink_folio_list` | 未知 |  | 有 |
| 52 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1085` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 53 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1085` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 54 | 资源状态失配 | P1 | `fs/userfaultfd.c:346` | `userfaultfd_must_wait` | 未知 | 2 | 有 |
| 55 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:197` | `userfaultfd_pte_wp` | 未知 | 1 | 有 |
| 56 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:203` | `userfaultfd_huge_pmd_wp` | 未知 | 0 | 部分 |
| 57 | 资源状态失配 | P1 | `mm/damon/vaddr.c:596` | `damos_va_filter_young_match` | 未找到保护 | 3 | 有 |
| 58 | 资源状态失配 | P1 | `mm/damon/vaddr.c:598` | `damos_va_filter_young_match` | 未找到保护 | 0 | 部分 |
| 59 | 资源状态失配 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | 已证明满足 | 0 | 部分 |
| 60 | 资源状态失配 | P1 | `mm/gup.c:725` | `follow_huge_pmd` | 已证明满足 | 0 | 部分 |
| 61 | 资源状态失配 | P1 | `mm/gup.c:1068` | `get_gate_page` | 未知 | 2 | 有 |
| 62 | 资源状态失配 | P1 | `mm/hmm.c:584` | `hmm_vma_walk_hugetlb_entry` | 未知 | 1 | 有 |
| 63 | 资源状态失配 | P1 | `mm/huge_memory.c:1547` | `insert_pmd` | 未知 | 0 | 部分 |
| 64 | 资源状态失配 | P1 | `mm/huge_memory.c:2178` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 65 | 资源状态失配 | P1 | `mm/huge_memory.c:2404` | `zap_huge_pmd` | 未知 | 0 | 部分 |
| 66 | 资源状态失配 | P1 | `mm/huge_memory.c:2973` | `__split_huge_zero_page_pmd` | 未知 | 0 | 部分 |
| 67 | 资源状态失配 | P1 | `mm/huge_memory.c:3025` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 68 | 资源状态失配 | P1 | `mm/huge_memory.c:3027` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 69 | 资源状态失配 | P1 | `mm/huge_memory.c:3359` | `__discard_anon_folio_pmd_locked` | 未找到保护 | 0 | 部分 |
| 70 | 资源状态失配 | P1 | `mm/huge_memory.c:3391` | `__discard_anon_folio_pmd_locked` | 未找到保护 | 0 | 部分 |
| 71 | 资源状态失配 | P1 | `mm/huge_memory.c:4890` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 72 | 资源状态失配 | P1 | `mm/huge_memory.c:4892` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 73 | 资源状态失配 | P1 | `mm/huge_memory.c:4898` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 74 | 资源状态失配 | P1 | `mm/huge_memory.c:4900` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 75 | 资源状态失配 | P1 | `mm/huge_memory.c:4903` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 76 | 资源状态失配 | P1 | `mm/huge_memory.c:4905` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 77 | 资源状态失配 | P1 | `mm/internal.h:277` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 78 | 资源状态失配 | P1 | `mm/internal.h:287` | `folio_pte_batch_flags` | 未找到保护 | 1 | 部分 |
| 79 | 资源状态失配 | P1 | `mm/internal.h:300` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 80 | 资源状态失配 | P1 | `mm/internal.h:302` | `folio_pte_batch_flags` | 未找到保护 | 3 | 有 |
| 81 | 资源状态失配 | P1 | `mm/internal.h:303` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 82 | 资源状态失配 | P1 | `mm/internal.h:1569` | `pmd_needs_soft_dirty_wp` | 未知 | 0 | 部分 |
| 83 | 资源状态失配 | P1 | `mm/internal.h:1574` | `pte_needs_soft_dirty_wp` | 未知 | 1 | 有 |
| 84 | 资源状态失配 | P1 | `mm/khugepaged.c:523` | `release_pte_pages` | 未知 | 2 | 有 |
| 85 | 资源状态失配 | P1 | `mm/ksm.c:1443` | `replace_page` | 未找到保护 | 0 | 部分 |
| 86 | 资源状态失配 | P1 | `mm/memory.c:754` | `vm_normal_page` | 未知 | 1 | 有 |
| 87 | 资源状态失配 | P1 | `mm/memory.c:754` | `vm_normal_page` | 未知 | 2 | 有 |
| 88 | 资源状态失配 | P1 | `mm/memory.c:796` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 89 | 资源状态失配 | P1 | `mm/memory.c:796` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 90 | 资源状态失配 | P1 | `mm/memory.c:2283` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 91 | 资源状态失配 | P1 | `mm/memory.c:2284` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 92 | 资源状态失配 | P1 | `mm/memory.c:3219` | `apply_to_pmd_range` | 未找到保护 | 0 | 部分 |
| 93 | 资源状态失配 | P1 | `mm/memory.c:5969` | `numa_rebuild_large_mapping` | 未找到保护 | 2 | 有 |
| 94 | 资源状态失配 | P1 | `mm/memory.c:6790` | `follow_pfnmap_start` | 未找到保护 | 0 | 部分 |
| 99 | 资源状态失配 | P1 | `mm/migrate_device.c:410` | `migrate_vma_collect_pmd` | 未知 | 1 | 有 |
| 100 | 资源状态失配 | P1 | `mm/migrate_device.c:431` | `migrate_vma_collect_pmd` | 未找到保护 | 2 | 有 |
| 101 | 资源状态失配 | P1 | `mm/migrate_device.c:1015` | `migrate_vma_insert_page` | 未知 | 0 | 部分 |
| 102 | 资源状态失配 | P1 | `mm/migrate_device.c:1085` | `migrate_vma_insert_page` | 未知 | 1 | 有 |
| 103 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 104 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 105 | 资源状态失配 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 106 | 资源状态失配 | P1 | `mm/mprotect.c:667` | `prot_none_pte_entry` | 未知 | 2 | 有 |
| 107 | 资源状态失配 | P1 | `mm/mprotect.c:676` | `prot_none_hugetlb_entry` | 未知 | 2 | 有 |
| 108 | 资源状态失配 | P1 | `mm/page_table_check.c:154` | `__page_table_check_pte_clear` | 未知 | 1 | 部分 |
| 109 | 资源状态失配 | P1 | `mm/page_table_check.c:165` | `__page_table_check_pmd_clear` | 未知 | 0 | 部分 |
| 110 | 资源状态失配 | P1 | `mm/page_table_check.c:212` | `__page_table_check_ptes_set` | 未知 | 0 | 有 |
| 111 | 资源状态失配 | P1 | `mm/page_table_check.c:212` | `__page_table_check_ptes_set` | 未知 | 1 | 部分 |
| 112 | 资源状态失配 | P1 | `mm/page_table_check.c:242` | `__page_table_check_pmds_set` | 未知 | 0 | 部分 |
| 113 | 资源状态失配 | P1 | `mm/page_table_check.c:242` | `__page_table_check_pmds_set` | 未知 | 0 | 部分 |
| 114 | 资源状态失配 | P1 | `mm/page_table_check.c:269` | `__page_table_check_pte_clear_range` | 未找到保护 | 0 | 部分 |
| 115 | 资源状态失配 | P1 | `mm/pagewalk.c:152` | `walk_pmd_range` | 未找到保护 | 0 | 部分 |
| 116 | 资源状态失配 | P1 | `mm/rmap.c:654` | `set_tlb_ubc_flush_pending` | 未找到保护 | 2 | 有 |
| 117 | 资源状态失配 | P1 | `mm/rmap.c:2033` | `try_to_unmap_one` | 未找到保护 | 2 | 有 |
| 118 | 资源状态失配 | P1 | `mm/rmap.c:2435` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 119 | 资源状态失配 | P1 | `mm/rmap.c:2437` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 120 | 资源状态失配 | P1 | `mm/vmscan.c:3394` | `get_pte_pfn` | 未找到保护 | 2 | 有 |
| 121 | 资源状态失配 | XV | `fs/proc/task_mmu.c:2387` | `make_uffd_wp_pte` | 未知 | 1 | 有 |
| 122 | 资源状态失配 | XV | `include/linux/swapops.h:72` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 123 | 资源状态失配 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 124 | 资源状态失配 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 125 | 资源状态失配 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 126 | 资源状态失配 | XV | `mm/gup.c:696` | `can_follow_write_pmd` | 已证明满足 | 0 | 部分 |
| 127 | 资源状态失配 | XV | `mm/huge_memory.c:1076` | `maybe_pmd_mkwrite` | 未找到保护 | 0 | 部分 |
| 128 | 资源状态失配 | XV | `mm/huge_memory.c:1551` | `insert_pmd` | 未知 | 0 | 部分 |
| 129 | 资源状态失配 | XV | `mm/huge_memory.c:1778` | `touch_pmd` | 未知 | 0 | 部分 |
| 130 | 资源状态失配 | XV | `mm/huge_memory.c:1806` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 131 | 资源状态失配 | XV | `mm/huge_memory.c:1808` | `copy_huge_non_present_pmd` | 未找到保护 | 0 | 部分 |
| 132 | 资源状态失配 | XV | `mm/huge_memory.c:1820` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 133 | 资源状态失配 | XV | `mm/huge_memory.c:1822` | `copy_huge_non_present_pmd` | 未找到保护 | 0 | 部分 |
| 134 | 资源状态失配 | XV | `mm/huge_memory.c:2164` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 135 | 资源状态失配 | XV | `mm/huge_memory.c:4932` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 136 | 资源状态失配 | XV | `mm/huge_memory.c:4955` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 137 | 资源状态失配 | XV | `mm/internal.h:229` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 138 | 资源状态失配 | XV | `mm/internal.h:231` | `__pte_batch_clear_ignored` | 未找到保护 | 1 | 有 |
| 139 | 资源状态失配 | XV | `mm/internal.h:233` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 140 | 资源状态失配 | XV | `mm/internal.h:234` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 141 | 资源状态失配 | XV | `mm/internal.h:315` | `folio_pte_batch_flags` | 未找到保护 | 5 | 有 |
| 142 | 资源状态失配 | XV | `mm/internal.h:317` | `folio_pte_batch_flags` | 未找到保护 | 4 | 有 |
| 143 | 资源状态失配 | XV | `mm/internal.h:341` | `pte_move_swp_offset` | 未知 | 0 | 部分 |
| 144 | 资源状态失配 | XV | `mm/internal.h:343` | `pte_move_swp_offset` | 未知 | 0 | 有 |
| 145 | 资源状态失配 | XV | `mm/madvise.c:350` | `madvise_folio_pte_batch` | 未找到保护 | 2 | 有 |
| 146 | 资源状态失配 | XV | `mm/memory.c:877` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 147 | 资源状态失配 | XV | `mm/memory.c:2287` | `insert_page_into_pte_locked` | 未找到保护 | 4 | 有 |
| 148 | 资源状态失配 | XV | `mm/memory.c:4108` | `do_wp_page` | 未知 | 1 | 有 |
| 149 | 资源状态失配 | XV | `mm/memory.c:4486` | `can_swapin_thp` | 未知 | 0 | 有 |
| 150 | 资源状态失配 | XV | `mm/memory.c:4855` | `do_swap_page` | 未找到保护 | 0 | 有 |
| 151 | 资源状态失配 | XV | `mm/memory.c:4884` | `do_swap_page` | 未找到保护 | 0 | 有 |
| 152 | 资源状态失配 | XV | `mm/migrate.c:327` | `try_to_map_unused_to_zeropage` | 未找到保护 | 0 | 部分 |
| 153 | 资源状态失配 | XV | `mm/migrate.c:387` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 154 | 资源状态失配 | XV | `mm/migrate.c:408` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 155 | 资源状态失配 | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | 未知 | 1 | 有 |
| 156 | 资源状态失配 | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | 未找到保护 | 4 | 有 |
| 157 | 资源状态失配 | XV | `mm/mremap.c:291` | `move_ptes` | 未知 | 3 | 有 |
| 158 | 资源状态失配 | XV | `mm/rmap.c:877` | `folio_referenced_one` | 未找到保护 | 3 | 有 |
| 159 | 资源状态失配 | XV | `mm/rmap.c:881` | `folio_referenced_one` | 未找到保护 | 0 | 部分 |
| 160 | 资源状态失配 | XV | `mm/swapfile.c:2133` | `pte_same_as_swp` | 未找到保护 | 0 | 有 |
| 161 | 资源状态失配 | XV | `mm/swapfile.c:2213` | `unuse_pte` | 未找到保护 | 0 | 有 |
| 162 | 资源状态失配 | XV | `mm/swapfile.c:2232` | `unuse_pte` | 未找到保护 | 0 | 部分 |
| 163 | 资源状态失配 | XV | `mm/util.c:1432` | `folio_pte_batch` | 未知 | 2 | 有 |
| 164 | 资源状态失配 | XV | `mm/util.c:1432` | `folio_pte_batch` | 未知 | 3 | 有 |
| 165 | 资源状态失配 | XV | `mm/vmscan.c:3616` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 166 | 资源状态失配 | XV | `mm/vmscan.c:3628` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 167 | 资源状态失配 | XV | `mm/vmscan.c:4217` | `lru_gen_look_around` | 未找到保护 | 3 | 有 |
| 168 | 资源状态失配 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | 未知 |  | 有 |
| 169 | 资源状态失配 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | 未知 |  | 有 |
| 170 | 类型或位宽失配 | EC | `arch/arm/include/asm/pgtable.h:298` | `__swp_entry` | 未知 |  | 有 |
| 171 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 172 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | 未知 |  | 有 |
| 173 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:400` | `pte_mkyoung` | 未知 |  | 有 |
| 174 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:428` | `pte_wrprotect` | 未知 |  | 有 |
| 175 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:534` | `pmd_wrprotect` | 未知 |  | 有 |
| 176 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:572` | `pmd_mkyoung` | 未知 |  | 有 |
| 177 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:595` | `pmd_mkinvalid` | 未知 |  | 有 |
| 178 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 179 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:213` | `__swp_entry` | 未知 |  | 有 |
| 180 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 181 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | 未知 |  | 有 |
| 182 | 类型或位宽失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:364` | `__swp_entry` | 未知 |  | 有 |
| 183 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:453` | `pte_wrprotect` | 未知 |  | 有 |
| 184 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:885` | `pud_mkold` | 未知 |  | 有 |
| 185 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:886` | `pud_wrprotect` | 未知 |  | 有 |
| 186 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:887` | `pud_mkdirty` | 未知 |  | 有 |
| 187 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:888` | `pud_mkclean` | 未知 |  | 有 |
| 188 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:890` | `pud_mkwrite` | 未知 |  | 有 |
| 189 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable-64.h:192` | `pud_leaf` | 未知 |  | 有 |
| 190 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:470` | `pte_mkyoung` | 未知 |  | 有 |
| 191 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:760` | `pmd_mkinvalid` | 未知 |  | 有 |
| 192 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:760` | `pmd_mkinvalid` | 未知 |  | 有 |
| 193 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1034` | `pud_wrprotect` | 未知 |  | 有 |
| 194 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1049` | `pud_mkyoung` | 未知 |  | 有 |
| 195 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1049` | `pud_mkyoung` | 未知 |  | 有 |
| 196 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1054` | `pud_mkold` | 未知 |  | 有 |
| 197 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1059` | `pud_mkdirty` | 未知 |  | 有 |
| 198 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1064` | `pud_mkclean` | 未知 |  | 有 |
| 199 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1069` | `pud_mkwrite` | 未知 |  | 有 |
| 200 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:408` | `pte_wrprotect` | 未知 |  | 有 |
| 201 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:437` | `pte_mkclean` | 未知 |  | 有 |
| 202 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:523` | `pmd_wrprotect` | 未知 |  | 有 |
| 203 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:557` | `pmd_mkclean` | 未知 |  | 有 |
| 204 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:617` | `pud_mkclean` | 未知 |  | 有 |
| 205 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:622` | `pud_wrprotect` | 未知 |  | 有 |
| 206 | 资源状态失配 | TLB | `mm/highmem.c:706` | `__kmap_local_sched_in` | 未知 |  | 部分 |
| 207 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:234` | `vmemmap_remap_pte` | 未知 |  | 部分 |
| 208 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:276` | `vmemmap_restore_pte` | 未知 |  | 部分 |
| 209 | 资源状态失配 | TLB | `mm/sparse-vmemmap.c:182` | `vmemmap_pte_populate` | 未知 |  | 部分 |
| 210 | 资源状态失配 | WK | `arch/arm/mm/init.c:436` | `free_initmem` | 未知 |  | 部分 |
| 211 | 资源状态失配 | WK | `arch/powerpc/mm/book3s64/slice.c:815` | `vma_mmu_pagesize` | 未知 |  | 部分 |
| 212 | 资源状态失配 | WK | `arch/x86/kernel/uprobes.c:1088` | `set_swbp` | 未知 |  | 部分 |
| 213 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:206` | `pmdp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 214 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:225` | `pudp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 215 | 资源状态失配 | CTX | `fs/aio.c:1147` | `flush_dcache_folio` | 未知 |  | 有 |
| 216 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1721` | `journal_reset` | 未知 |  | 有 |
| 217 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1722` | `journal_reset` | 未知 |  | 有 |
| 218 | 类型或位宽失配 | WT | `fs/proc/vmcore.c:616` | `mmap_vmcore` | 未知 |  | 有 |
| 219 | 类型或位宽失配 | WT | `include/linux/filter.h:719` | `__bpf_prog_run` | 未知 |  | 有 |
| 220 | 类型或位宽失配 | WT | `include/linux/of.h:248` | `of_read_ulong` | 未知 |  | 有 |
| 221 | 类型或位宽失配 | WT | `kernel/bpf/trampoline.c:978` | `__update_prog_stats` | 未知 |  | 部分 |
| 222 | 类型或位宽失配 | WT | `kernel/rcu/tree.c:2576` | `rcu_do_batch` | 可能不满足 |  | 有 |
| 223 | 类型或位宽失配 | WT | `kernel/watchdog.c:642` | `get_timestamp` | 未知 |  | 部分 |
| 224 | 资源状态失配 | WK | `arch/mips/mm/init.c:486` | `free_initmem` | 未知 |  | 部分 |
| 225 | 资源状态失配 | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | 未知 |  | 部分 |
| 226 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |
| 227 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |

优先清单（未找到保护且 n_need > 0，26 行）：57, 77, 78, 79, 80, 81, 93, 100, 116, 117, 118, 119, 120, 130, 132, 137, 138, 139, 140, 141, 142, 145, 147, 156, 158, 167
