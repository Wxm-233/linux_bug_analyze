# 主表（新三类，1a087033a6ba）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 5 | 0 | 5 |
| 资源格式不匹配 | WT | 0 | 8 | 8 |
| 资源检查缺失 | CTX | 1 | 2 | 3 |
| 资源检查缺失 | EC | 1 | 0 | 1 |
| 资源检查缺失 | ORD | 58 | 0 | 58 |
| 资源检查缺失 | P1 | 50 | 0 | 50 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 48 | 0 | 48 |
| 资源更新缺失 | EC | 33 | 0 | 33 |
| 资源更新缺失 | TLB | 4 | 0 | 4 |
| 资源更新缺失 | WK | 3 | 2 | 5 |
| **合计** | | | | **233** |

## 资源格式不匹配（13 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 157 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/arm/include/asm/pgtable.h:289` | `__swp_entry` | arm |
| 164 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 165 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:213` | `__swp_entry` | mips |
| 168 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:365` | `__swp_entry` | powerpc |
| 176 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/riscv/include/asm/pgtable.h:330` | `pfn_pte` | riscv |
| 222 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1718` | `journal_reset` | - |
| 223 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1719` | `journal_reset` | - |
| 224 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:616` | `mmap_vmcore` | - |
| 225 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:720` | `__bpf_prog_run` | - |
| 226 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:248` | `of_read_ulong` | - |
| 227 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:1274` | `__update_prog_stats` | - |
| 228 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2616` | `rcu_do_batch` | - |
| 229 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:664` | `get_timestamp` | - |

## 资源检查缺失（161 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:2011` | `dax_iomap_pmd_fault` | - |
| 2 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:2132` | `dax_insert_pfn_mkwrite` | - |
| 3 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | - |
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1477` | `do_huge_pmd_anonymous_page` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1544` | `insert_pmd` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1867` | `copy_huge_pmd` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2361` | `zap_huge_pmd_folio` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:3032` | `__split_huge_pmd_locked` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:3805` | `__folio_freeze_and_split_unmapped` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1858` | `try_collapse_pte_mapped_thp` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2244` | `collapse_file` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2677` | `collapse_scan_file` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:5469` | `do_set_pmd` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/migrate_device.c:792` | `migrate_vma_insert_huge_pmd_page` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/page_io.c:537` | `swap_zeromap_batch` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/rmap.c:1747` | `folio_add_file_rmap_pmd` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:671` | `shmem_parse_huge` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1593` | `shmem_writeout` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1794` | `shmem_hpage_pmd_enabled` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1916` | `shmem_alloc_and_add_folio` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:5342` | `shmem_init` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap.h:86` | `swp_cluster_offset` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap.h:110` | `__swap_offset_to_cluster` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_state.c:407` | `__swap_cache_alloc` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_state.c:511` | `swap_cache_alloc_folio` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:253` | `swap_table_get` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:409` | `cluster_offset` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:501` | `swap_cluster_assert_empty` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:607` | `__free_cluster` | - |
| 38 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:664` | `swap_do_scheduled_discard` | - |
| 39 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:745` | `partial_free_cluster` | - |
| 40 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:761` | `relocate_cluster` | - |
| 41 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:790` | `swap_cluster_setup_bad_slot` | - |
| 42 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:841` | `cluster_reclaim_range` | - |
| 43 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:888` | `cluster_scan_range` | - |
| 44 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:967` | `alloc_swap_scan_cluster` | - |
| 45 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1038` | `swap_reclaim_full_clusters` | - |
| 46 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1460` | `swap_extend_table_alloc` | - |
| 47 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1512` | `swap_extend_table_try_free` | - |
| 48 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1585` | `swap_put_entries_cluster` | - |
| 49 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1691` | `swap_dup_entries_cluster` | - |
| 50 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1735` | `folio_alloc_swap` | - |
| 51 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1974` | `swap_entry_swapped` | - |
| 52 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2117` | `swap_put_entries_direct` | - |
| 53 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2192` | `swap_free_hibernation_slot` | - |
| 54 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2693` | `find_next_to_unuse` | - |
| 55 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3007` | `wait_for_allocation` | - |
| 56 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3022` | `free_swap_cluster_info` | - |
| 57 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3517` | `setup_swap_clusters_info` | - |
| 58 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/vmscan.c:1059` | `shrink_folio_list` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:214` | `userfaultfd_pte_wp` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:220` | `userfaultfd_huge_pmd_wp` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/vaddr.c:554` | `damos_va_filter_young_match` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/vaddr.c:556` | `damos_va_filter_young_match` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:725` | `follow_huge_pmd` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:1068` | `get_gate_page` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:584` | `hmm_vma_walk_hugetlb_entry` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1565` | `insert_pmd` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2196` | `can_change_pmd_writable` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3019` | `__split_huge_zero_page_pmd` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3071` | `__split_huge_pmd_locked` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3073` | `__split_huge_pmd_locked` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3407` | `__discard_anon_folio_pmd_locked` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3439` | `__discard_anon_folio_pmd_locked` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:347` | `folio_pte_batch_flags` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:357` | `folio_pte_batch_flags` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:370` | `folio_pte_batch_flags` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:372` | `folio_pte_batch_flags` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:373` | `folio_pte_batch_flags` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1748` | `pmd_needs_soft_dirty_wp` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1753` | `pte_needs_soft_dirty_wp` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:652` | `release_pte_pages` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1446` | `replace_page` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:770` | `vm_normal_page` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:770` | `vm_normal_page` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:812` | `vm_normal_page_pmd` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:812` | `vm_normal_page_pmd` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2363` | `insert_page_into_pte_locked` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2364` | `insert_page_into_pte_locked` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:3375` | `apply_to_pmd_range` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:6074` | `numa_rebuild_large_mapping` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:404` | `migrate_vma_collect_pmd` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:425` | `migrate_vma_collect_pmd` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:1012` | `migrate_vma_insert_page` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:1082` | `migrate_vma_insert_page` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:697` | `prot_none_pte_entry` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:706` | `prot_none_hugetlb_entry` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:269` | `__page_table_check_pte_clear_range` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:170` | `walk_pmd_range` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:747` | `set_tlb_ubc_flush_pending` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2166` | `try_to_unmap_one` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2572` | `try_to_migrate_one` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2574` | `try_to_migrate_one` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3365` | `get_pte_pfn` | - |
| 109 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:2486` | `make_uffd_wp_pte` | - |
| 110 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:72` | `pte_swp_clear_flags` | - |
| 111 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | - |
| 112 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 113 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 114 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/gup.c:696` | `can_follow_write_pmd` | - |
| 115 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1183` | `maybe_pmd_mkwrite` | - |
| 116 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1569` | `insert_pmd` | - |
| 117 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1796` | `touch_pmd` | - |
| 118 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1824` | `copy_huge_non_present_pmd` | - |
| 119 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1826` | `copy_huge_non_present_pmd` | - |
| 120 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1838` | `copy_huge_non_present_pmd` | - |
| 121 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1840` | `copy_huge_non_present_pmd` | - |
| 122 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/huge_memory.c:2182` | `can_change_pmd_writable` | - |
| 123 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:4898` | `set_pmd_migration_entry` | - |
| 124 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:4958` | `remove_migration_pmd` | - |
| 125 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:4981` | `remove_migration_pmd` | - |
| 126 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:299` | `__pte_batch_clear_ignored` | - |
| 127 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:301` | `__pte_batch_clear_ignored` | - |
| 128 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:303` | `__pte_batch_clear_ignored` | - |
| 129 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:304` | `__pte_batch_clear_ignored` | - |
| 130 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:385` | `folio_pte_batch_flags` | - |
| 131 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:387` | `folio_pte_batch_flags` | - |
| 132 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:411` | `pte_move_swp_offset` | - |
| 133 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:413` | `pte_move_swp_offset` | - |
| 134 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/madvise.c:349` | `madvise_folio_pte_batch` | - |
| 135 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:893` | `restore_exclusive_pte` | - |
| 136 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:2367` | `insert_page_into_pte_locked` | - |
| 137 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:4264` | `do_wp_page` | - |
| 138 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/memory.c:4633` | `can_swapin_thp` | - |
| 139 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/memory.c:4945` | `do_swap_page` | - |
| 140 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:327` | `try_to_map_unused_to_zeropage` | - |
| 141 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:387` | `remove_migration_pte` | - |
| 142 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:408` | `remove_migration_pte` | - |
| 143 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | - |
| 144 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | - |
| 145 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mremap.c:291` | `move_ptes` | - |
| 146 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/rmap.c:985` | `folio_referenced_one` | - |
| 147 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/rmap.c:988` | `folio_referenced_one` | - |
| 148 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/rmap.c:1977` | `folio_unmap_pte_batch` | - |
| 149 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:2398` | `pte_same_as_swp` | - |
| 150 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:2478` | `unuse_pte` | - |
| 151 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:2497` | `unuse_pte` | - |
| 152 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/util.c:1570` | `folio_pte_batch` | - |
| 153 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/util.c:1570` | `folio_pte_batch` | - |
| 154 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3601` | `walk_pmd_range_locked` | - |
| 155 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/vmscan.c:3613` | `walk_pmd_range_locked` | - |
| 156 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/vmscan.c:4204` | `lru_gen_look_around` | - |
| 175 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable-64.h:192` | `pud_leaf` | riscv |
| 220 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pudp_huge_get_and_clear_full` | powerpc |
| 221 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1200` | `flush_dcache_folio` | sh |
| 232 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | loongarch |
| 233 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv |

## 资源更新缺失（42 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 158 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:297` | `pte_mkwrite_novma` | hexagon |
| 159 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:304` | `pte_mkexec` | hexagon |
| 160 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:402` | `pte_mkyoung` | loongarch |
| 161 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:578` | `pmd_mkyoung` | loongarch |
| 162 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:601` | `pmd_mkinvalid` | loongarch |
| 163 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:601` | `pmd_mkinvalid` | loongarch |
| 166 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | mips |
| 167 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | mips |
| 169 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:459` | `pte_wrprotect` | powerpc |
| 170 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | powerpc |
| 171 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | powerpc |
| 172 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | powerpc |
| 173 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | powerpc |
| 174 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | powerpc |
| 177 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | riscv |
| 178 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | riscv |
| 179 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:773` | `pmd_mkinvalid` | riscv |
| 180 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:773` | `pmd_mkinvalid` | riscv |
| 186 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:844` | `pmd_mkyoung` | riscv |
| 189 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/riscv/include/asm/pgtable.h:857` | `pmd_mkwrite_shstk` | riscv |
| 194 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1055` | `pud_wrprotect` | riscv |
| 197 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1070` | `pud_mkyoung` | riscv |
| 198 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1070` | `pud_mkyoung` | riscv |
| 199 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1075` | `pud_mkold` | riscv |
| 201 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkdirty` | riscv |
| 203 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1085` | `pud_mkclean` | riscv |
| 206 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1090` | `pud_mkwrite` | riscv |
| 207 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:401` | `pte_wrprotect` | x86 |
| 208 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:430` | `pte_mkclean` | x86 |
| 209 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:516` | `pmd_wrprotect` | x86 |
| 210 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:550` | `pmd_mkclean` | x86 |
| 211 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:610` | `pud_mkclean` | x86 |
| 212 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:615` | `pud_wrprotect` | x86 |
| 213 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | - |
| 214 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:233` | `vmemmap_remap_pte` | - |
| 215 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:260` | `vmemmap_restore_pte` | - |
| 216 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:177` | `vmemmap_pte_populate` | - |
| 217 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:419` | `free_initmem` | arm |
| 218 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:815` | `vma_mmu_pagesize` | powerpc |
| 219 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/x86/kernel/uprobes.c:1088` | `set_swbp` | x86 |
| 230 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:499` | `free_initmem` | mips |
| 231 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
