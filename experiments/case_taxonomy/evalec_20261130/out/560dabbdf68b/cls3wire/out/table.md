# 主表（新三类，560dabbdf68b）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 1 | 0 | 1 |
| 资源格式不匹配 | WT | 0 | 9 | 9 |
| 资源检查缺失 | CTX | 0 | 6 | 6 |
| 资源检查缺失 | EC | 2 | 0 | 2 |
| 资源检查缺失 | ORD | 29 | 0 | 29 |
| 资源检查缺失 | P1 | 55 | 0 | 55 |
| 资源检查缺失 | XV | 23 | 0 | 23 |
| 资源更新缺失 | EC | 31 | 0 | 31 |
| 资源更新缺失 | TLB | 2 | 0 | 2 |
| **合计** | | | | **158** |

## 资源格式不匹配（10 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 130 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 144 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:576` | `mmap_vmcore` | - |
| 145 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/acct.c:461` | `fill_ac` | - |
| 146 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/acct.c:462` | `fill_ac` | - |
| 147 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | - |
| 148 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:968` | `build_map_info` | - |
| 149 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:150` | `snapshot_read` | - |
| 150 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:180` | `snapshot_write` | - |
| 151 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `lib/test_hmm.c:500` | `dmirror_allocate_chunk` | - |
| 152 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:3033` | `read_swap_header` | - |

## 资源检查缺失（115 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `drivers/base/node.c:369` | `node_read_meminfo` | - |
| 2 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:567` | `__do_huge_pmd_anonymous_page` | - |
| 3 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:696` | `do_huge_pmd_anonymous_page` | - |
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1000` | `copy_huge_pmd` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1642` | `zap_huge_pmd` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2016` | `__split_huge_pmd_locked` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:442` | `hugepage_vma_check` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:591` | `__collapse_huge_page_isolate` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1424` | `collapse_pte_mapped_thp` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1626` | `collapse_file` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1957` | `khugepaged_scan_file` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2047` | `khugepaged_scan_mm_slot` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memcontrol.c:4075` | `memcg_stat_show` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:3708` | `do_set_pmd` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/migrate.c:404` | `migrate_page_move_mapping` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:339` | `lock_cluster` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:441` | `swap_cluster_schedule_discard` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:469` | `swap_do_scheduled_discard` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:536` | `inc_cluster_info_page` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:556` | `dec_cluster_info_page` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:577` | `scan_swap_map_ssd_cluster_conflict` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:600` | `scan_swap_map_try_ssd_cluster` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:760` | `scan_swap_map_slots` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:975` | `swap_alloc_cluster` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1010` | `swap_free_cluster` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1038` | `get_swap_pages` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1370` | `put_swap_page` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1584` | `swap_page_trans_huge_swapped` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3059` | `setup_swap_map_and_extents` | - |
| 30 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:533` | `smaps_pte_entry` | - |
| 31 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:533` | `smaps_pte_entry` | - |
| 32 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:564` | `smaps_pmd_entry` | - |
| 33 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:564` | `smaps_pmd_entry` | - |
| 34 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/userfaultfd.c:334` | `userfaultfd_must_wait` | - |
| 35 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `kernel/events/uprobes.c:197` | `__replace_page` | - |
| 36 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:179` | `pmd_to_hmm_pfn_flags` | - |
| 37 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:202` | `hmm_vma_handle_pmd` | - |
| 38 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:496` | `hmm_vma_walk_hugetlb_entry` | - |
| 39 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:767` | `insert_pfn_pmd` | - |
| 40 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:951` | `follow_devmap_pmd` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:968` | `follow_devmap_pmd` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1801` | `change_huge_pmd` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2099` | `__split_huge_pmd_locked` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2101` | `__split_huge_pmd_locked` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2102` | `__split_huge_pmd_locked` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2103` | `__split_huge_pmd_locked` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2104` | `__split_huge_pmd_locked` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2233` | `__split_huge_pmd` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2947` | `set_pmd_migration_entry` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2949` | `set_pmd_migration_entry` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2951` | `set_pmd_migration_entry` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:565` | `release_pte_pages` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:737` | `__collapse_huge_page_copy` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:740` | `__collapse_huge_page_copy` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1257` | `khugepaged_scan_pmd` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:597` | `vm_normal_page` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:600` | `vm_normal_page` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:608` | `vm_normal_page` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1045` | `copy_pmd_range` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1341` | `zap_pmd_range` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1929` | `insert_pfn` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:1930` | `insert_pfn` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:3641` | `pmd_devmap_trans_unstable` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:4494` | `__handle_mm_fault` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:4498` | `__handle_mm_fault` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:4815` | `follow_pfn` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:4837` | `follow_phys` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:4841` | `follow_phys` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate.c:2880` | `migrate_vma_insert_page` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate.c:2953` | `migrate_vma_insert_page` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:238` | `change_pmd_range` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:250` | `change_pmd_range` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:374` | `prot_none_pte_entry` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:382` | `prot_none_hugetlb_entry` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:286` | `move_page_tables` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:926` | `page_mkclean_one` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:926` | `page_mkclean_one` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:929` | `page_mkclean_one` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:940` | `page_mkclean_one` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:940` | `page_mkclean_one` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1459` | `try_to_unmap_one` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1546` | `try_to_unmap_one` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1558` | `try_to_unmap_one` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1564` | `try_to_unmap_one` | - |
| 85 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1371` | `pte_to_pagemap_entry` | - |
| 86 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1436` | `pagemap_pmd_range` | - |
| 87 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:771` | `insert_pfn_pmd` | - |
| 88 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:1028` | `copy_huge_pmd` | - |
| 89 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1038` | `copy_huge_pmd` | - |
| 90 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1100` | `copy_huge_pmd` | - |
| 91 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1250` | `huge_pmd_set_accessed` | - |
| 92 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1304` | `do_huge_pmd_wp_page` | - |
| 93 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1537` | `do_huge_pmd_numa_page` | - |
| 94 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1817` | `change_huge_pmd` | - |
| 95 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2095` | `__split_huge_pmd_locked` | - |
| 96 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:2973` | `remove_migration_pmd` | - |
| 97 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:1933` | `insert_pfn` | - |
| 98 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:237` | `remove_migration_pte` | - |
| 99 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:252` | `remove_migration_pte` | - |
| 100 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:153` | `change_pte_range` | - |
| 101 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:788` | `page_referenced_one` | - |
| 102 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:802` | `page_referenced_one` | - |
| 103 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:931` | `page_mkclean_one` | - |
| 104 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:945` | `page_mkclean_one` | - |
| 105 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1516` | `try_to_unmap_one` | - |
| 106 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:1537` | `try_to_unmap_one` | - |
| 107 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1892` | `pte_same_as_swp` | - |
| 112 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:407` | `pmd_dirty` | arm64 |
| 129 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | —（这一行没有边界证据） | EC | `arch/arm64/include/asm/pgtable.h:504` | `pmd_leaf` | arm64 |
| 153 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | riscv |
| 154 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | s390 |
| 155 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:3728` | `pte_alloc_one` | arc |
| 156 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:3728` | `pte_alloc_one` | m68k |
| 157 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:3728` | `pte_alloc_one` | s390 |
| 158 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:3728` | `pte_alloc_one` | sparc |

## 资源更新缺失（33 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 108 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm/include/asm/pgtable-3level.h:170` | `pte_mkhuge` | arm |
| 109 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:113` | `pte_dirty` | arm64 |
| 110 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:167` | `pte_wrprotect` | arm64 |
| 111 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:174` | `pte_mkwrite` | arm64 |
| 113 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:407` | `pmd_dirty` | arm64 |
| 114 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:410` | `pmd_wrprotect` | arm64 |
| 115 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:410` | `pmd_wrprotect` | arm64 |
| 116 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:410` | `pmd_wrprotect` | arm64 |
| 117 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:410` | `pmd_wrprotect` | arm64 |
| 118 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:411` | `pmd_mkold` | arm64 |
| 119 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:412` | `pmd_mkwrite` | arm64 |
| 120 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:412` | `pmd_mkwrite` | arm64 |
| 121 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:413` | `pmd_mkclean` | arm64 |
| 122 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:413` | `pmd_mkclean` | arm64 |
| 123 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:414` | `pmd_mkdirty` | arm64 |
| 124 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:415` | `pmd_mkyoung` | arm64 |
| 125 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:417` | `pmd_mkinvalid` | arm64 |
| 126 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:427` | `pmd_write` | arm64 |
| 127 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:434` | `pmd_mkdevmap` | arm64 |
| 128 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:442` | `pfn_pmd` | arm64 |
| 131 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 132 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:305` | `pte_write` | mips |
| 133 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:336` | `pte_mkwrite` | mips |
| 134 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:336` | `pte_mkwrite` | mips |
| 135 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:347` | `pte_mkdirty` | mips |
| 136 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:273` | `pte_mkyoung` | riscv |
| 137 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:183` | `pte_write` | x86 |
| 138 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:334` | `pte_mkclean` | x86 |
| 139 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:344` | `pte_wrprotect` | x86 |
| 140 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:344` | `pte_wrprotect` | x86 |
| 141 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:603` | `pfn_pte` | x86 |
| 142 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:155` | `vmemmap_pte_populate` | - |
| 143 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/vmalloc.c:213` | `vmap_pte_range` | - |
