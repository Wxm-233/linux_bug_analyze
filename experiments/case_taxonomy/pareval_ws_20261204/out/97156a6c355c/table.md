# 主表（97156a6c355c，232 行，anyverec3 任意版本）

| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |
|---|---|---|---|---|---|---|---|
| 1 | 资源状态失配 | ORD | `fs/dax.c:2004` | `dax_iomap_pmd_fault` | 未知 |  | 有 |
| 2 | 资源状态失配 | ORD | `fs/dax.c:2125` | `dax_insert_pfn_mkwrite` | 未知 |  | 有 |
| 3 | 资源状态失配 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | 未知 |  | 有 |
| 4 | 资源状态失配 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | 未知 |  | 有 |
| 5 | 资源状态失配 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | 未知 |  | 有 |
| 6 | 资源状态失配 | ORD | `mm/huge_memory.c:1559` | `do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 7 | 资源状态失配 | ORD | `mm/huge_memory.c:1626` | `insert_pmd` | 未知 |  | 有 |
| 8 | 资源状态失配 | ORD | `mm/huge_memory.c:1952` | `copy_huge_pmd` | 未知 |  | 有 |
| 9 | 资源状态失配 | ORD | `mm/huge_memory.c:2484` | `zap_huge_pmd_folio` | 未知 |  | 有 |
| 10 | 资源状态失配 | ORD | `mm/huge_memory.c:3178` | `__split_huge_pmd_locked` | 未知 |  | 有 |
| 11 | 资源状态失配 | ORD | `mm/huge_memory.c:4123` | `__folio_freeze_split_file` | 未知 |  | 有 |
| 12 | 资源状态失配 | ORD | `mm/khugepaged.c:941` | `collapse_policy_khugepaged` | 未知 |  | 有 |
| 13 | 资源状态失配 | ORD | `mm/khugepaged.c:970` | `collapse_policy_madvise` | 未知 |  | 有 |
| 14 | 资源状态失配 | ORD | `mm/khugepaged.c:1837` | `try_collapse_pte_mapped_thp` | 未知 |  | 有 |
| 15 | 资源状态失配 | ORD | `mm/khugepaged.c:2231` | `collapse_file` | 未知 |  | 有 |
| 16 | 资源状态失配 | ORD | `mm/khugepaged.c:2666` | `collapse_scan_file` | 未知 |  | 有 |
| 17 | 资源状态失配 | ORD | `mm/memory.c:5678` | `do_set_pmd` | 未知 |  | 有 |
| 18 | 资源状态失配 | ORD | `mm/migrate_device.c:805` | `migrate_vma_insert_huge_pmd_page` | 未知 |  | 有 |
| 19 | 资源状态失配 | ORD | `mm/page_io.c:405` | `swap_zeromap_batch` | 未知 |  | 有 |
| 20 | 资源状态失配 | ORD | `mm/rmap.c:1755` | `folio_add_file_rmap_pmd` | 未知 |  | 有 |
| 21 | 资源状态失配 | ORD | `mm/shmem.c:678` | `shmem_parse_huge` | 未知 |  | 有 |
| 22 | 资源状态失配 | ORD | `mm/shmem.c:1843` | `shmem_writeout` | 未知 |  | 有 |
| 23 | 资源状态失配 | ORD | `mm/shmem.c:2064` | `shmem_hpage_pmd_enabled` | 未知 |  | 有 |
| 24 | 资源状态失配 | ORD | `mm/shmem.c:2189` | `shmem_alloc_and_add_folio` | 未知 |  | 有 |
| 25 | 资源状态失配 | ORD | `mm/shmem.c:5662` | `shmem_init` | 未知 |  | 有 |
| 26 | 资源状态失配 | ORD | `mm/swap.h:100` | `swp_cluster_offset` | 未知 |  | 有 |
| 27 | 资源状态失配 | ORD | `mm/swap.h:124` | `__swap_offset_to_cluster` | 未知 |  | 有 |
| 28 | 资源状态失配 | ORD | `mm/swap_state.c:431` | `__swap_cache_alloc` | 未知 |  | 有 |
| 29 | 资源状态失配 | ORD | `mm/swap_state.c:537` | `__swap_cache_alloc_folio` | 未知 |  | 有 |
| 30 | 资源状态失配 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | 未知 |  | 有 |
| 31 | 资源状态失配 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | 未知 |  | 有 |
| 32 | 资源状态失配 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | 未知 |  | 有 |
| 33 | 资源状态失配 | ORD | `mm/swap_table.h:253` | `swap_table_get` | 未知 |  | 有 |
| 34 | 资源状态失配 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | 未知 |  | 有 |
| 35 | 资源状态失配 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | 未知 |  | 有 |
| 36 | 资源状态失配 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | 未知 |  | 有 |
| 37 | 资源状态失配 | ORD | `mm/swapfile.c:407` | `cluster_offset` | 未知 |  | 有 |
| 38 | 资源状态失配 | ORD | `mm/swapfile.c:509` | `swap_cluster_assert_empty` | 未知 |  | 有 |
| 39 | 资源状态失配 | ORD | `mm/swapfile.c:615` | `__free_cluster` | 未知 |  | 有 |
| 40 | 资源状态失配 | ORD | `mm/swapfile.c:672` | `swap_do_scheduled_discard` | 未知 |  | 有 |
| 41 | 资源状态失配 | ORD | `mm/swapfile.c:753` | `partial_free_cluster` | 未知 |  | 有 |
| 42 | 资源状态失配 | ORD | `mm/swapfile.c:769` | `relocate_cluster` | 未知 |  | 有 |
| 43 | 资源状态失配 | ORD | `mm/swapfile.c:798` | `swap_cluster_setup_bad_slot` | 未知 |  | 有 |
| 44 | 资源状态失配 | ORD | `mm/swapfile.c:849` | `cluster_reclaim_range` | 未知 |  | 有 |
| 45 | 资源状态失配 | ORD | `mm/swapfile.c:896` | `cluster_scan_range` | 未知 |  | 有 |
| 46 | 资源状态失配 | ORD | `mm/swapfile.c:975` | `alloc_swap_scan_cluster` | 未知 |  | 有 |
| 47 | 资源状态失配 | ORD | `mm/swapfile.c:1046` | `swap_reclaim_full_clusters` | 未知 |  | 有 |
| 48 | 资源状态失配 | ORD | `mm/swapfile.c:1472` | `swap_extend_table_alloc` | 未知 |  | 有 |
| 49 | 资源状态失配 | ORD | `mm/swapfile.c:1524` | `swap_extend_table_try_free` | 未知 |  | 有 |
| 50 | 资源状态失配 | ORD | `mm/swapfile.c:1594` | `swap_put_entries_cluster` | 未知 |  | 有 |
| 51 | 资源状态失配 | ORD | `mm/swapfile.c:1700` | `swap_dup_entries_cluster` | 未知 |  | 有 |
| 52 | 资源状态失配 | ORD | `mm/swapfile.c:1745` | `folio_alloc_swap` | 未知 |  | 有 |
| 53 | 资源状态失配 | ORD | `mm/swapfile.c:1999` | `swap_entry_swapped` | 未知 |  | 有 |
| 54 | 资源状态失配 | ORD | `mm/swapfile.c:2142` | `swap_put_entries_direct` | 未知 |  | 有 |
| 55 | 资源状态失配 | ORD | `mm/swapfile.c:2217` | `swap_free_hibernation_slot` | 未知 |  | 有 |
| 56 | 资源状态失配 | ORD | `mm/swapfile.c:2791` | `find_next_to_unuse` | 未知 |  | 有 |
| 57 | 资源状态失配 | ORD | `mm/swapfile.c:3125` | `wait_for_allocation` | 未知 |  | 有 |
| 58 | 资源状态失配 | ORD | `mm/swapfile.c:3140` | `free_swap_cluster_info` | 未知 |  | 有 |
| 59 | 资源状态失配 | ORD | `mm/swapfile.c:3635` | `setup_swap_clusters_info` | 未知 |  | 有 |
| 60 | 资源状态失配 | ORD | `mm/vmscan.c:1165` | `shrink_folio_list` | 未知 |  | 有 |
| 61 | 资源状态失配 | ORD | `mm/zswap.c:1609` | `zswap_is_present` | 未知 |  | 有 |
| 62 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1042` | `smaps_pmd_entry` | 未知 | 2 | 有 |
| 63 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1042` | `smaps_pmd_entry` | 未知 | 1 | 有 |
| 64 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:240` | `userfaultfd_pte_wp` | 未知 | 1 | 有 |
| 65 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:246` | `userfaultfd_huge_pmd_wp` | 未知 | 1 | 有 |
| 67 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:258` | `userfaultfd_huge_pmd_rwp` | 已证明满足 | 1 | 有 |
| 68 | 资源状态失配 | P1 | `mm/damon/ops-common.c:130` | `damon_hugetlb_ptep_mkold` | 未找到保护 | 2 | 有 |
| 69 | 资源状态失配 | P1 | `mm/damon/ops-common.c:145` | `damon_hugetlb_mkold` | 未找到保护 | 1 | 有 |
| 70 | 资源状态失配 | P1 | `mm/damon/vaddr.c:532` | `damon_va_young_addr` | 未找到保护 | 3 | 有 |
| 71 | 资源状态失配 | P1 | `mm/damon/vaddr.c:534` | `damon_va_young_addr` | 未找到保护 | 1 | 有 |
| 72 | 资源状态失配 | P1 | `mm/damon/vaddr.c:732` | `damos_va_filter_young_match` | 未找到保护 | 3 | 有 |
| 73 | 资源状态失配 | P1 | `mm/damon/vaddr.c:734` | `damos_va_filter_young_match` | 未找到保护 | 1 | 有 |
| 74 | 资源状态失配 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | 已证明满足 | 1 | 有 |
| 75 | 资源状态失配 | P1 | `mm/gup.c:725` | `follow_huge_pmd` | 已证明满足 | 1 | 有 |
| 76 | 资源状态失配 | P1 | `mm/gup.c:1068` | `get_gate_page` | 未知 | 2 | 有 |
| 77 | 资源状态失配 | P1 | `mm/hmm.c:578` | `hmm_vma_walk_hugetlb_entry` | 未知 | 1 | 有 |
| 78 | 资源状态失配 | P1 | `mm/huge_memory.c:1647` | `insert_pmd` | 未知 | 2 | 有 |
| 79 | 资源状态失配 | P1 | `mm/huge_memory.c:2287` | `can_change_pmd_writable` | 未知 | 2 | 有 |
| 80 | 资源状态失配 | P1 | `mm/huge_memory.c:2757` | `change_huge_pmd` | 未知 | 1 | 有 |
| 81 | 资源状态失配 | P1 | `mm/huge_memory.c:3160` | `__split_huge_zero_page_pmd` | 未知 | 1 | 有 |
| 82 | 资源状态失配 | P1 | `mm/huge_memory.c:3164` | `__split_huge_zero_page_pmd` | 未知 | 1 | 有 |
| 83 | 资源状态失配 | P1 | `mm/huge_memory.c:3217` | `__split_huge_pmd_locked` | 未知 | 2 | 有 |
| 84 | 资源状态失配 | P1 | `mm/huge_memory.c:3219` | `__split_huge_pmd_locked` | 未知 | 1 | 有 |
| 85 | 资源状态失配 | P1 | `mm/huge_memory.c:3567` | `__discard_anon_folio_pmd_locked` | 未知 | 2 | 有 |
| 86 | 资源状态失配 | P1 | `mm/huge_memory.c:3599` | `__discard_anon_folio_pmd_locked` | 未知 | 2 | 有 |
| 87 | 资源状态失配 | P1 | `mm/internal.h:427` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 88 | 资源状态失配 | P1 | `mm/internal.h:437` | `folio_pte_batch_flags` | 未找到保护 | 1 | 部分 |
| 89 | 资源状态失配 | P1 | `mm/internal.h:450` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 90 | 资源状态失配 | P1 | `mm/internal.h:452` | `folio_pte_batch_flags` | 未找到保护 | 3 | 有 |
| 91 | 资源状态失配 | P1 | `mm/internal.h:453` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 92 | 资源状态失配 | P1 | `mm/internal.h:1418` | `pmd_needs_soft_dirty_wp` | 未知 | 1 | 有 |
| 93 | 资源状态失配 | P1 | `mm/internal.h:1423` | `pte_needs_soft_dirty_wp` | 未知 | 1 | 有 |
| 94 | 资源状态失配 | P1 | `mm/khugepaged.c:563` | `release_pte_pages` | 未知 | 2 | 有 |
| 95 | 资源状态失配 | P1 | `mm/ksm.c:1466` | `replace_page` | 未找到保护 | 0 | 部分 |
| 96 | 资源状态失配 | P1 | `mm/memory.c:792` | `vm_normal_page` | 未知 | 1 | 有 |
| 97 | 资源状态失配 | P1 | `mm/memory.c:792` | `vm_normal_page` | 未知 | 2 | 有 |
| 98 | 资源状态失配 | P1 | `mm/memory.c:836` | `vm_normal_page_pmd` | 未知 | 1 | 有 |
| 99 | 资源状态失配 | P1 | `mm/memory.c:836` | `vm_normal_page_pmd` | 未知 | 2 | 有 |
| 100 | 资源状态失配 | P1 | `mm/memory.c:2458` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 101 | 资源状态失配 | P1 | `mm/memory.c:2459` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 102 | 资源状态失配 | P1 | `mm/memory.c:3570` | `apply_to_pmd_range` | 未找到保护 | 1 | 有 |
| 103 | 资源状态失配 | P1 | `mm/memory.c:6283` | `numa_rebuild_large_mapping` | 未找到保护 | 2 | 有 |
| 104 | 资源状态失配 | P1 | `mm/migrate_device.c:1025` | `migrate_vma_insert_page` | 未知 | 1 | 有 |
| 105 | 资源状态失配 | P1 | `mm/migrate_device.c:1095` | `migrate_vma_insert_page` | 未知 | 1 | 有 |
| 106 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 107 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 108 | 资源状态失配 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 109 | 资源状态失配 | P1 | `mm/mprotect.c:733` | `prot_none_pte_entry` | 未知 | 2 | 有 |
| 110 | 资源状态失配 | P1 | `mm/mprotect.c:745` | `prot_none_hugetlb_entry` | 未知 | 1 | 有 |
| 111 | 资源状态失配 | P1 | `mm/page_table_check.c:281` | `__page_table_check_pte_clear_range` | 未找到保护 | 0 | 有 |
| 112 | 资源状态失配 | P1 | `mm/pagewalk.c:169` | `walk_pmd_range` | 未找到保护 | 1 | 有 |
| 113 | 资源状态失配 | P1 | `mm/rmap.c:749` | `set_tlb_ubc_flush_pending` | 未找到保护 | 2 | 有 |
| 114 | 资源状态失配 | P1 | `mm/rmap.c:2018` | `try_to_unmap_poisoned_hugetlb_one` | 未找到保护 | 2 | 有 |
| 115 | 资源状态失配 | P1 | `mm/rmap.c:2615` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 116 | 资源状态失配 | P1 | `mm/rmap.c:2617` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 117 | 资源状态失配 | P1 | `mm/vmscan.c:3584` | `get_pte_pfn` | 未找到保护 | 2 | 有 |
| 118 | 资源状态失配 | XV | `fs/proc/task_mmu.c:2399` | `make_uffd_wp_pte` | 未知 | 1 | 有 |
| 119 | 资源状态失配 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 120 | 资源状态失配 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 121 | 资源状态失配 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 122 | 资源状态失配 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 123 | 资源状态失配 | XV | `mm/damon/ops-common.c:133` | `damon_hugetlb_ptep_mkold` | 未找到保护 | 2 | 有 |
| 124 | 资源状态失配 | XV | `mm/gup.c:696` | `can_follow_write_pmd` | 已证明满足 | 1 | 有 |
| 125 | 资源状态失配 | XV | `mm/gup.c:698` | `can_follow_write_pmd` | 已证明满足 | 1 | 有 |
| 126 | 资源状态失配 | XV | `mm/huge_memory.c:1261` | `maybe_pmd_mkwrite` | 未找到保护 | 4 | 有 |
| 127 | 资源状态失配 | XV | `mm/huge_memory.c:1651` | `insert_pmd` | 未知 | 3 | 有 |
| 128 | 资源状态失配 | XV | `mm/huge_memory.c:1881` | `touch_pmd` | 未知 | 3 | 有 |
| 129 | 资源状态失配 | XV | `mm/huge_memory.c:1909` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 130 | 资源状态失配 | XV | `mm/huge_memory.c:1911` | `copy_huge_non_present_pmd` | 未找到保护 | 2 | 有 |
| 131 | 资源状态失配 | XV | `mm/huge_memory.c:1923` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 132 | 资源状态失配 | XV | `mm/huge_memory.c:1925` | `copy_huge_non_present_pmd` | 未找到保护 | 2 | 有 |
| 133 | 资源状态失配 | XV | `mm/huge_memory.c:2273` | `can_change_pmd_writable` | 未知 | 1 | 有 |
| 134 | 资源状态失配 | XV | `mm/huge_memory.c:2277` | `can_change_pmd_writable` | 未知 | 1 | 有 |
| 135 | 资源状态失配 | XV | `mm/huge_memory.c:5091` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 136 | 资源状态失配 | XV | `mm/huge_memory.c:5150` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 137 | 资源状态失配 | XV | `mm/huge_memory.c:5176` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 138 | 资源状态失配 | XV | `mm/internal.h:379` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 139 | 资源状态失配 | XV | `mm/internal.h:381` | `__pte_batch_clear_ignored` | 未找到保护 | 1 | 有 |
| 140 | 资源状态失配 | XV | `mm/internal.h:383` | `__pte_batch_clear_ignored` | 未找到保护 | 4 | 有 |
| 141 | 资源状态失配 | XV | `mm/internal.h:384` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 142 | 资源状态失配 | XV | `mm/internal.h:465` | `folio_pte_batch_flags` | 未找到保护 | 5 | 有 |
| 143 | 资源状态失配 | XV | `mm/internal.h:467` | `folio_pte_batch_flags` | 未找到保护 | 4 | 有 |
| 144 | 资源状态失配 | XV | `mm/internal.h:491` | `pte_move_swp_offset` | 未知 | 0 | 部分 |
| 145 | 资源状态失配 | XV | `mm/internal.h:493` | `pte_move_swp_offset` | 未知 | 0 | 有 |
| 146 | 资源状态失配 | XV | `mm/madvise.c:359` | `madvise_folio_pte_batch` | 未找到保护 | 2 | 有 |
| 147 | 资源状态失配 | XV | `mm/memory.c:919` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 148 | 资源状态失配 | XV | `mm/memory.c:2462` | `insert_page_into_pte_locked` | 未找到保护 | 4 | 有 |
| 149 | 资源状态失配 | XV | `mm/memory.c:4452` | `do_wp_page` | 未知 | 1 | 有 |
| 150 | 资源状态失配 | XV | `mm/memory.c:4463` | `do_wp_page` | 未知 | 1 | 有 |
| 151 | 资源状态失配 | XV | `mm/memory.c:4830` | `can_swapin_thp` | 未知 | 0 | 有 |
| 152 | 资源状态失配 | XV | `mm/memory.c:5139` | `do_swap_page` | 未找到保护 | 0 | 有 |
| 153 | 资源状态失配 | XV | `mm/migrate.c:328` | `try_to_map_unused_to_zeropage` | 未找到保护 | 0 | 部分 |
| 154 | 资源状态失配 | XV | `mm/migrate.c:395` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 155 | 资源状态失配 | XV | `mm/migrate.c:420` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 156 | 资源状态失配 | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | 未知 | 1 | 有 |
| 157 | 资源状态失配 | XV | `mm/mprotect.c:55` | `maybe_change_pte_writable` | 未知 | 1 | 有 |
| 158 | 资源状态失配 | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | 未找到保护 | 4 | 有 |
| 159 | 资源状态失配 | XV | `mm/mremap.c:291` | `move_ptes` | 未知 | 3 | 有 |
| 160 | 资源状态失配 | XV | `mm/rmap.c:988` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 161 | 资源状态失配 | XV | `mm/rmap.c:991` | `folio_referenced_one` | 未找到保护 | 0 | 部分 |
| 162 | 资源状态失配 | XV | `mm/rmap.c:1982` | `folio_unmap_pte_batch` | 未找到保护 | 3 | 有 |
| 163 | 资源状态失配 | XV | `mm/rmap.c:2135` | `swp_pte_prepare` | 未知 | 0 | 部分 |
| 164 | 资源状态失配 | XV | `mm/swapfile.c:2491` | `pte_same_as_swp` | 未找到保护 | 0 | 有 |
| 165 | 资源状态失配 | XV | `mm/swapfile.c:2571` | `unuse_pte` | 未找到保护 | 0 | 有 |
| 166 | 资源状态失配 | XV | `mm/swapfile.c:2590` | `unuse_pte` | 未找到保护 | 0 | 部分 |
| 167 | 资源状态失配 | XV | `mm/userfaultfd.c:1426` | `move_swap_pte` | 未找到保护 | 2 | 有 |
| 168 | 资源状态失配 | XV | `mm/util.c:1659` | `folio_pte_batch` | 未知 | 2 | 有 |
| 169 | 资源状态失配 | XV | `mm/util.c:1659` | `folio_pte_batch` | 未知 | 3 | 有 |
| 170 | 资源状态失配 | XV | `mm/vmscan.c:3818` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 171 | 资源状态失配 | XV | `mm/vmscan.c:3830` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 172 | 资源状态失配 | XV | `mm/vmscan.c:4458` | `lru_gen_look_around` | 未找到保护 | 2 | 有 |
| 173 | 资源状态失配 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | 未知 |  | 有 |
| 174 | 资源状态失配 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | 未知 |  | 有 |
| 175 | 类型或位宽失配 | EC | `arch/arm/include/asm/pgtable.h:282` | `__swp_entry` | 未知 |  | 有 |
| 176 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:294` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 177 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:301` | `pte_mkexec` | 未知 |  | 有 |
| 178 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:397` | `pte_mkyoung` | 未知 |  | 有 |
| 179 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:573` | `pmd_mkyoung` | 未知 |  | 有 |
| 180 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:596` | `pmd_mkinvalid` | 未知 |  | 有 |
| 181 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:178` | `pfn_pte` | 未知 |  | 有 |
| 182 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:203` | `__swp_entry` | 未知 |  | 有 |
| 183 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 184 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | 未知 |  | 有 |
| 185 | 类型或位宽失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:363` | `__swp_entry` | 未知 |  | 有 |
| 186 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:457` | `pte_wrprotect` | 未知 |  | 有 |
| 187 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:487` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 188 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | 未知 |  | 有 |
| 189 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | 未知 |  | 有 |
| 190 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | 未知 |  | 有 |
| 191 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | 未知 |  | 有 |
| 192 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | 未知 |  | 有 |
| 193 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1049` | `pmd_mkwrite_novma` | 未知 |  | 有 |
| 194 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable-64.h:226` | `pud_leaf` | 未知 |  | 有 |
| 195 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | 未知 |  | 有 |
| 196 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | 未知 |  | 有 |
| 197 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:776` | `pmd_mkinvalid` | 未知 |  | 有 |
| 198 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:776` | `pmd_mkinvalid` | 未知 |  | 有 |
| 199 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1065` | `pud_wrprotect` | 未知 |  | 有 |
| 200 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkyoung` | 未知 |  | 有 |
| 201 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkyoung` | 未知 |  | 有 |
| 202 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1085` | `pud_mkold` | 未知 |  | 有 |
| 203 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1090` | `pud_mkdirty` | 未知 |  | 有 |
| 204 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1095` | `pud_mkclean` | 未知 |  | 有 |
| 205 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1100` | `pud_mkwrite` | 未知 |  | 有 |
| 206 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:405` | `pte_wrprotect` | 未知 |  | 有 |
| 207 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:434` | `pte_mkclean` | 未知 |  | 有 |
| 208 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:444` | `pte_mkexec` | 未知 |  | 有 |
| 209 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:520` | `pmd_wrprotect` | 未知 |  | 有 |
| 210 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:554` | `pmd_mkclean` | 未知 |  | 有 |
| 211 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:614` | `pud_mkclean` | 未知 |  | 有 |
| 212 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:619` | `pud_wrprotect` | 未知 |  | 有 |
| 213 | 资源状态失配 | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | 未知 |  | 部分 |
| 214 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:232` | `vmemmap_remap_pte` | 未知 |  | 部分 |
| 215 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:259` | `vmemmap_restore_pte` | 未知 |  | 部分 |
| 216 | 资源状态失配 | WK | `arch/arm/mm/init.c:419` | `free_initmem` | 未知 |  | 部分 |
| 217 | 资源状态失配 | WK | `arch/powerpc/mm/book3s64/slice.c:817` | `vma_mmu_pagesize` | 未知 |  | 部分 |
| 218 | 资源状态失配 | WK | `arch/x86/kernel/perf_regs.c:267` | `perf_get_regs_user` | 未知 |  | 部分 |
| 219 | 资源状态失配 | WK | `arch/x86/kernel/uprobes.c:1146` | `set_swbp` | 未知 |  | 部分 |
| 220 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:210` | `pudp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 221 | 资源状态失配 | CTX | `fs/aio.c:1210` | `flush_dcache_folio` | 未知 |  | 有 |
| 222 | 资源状态失配 | CTX | `include/linux/highmem.h:554` | `flush_dcache_page` | 未知 |  | 有 |
| 223 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1724` | `journal_reset` | 未知 |  | 有 |
| 224 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1725` | `journal_reset` | 未知 |  | 有 |
| 225 | 类型或位宽失配 | WT | `fs/proc/vmcore.c:617` | `mmap_vmcore` | 未知 |  | 有 |
| 226 | 类型或位宽失配 | WT | `include/linux/filter.h:803` | `__bpf_prog_run` | 未知 |  | 有 |
| 227 | 类型或位宽失配 | WT | `include/linux/of.h:248` | `of_read_ulong` | 未知 |  | 有 |
| 228 | 类型或位宽失配 | WT | `kernel/bpf/trampoline.c:1373` | `__update_prog_stats` | 未知 |  | 部分 |
| 229 | 类型或位宽失配 | WT | `kernel/rcu/tree.c:2621` | `rcu_do_batch` | 可能不满足 |  | 有 |
| 230 | 类型或位宽失配 | WT | `kernel/watchdog.c:667` | `get_timestamp` | 未知 |  | 部分 |
| 231 | 资源状态失配 | WK | `arch/mips/mm/init.c:499` | `free_initmem` | 未知 |  | 部分 |
| 232 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |
| 233 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |

优先清单（未找到保护且 n_need > 0，38 行）：68, 69, 70, 71, 72, 73, 87, 88, 89, 90, 91, 102, 103, 112, 113, 114, 115, 116, 117, 123, 126, 129, 130, 131, 132, 138, 139, 140, 141, 142, 143, 146, 148, 158, 160, 162, 167, 172
