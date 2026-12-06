# 主表（1a087033a6ba，233 行，anyverec3 任意版本）

| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |
|---|---|---|---|---|---|---|---|
| 1 | 资源状态失配 | ORD | `fs/dax.c:2011` | `dax_iomap_pmd_fault` | 未知 |  | 有 |
| 2 | 资源状态失配 | ORD | `fs/dax.c:2132` | `dax_insert_pfn_mkwrite` | 未知 |  | 有 |
| 3 | 资源状态失配 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | 未知 |  | 有 |
| 4 | 资源状态失配 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | 未知 |  | 有 |
| 5 | 资源状态失配 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | 未知 |  | 有 |
| 6 | 资源状态失配 | ORD | `mm/huge_memory.c:1477` | `do_huge_pmd_anonymous_page` | 未知 |  | 有 |
| 7 | 资源状态失配 | ORD | `mm/huge_memory.c:1544` | `insert_pmd` | 未知 |  | 有 |
| 8 | 资源状态失配 | ORD | `mm/huge_memory.c:1867` | `copy_huge_pmd` | 未知 |  | 有 |
| 9 | 资源状态失配 | ORD | `mm/huge_memory.c:2361` | `zap_huge_pmd_folio` | 未知 |  | 有 |
| 10 | 资源状态失配 | ORD | `mm/huge_memory.c:3032` | `__split_huge_pmd_locked` | 未知 |  | 有 |
| 11 | 资源状态失配 | ORD | `mm/huge_memory.c:3805` | `__folio_freeze_and_split_unmapped` | 未知 |  | 有 |
| 12 | 资源状态失配 | ORD | `mm/khugepaged.c:1858` | `try_collapse_pte_mapped_thp` | 未知 |  | 有 |
| 13 | 资源状态失配 | ORD | `mm/khugepaged.c:2244` | `collapse_file` | 未知 |  | 有 |
| 14 | 资源状态失配 | ORD | `mm/khugepaged.c:2677` | `collapse_scan_file` | 未知 |  | 有 |
| 15 | 资源状态失配 | ORD | `mm/memory.c:5469` | `do_set_pmd` | 未知 |  | 有 |
| 16 | 资源状态失配 | ORD | `mm/migrate_device.c:792` | `migrate_vma_insert_huge_pmd_page` | 未知 |  | 有 |
| 17 | 资源状态失配 | ORD | `mm/page_io.c:537` | `swap_zeromap_batch` | 未知 |  | 有 |
| 18 | 资源状态失配 | ORD | `mm/rmap.c:1747` | `folio_add_file_rmap_pmd` | 未知 |  | 有 |
| 19 | 资源状态失配 | ORD | `mm/shmem.c:671` | `shmem_parse_huge` | 未知 |  | 有 |
| 20 | 资源状态失配 | ORD | `mm/shmem.c:1593` | `shmem_writeout` | 未知 |  | 有 |
| 21 | 资源状态失配 | ORD | `mm/shmem.c:1794` | `shmem_hpage_pmd_enabled` | 未知 |  | 有 |
| 22 | 资源状态失配 | ORD | `mm/shmem.c:1916` | `shmem_alloc_and_add_folio` | 未知 |  | 有 |
| 23 | 资源状态失配 | ORD | `mm/shmem.c:5342` | `shmem_init` | 未知 |  | 有 |
| 24 | 资源状态失配 | ORD | `mm/swap.h:86` | `swp_cluster_offset` | 未知 |  | 有 |
| 25 | 资源状态失配 | ORD | `mm/swap.h:110` | `__swap_offset_to_cluster` | 未知 |  | 有 |
| 26 | 资源状态失配 | ORD | `mm/swap_state.c:407` | `__swap_cache_alloc` | 未知 |  | 有 |
| 27 | 资源状态失配 | ORD | `mm/swap_state.c:511` | `swap_cache_alloc_folio` | 未知 |  | 有 |
| 28 | 资源状态失配 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | 未知 |  | 有 |
| 29 | 资源状态失配 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | 未知 |  | 有 |
| 30 | 资源状态失配 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | 未知 |  | 有 |
| 31 | 资源状态失配 | ORD | `mm/swap_table.h:253` | `swap_table_get` | 未知 |  | 有 |
| 32 | 资源状态失配 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | 未知 |  | 有 |
| 33 | 资源状态失配 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | 未知 |  | 有 |
| 34 | 资源状态失配 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | 未知 |  | 有 |
| 35 | 资源状态失配 | ORD | `mm/swapfile.c:409` | `cluster_offset` | 未知 |  | 有 |
| 36 | 资源状态失配 | ORD | `mm/swapfile.c:501` | `swap_cluster_assert_empty` | 未知 |  | 有 |
| 37 | 资源状态失配 | ORD | `mm/swapfile.c:607` | `__free_cluster` | 未知 |  | 有 |
| 38 | 资源状态失配 | ORD | `mm/swapfile.c:664` | `swap_do_scheduled_discard` | 未知 |  | 有 |
| 39 | 资源状态失配 | ORD | `mm/swapfile.c:745` | `partial_free_cluster` | 未知 |  | 有 |
| 40 | 资源状态失配 | ORD | `mm/swapfile.c:761` | `relocate_cluster` | 未知 |  | 有 |
| 41 | 资源状态失配 | ORD | `mm/swapfile.c:790` | `swap_cluster_setup_bad_slot` | 未知 |  | 有 |
| 42 | 资源状态失配 | ORD | `mm/swapfile.c:841` | `cluster_reclaim_range` | 未知 |  | 有 |
| 43 | 资源状态失配 | ORD | `mm/swapfile.c:888` | `cluster_scan_range` | 未知 |  | 有 |
| 44 | 资源状态失配 | ORD | `mm/swapfile.c:967` | `alloc_swap_scan_cluster` | 未知 |  | 有 |
| 45 | 资源状态失配 | ORD | `mm/swapfile.c:1038` | `swap_reclaim_full_clusters` | 未知 |  | 有 |
| 46 | 资源状态失配 | ORD | `mm/swapfile.c:1460` | `swap_extend_table_alloc` | 未知 |  | 有 |
| 47 | 资源状态失配 | ORD | `mm/swapfile.c:1512` | `swap_extend_table_try_free` | 未知 |  | 有 |
| 48 | 资源状态失配 | ORD | `mm/swapfile.c:1585` | `swap_put_entries_cluster` | 未知 |  | 有 |
| 49 | 资源状态失配 | ORD | `mm/swapfile.c:1691` | `swap_dup_entries_cluster` | 未知 |  | 有 |
| 50 | 资源状态失配 | ORD | `mm/swapfile.c:1735` | `folio_alloc_swap` | 未知 |  | 有 |
| 51 | 资源状态失配 | ORD | `mm/swapfile.c:1974` | `swap_entry_swapped` | 未知 |  | 有 |
| 52 | 资源状态失配 | ORD | `mm/swapfile.c:2117` | `swap_put_entries_direct` | 未知 |  | 有 |
| 53 | 资源状态失配 | ORD | `mm/swapfile.c:2192` | `swap_free_hibernation_slot` | 未知 |  | 有 |
| 54 | 资源状态失配 | ORD | `mm/swapfile.c:2693` | `find_next_to_unuse` | 未知 |  | 有 |
| 55 | 资源状态失配 | ORD | `mm/swapfile.c:3007` | `wait_for_allocation` | 未知 |  | 有 |
| 56 | 资源状态失配 | ORD | `mm/swapfile.c:3022` | `free_swap_cluster_info` | 未知 |  | 有 |
| 57 | 资源状态失配 | ORD | `mm/swapfile.c:3517` | `setup_swap_clusters_info` | 未知 |  | 有 |
| 58 | 资源状态失配 | ORD | `mm/vmscan.c:1059` | `shrink_folio_list` | 未知 |  | 有 |
| 59 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 60 | 资源状态失配 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | 未知 | 0 | 部分 |
| 61 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:214` | `userfaultfd_pte_wp` | 未知 | 1 | 有 |
| 62 | 资源状态失配 | P1 | `include/linux/userfaultfd_k.h:220` | `userfaultfd_huge_pmd_wp` | 未知 | 0 | 部分 |
| 63 | 资源状态失配 | P1 | `mm/damon/vaddr.c:554` | `damos_va_filter_young_match` | 未找到保护 | 3 | 有 |
| 64 | 资源状态失配 | P1 | `mm/damon/vaddr.c:556` | `damos_va_filter_young_match` | 未找到保护 | 0 | 部分 |
| 65 | 资源状态失配 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | 已证明满足 | 0 | 部分 |
| 66 | 资源状态失配 | P1 | `mm/gup.c:725` | `follow_huge_pmd` | 已证明满足 | 0 | 部分 |
| 67 | 资源状态失配 | P1 | `mm/gup.c:1068` | `get_gate_page` | 未知 | 2 | 有 |
| 68 | 资源状态失配 | P1 | `mm/hmm.c:584` | `hmm_vma_walk_hugetlb_entry` | 未知 | 1 | 有 |
| 69 | 资源状态失配 | P1 | `mm/huge_memory.c:1565` | `insert_pmd` | 未知 | 0 | 部分 |
| 70 | 资源状态失配 | P1 | `mm/huge_memory.c:2196` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 71 | 资源状态失配 | P1 | `mm/huge_memory.c:3019` | `__split_huge_zero_page_pmd` | 未知 | 0 | 部分 |
| 72 | 资源状态失配 | P1 | `mm/huge_memory.c:3071` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 73 | 资源状态失配 | P1 | `mm/huge_memory.c:3073` | `__split_huge_pmd_locked` | 未知 | 0 | 部分 |
| 74 | 资源状态失配 | P1 | `mm/huge_memory.c:3407` | `__discard_anon_folio_pmd_locked` | 未找到保护 | 0 | 部分 |
| 75 | 资源状态失配 | P1 | `mm/huge_memory.c:3439` | `__discard_anon_folio_pmd_locked` | 未找到保护 | 0 | 部分 |
| 76 | 资源状态失配 | P1 | `mm/internal.h:347` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 77 | 资源状态失配 | P1 | `mm/internal.h:357` | `folio_pte_batch_flags` | 未找到保护 | 1 | 部分 |
| 78 | 资源状态失配 | P1 | `mm/internal.h:370` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 79 | 资源状态失配 | P1 | `mm/internal.h:372` | `folio_pte_batch_flags` | 未找到保护 | 3 | 有 |
| 80 | 资源状态失配 | P1 | `mm/internal.h:373` | `folio_pte_batch_flags` | 未找到保护 | 2 | 有 |
| 81 | 资源状态失配 | P1 | `mm/internal.h:1748` | `pmd_needs_soft_dirty_wp` | 未知 | 0 | 部分 |
| 82 | 资源状态失配 | P1 | `mm/internal.h:1753` | `pte_needs_soft_dirty_wp` | 未知 | 1 | 有 |
| 83 | 资源状态失配 | P1 | `mm/khugepaged.c:652` | `release_pte_pages` | 未知 | 2 | 有 |
| 84 | 资源状态失配 | P1 | `mm/ksm.c:1446` | `replace_page` | 未找到保护 | 0 | 部分 |
| 85 | 资源状态失配 | P1 | `mm/memory.c:770` | `vm_normal_page` | 未知 | 1 | 有 |
| 86 | 资源状态失配 | P1 | `mm/memory.c:770` | `vm_normal_page` | 未知 | 2 | 有 |
| 87 | 资源状态失配 | P1 | `mm/memory.c:812` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 88 | 资源状态失配 | P1 | `mm/memory.c:812` | `vm_normal_page_pmd` | 未知 | 0 | 部分 |
| 89 | 资源状态失配 | P1 | `mm/memory.c:2363` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 90 | 资源状态失配 | P1 | `mm/memory.c:2364` | `insert_page_into_pte_locked` | 未知 | 2 | 有 |
| 91 | 资源状态失配 | P1 | `mm/memory.c:3375` | `apply_to_pmd_range` | 未找到保护 | 0 | 部分 |
| 92 | 资源状态失配 | P1 | `mm/memory.c:6074` | `numa_rebuild_large_mapping` | 未找到保护 | 2 | 有 |
| 93 | 资源状态失配 | P1 | `mm/migrate_device.c:404` | `migrate_vma_collect_pmd` | 未知 | 1 | 有 |
| 94 | 资源状态失配 | P1 | `mm/migrate_device.c:425` | `migrate_vma_collect_pmd` | 未找到保护 | 2 | 有 |
| 95 | 资源状态失配 | P1 | `mm/migrate_device.c:1012` | `migrate_vma_insert_page` | 未知 | 0 | 部分 |
| 96 | 资源状态失配 | P1 | `mm/migrate_device.c:1082` | `migrate_vma_insert_page` | 未知 | 1 | 有 |
| 97 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 98 | 资源状态失配 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 99 | 资源状态失配 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | 未知 | 2 | 有 |
| 100 | 资源状态失配 | P1 | `mm/mprotect.c:697` | `prot_none_pte_entry` | 未知 | 2 | 有 |
| 101 | 资源状态失配 | P1 | `mm/mprotect.c:706` | `prot_none_hugetlb_entry` | 未知 | 2 | 有 |
| 102 | 资源状态失配 | P1 | `mm/page_table_check.c:269` | `__page_table_check_pte_clear_range` | 未找到保护 | 0 | 部分 |
| 103 | 资源状态失配 | P1 | `mm/pagewalk.c:170` | `walk_pmd_range` | 未找到保护 | 0 | 部分 |
| 104 | 资源状态失配 | P1 | `mm/rmap.c:747` | `set_tlb_ubc_flush_pending` | 未找到保护 | 2 | 有 |
| 105 | 资源状态失配 | P1 | `mm/rmap.c:2166` | `try_to_unmap_one` | 未找到保护 | 2 | 有 |
| 106 | 资源状态失配 | P1 | `mm/rmap.c:2572` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 107 | 资源状态失配 | P1 | `mm/rmap.c:2574` | `try_to_migrate_one` | 未找到保护 | 2 | 有 |
| 108 | 资源状态失配 | P1 | `mm/vmscan.c:3365` | `get_pte_pfn` | 未找到保护 | 2 | 有 |
| 109 | 资源状态失配 | XV | `fs/proc/task_mmu.c:2486` | `make_uffd_wp_pte` | 未知 | 1 | 有 |
| 110 | 资源状态失配 | XV | `include/linux/swapops.h:72` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 111 | 资源状态失配 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | 未找到保护 | 0 | 有 |
| 112 | 资源状态失配 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 113 | 资源状态失配 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | 未找到保护 | 0 | 部分 |
| 114 | 资源状态失配 | XV | `mm/gup.c:696` | `can_follow_write_pmd` | 已证明满足 | 0 | 部分 |
| 115 | 资源状态失配 | XV | `mm/huge_memory.c:1183` | `maybe_pmd_mkwrite` | 未找到保护 | 0 | 部分 |
| 116 | 资源状态失配 | XV | `mm/huge_memory.c:1569` | `insert_pmd` | 未知 | 0 | 部分 |
| 117 | 资源状态失配 | XV | `mm/huge_memory.c:1796` | `touch_pmd` | 未知 | 0 | 部分 |
| 118 | 资源状态失配 | XV | `mm/huge_memory.c:1824` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 119 | 资源状态失配 | XV | `mm/huge_memory.c:1826` | `copy_huge_non_present_pmd` | 未找到保护 | 0 | 部分 |
| 120 | 资源状态失配 | XV | `mm/huge_memory.c:1838` | `copy_huge_non_present_pmd` | 未找到保护 | 1 | 部分 |
| 121 | 资源状态失配 | XV | `mm/huge_memory.c:1840` | `copy_huge_non_present_pmd` | 未找到保护 | 0 | 部分 |
| 122 | 资源状态失配 | XV | `mm/huge_memory.c:2182` | `can_change_pmd_writable` | 未知 | 0 | 部分 |
| 123 | 资源状态失配 | XV | `mm/huge_memory.c:4898` | `set_pmd_migration_entry` | 未找到保护 | 0 | 部分 |
| 124 | 资源状态失配 | XV | `mm/huge_memory.c:4958` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 125 | 资源状态失配 | XV | `mm/huge_memory.c:4981` | `remove_migration_pmd` | 未知 | 0 | 部分 |
| 126 | 资源状态失配 | XV | `mm/internal.h:299` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 127 | 资源状态失配 | XV | `mm/internal.h:301` | `__pte_batch_clear_ignored` | 未找到保护 | 1 | 有 |
| 128 | 资源状态失配 | XV | `mm/internal.h:303` | `__pte_batch_clear_ignored` | 未找到保护 | 4 | 有 |
| 129 | 资源状态失配 | XV | `mm/internal.h:304` | `__pte_batch_clear_ignored` | 未找到保护 | 3 | 有 |
| 130 | 资源状态失配 | XV | `mm/internal.h:385` | `folio_pte_batch_flags` | 未找到保护 | 5 | 有 |
| 131 | 资源状态失配 | XV | `mm/internal.h:387` | `folio_pte_batch_flags` | 未找到保护 | 4 | 有 |
| 132 | 资源状态失配 | XV | `mm/internal.h:411` | `pte_move_swp_offset` | 未知 | 0 | 部分 |
| 133 | 资源状态失配 | XV | `mm/internal.h:413` | `pte_move_swp_offset` | 未知 | 0 | 有 |
| 134 | 资源状态失配 | XV | `mm/madvise.c:349` | `madvise_folio_pte_batch` | 未找到保护 | 2 | 有 |
| 135 | 资源状态失配 | XV | `mm/memory.c:893` | `restore_exclusive_pte` | 未知 | 0 | 部分 |
| 136 | 资源状态失配 | XV | `mm/memory.c:2367` | `insert_page_into_pte_locked` | 未找到保护 | 4 | 有 |
| 137 | 资源状态失配 | XV | `mm/memory.c:4264` | `do_wp_page` | 未知 | 1 | 有 |
| 138 | 资源状态失配 | XV | `mm/memory.c:4633` | `can_swapin_thp` | 未知 | 0 | 有 |
| 139 | 资源状态失配 | XV | `mm/memory.c:4945` | `do_swap_page` | 未找到保护 | 0 | 有 |
| 140 | 资源状态失配 | XV | `mm/migrate.c:327` | `try_to_map_unused_to_zeropage` | 未找到保护 | 0 | 部分 |
| 141 | 资源状态失配 | XV | `mm/migrate.c:387` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 142 | 资源状态失配 | XV | `mm/migrate.c:408` | `remove_migration_pte` | 未找到保护 | 0 | 部分 |
| 143 | 资源状态失配 | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | 未知 | 1 | 有 |
| 144 | 资源状态失配 | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | 未找到保护 | 4 | 有 |
| 145 | 资源状态失配 | XV | `mm/mremap.c:291` | `move_ptes` | 未知 | 3 | 有 |
| 146 | 资源状态失配 | XV | `mm/rmap.c:985` | `folio_referenced_one` | 未找到保护 | 2 | 有 |
| 147 | 资源状态失配 | XV | `mm/rmap.c:988` | `folio_referenced_one` | 未找到保护 | 0 | 部分 |
| 148 | 资源状态失配 | XV | `mm/rmap.c:1977` | `folio_unmap_pte_batch` | 未找到保护 | 3 | 有 |
| 149 | 资源状态失配 | XV | `mm/swapfile.c:2398` | `pte_same_as_swp` | 未找到保护 | 0 | 有 |
| 150 | 资源状态失配 | XV | `mm/swapfile.c:2478` | `unuse_pte` | 未找到保护 | 0 | 有 |
| 151 | 资源状态失配 | XV | `mm/swapfile.c:2497` | `unuse_pte` | 未找到保护 | 0 | 部分 |
| 152 | 资源状态失配 | XV | `mm/util.c:1570` | `folio_pte_batch` | 未知 | 2 | 有 |
| 153 | 资源状态失配 | XV | `mm/util.c:1570` | `folio_pte_batch` | 未知 | 3 | 有 |
| 154 | 资源状态失配 | XV | `mm/vmscan.c:3601` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 155 | 资源状态失配 | XV | `mm/vmscan.c:3613` | `walk_pmd_range_locked` | 未找到保护 | 0 | 部分 |
| 156 | 资源状态失配 | XV | `mm/vmscan.c:4204` | `lru_gen_look_around` | 未找到保护 | 2 | 有 |
| 157 | 类型或位宽失配 | EC | `arch/arm/include/asm/pgtable.h:289` | `__swp_entry` | 未知 |  | 有 |
| 158 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:297` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 159 | 资源状态失配 | EC | `arch/hexagon/include/asm/pgtable.h:304` | `pte_mkexec` | 未知 |  | 有 |
| 160 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:402` | `pte_mkyoung` | 未知 |  | 有 |
| 161 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:578` | `pmd_mkyoung` | 未知 |  | 有 |
| 162 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:601` | `pmd_mkinvalid` | 未知 |  | 有 |
| 163 | 资源状态失配 | EC | `arch/loongarch/include/asm/pgtable.h:601` | `pmd_mkinvalid` | 未知 |  | 有 |
| 164 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | 未知 |  | 有 |
| 165 | 类型或位宽失配 | EC | `arch/mips/include/asm/pgtable-32.h:213` | `__swp_entry` | 未知 |  | 有 |
| 166 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | 未知 |  | 有 |
| 167 | 资源状态失配 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | 未知 |  | 有 |
| 168 | 类型或位宽失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:365` | `__swp_entry` | 未知 |  | 有 |
| 169 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:459` | `pte_wrprotect` | 未知 |  | 有 |
| 170 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | 未知 |  | 有 |
| 171 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | 未知 |  | 有 |
| 172 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | 未知 |  | 有 |
| 173 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | 未知 |  | 有 |
| 174 | 资源状态失配 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | 未知 |  | 有 |
| 175 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable-64.h:192` | `pud_leaf` | 未知 |  | 有 |
| 176 | 类型或位宽失配 | EC | `arch/riscv/include/asm/pgtable.h:330` | `pfn_pte` | 未知 |  | 有 |
| 177 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | 未知 |  | 有 |
| 178 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | 未知 |  | 有 |
| 179 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:773` | `pmd_mkinvalid` | 未知 |  | 有 |
| 180 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:773` | `pmd_mkinvalid` | 未知 |  | 有 |
| 181 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:773` | `pmd_mkinvalid` | 未知 |  | 有 |
| 182 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:780` | `pmd_pfn` | 未知 |  | 有 |
| 183 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:787` | `pud_pfn` | 未知 |  | 有 |
| 184 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:839` | `pmd_mkold` | 未知 |  | 有 |
| 185 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:844` | `pmd_mkyoung` | 未知 |  | 有 |
| 186 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:844` | `pmd_mkyoung` | 未知 |  | 有 |
| 187 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:852` | `pmd_mkwrite_novma` | 未知 |  | 有 |
| 188 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:857` | `pmd_mkwrite_shstk` | 未知 |  | 有 |
| 189 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:857` | `pmd_mkwrite_shstk` | 未知 |  | 有 |
| 190 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:862` | `pmd_wrprotect` | 未知 |  | 有 |
| 191 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:867` | `pmd_mkclean` | 未知 |  | 有 |
| 192 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:872` | `pmd_mkdirty` | 未知 |  | 有 |
| 193 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:883` | `pmd_mkspecial` | 未知 |  | 有 |
| 194 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1055` | `pud_wrprotect` | 未知 |  | 有 |
| 195 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1055` | `pud_wrprotect` | 未知 |  | 有 |
| 196 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1070` | `pud_mkyoung` | 未知 |  | 有 |
| 197 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1070` | `pud_mkyoung` | 未知 |  | 有 |
| 198 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1070` | `pud_mkyoung` | 未知 |  | 有 |
| 199 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1075` | `pud_mkold` | 未知 |  | 有 |
| 200 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1075` | `pud_mkold` | 未知 |  | 有 |
| 201 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkdirty` | 未知 |  | 有 |
| 202 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkdirty` | 未知 |  | 有 |
| 203 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1085` | `pud_mkclean` | 未知 |  | 有 |
| 204 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1085` | `pud_mkclean` | 未知 |  | 有 |
| 205 | 未映射 | EC | `arch/riscv/include/asm/pgtable.h:1090` | `pud_mkwrite` | 未知 |  | 有 |
| 206 | 资源状态失配 | EC | `arch/riscv/include/asm/pgtable.h:1090` | `pud_mkwrite` | 未知 |  | 有 |
| 207 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:401` | `pte_wrprotect` | 未知 |  | 有 |
| 208 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:430` | `pte_mkclean` | 未知 |  | 有 |
| 209 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:516` | `pmd_wrprotect` | 未知 |  | 有 |
| 210 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:550` | `pmd_mkclean` | 未知 |  | 有 |
| 211 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:610` | `pud_mkclean` | 未知 |  | 有 |
| 212 | 资源状态失配 | EC | `arch/x86/include/asm/pgtable.h:615` | `pud_wrprotect` | 未知 |  | 有 |
| 213 | 资源状态失配 | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | 未知 |  | 部分 |
| 214 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:233` | `vmemmap_remap_pte` | 未知 |  | 部分 |
| 215 | 资源状态失配 | TLB | `mm/hugetlb_vmemmap.c:260` | `vmemmap_restore_pte` | 未知 |  | 部分 |
| 216 | 资源状态失配 | TLB | `mm/sparse-vmemmap.c:177` | `vmemmap_pte_populate` | 未知 |  | 部分 |
| 217 | 资源状态失配 | WK | `arch/arm/mm/init.c:419` | `free_initmem` | 未知 |  | 部分 |
| 218 | 资源状态失配 | WK | `arch/powerpc/mm/book3s64/slice.c:815` | `vma_mmu_pagesize` | 未知 |  | 部分 |
| 219 | 资源状态失配 | WK | `arch/x86/kernel/uprobes.c:1088` | `set_swbp` | 未知 |  | 部分 |
| 220 | 资源状态失配 | XA | `arch/powerpc/mm/book3s64/pgtable.c:210` | `pudp_huge_get_and_clear_full` | 未知 |  | 部分 |
| 221 | 资源状态失配 | CTX | `fs/aio.c:1200` | `flush_dcache_folio` | 未知 |  | 有 |
| 222 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1718` | `journal_reset` | 未知 |  | 有 |
| 223 | 类型或位宽失配 | WT | `fs/jbd2/journal.c:1719` | `journal_reset` | 未知 |  | 有 |
| 224 | 类型或位宽失配 | WT | `fs/proc/vmcore.c:616` | `mmap_vmcore` | 未知 |  | 有 |
| 225 | 类型或位宽失配 | WT | `include/linux/filter.h:720` | `__bpf_prog_run` | 未知 |  | 有 |
| 226 | 类型或位宽失配 | WT | `include/linux/of.h:248` | `of_read_ulong` | 未知 |  | 有 |
| 227 | 类型或位宽失配 | WT | `kernel/bpf/trampoline.c:1274` | `__update_prog_stats` | 未知 |  | 部分 |
| 228 | 类型或位宽失配 | WT | `kernel/rcu/tree.c:2616` | `rcu_do_batch` | 可能不满足 |  | 有 |
| 229 | 类型或位宽失配 | WT | `kernel/watchdog.c:664` | `get_timestamp` | 未知 |  | 部分 |
| 230 | 资源状态失配 | WK | `arch/mips/mm/init.c:499` | `free_initmem` | 未知 |  | 部分 |
| 231 | 资源状态失配 | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | 未知 |  | 部分 |
| 232 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |
| 233 | 资源状态失配 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | 未知 |  | 有 |

优先清单（未找到保护且 n_need > 0，27 行）：63, 76, 77, 78, 79, 80, 92, 94, 104, 105, 106, 107, 108, 118, 120, 126, 127, 128, 129, 130, 131, 134, 136, 144, 146, 148, 156
