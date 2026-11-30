# 正式主表（df2908090cda，223 行，两类）

分类按师兄新版 Design 的两类；“原三类”列是 11-28 采用的三类，便于追溯。原行号保留。

| 类 | 原三类 | 引擎 | 行数 |
|---|---|---|---|
| 类型或位宽失配 | 资源格式不匹配 | EC | 4 |
| 类型或位宽失配 | 资源格式不匹配 | WT | 8 |
| 资源状态失配 | 资源检查缺失 | CTX | 3 |
| 资源状态失配 | 资源检查缺失 | EC | 1 |
| 资源状态失配 | 资源检查缺失 | ORD | 58 |
| 资源状态失配 | 资源检查缺失 | P1 | 51 |
| 资源状态失配 | 资源检查缺失 | XA | 1 |
| 资源状态失配 | 资源检查缺失 | XV | 54 |
| 资源状态失配 | 资源更新缺失 | EC | 35 |
| 资源状态失配 | 资源更新缺失 | TLB | 4 |
| 资源状态失配 | 资源更新缺失 | WK | 4 |
| **合计** | | | **223** |

## 类型或位宽失配（12 行）

| 原号 | 原三类 | 子情形 | 对应程度 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 167 | 资源格式不匹配 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/arm/include/asm/pgtable.h:289` | `__swp_entry` | arm |
| 173 | 资源格式不匹配 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:158` | `pfn_pte` | mips |
| 174 | 资源格式不匹配 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:241` | `__swp_entry` | mips |
| 184 | 资源格式不匹配 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | EC | `arch/powerpc/include/asm/nohash/32/pgtable.h:193` | `__swp_entry` | powerpc |
| 214 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/jbd2/journal.c:1719` | `journal_reset` | - |
| 215 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/jbd2/journal.c:1720` | `journal_reset` | - |
| 216 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `fs/proc/vmcore.c:616` | `mmap_vmcore` | - |
| 217 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `include/linux/filter.h:775` | `__bpf_prog_run` | - |
| 218 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | — | WT | `include/linux/of.h:248` | `of_read_ulong` | - |
| 219 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `kernel/bpf/trampoline.c:1321` | `__update_prog_stats` | - |
| 220 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | — | WT | `kernel/rcu/tree.c:2621` | `rcu_do_batch` | - |
| 221 | 资源格式不匹配 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | WT | `kernel/watchdog.c:664` | `get_timestamp` | - |

## 资源状态失配（211 行）

| 原号 | 原三类 | 子情形 | 对应程度 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `fs/dax.c:2011` | `dax_iomap_pmd_fault` | - |
| 2 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `fs/dax.c:2132` | `dax_insert_pfn_mkwrite` | - |
| 3 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | - |
| 4 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | - |
| 5 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | - |
| 6 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1521` | `do_huge_pmd_anonymous_page` | - |
| 7 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1588` | `insert_pmd` | - |
| 8 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:1911` | `copy_huge_pmd` | - |
| 9 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:2439` | `zap_huge_pmd_folio` | - |
| 10 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:3144` | `__split_huge_pmd_locked` | - |
| 11 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/huge_memory.c:3932` | `__folio_freeze_and_split_unmapped` | - |
| 12 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:1853` | `try_collapse_pte_mapped_thp` | - |
| 13 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:2244` | `collapse_file` | - |
| 14 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/khugepaged.c:2677` | `collapse_scan_file` | - |
| 15 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/memory.c:5609` | `do_set_pmd` | - |
| 16 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/migrate_device.c:803` | `migrate_vma_insert_huge_pmd_page` | - |
| 17 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/page_io.c:399` | `swap_zeromap_batch` | - |
| 18 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/rmap.c:1753` | `folio_add_file_rmap_pmd` | - |
| 19 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:672` | `shmem_parse_huge` | - |
| 20 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1609` | `shmem_writeout` | - |
| 21 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1820` | `shmem_hpage_pmd_enabled` | - |
| 22 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:1942` | `shmem_alloc_and_add_folio` | - |
| 23 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/shmem.c:5377` | `shmem_init` | - |
| 24 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap.h:100` | `swp_cluster_offset` | - |
| 25 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap.h:124` | `__swap_offset_to_cluster` | - |
| 26 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_state.c:413` | `__swap_cache_alloc` | - |
| 27 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_state.c:517` | `swap_cache_alloc_folio` | - |
| 28 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | - |
| 29 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | - |
| 30 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | - |
| 31 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:253` | `swap_table_get` | - |
| 32 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | - |
| 33 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | - |
| 34 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | - |
| 35 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:409` | `cluster_offset` | - |
| 36 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:501` | `swap_cluster_assert_empty` | - |
| 37 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:607` | `__free_cluster` | - |
| 38 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:664` | `swap_do_scheduled_discard` | - |
| 39 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:745` | `partial_free_cluster` | - |
| 40 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:761` | `relocate_cluster` | - |
| 41 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:790` | `swap_cluster_setup_bad_slot` | - |
| 42 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:841` | `cluster_reclaim_range` | - |
| 43 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:888` | `cluster_scan_range` | - |
| 44 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:967` | `alloc_swap_scan_cluster` | - |
| 45 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1038` | `swap_reclaim_full_clusters` | - |
| 46 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1466` | `swap_extend_table_alloc` | - |
| 47 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1518` | `swap_extend_table_try_free` | - |
| 48 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1591` | `swap_put_entries_cluster` | - |
| 49 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1697` | `swap_dup_entries_cluster` | - |
| 50 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1741` | `folio_alloc_swap` | - |
| 51 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:1980` | `swap_entry_swapped` | - |
| 52 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2123` | `swap_put_entries_direct` | - |
| 53 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2198` | `swap_free_hibernation_slot` | - |
| 54 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:2711` | `find_next_to_unuse` | - |
| 55 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3026` | `wait_for_allocation` | - |
| 56 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3041` | `free_swap_cluster_info` | - |
| 57 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/swapfile.c:3536` | `setup_swap_clusters_info` | - |
| 58 | 资源检查缺失 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | ORD | `mm/vmscan.c:1062` | `shrink_folio_list` | - |
| 59 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - |
| 60 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `fs/proc/task_mmu.c:1129` | `smaps_pmd_entry` | - |
| 61 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:241` | `userfaultfd_pte_wp` | - |
| 62 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:247` | `userfaultfd_huge_pmd_wp` | - |
| 64 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `include/linux/userfaultfd_k.h:259` | `userfaultfd_huge_pmd_rwp` | - |
| 65 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/damon/vaddr.c:530` | `damos_va_filter_young_match` | - |
| 66 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/damon/vaddr.c:532` | `damos_va_filter_young_match` | - |
| 67 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | - |
| 68 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/gup.c:725` | `follow_huge_pmd` | - |
| 69 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/gup.c:1068` | `get_gate_page` | - |
| 70 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/hmm.c:578` | `hmm_vma_walk_hugetlb_entry` | - |
| 71 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:1609` | `insert_pmd` | - |
| 72 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:2246` | `can_change_pmd_writable` | - |
| 73 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/huge_memory.c:2723` | `change_huge_pmd` | - |
| 74 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3126` | `__split_huge_zero_page_pmd` | - |
| 75 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3130` | `__split_huge_zero_page_pmd` | - |
| 76 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3183` | `__split_huge_pmd_locked` | - |
| 77 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3185` | `__split_huge_pmd_locked` | - |
| 78 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3523` | `__discard_anon_folio_pmd_locked` | - |
| 79 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/huge_memory.c:3555` | `__discard_anon_folio_pmd_locked` | - |
| 80 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/internal.h:422` | `folio_pte_batch_flags` | - |
| 81 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/internal.h:432` | `folio_pte_batch_flags` | - |
| 82 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/internal.h:445` | `folio_pte_batch_flags` | - |
| 83 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/internal.h:447` | `folio_pte_batch_flags` | - |
| 84 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/internal.h:448` | `folio_pte_batch_flags` | - |
| 85 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:1422` | `pmd_needs_soft_dirty_wp` | - |
| 86 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/internal.h:1427` | `pte_needs_soft_dirty_wp` | - |
| 87 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/khugepaged.c:654` | `release_pte_pages` | - |
| 88 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/ksm.c:1464` | `replace_page` | - |
| 89 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:829` | `vm_normal_page` | - |
| 90 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:829` | `vm_normal_page` | - |
| 91 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:873` | `vm_normal_page_pmd` | - |
| 92 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:873` | `vm_normal_page_pmd` | - |
| 93 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/memory.c:2494` | `insert_page_into_pte_locked` | - |
| 94 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/memory.c:2495` | `insert_page_into_pte_locked` | - |
| 95 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:3507` | `apply_to_pmd_range` | - |
| 96 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/memory.c:6214` | `numa_rebuild_large_mapping` | - |
| 97 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/migrate_device.c:1023` | `migrate_vma_insert_page` | - |
| 98 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/migrate_device.c:1093` | `migrate_vma_insert_page` | - |
| 99 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 100 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 101 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | - |
| 102 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/mprotect.c:733` | `prot_none_pte_entry` | - |
| 103 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/mprotect.c:745` | `prot_none_hugetlb_entry` | - |
| 104 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/page_table_check.c:281` | `__page_table_check_pte_clear_range` | - |
| 105 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/pagewalk.c:169` | `walk_pmd_range` | - |
| 106 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/rmap.c:747` | `set_tlb_ubc_flush_pending` | - |
| 107 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/rmap.c:2016` | `try_to_unmap_poisoned_hugetlb_one` | - |
| 108 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/rmap.c:2625` | `try_to_migrate_one` | - |
| 109 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | — | P1 | `mm/rmap.c:2627` | `try_to_migrate_one` | - |
| 110 | 资源检查缺失 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | P1 | `mm/vmscan.c:3443` | `get_pte_pfn` | - |
| 111 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `fs/proc/task_mmu.c:2510` | `make_uffd_wp_pte` | - |
| 112 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | - |
| 113 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 114 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 115 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - |
| 116 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/gup.c:696` | `can_follow_write_pmd` | - |
| 117 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/gup.c:698` | `can_follow_write_pmd` | - |
| 118 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/huge_memory.c:1224` | `maybe_pmd_mkwrite` | - |
| 119 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1613` | `insert_pmd` | - |
| 120 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1840` | `touch_pmd` | - |
| 121 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1868` | `copy_huge_non_present_pmd` | - |
| 122 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1870` | `copy_huge_non_present_pmd` | - |
| 123 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1882` | `copy_huge_non_present_pmd` | - |
| 124 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:1884` | `copy_huge_non_present_pmd` | - |
| 125 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/huge_memory.c:2232` | `can_change_pmd_writable` | - |
| 126 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/huge_memory.c:2236` | `can_change_pmd_writable` | - |
| 127 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/huge_memory.c:5051` | `set_pmd_migration_entry` | - |
| 128 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:5110` | `remove_migration_pmd` | - |
| 129 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/huge_memory.c:5136` | `remove_migration_pmd` | - |
| 130 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:374` | `__pte_batch_clear_ignored` | - |
| 131 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:376` | `__pte_batch_clear_ignored` | - |
| 132 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:378` | `__pte_batch_clear_ignored` | - |
| 133 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:379` | `__pte_batch_clear_ignored` | - |
| 134 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:460` | `folio_pte_batch_flags` | - |
| 135 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:462` | `folio_pte_batch_flags` | - |
| 136 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:486` | `pte_move_swp_offset` | - |
| 137 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/internal.h:488` | `pte_move_swp_offset` | - |
| 138 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/madvise.c:358` | `madvise_folio_pte_batch` | - |
| 139 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/memory.c:956` | `restore_exclusive_pte` | - |
| 140 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/memory.c:2498` | `insert_page_into_pte_locked` | - |
| 141 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/memory.c:4389` | `do_wp_page` | - |
| 142 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/memory.c:4400` | `do_wp_page` | - |
| 143 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/memory.c:4767` | `can_swapin_thp` | - |
| 144 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/memory.c:5070` | `do_swap_page` | - |
| 145 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/migrate.c:328` | `try_to_map_unused_to_zeropage` | - |
| 146 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/migrate.c:395` | `remove_migration_pte` | - |
| 147 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/migrate.c:420` | `remove_migration_pte` | - |
| 148 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | - |
| 149 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/mprotect.c:55` | `maybe_change_pte_writable` | - |
| 150 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | - |
| 151 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/mremap.c:291` | `move_ptes` | - |
| 152 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/rmap.c:986` | `folio_referenced_one` | - |
| 153 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/rmap.c:989` | `folio_referenced_one` | - |
| 154 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/rmap.c:1980` | `folio_unmap_pte_batch` | - |
| 155 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/rmap.c:2133` | `swp_pte_prepare` | - |
| 156 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/swapfile.c:2411` | `pte_same_as_swp` | - |
| 157 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/swapfile.c:2491` | `unuse_pte` | - |
| 158 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | — | XV | `mm/swapfile.c:2510` | `unuse_pte` | - |
| 159 | 资源检查缺失 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | XV | `mm/userfaultfd.c:1454` | `move_swap_pte` | - |
| 160 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/util.c:1570` | `folio_pte_batch` | - |
| 161 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/util.c:1570` | `folio_pte_batch` | - |
| 162 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/vmscan.c:3679` | `walk_pmd_range_locked` | - |
| 163 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/vmscan.c:3691` | `walk_pmd_range_locked` | - |
| 164 | 资源检查缺失 | 经包装函数传入的项，定义域未保证 | 代理证据 | — | XV | `mm/vmscan.c:4279` | `lru_gen_look_around` | - |
| 165 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm |
| 166 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm |
| 168 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:297` | `pte_mkwrite_novma` | hexagon |
| 169 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | — | EC | `arch/hexagon/include/asm/pgtable.h:304` | `pte_mkexec` | hexagon |
| 170 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:409` | `pte_mkyoung` | loongarch |
| 171 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:585` | `pmd_mkyoung` | loongarch |
| 172 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:608` | `pmd_mkinvalid` | loongarch |
| 175 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/mips/include/asm/pgtable.h:377` | `pte_mkwrite_novma` | mips |
| 176 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/mips/include/asm/pgtable.h:385` | `pte_mkdirty` | mips |
| 177 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:598` | `pte_mkwrite_novma` | powerpc |
| 178 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | powerpc |
| 179 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | powerpc |
| 180 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | powerpc |
| 181 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | powerpc |
| 182 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | powerpc |
| 183 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1056` | `pmd_mkwrite_novma` | powerpc |
| 185 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/powerpc/include/asm/nohash/32/pte-8xx.h:87` | `pte_wrprotect` | powerpc |
| 186 | 资源检查缺失 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable-64.h:192` | `pud_leaf` | riscv |
| 187 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | — | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | riscv |
| 188 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | riscv |
| 189 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:780` | `pmd_mkinvalid` | riscv |
| 190 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:780` | `pmd_mkinvalid` | riscv |
| 191 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1062` | `pud_wrprotect` | riscv |
| 192 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1077` | `pud_mkyoung` | riscv |
| 193 | 资源更新缺失 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1077` | `pud_mkyoung` | riscv |
| 194 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1082` | `pud_mkold` | riscv |
| 195 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1087` | `pud_mkdirty` | riscv |
| 196 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1092` | `pud_mkclean` | riscv |
| 197 | 资源更新缺失 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1097` | `pud_mkwrite` | riscv |
| 198 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:401` | `pte_wrprotect` | x86 |
| 199 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:430` | `pte_mkclean` | x86 |
| 200 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | — | EC | `arch/x86/include/asm/pgtable.h:440` | `pte_mkexec` | x86 |
| 201 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:516` | `pmd_wrprotect` | x86 |
| 202 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:550` | `pmd_mkclean` | x86 |
| 203 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:610` | `pud_mkclean` | x86 |
| 204 | 资源更新缺失 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | EC | `arch/x86/include/asm/pgtable.h:615` | `pud_wrprotect` | x86 |
| 205 | 资源更新缺失 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | — | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | - |
| 206 | 资源更新缺失 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | — | TLB | `mm/hugetlb_vmemmap.c:232` | `vmemmap_remap_pte` | - |
| 207 | 资源更新缺失 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | — | TLB | `mm/hugetlb_vmemmap.c:259` | `vmemmap_restore_pte` | - |
| 208 | 资源更新缺失 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | — | TLB | `mm/sparse-vmemmap.c:179` | `vmemmap_pte_populate` | - |
| 209 | 资源更新缺失 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | — | WK | `arch/arm/mm/init.c:419` | `free_initmem` | arm |
| 210 | 资源更新缺失 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | — | WK | `arch/powerpc/mm/book3s64/slice.c:817` | `vma_mmu_pagesize` | powerpc |
| 211 | 资源更新缺失 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | — | WK | `arch/x86/kernel/uprobes.c:1146` | `set_swbp` | x86 |
| 212 | 资源检查缺失 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pudp_huge_get_and_clear_full` | powerpc |
| 213 | 资源检查缺失 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | — | CTX | `fs/aio.c:1200` | `flush_dcache_folio` | sh |
| 222 | 资源更新缺失 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | — | WK | `arch/mips/mm/init.c:499` | `free_initmem` | mips |
| 223 | 资源检查缺失 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | — | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | loongarch |
| 224 | 资源检查缺失 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | — | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv |
