# 主表（新三类，97156a6c355c）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 4 | 0 | 4 |
| 资源格式不匹配 | WT | 0 | 8 | 8 |
| 资源检查缺失 | CTX | 2 | 2 | 4 |
| 资源检查缺失 | EC | 1 | 0 | 1 |
| 资源检查缺失 | ORD | 61 | 0 | 61 |
| 资源检查缺失 | P1 | 56 | 0 | 56 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 55 | 0 | 55 |
| 资源更新缺失 | EC | 35 | 0 | 35 |
| 资源更新缺失 | TLB | 3 | 0 | 3 |
| 资源更新缺失 | WK | 4 | 1 | 5 |
| **合计** | | | | **233** |

## 资源格式不匹配（12 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 175 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/arm/include/asm/pgtable.h:282` | `__swp_entry` | arm |
| 181 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:178` | `pfn_pte` | mips |
| 182 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:203` | `__swp_entry` | mips |
| 185 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:363` | `__swp_entry` | powerpc |
| 223 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1724` | `journal_reset` | - |
| 224 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1725` | `journal_reset` | - |
| 225 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:617` | `mmap_vmcore` | - |
| 226 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:803` | `__bpf_prog_run` | - |
| 227 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:248` | `of_read_ulong` | - |
| 228 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:1373` | `__update_prog_stats` | - |
| 229 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2621` | `rcu_do_batch` | - |
| 230 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:667` | `get_timestamp` | - |

## 资源检查缺失（178 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:2004` | `dax_iomap_pmd_fault` | - |
| 2 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:2125` | `dax_insert_pfn_mkwrite` | - |
| 3 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:333` | `__folio_rmap_sanity_checks` | - |
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:559` | `folio_dup_file_rmap_pmd` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/debug_vm_pgtable.c:1144` | `init_args` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1559` | `do_huge_pmd_anonymous_page` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1626` | `insert_pmd` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1952` | `copy_huge_pmd` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2484` | `zap_huge_pmd_folio` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:3178` | `__split_huge_pmd_locked` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:4123` | `__folio_freeze_split_file` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:941` | `collapse_policy_khugepaged` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:970` | `collapse_policy_madvise` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1837` | `try_collapse_pte_mapped_thp` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2231` | `collapse_file` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2666` | `collapse_scan_file` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:5678` | `do_set_pmd` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/migrate_device.c:805` | `migrate_vma_insert_huge_pmd_page` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/page_io.c:405` | `swap_zeromap_batch` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/rmap.c:1755` | `folio_add_file_rmap_pmd` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:678` | `shmem_parse_huge` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1843` | `shmem_writeout` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2064` | `shmem_hpage_pmd_enabled` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2189` | `shmem_alloc_and_add_folio` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:5662` | `shmem_init` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap.h:100` | `swp_cluster_offset` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap.h:124` | `__swap_offset_to_cluster` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_state.c:431` | `__swap_cache_alloc` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_state.c:537` | `__swap_cache_alloc_folio` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:221` | `__swap_table_set` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:231` | `__swap_table_xchg` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:242` | `__swap_table_get` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:253` | `swap_table_get` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:314` | `__swap_cgroup_set` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swap_table.h:326` | `__swap_cgroup_get` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:178` | `swap_only_has_cache` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:407` | `cluster_offset` | - |
| 38 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:509` | `swap_cluster_assert_empty` | - |
| 39 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:615` | `__free_cluster` | - |
| 40 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:672` | `swap_do_scheduled_discard` | - |
| 41 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:753` | `partial_free_cluster` | - |
| 42 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:769` | `relocate_cluster` | - |
| 43 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:798` | `swap_cluster_setup_bad_slot` | - |
| 44 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:849` | `cluster_reclaim_range` | - |
| 45 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:896` | `cluster_scan_range` | - |
| 46 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:975` | `alloc_swap_scan_cluster` | - |
| 47 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1046` | `swap_reclaim_full_clusters` | - |
| 48 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1472` | `swap_extend_table_alloc` | - |
| 49 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1524` | `swap_extend_table_try_free` | - |
| 50 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1594` | `swap_put_entries_cluster` | - |
| 51 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1700` | `swap_dup_entries_cluster` | - |
| 52 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1745` | `folio_alloc_swap` | - |
| 53 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1999` | `swap_entry_swapped` | - |
| 54 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2142` | `swap_put_entries_direct` | - |
| 55 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2217` | `swap_free_hibernation_slot` | - |
| 56 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2791` | `find_next_to_unuse` | - |
| 57 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3125` | `wait_for_allocation` | - |
| 58 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3140` | `free_swap_cluster_info` | - |
| 59 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3635` | `setup_swap_clusters_info` | - |
| 60 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/vmscan.c:1165` | `shrink_folio_list` | - |
| 61 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/zswap.c:1609` | `zswap_is_present` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:1042` | `smaps_pmd_entry` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:1042` | `smaps_pmd_entry` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:240` | `userfaultfd_pte_wp` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:246` | `userfaultfd_huge_pmd_wp` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:252` | `userfaultfd_pte_rwp` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:258` | `userfaultfd_huge_pmd_rwp` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:130` | `damon_hugetlb_ptep_mkold` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/ops-common.c:145` | `damon_hugetlb_mkold` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/vaddr.c:532` | `damon_va_young_addr` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/vaddr.c:534` | `damon_va_young_addr` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/vaddr.c:732` | `damos_va_filter_young_match` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/vaddr.c:734` | `damos_va_filter_young_match` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:689` | `can_follow_write_pmd` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:725` | `follow_huge_pmd` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:1068` | `get_gate_page` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:578` | `hmm_vma_walk_hugetlb_entry` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1647` | `insert_pmd` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2287` | `can_change_pmd_writable` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2757` | `change_huge_pmd` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3160` | `__split_huge_zero_page_pmd` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3164` | `__split_huge_zero_page_pmd` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3217` | `__split_huge_pmd_locked` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3219` | `__split_huge_pmd_locked` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3567` | `__discard_anon_folio_pmd_locked` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3599` | `__discard_anon_folio_pmd_locked` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:427` | `folio_pte_batch_flags` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:437` | `folio_pte_batch_flags` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:450` | `folio_pte_batch_flags` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:452` | `folio_pte_batch_flags` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:453` | `folio_pte_batch_flags` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1418` | `pmd_needs_soft_dirty_wp` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1423` | `pte_needs_soft_dirty_wp` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:563` | `release_pte_pages` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1466` | `replace_page` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:792` | `vm_normal_page` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:792` | `vm_normal_page` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:836` | `vm_normal_page_pmd` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:836` | `vm_normal_page_pmd` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2458` | `insert_page_into_pte_locked` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2459` | `insert_page_into_pte_locked` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:3570` | `apply_to_pmd_range` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:6283` | `numa_rebuild_large_mapping` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:1025` | `migrate_vma_insert_page` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:1095` | `migrate_vma_insert_page` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:85` | `can_change_shared_pte_writable` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:94` | `can_change_shared_pte_writable` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:733` | `prot_none_pte_entry` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:745` | `prot_none_hugetlb_entry` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:281` | `__page_table_check_pte_clear_range` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:169` | `walk_pmd_range` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:749` | `set_tlb_ubc_flush_pending` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2018` | `try_to_unmap_poisoned_hugetlb_one` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2615` | `try_to_migrate_one` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2617` | `try_to_migrate_one` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3584` | `get_pte_pfn` | - |
| 118 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:2399` | `make_uffd_wp_pte` | - |
| 119 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | - |
| 120 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 121 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 122 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - |
| 123 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:133` | `damon_hugetlb_ptep_mkold` | - |
| 124 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/gup.c:696` | `can_follow_write_pmd` | - |
| 125 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/gup.c:698` | `can_follow_write_pmd` | - |
| 126 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1261` | `maybe_pmd_mkwrite` | - |
| 127 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1651` | `insert_pmd` | - |
| 128 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1881` | `touch_pmd` | - |
| 129 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1909` | `copy_huge_non_present_pmd` | - |
| 130 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1911` | `copy_huge_non_present_pmd` | - |
| 131 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1923` | `copy_huge_non_present_pmd` | - |
| 132 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1925` | `copy_huge_non_present_pmd` | - |
| 133 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/huge_memory.c:2273` | `can_change_pmd_writable` | - |
| 134 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/huge_memory.c:2277` | `can_change_pmd_writable` | - |
| 135 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:5091` | `set_pmd_migration_entry` | - |
| 136 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:5150` | `remove_migration_pmd` | - |
| 137 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:5176` | `remove_migration_pmd` | - |
| 138 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:379` | `__pte_batch_clear_ignored` | - |
| 139 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:381` | `__pte_batch_clear_ignored` | - |
| 140 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:383` | `__pte_batch_clear_ignored` | - |
| 141 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:384` | `__pte_batch_clear_ignored` | - |
| 142 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:465` | `folio_pte_batch_flags` | - |
| 143 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:467` | `folio_pte_batch_flags` | - |
| 144 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:491` | `pte_move_swp_offset` | - |
| 145 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:493` | `pte_move_swp_offset` | - |
| 146 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/madvise.c:359` | `madvise_folio_pte_batch` | - |
| 147 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:919` | `restore_exclusive_pte` | - |
| 148 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:2462` | `insert_page_into_pte_locked` | - |
| 149 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/memory.c:4452` | `do_wp_page` | - |
| 150 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:4463` | `do_wp_page` | - |
| 151 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/memory.c:4830` | `can_swapin_thp` | - |
| 152 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/memory.c:5139` | `do_swap_page` | - |
| 153 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:328` | `try_to_map_unused_to_zeropage` | - |
| 154 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:395` | `remove_migration_pte` | - |
| 155 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:420` | `remove_migration_pte` | - |
| 156 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/mprotect.c:51` | `maybe_change_pte_writable` | - |
| 157 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mprotect.c:55` | `maybe_change_pte_writable` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/mprotect.c:134` | `prot_commit_flush_ptes` | - |
| 159 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mremap.c:291` | `move_ptes` | - |
| 160 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/rmap.c:988` | `folio_referenced_one` | - |
| 161 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/rmap.c:991` | `folio_referenced_one` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/rmap.c:1982` | `folio_unmap_pte_batch` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/rmap.c:2135` | `swp_pte_prepare` | - |
| 164 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:2491` | `pte_same_as_swp` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:2571` | `unuse_pte` | - |
| 166 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:2590` | `unuse_pte` | - |
| 167 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/userfaultfd.c:1426` | `move_swap_pte` | - |
| 168 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/util.c:1659` | `folio_pte_batch` | - |
| 169 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/util.c:1659` | `folio_pte_batch` | - |
| 170 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3818` | `walk_pmd_range_locked` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/vmscan.c:3830` | `walk_pmd_range_locked` | - |
| 172 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层-配置差异 mm/inte） | XV | `mm/vmscan.c:4458` | `lru_gen_look_around` | - |
| 194 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable-64.h:226` | `pud_leaf` | riscv |
| 220 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pudp_huge_get_and_clear_full` | powerpc |
| 221 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1210` | `flush_dcache_folio` | sh |
| 222 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/highmem.h:554` | `flush_dcache_page` | sh |
| 232 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | loongarch |
| 233 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv |

## 资源更新缺失（43 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 173 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm |
| 174 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:217` | `pmd_mkinvalid` | arm |
| 176 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:294` | `pte_mkwrite_novma` | hexagon |
| 177 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:301` | `pte_mkexec` | hexagon |
| 178 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:397` | `pte_mkyoung` | loongarch |
| 179 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:573` | `pmd_mkyoung` | loongarch |
| 180 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:596` | `pmd_mkinvalid` | loongarch |
| 183 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | mips |
| 184 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | mips |
| 186 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:457` | `pte_wrprotect` | powerpc |
| 187 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:487` | `pte_mkwrite_novma` | powerpc |
| 188 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:900` | `pud_mkold` | powerpc |
| 189 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:901` | `pud_wrprotect` | powerpc |
| 190 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:902` | `pud_mkdirty` | powerpc |
| 191 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:903` | `pud_mkclean` | powerpc |
| 192 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:905` | `pud_mkwrite` | powerpc |
| 193 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1049` | `pmd_mkwrite_novma` | powerpc |
| 195 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/riscv/include/asm/pgtable.h:458` | `pte_mkwrite_shstk` | riscv |
| 196 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:475` | `pte_mkyoung` | riscv |
| 197 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:776` | `pmd_mkinvalid` | riscv |
| 198 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:776` | `pmd_mkinvalid` | riscv |
| 199 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1065` | `pud_wrprotect` | riscv |
| 200 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkyoung` | riscv |
| 201 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1080` | `pud_mkyoung` | riscv |
| 202 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1085` | `pud_mkold` | riscv |
| 203 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1090` | `pud_mkdirty` | riscv |
| 204 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1095` | `pud_mkclean` | riscv |
| 205 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:1100` | `pud_mkwrite` | riscv |
| 206 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:405` | `pte_wrprotect` | x86 |
| 207 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:434` | `pte_mkclean` | x86 |
| 208 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/x86/include/asm/pgtable.h:444` | `pte_mkexec` | x86 |
| 209 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:520` | `pmd_wrprotect` | x86 |
| 210 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:554` | `pmd_mkclean` | x86 |
| 211 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:614` | `pud_mkclean` | x86 |
| 212 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:619` | `pud_wrprotect` | x86 |
| 213 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:707` | `__kmap_local_sched_in` | - |
| 214 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:232` | `vmemmap_remap_pte` | - |
| 215 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:259` | `vmemmap_restore_pte` | - |
| 216 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:419` | `free_initmem` | arm |
| 217 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:817` | `vma_mmu_pagesize` | powerpc |
| 218 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/x86/kernel/perf_regs.c:267` | `perf_get_regs_user` | x86 |
| 219 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/x86/kernel/uprobes.c:1146` | `set_swbp` | x86 |
| 231 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:499` | `free_initmem` | mips |
