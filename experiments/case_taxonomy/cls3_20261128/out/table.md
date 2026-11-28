# 主表（新三类，df2908090cda）

来源：`evid_20261126/out/table.json`，只加分类列，其余不变。分类规则见 `../rules.json`。

## 资源格式不匹配（12 行：原文形态 12）

| 原号 | 优先级 | 子情形 | 对应程度 | 预期方向 | 引擎 | 位置 | 函数 | 架构 | 关键资源 |
|---|---|---|---|---|---|---|---|---|---|
| 167 | 1 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/arm/include/asm/pgtable.h:289` | `__swp_entry` | arm | __swp_entry() 编码的 offset 字段（构建 arm_lpae） |
| 173 | 1 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:158` | `pfn_pte` | mips | pfn_pte() 编码的 pfn 字段（构建 mips32xpa,mips64） |
| 174 | 1 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:241` | `__swp_entry` | mips | __swp_entry() 编码的 offset 字段（构建 mips32xpa,mips64） |
| 184 | 1 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/powerpc/include/asm/nohash/32/pgtable.h:193` | `__swp_entry` | powerpc | __swp_entry() 编码的 offset 字段（构建 ppc44x） |
| 214 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/jbd2/journal.c:1719` | `journal_reset` | - | 赋给 `journal->j_first` 的值 `first` |
| 215 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/jbd2/journal.c:1720` | `journal_reset` | - | 赋给 `journal->j_last` 的值 `last` |
| 216 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/proc/vmcore.c:616` | `mmap_vmcore` | - | 传给 remap_pfn_range() 第 3 个参数的值 `pfn` |
| 217 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `include/linux/filter.h:775` | `__bpf_prog_run` | - | 传给 u64_stats_add() 第 2 个参数的值 `duration` |
| 218 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `include/linux/of.h:248` | `of_read_ulong` | - | 返回值 `of_read_number(cell,size)` |
| 219 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `kernel/bpf/trampoline.c:1321` | `__update_prog_stats` | - | 传给 u64_stats_add() 第 2 个参数的值 `duration` |
| 220 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `kernel/rcu/tree.c:2621` | `rcu_do_batch` | - | 赋给 `tlimit` 的值 `local_clock()+rrn` |
| 221 | 2 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `kernel/watchdog.c:664` | `get_timestamp` | - | 返回值 `running_clock()>>30LL` |

## 资源检查缺失（169 行：原文形态 58、代理证据 107、扩展形态 4）

| 原号 | 优先级 | 子情形 | 对应程度 | 预期方向 | 引擎 | 位置 | 函数 | 架构 | 关键资源 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `fs/dax.c:2011` | `dax_iomap_pmd_fault` | - | 由页大小派生的阶数/大小 PMD_ORDER |
| 2 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `fs/dax.c:2132` | `dax_insert_pfn_mkwrite` | - | 由页大小派生的阶数/大小 PMD_ORDER |
| 3 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、HPAGE_PUD_NR |
| 4 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 5 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER、HPAGE_PUD_ORDER |
| 6 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1521` | `do_huge_pmd_anonymous_page` | - | 由页大小派生的阶数/大小 PMD_ORDER |
| 7 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1588` | `insert_pmd` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 8 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1911` | `copy_huge_pmd` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 9 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:2439` | `zap_huge_pmd_folio` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 10 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:3144` | `__split_huge_pmd_locked` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 11 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:3932` | `__folio_freeze_and_split_unmapped` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER |
| 12 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:1853` | `try_collapse_pte_mapped_thp` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、PMD_ORDER |
| 13 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:2244` | `collapse_file` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、HPAGE_PMD_ORDER |
| 14 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:2677` | `collapse_scan_file` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、HPAGE_PMD_ORDER |
| 15 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/memory.c:5609` | `do_set_pmd` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、PMD_ORDER |
| 16 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/migrate_device.c:803` | `migrate_vma_insert_huge_pmd_page` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR、HPAGE_PMD_ORDER |
| 17 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/page_io.c:399` | `swap_zeromap_batch` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 18 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/rmap.c:1753` | `folio_add_file_rmap_pmd` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 19 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:672` | `shmem_parse_huge` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER |
| 20 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1609` | `shmem_writeout` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER |
| 21 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1820` | `shmem_hpage_pmd_enabled` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER |
| 22 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1942` | `shmem_alloc_and_add_folio` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 23 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:5377` | `shmem_init` | - | 由页大小派生的阶数/大小 HPAGE_PMD_ORDER |
| 24 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap.h:100` | `swp_cluster_offset` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 25 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap.h:124` | `__swap_offset_to_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 26 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_state.c:413` | `__swap_cache_alloc` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 27 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_state.c:517` | `swap_cache_alloc_folio` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 28 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 29 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 30 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 31 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:253` | `swap_table_get` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 32 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 33 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 34 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 35 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:409` | `cluster_offset` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 36 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:501` | `swap_cluster_assert_empty` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 37 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:607` | `__free_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 38 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:664` | `swap_do_scheduled_discard` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 39 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:745` | `partial_free_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 40 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:761` | `relocate_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 41 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:790` | `swap_cluster_setup_bad_slot` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 42 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:841` | `cluster_reclaim_range` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 43 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:888` | `cluster_scan_range` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 44 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:967` | `alloc_swap_scan_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 45 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1038` | `swap_reclaim_full_clusters` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 46 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1466` | `swap_extend_table_alloc` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 47 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1518` | `swap_extend_table_try_free` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 48 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1591` | `swap_put_entries_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 49 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1697` | `swap_dup_entries_cluster` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 50 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1741` | `folio_alloc_swap` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 51 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1980` | `swap_entry_swapped` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 52 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2123` | `swap_put_entries_direct` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 53 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2198` | `swap_free_hibernation_slot` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 54 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2711` | `find_next_to_unuse` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 55 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3026` | `wait_for_allocation` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 56 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3041` | `free_swap_cluster_info` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER |
| 57 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3536` | `setup_swap_clusters_info` | - | 由页大小派生的阶数/大小 SWAPFILE_CLUSTER、SWAP_NR_ORDERS |
| 58 | 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/vmscan.c:1062` | `shrink_folio_list` | - | 由页大小派生的阶数/大小 HPAGE_PMD_NR |
| 59 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - | 页表项 `*pmd`（交给 pmd_dirty()） |
| 60 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - | 页表项 `*pmd`（交给 pmd_young()） |
| 61 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:241` | `userfaultfd_pte_wp` | - | 页表项 `pte`（交给 pte_uffd()） |
| 62 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:247` | `userfaultfd_huge_pmd_wp` | - | 页表项 `pmd`（交给 pmd_uffd()） |
| 63 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:253` | `userfaultfd_pte_rwp` | - | 页表项 `pte`（交给 pte_uffd()） |
| 64 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:259` | `userfaultfd_huge_pmd_rwp` | - | 页表项 `pmd`（交给 pmd_uffd()） |
| 65 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/damon/vaddr.c:530` | `damos_va_filter_young_match` | - | 页表项 `*ptep`（交给 pte_young()） |
| 66 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/damon/vaddr.c:532` | `damos_va_filter_young_match` | - | 页表项 `*pmdp`（交给 pmd_young()） |
| 67 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | - | 页表项 `pmd`（交给 pmd_write()） |
| 68 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/gup.c:725` | `follow_huge_pmd` | - | 页表项 `*pmd`（交给 pmd_write()） |
| 69 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/gup.c:1068` | `get_gate_page` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 70 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/hmm.c:578` | `hmm_vma_walk_hugetlb_entry` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 71 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:1609` | `insert_pmd` | - | 页表项 `*pmd`（交给 pmd_pfn()） |
| 72 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:2246` | `can_change_pmd_writable` | - | 页表项 `pmd`（交给 pmd_dirty()） |
| 73 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:2723` | `change_huge_pmd` | - | 页表项 `*pmd`（交给 pmd_uffd()） |
| 74 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3126` | `__split_huge_zero_page_pmd` | - | 页表项 `*pmd`（交给 pmd_uffd()） |
| 75 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3130` | `__split_huge_zero_page_pmd` | - | 页表项 `*pmd`（交给 pmd_uffd()） |
| 76 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3183` | `__split_huge_pmd_locked` | - | 页表项 `*pmd`（交给 pmd_dirty()） |
| 77 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3185` | `__split_huge_pmd_locked` | - | 页表项 `*pmd`（交给 pmd_young()） |
| 78 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3523` | `__discard_anon_folio_pmd_locked` | - | 页表项 `*pmdp`（交给 pmd_dirty()） |
| 79 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:3555` | `__discard_anon_folio_pmd_locked` | - | 页表项 `*pmdp`（交给 pmd_dirty()） |
| 80 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:422` | `folio_pte_batch_flags` | - | 页表项 `*ptentp`（交给 pte_pfn()） |
| 81 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:432` | `folio_pte_batch_flags` | - | 页表项 `*ptentp`（交给 pte_pfn()） |
| 82 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:445` | `folio_pte_batch_flags` | - | 页表项 `*ptep`（交给 pte_write()） |
| 83 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:447` | `folio_pte_batch_flags` | - | 页表项 `*ptep`（交给 pte_young()） |
| 84 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:448` | `folio_pte_batch_flags` | - | 页表项 `*ptep`（交给 pte_dirty()） |
| 85 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:1422` | `pmd_needs_soft_dirty_wp` | - | 页表项 `pmd`（交给 pmd_soft_dirty()） |
| 86 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:1427` | `pte_needs_soft_dirty_wp` | - | 页表项 `pte`（交给 pte_soft_dirty()） |
| 87 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/khugepaged.c:654` | `release_pte_pages` | - | 页表项 `*_pte`（交给 pte_pfn()） |
| 88 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/ksm.c:1464` | `replace_page` | - | 页表项 `*ptep`（交给 pte_pfn()） |
| 89 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:829` | `vm_normal_page` | - | 页表项 `pte`（交给 pte_special()） |
| 90 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:829` | `vm_normal_page` | - | 页表项 `pte`（交给 pte_pfn()） |
| 91 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:873` | `vm_normal_page_pmd` | - | 页表项 `pmd`（交给 pmd_special()） |
| 92 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:873` | `vm_normal_page_pmd` | - | 页表项 `pmd`（交给 pmd_pfn()） |
| 93 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:2494` | `insert_page_into_pte_locked` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 94 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:2495` | `insert_page_into_pte_locked` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 95 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:3507` | `apply_to_pmd_range` | - | 页表项 `*pmd`（交给 pmd_leaf()） |
| 96 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:6214` | `numa_rebuild_large_mapping` | - | 页表项 `fault_pte`（交给 pte_pfn()） |
| 97 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/migrate_device.c:1023` | `migrate_vma_insert_page` | - | 页表项 `*pmdp`（交给 pmd_leaf()） |
| 98 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/migrate_device.c:1093` | `migrate_vma_insert_page` | - | 页表项 `*ptep`（交给 pte_pfn()） |
| 99 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - | 页表项 `pte`（交给 pte_dirty()） |
| 100 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - | 页表项 `pte`（交给 pte_pfn()） |
| 101 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | - | 页表项 `pte`（交给 pte_dirty()） |
| 102 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:733` | `prot_none_pte_entry` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 103 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:745` | `prot_none_hugetlb_entry` | - | 页表项 `*pte`（交给 pte_pfn()） |
| 104 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/page_table_check.c:281` | `__page_table_check_pte_clear_range` | - | 页表项 `pmd`（交给 pmd_leaf()） |
| 105 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/pagewalk.c:169` | `walk_pmd_range` | - | 页表项 `*pmd`（交给 pmd_leaf()） |
| 106 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/rmap.c:747` | `set_tlb_ubc_flush_pending` | - | 页表项 `pteval`（交给 pte_dirty()） |
| 107 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/rmap.c:2016` | `try_to_unmap_poisoned_hugetlb_one` | - | 页表项 `*pvmw.pte`（交给 pte_pfn()） |
| 108 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/rmap.c:2625` | `try_to_migrate_one` | - | 页表项 `*pvmw.pte`（交给 pte_dirty()） |
| 109 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/rmap.c:2627` | `try_to_migrate_one` | - | 页表项 `*pvmw.pte`（交给 pte_write()） |
| 110 | 1 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/vmscan.c:3443` | `get_pte_pfn` | - | 页表项 `pte`（交给 pte_pfn()） |
| 111 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `fs/proc/task_mmu.c:2510` | `make_uffd_wp_pte` | - | 页表项 `*pte`（交给 pte_mkuffd()） |
| 112 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | - | 页表项 `pte`（交给 pte_swp_exclusive()） |
| 113 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - | 页表项 `pte`（交给 pte_swp_clear_exclusive()） |
| 114 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - | 页表项 `pte`（交给 pte_swp_soft_dirty()） |
| 115 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - | 页表项 `pte`（交给 pte_swp_clear_soft_dirty()） |
| 116 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/gup.c:696` | `can_follow_write_pmd` | - | 页表项 `pmd`（经辅助函数 pmd_needs_soft_dirty_wp() 第 2 个参数传入，pmd_needs_soft_dirty_wp 内部对它调用 pmd_soft_dirty()） |
| 117 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/gup.c:698` | `can_follow_write_pmd` | - | 页表项 `pmd`（经辅助函数 userfaultfd_huge_pmd_wp() 第 2 个参数传入，userfaultfd_huge_pmd_wp 内部对它调用 pmd_uffd()） |
| 118 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1224` | `maybe_pmd_mkwrite` | - | 页表项 `pmd`（经辅助函数 pmd_mkwrite() 第 1 个参数传入，pmd_mkwrite 内部对它调用 pmd_mkwrite_novma()） |
| 119 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1613` | `insert_pmd` | - | 页表项 `*pmd`（交给 pmd_mkyoung()） |
| 120 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1840` | `touch_pmd` | - | 页表项 `*pmd`（交给 pmd_mkyoung()） |
| 121 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1868` | `copy_huge_non_present_pmd` | - | 页表项 `pmd`（交给 pmd_swp_mksoft_dirty()） |
| 122 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1870` | `copy_huge_non_present_pmd` | - | 页表项 `pmd`（交给 pmd_swp_mkuffd()） |
| 123 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1882` | `copy_huge_non_present_pmd` | - | 页表项 `pmd`（交给 pmd_swp_mksoft_dirty()） |
| 124 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1884` | `copy_huge_non_present_pmd` | - | 页表项 `pmd`（交给 pmd_swp_mkuffd()） |
| 125 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:2232` | `can_change_pmd_writable` | - | 页表项 `pmd`（经辅助函数 pmd_needs_soft_dirty_wp() 第 2 个参数传入，pmd_needs_soft_dirty_wp 内部对它调用 pmd_soft_dirty()） |
| 126 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:2236` | `can_change_pmd_writable` | - | 页表项 `pmd`（经辅助函数 userfaultfd_huge_pmd_wp() 第 2 个参数传入，userfaultfd_huge_pmd_wp 内部对它调用 pmd_uffd()） |
| 127 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:5051` | `set_pmd_migration_entry` | - | 页表项 `*pvmw->pmd`（交给 pmd_swp_soft_dirty()） |
| 128 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:5110` | `remove_migration_pmd` | - | 页表项 `*pvmw->pmd`（交给 pmd_swp_soft_dirty()） |
| 129 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:5136` | `remove_migration_pmd` | - | 页表项 `*pvmw->pmd`（交给 pmd_swp_soft_dirty()） |
| 130 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:374` | `__pte_batch_clear_ignored` | - | 页表项 `pte`（交给 pte_mkclean()） |
| 131 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:376` | `__pte_batch_clear_ignored` | - | 页表项 `pte`（交给 pte_clear_soft_dirty()） |
| 132 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:378` | `__pte_batch_clear_ignored` | - | 页表项 `pte`（交给 pte_wrprotect()） |
| 133 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:379` | `__pte_batch_clear_ignored` | - | 页表项 `pte`（交给 pte_mkold()） |
| 134 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:460` | `folio_pte_batch_flags` | - | 页表项 `*ptentp`（交给 pte_mkyoung()） |
| 135 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:462` | `folio_pte_batch_flags` | - | 页表项 `*ptentp`（交给 pte_mkdirty()） |
| 136 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:486` | `pte_move_swp_offset` | - | 页表项 `pte`（交给 pte_swp_soft_dirty()） |
| 137 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:488` | `pte_move_swp_offset` | - | 页表项 `pte`（交给 pte_swp_exclusive()） |
| 138 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/madvise.c:358` | `madvise_folio_pte_batch` | - | 页表项 `*ptentp`（经辅助函数 folio_pte_batch_flags() 第 4 个参数传入，folio_pte_batch_flags 内部对它调用 pte_pfn()） |
| 139 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/memory.c:956` | `restore_exclusive_pte` | - | 页表项 `orig_pte`（交给 pte_swp_soft_dirty()） |
| 140 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/memory.c:2498` | `insert_page_into_pte_locked` | - | 页表项 `*pte`（经辅助函数 maybe_mkwrite() 第 1 个参数传入，maybe_mkwrite 内部对它调用 pte_mkwrite_novma()） |
| 141 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/memory.c:4389` | `do_wp_page` | - | 页表项 `*vmf->pte`（经辅助函数 userfaultfd_pte_wp() 第 2 个参数传入，userfaultfd_pte_wp 内部对它调用 pte_uffd()） |
| 142 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/memory.c:4400` | `do_wp_page` | - | 页表项 `*vmf->pte`（交给 pte_clear_uffd()） |
| 143 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/memory.c:4767` | `can_swapin_thp` | - | 页表项 `*ptep`（经辅助函数 swap_pte_batch() 第 3 个参数传入，swap_pte_batch 内部对它调用 pte_swp_exclusive()） |
| 144 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/memory.c:5070` | `do_swap_page` | - | 页表项 `*folio_ptep`（经辅助函数 swap_pte_batch() 第 3 个参数传入，swap_pte_batch 内部对它调用 pte_swp_exclusive()） |
| 145 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/migrate.c:328` | `try_to_map_unused_to_zeropage` | - | 页表项 `old_pte`（交给 pte_swp_soft_dirty()） |
| 146 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/migrate.c:395` | `remove_migration_pte` | - | 页表项 `*pvmw.pte`（交给 pte_swp_soft_dirty()） |
| 147 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/migrate.c:420` | `remove_migration_pte` | - | 页表项 `*pvmw.pte`（交给 pte_swp_soft_dirty()） |
| 148 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | - | 页表项 `pte`（经辅助函数 pte_needs_soft_dirty_wp() 第 2 个参数传入，pte_needs_soft_dirty_wp 内部对它调用 pte_soft_dirty()） |
| 149 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/mprotect.c:55` | `maybe_change_pte_writable` | - | 页表项 `pte`（经辅助函数 userfaultfd_pte_wp() 第 2 个参数传入，userfaultfd_pte_wp 内部对它调用 pte_uffd()） |
| 150 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | - | 页表项 `ptent`（经辅助函数 pte_mkwrite() 第 1 个参数传入，pte_mkwrite 内部对它调用 pte_mkwrite_novma()） |
| 151 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/mremap.c:291` | `move_ptes` | - | 页表项 `*old_ptep`（经辅助函数 get_and_clear_ptes() 第 3 个参数传入，get_and_clear_ptes 内部对它调用 pte_young()） |
| 152 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/rmap.c:986` | `folio_referenced_one` | - | 页表项 `*pvmw.pte`（经辅助函数 clear_flush_young_ptes_notify() 第 3 个参数传入，clear_flush_young_ptes_notify 内部对它调用 pte_mkold()） |
| 153 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/rmap.c:989` | `folio_referenced_one` | - | 页表项 `*pvmw.pmd`（经辅助函数 pmdp_clear_flush_young_notify() 第 3 个参数传入，pmdp_clear_flush_young_notify 内部对它调用 pmd_mkold()） |
| 154 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/rmap.c:1980` | `folio_unmap_pte_batch` | - | 页表项 `*pvmw->pte`（经辅助函数 folio_pte_batch_flags() 第 3 个参数传入，folio_pte_batch_flags 内部对它调用 pte_young()） |
| 155 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/rmap.c:2133` | `swp_pte_prepare` | - | 页表项 `old_pte`（交给 pte_swp_soft_dirty()） |
| 156 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/swapfile.c:2411` | `pte_same_as_swp` | - | 页表项 `pte`（经辅助函数 pte_swp_clear_flags() 第 1 个参数传入，pte_swp_clear_flags 内部对它调用 pte_swp_clear_exclusive()） |
| 157 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/swapfile.c:2491` | `unuse_pte` | - | 页表项 `*pte`（交给 pte_swp_exclusive()） |
| 158 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/swapfile.c:2510` | `unuse_pte` | - | 页表项 `*pte`（交给 pte_swp_soft_dirty()） |
| 159 | 1 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/userfaultfd.c:1454` | `move_swap_pte` | - | 页表项 `orig_src_pte`（交给 pte_swp_mkuffd()） |
| 160 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/util.c:1570` | `folio_pte_batch` | - | 页表项 `pte`（经辅助函数 folio_pte_batch_flags() 第 4 个参数传入，folio_pte_batch_flags 内部对它调用 pte_pfn()） |
| 161 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/util.c:1570` | `folio_pte_batch` | - | 页表项 `*ptep`（经辅助函数 folio_pte_batch_flags() 第 3 个参数传入，folio_pte_batch_flags 内部对它调用 pte_young()） |
| 162 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/vmscan.c:3679` | `walk_pmd_range_locked` | - | 页表项 `*pmd+i`（经辅助函数 pmdp_test_and_clear_young() 第 3 个参数传入，pmdp_test_and_clear_young 内部对它调用 pmd_mkold()） |
| 163 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/vmscan.c:3691` | `walk_pmd_range_locked` | - | 页表项 `*pmd+i`（经辅助函数 pmdp_test_and_clear_young_notify() 第 3 个参数传入，pmdp_test_and_clear_young_notify 内部对它调用 pmd_mkold()） |
| 164 | 1 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | XV | `mm/vmscan.c:4279` | `lru_gen_look_around` | - | 页表项 `*pte`（经辅助函数 test_and_clear_young_ptes_notify() 第 3 个参数传入，test_and_clear_young_ptes_notify 内部对它调用 pte_mkold()） |
| 186 | 1 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable-64.h:192` | `pud_leaf` | riscv | 经 pud_leaf() 处理后的页表项（构建 riscv64_thp） |
| 212 | 1 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pudp_huge_get_and_clear_full` | powerpc | pudp_huge_get_and_clear_full() 收到的页表项（powerpc 实现） |
| 213 | 1 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | CTX | `fs/aio.c:1200` | `flush_dcache_folio` | sh | 架构钩子 flush_dcache_folio() 的 sh 实现（调用点 fs/aio.c:1200 aio_complete） |
| 223 | 2 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | loongarch | 架构钩子 set_memory_rw() 的 loongarch 实现（调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page） |
| 224 | 2 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv | 架构钩子 set_memory_rw() 的 riscv 实现（调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page） |

## 资源更新缺失（43 行：代理证据 31、扩展形态 12）

| 原号 | 优先级 | 子情形 | 对应程度 | 预期方向 | 引擎 | 位置 | 函数 | 架构 | 关键资源 |
|---|---|---|---|---|---|---|---|---|---|
| 165 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm | 经 pmd_mkinvalid() 处理后的页表项（构建 arm_lpae） |
| 166 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm | 经 pmd_mkinvalid() 处理后的页表项（构建 arm_lpae） |
| 168 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:297` | `pte_mkwrite_novma` | hexagon | 调用 pte_mkwrite_novma() 前后的页表项（构建 hexagon） |
| 169 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:304` | `pte_mkexec` | hexagon | 调用 pte_mkexec() 前后的页表项（构建 hexagon） |
| 170 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:409` | `pte_mkyoung` | loongarch | 调用 pte_mkyoung() 前后的页表项（构建 loongarch） |
| 171 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:585` | `pmd_mkyoung` | loongarch | 调用 pmd_mkyoung() 前后的页表项（构建 loongarch） |
| 172 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:608` | `pmd_mkinvalid` | loongarch | 调用 pmd_mkinvalid() 前后的页表项（构建 loongarch） |
| 175 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/mips/include/asm/pgtable.h:377` | `pte_mkwrite_novma` | mips | 调用 pte_mkwrite_novma() 前后的页表项（构建 mips32,mips32xpa,mips64） |
| 176 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/mips/include/asm/pgtable.h:385` | `pte_mkdirty` | mips | 调用 pte_mkdirty() 前后的页表项（构建 mips32,mips32xpa,mips64） |
| 177 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:598` | `pte_mkwrite_novma` | powerpc | 调用 pte_mkwrite_novma() 前后的页表项（构建 ppc64le,ppc64le_hash） |
| 178 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | powerpc | 经 pud_mkold() 处理后的页表项（构建 ppc64le） |
| 179 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | powerpc | 经 pud_wrprotect() 处理后的页表项（构建 ppc64le） |
| 180 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | powerpc | 经 pud_mkdirty() 处理后的页表项（构建 ppc64le） |
| 181 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | powerpc | 经 pud_mkclean() 处理后的页表项（构建 ppc64le） |
| 182 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | powerpc | 经 pud_mkwrite() 处理后的页表项（构建 ppc64le） |
| 183 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1056` | `pmd_mkwrite_novma` | powerpc | 调用 pmd_mkwrite_novma() 前后的页表项（构建 ppc64le,ppc64le_hash） |
| 185 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/nohash/32/pte-8xx.h:87` | `pte_wrprotect` | powerpc | 调用 pte_wrprotect() 前后的页表项（构建 ppc8xx） |
| 187 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | riscv | 调用 pte_mkwrite_shstk() 前后的页表项（构建 rv32_abi） |
| 188 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | riscv | 调用 pte_mkyoung() 前后的页表项（构建 rv32_abi） |
| 189 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:780` | `pmd_mkinvalid` | riscv | 经 pmd_mkinvalid() 处理后的页表项（构建 riscv64） |
| 190 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:780` | `pmd_mkinvalid` | riscv | 经 pmd_mkinvalid() 处理后的页表项（构建 riscv64） |
| 191 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1062` | `pud_wrprotect` | riscv | 经 pud_wrprotect() 处理后的页表项（构建 riscv64_thp） |
| 192 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1077` | `pud_mkyoung` | riscv | 经 pud_mkyoung() 处理后的页表项（构建 riscv64_thp） |
| 193 | 1 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1077` | `pud_mkyoung` | riscv | 调用 pud_mkyoung() 前后的页表项（构建 riscv64_thp） |
| 194 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1082` | `pud_mkold` | riscv | 经 pud_mkold() 处理后的页表项（构建 riscv64_thp） |
| 195 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1087` | `pud_mkdirty` | riscv | 经 pud_mkdirty() 处理后的页表项（构建 riscv64_thp） |
| 196 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1092` | `pud_mkclean` | riscv | 经 pud_mkclean() 处理后的页表项（构建 riscv64_thp） |
| 197 | 1 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1097` | `pud_mkwrite` | riscv | 经 pud_mkwrite() 处理后的页表项（构建 riscv64_thp） |
| 198 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:401` | `pte_wrprotect` | x86 | 调用 pte_wrprotect() 前后的页表项（构建 i386,i386_pae,x86_64） |
| 199 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:430` | `pte_mkclean` | x86 | 调用 pte_mkclean() 前后的页表项（构建 i386,i386_pae,x86_64） |
| 200 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:440` | `pte_mkexec` | x86 | 调用 pte_mkexec() 前后的页表项（构建 x86_64） |
| 201 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:516` | `pmd_wrprotect` | x86 | 调用 pmd_wrprotect() 前后的页表项（构建 i386_pae,x86_64） |
| 202 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:550` | `pmd_mkclean` | x86 | 调用 pmd_mkclean() 前后的页表项（构建 i386_pae,x86_64） |
| 203 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:610` | `pud_mkclean` | x86 | 调用 pud_mkclean() 前后的页表项（构建 x86_64） |
| 204 | 1 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:615` | `pud_wrprotect` | x86 | 调用 pud_wrprotect() 前后的页表项（构建 x86_64） |
| 205 | 1 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | - | 内核页表的改动：set_pte_at(&init_mm)（建立、改动或释放内核映射） |
| 206 | 1 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | TLB | `mm/hugetlb_vmemmap.c:232` | `vmemmap_remap_pte` | - | 内核页表的改动：set_pte_at(&init_mm)（建立、改动或释放内核映射） |
| 207 | 1 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | TLB | `mm/hugetlb_vmemmap.c:259` | `vmemmap_restore_pte` | - | 内核页表的改动：set_pte_at(&init_mm)（建立、改动或释放内核映射） |
| 208 | 1 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | TLB | `mm/sparse-vmemmap.c:179` | `vmemmap_pte_populate` | - | 内核页表的改动：set_pte_at(&init_mm)（建立、改动或释放内核映射） |
| 209 | 1 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | WK | `arch/arm/mm/init.c:419` | `free_initmem` | arm | 弱定义 free_initmem() 默认实现的效果：调用 free_initmem_default() |
| 210 | 1 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | WK | `arch/powerpc/mm/book3s64/slice.c:817` | `vma_mmu_pagesize` | powerpc | 弱定义 vma_mmu_pagesize() 默认实现的效果：调用 vma_kernel_pagesize() |
| 211 | 1 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | WK | `arch/x86/kernel/uprobes.c:1146` | `set_swbp` | x86 | 弱定义 set_swbp() 默认实现的效果：调用 uprobe_write_opcode() |
| 222 | 2 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | WK | `arch/mips/mm/init.c:499` | `free_initmem` | mips | 弱定义 free_initmem() 默认实现的效果：调用 free_initmem_default() |
