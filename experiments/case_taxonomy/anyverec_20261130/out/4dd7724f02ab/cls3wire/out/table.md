# 主表（新三类，4dd7724f02ab）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 2 | 0 | 2 |
| 资源格式不匹配 | WT | 3 | 20 | 23 |
| 资源检查缺失 | CTX | 5 | 0 | 5 |
| 资源检查缺失 | EC | 2 | 0 | 2 |
| 资源检查缺失 | ORD | 36 | 0 | 36 |
| 资源检查缺失 | P1 | 113 | 0 | 113 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 99 | 0 | 99 |
| 资源更新缺失 | EC | 25 | 0 | 25 |
| 资源更新缺失 | TLB | 4 | 0 | 4 |
| 资源更新缺失 | WK | 3 | 2 | 5 |
| **合计** | | | | **315** |

## 资源格式不匹配（25 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/iomap/buffered-io.c:1162` | `iomap_write_delalloc_scan` | - |
| 2 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/libfs.c:38` | `simple_getattr` | - |
| 3 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/proc/meminfo.c:30` | `show_val_kb` | - |
| 252 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/arm64/include/asm/pgtable.h:91` | `pfn_pte` | arm64 |
| 264 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 294 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2682` | `ext4_do_writepages` | - |
| 295 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2683` | `ext4_do_writepages` | - |
| 296 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | - |
| 297 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1739` | `journal_reset` | - |
| 298 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1740` | `journal_reset` | - |
| 299 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:597` | `mmap_vmcore` | - |
| 300 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:688` | `__bpf_prog_run` | - |
| 301 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:248` | `of_read_ulong` | - |
| 302 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:894` | `update_prog_stats` | - |
| 303 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:132` | `offset_to_vaddr` | - |
| 304 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:961` | `build_map_info` | - |
| 305 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:154` | `snapshot_read` | - |
| 306 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2540` | `rcu_do_batch` | - |
| 307 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/resource.c:507` | `walk_system_ram_range` | - |
| 308 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:553` | `get_timestamp` | - |
| 309 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/filemap.c:3037` | `mapping_seek_hole_data` | - |
| 310 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:792` | `bdi_set_min_bytes` | - |
| 311 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:811` | `bdi_set_max_bytes` | - |
| 312 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/shmem.c:3268` | `shmem_fallocate` | - |
| 313 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:2978` | `read_swap_header` | - |

## 资源检查缺失（256 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:1809` | `dax_iomap_pmd_fault` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:1930` | `dax_insert_pfn_mkwrite` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:383` | `folio_dup_file_rmap_pmd` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:944` | `__do_huge_pmd_anonymous_page` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1074` | `do_huge_pmd_anonymous_page` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1830` | `zap_huge_pmd` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2380` | `__split_huge_pmd_locked` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:3076` | `split_huge_page_to_list_to_order` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:563` | `__collapse_huge_page_isolate` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:709` | `__collapse_huge_page_copy_succeeded` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1490` | `collapse_pte_mapped_thp` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1805` | `collapse_file` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2229` | `hpage_collapse_scan_file` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2336` | `khugepaged_scan_mm_slot` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2707` | `madvise_collapse` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:4697` | `do_set_pmd` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/rmap.c:1517` | `folio_add_file_rmap_pmd` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:554` | `__shmem_huge_global_enabled` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1761` | `shmem_alloc_and_add_folio` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:4816` | `shmem_init` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:4894` | `shmem_enabled_store` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:4949` | `thpsize_shmem_enabled_store` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:353` | `lock_cluster` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:455` | `swap_cluster_schedule_discard` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:483` | `swap_do_scheduled_discard` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:560` | `add_cluster_info_page` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:590` | `dec_cluster_info_page` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:611` | `scan_swap_map_ssd_cluster_conflict` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:648` | `scan_swap_map_try_ssd_cluster` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:828` | `scan_swap_map_slots` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1059` | `swap_free_cluster` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1381` | `swap_free_nr` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1402` | `put_swap_folio` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3004` | `setup_swap_map_and_extents` | - |
| 38 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:3374` | `__swap_duplicate` | - |
| 39 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/vmscan.c:1039` | `shrink_folio_list` | - |
| 40 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `drivers/vfio/vfio_iommu_type1.c:542` | `follow_fault_pfn` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `drivers/vfio/vfio_iommu_type1.c:545` | `follow_fault_pfn` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/dax.c:1738` | `dax_iomap_pte_fault` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/dax.c:1860` | `dax_iomap_pmd_fault` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:886` | `smaps_pmd_entry` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:886` | `smaps_pmd_entry` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `fs/userfaultfd.c:329` | `userfaultfd_must_wait` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/huge_mm.h:372` | `pmd_trans_huge_lock` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:201` | `userfaultfd_pte_wp` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:207` | `userfaultfd_huge_pmd_wp` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `kernel/events/uprobes.c:195` | `__replace_page` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/ops-common.c:42` | `damon_ptep_mkold` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/ops-common.c:57` | `damon_pmdp_mkold` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/paddr.c:100` | `damon_folio_young_one` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/paddr.c:105` | `damon_folio_young_one` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:664` | `can_follow_write_pmd` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:720` | `follow_huge_pmd` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:1116` | `get_gate_page` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:2984` | `gup_fast_devmap_pmd_leaf` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:509` | `hmm_vma_walk_hugetlb_entry` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1149` | `insert_pfn_pmd` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1328` | `follow_devmap_pmd` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1335` | `follow_devmap_pmd` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1665` | `can_change_pmd_writable` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2258` | `__pmd_trans_huge_lock` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2367` | `__split_huge_zero_page_pmd` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2396` | `__split_huge_pmd_locked` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2418` | `__split_huge_pmd_locked` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2420` | `__split_huge_pmd_locked` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2483` | `__split_huge_pmd_locked` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2487` | `__split_huge_pmd_locked` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2488` | `__split_huge_pmd_locked` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2489` | `__split_huge_pmd_locked` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2490` | `__split_huge_pmd_locked` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2611` | `split_huge_pmd_locked` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2712` | `__discard_anon_folio_pmd_locked` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2740` | `__discard_anon_folio_pmd_locked` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3736` | `set_pmd_migration_entry` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3738` | `set_pmd_migration_entry` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3744` | `set_pmd_migration_entry` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3746` | `set_pmd_migration_entry` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3749` | `set_pmd_migration_entry` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3751` | `set_pmd_migration_entry` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:176` | `folio_pte_batch` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:185` | `folio_pte_batch` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:187` | `folio_pte_batch` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:189` | `folio_pte_batch` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:200` | `folio_pte_batch` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1333` | `pmd_needs_soft_dirty_wp` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:1338` | `pte_needs_soft_dirty_wp` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:532` | `release_pte_pages` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:717` | `__collapse_huge_page_copy_succeeded` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:719` | `__collapse_huge_page_copy_succeeded` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:813` | `__collapse_huge_page_copy` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1305` | `hpage_collapse_scan_pmd` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1317` | `hpage_collapse_scan_pmd` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1330` | `hpage_collapse_scan_pmd` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1402` | `hpage_collapse_scan_pmd` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1274` | `write_protect_page` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1274` | `write_protect_page` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1309` | `write_protect_page` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1409` | `replace_page` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:596` | `vm_normal_page` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:599` | `vm_normal_page` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:607` | `vm_normal_page` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:673` | `vm_normal_page_pmd` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:695` | `vm_normal_page_pmd` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1239` | `copy_pmd_range` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1713` | `zap_pmd_range` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2336` | `insert_pfn` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2337` | `insert_pfn` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2834` | `apply_to_pmd_range` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:5266` | `numa_rebuild_large_mapping` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:6206` | `generic_access_phys` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:6208` | `generic_access_phys` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:199` | `migrate_vma_collect_pmd` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:219` | `migrate_vma_collect_pmd` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:599` | `migrate_vma_insert_page` | - |
| 118 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:667` | `migrate_vma_insert_page` | - |
| 119 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:74` | `can_change_pte_writable` | - |
| 120 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:74` | `can_change_pte_writable` | - |
| 121 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:83` | `can_change_pte_writable` | - |
| 122 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:384` | `change_pmd_range` | - |
| 123 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:552` | `prot_none_pte_entry` | - |
| 124 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:561` | `prot_none_hugetlb_entry` | - |
| 125 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:613` | `move_page_tables` | - |
| 126 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:169` | `__page_table_check_pte_clear` | - |
| 127 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:180` | `__page_table_check_pmd_clear` | - |
| 128 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:225` | `__page_table_check_ptes_set` | - |
| 129 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:225` | `__page_table_check_ptes_set` | - |
| 130 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:246` | `__page_table_check_pmd_set` | - |
| 131 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:247` | `__page_table_check_pmd_set` | - |
| 132 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:272` | `__page_table_check_pte_clear_range` | - |
| 133 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:117` | `walk_pmd_range` | - |
| 134 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/pagewalk.c:777` | `folio_walk_start` | - |
| 135 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/pagewalk.c:789` | `folio_walk_start` | - |
| 136 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/pagewalk.c:815` | `folio_walk_start` | - |
| 137 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/pgtable-generic.c:296` | `__pte_offset_map` | - |
| 138 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:680` | `set_tlb_ubc_flush_pending` | - |
| 139 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:890` | `folio_referenced_one` | - |
| 140 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1040` | `page_vma_mkclean_one` | - |
| 141 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1040` | `page_vma_mkclean_one` | - |
| 142 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1043` | `page_vma_mkclean_one` | - |
| 143 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1054` | `page_vma_mkclean_one` | - |
| 144 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1054` | `page_vma_mkclean_one` | - |
| 145 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1715` | `try_to_unmap_one` | - |
| 146 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1799` | `try_to_unmap_one` | - |
| 147 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:2059` | `try_to_migrate_one` | - |
| 148 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2075` | `try_to_migrate_one` | - |
| 149 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2169` | `try_to_migrate_one` | - |
| 150 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/userfaultfd.c:1682` | `move_pages` | - |
| 151 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3301` | `get_pte_pfn` | - |
| 152 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3319` | `get_pmd_pfn` | - |
| 153 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:823` | `smaps_pte_entry` | - |
| 154 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:869` | `smaps_pmd_entry` | - |
| 155 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `fs/proc/task_mmu.c:1025` | `smaps_hugetlb_range` | - |
| 156 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1719` | `pte_to_pagemap_entry` | - |
| 157 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1723` | `pte_to_pagemap_entry` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `fs/proc/task_mmu.c:1792` | `pagemap_pmd_range` | - |
| 159 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1804` | `pagemap_pmd_range` | - |
| 160 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1900` | `pagemap_hugetlb_range` | - |
| 161 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `fs/proc/task_mmu.c:2111` | `pagemap_page_category` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:2115` | `pagemap_page_category` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:2120` | `pagemap_page_category` | - |
| 164 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:2134` | `make_uffd_wp_pte` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:2137` | `make_uffd_wp_pte` | - |
| 166 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:2175` | `pagemap_thp_category` | - |
| 167 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:2179` | `pagemap_thp_category` | - |
| 168 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:2227` | `pagemap_hugetlb_category` | - |
| 169 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:2229` | `pagemap_hugetlb_category` | - |
| 170 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:2249` | `make_uffd_wp_huge_pte` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `fs/proc/task_mmu.c:2487` | `pagemap_scan_pmd_entry` | - |
| 172 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `fs/proc/task_mmu.c:2505` | `pagemap_scan_pmd_entry` | - |
| 173 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 174 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 175 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - |
| 176 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:77` | `pte_swp_clear_flags` | - |
| 177 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:543` | `pmd_to_swp_entry` | - |
| 178 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:544` | `pmd_to_swp_entry` | - |
| 179 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/damon/ops-common.c:47` | `damon_ptep_mkold` | - |
| 180 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/damon/ops-common.c:62` | `damon_pmdp_mkold` | - |
| 181 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/gup.c:691` | `can_follow_write_pmd` | - |
| 182 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | - |
| 183 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | - |
| 184 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:840` | `maybe_pmd_mkwrite` | - |
| 185 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1153` | `insert_pfn_pmd` | - |
| 186 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1317` | `touch_pmd` | - |
| 187 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1393` | `copy_huge_pmd` | - |
| 188 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1400` | `copy_huge_pmd` | - |
| 189 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1454` | `copy_huge_pmd` | - |
| 190 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/huge_memory.c:1651` | `can_change_pmd_writable` | - |
| 191 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:1871` | `zap_huge_pmd` | - |
| 192 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1913` | `move_soft_dirty_pmd` | - |
| 193 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1999` | `change_huge_pmd` | - |
| 194 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:2014` | `change_huge_pmd` | - |
| 195 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2021` | `change_huge_pmd` | - |
| 196 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2413` | `__split_huge_pmd_locked` | - |
| 197 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2447` | `__split_huge_pmd_locked` | - |
| 198 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2454` | `__split_huge_pmd_locked` | - |
| 199 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/huge_memory.c:3774` | `remove_migration_pmd` | - |
| 200 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:3777` | `remove_migration_pmd` | - |
| 201 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:5304` | `is_hugetlb_entry_migration` | - |
| 202 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:5317` | `is_hugetlb_entry_hwpoisoned` | - |
| 203 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层（体内架构配置）） | XV | `mm/hugetlb.c:5680` | `__unmap_hugepage_range` | - |
| 204 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:6933` | `hugetlb_change_protection` | - |
| 205 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:124` | `__pte_batch_clear_ignored` | - |
| 206 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:126` | `__pte_batch_clear_ignored` | - |
| 207 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:127` | `__pte_batch_clear_ignored` | - |
| 208 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/internal.h:190` | `folio_pte_batch` | - |
| 209 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:235` | `pte_move_swp_offset` | - |
| 210 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:237` | `pte_move_swp_offset` | - |
| 211 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `mm/khugepaged.c:1294` | `hpage_collapse_scan_pmd` | - |
| 212 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/ksm.c:1311` | `write_protect_page` | - |
| 213 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/madvise.c:194` | `swapin_walk_pmd_entry` | - |
| 214 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:732` | `restore_exclusive_pte` | - |
| 215 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:735` | `restore_exclusive_pte` | - |
| 216 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:2340` | `insert_pfn` | - |
| 217 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:3657` | `do_wp_page` | - |
| 218 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/memory.c:4230` | `do_swap_page` | - |
| 219 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/migrate.c:216` | `remove_migration_pte` | - |
| 220 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:221` | `remove_migration_pte` | - |
| 221 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:242` | `remove_migration_pte` | - |
| 222 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/migrate.c:325` | `migration_entry_wait` | - |
| 223 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/migrate.c:362` | `migration_entry_wait_huge` | - |
| 224 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/migrate.c:375` | `pmd_migration_entry_wait` | - |
| 225 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:125` | `mincore_pte_range` | - |
| 226 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:131` | `mincore_pte_range` | - |
| 227 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/mprotect.c:56` | `can_change_pte_writable` | - |
| 228 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mprotect.c:200` | `change_pte_range` | - |
| 229 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:216` | `change_pte_range` | - |
| 230 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:232` | `change_pte_range` | - |
| 231 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/mremap.c:131` | `move_soft_dirty_pte` | - |
| 232 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/page_table_check.c:209` | `page_table_check_pte_flags` | - |
| 233 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/page_table_check.c:234` | `page_table_check_pmd_flags` | - |
| 234 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:63` | `map_pte` | - |
| 235 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:105` | `check_pte` | - |
| 236 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:116` | `check_pte` | - |
| 237 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/page_vma_mapped.c:248` | `page_vma_mapped_walk` | - |
| 238 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:895` | `folio_referenced_one` | - |
| 239 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:899` | `folio_referenced_one` | - |
| 240 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1045` | `page_vma_mkclean_one` | - |
| 241 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1060` | `page_vma_mkclean_one` | - |
| 242 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/rmap.c:2189` | `try_to_migrate_one` | - |
| 243 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:2202` | `try_to_migrate_one` | - |
| 244 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swap_state.c:828` | `swap_vma_readahead` | - |
| 245 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1837` | `pte_same_as_swp` | - |
| 246 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:1910` | `unuse_pte` | - |
| 247 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:1929` | `unuse_pte` | - |
| 248 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1973` | `unuse_pte_range` | - |
| 249 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/userfaultfd.c:210` | `mfill_atomic_install_pte` | - |
| 250 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3485` | `walk_pmd_range_locked` | - |
| 251 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3493` | `walk_pmd_range_locked` | - |
| 279 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:1062` | `pud_present` | x86 |
| 280 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:1078` | `pud_leaf` | x86 |
| 288 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pmdp_huge_get_and_clear_full` | powerpc |
| 289 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1147` | `flush_dcache_folio` | sh |
| 290 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3659` | `__kernel_map_pages` | riscv |
| 291 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv |
| 292 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4726` | `pte_alloc_one` | m68k |
| 293 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4726` | `pte_alloc_one` | sparc |

## 资源更新缺失（34 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 253 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:190` | `pte_mkwrite_novma` | arm64 |
| 254 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:553` | `pmd_mkwrite_novma` | arm64 |
| 255 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:575` | `pmd_mkdevmap` | arm64 |
| 256 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:303` | `pte_mkwrite_novma` | hexagon |
| 257 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:310` | `pte_mkexec` | hexagon |
| 258 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:390` | `pte_mkyoung` | loongarch |
| 259 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:418` | `pte_wrprotect` | loongarch |
| 260 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:438` | `pte_mkdevmap` | loongarch |
| 261 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:530` | `pmd_wrprotect` | loongarch |
| 262 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:568` | `pmd_mkyoung` | loongarch |
| 263 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/loongarch/include/asm/pgtable.h:600` | `pmd_mkinvalid` | loongarch |
| 265 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:322` | `pte_mkwrite_novma` | mips |
| 266 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:333` | `pte_mkdirty` | mips |
| 267 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:452` | `pte_wrprotect` | powerpc |
| 268 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:482` | `pte_mkwrite_novma` | powerpc |
| 269 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:439` | `pte_mkyoung` | riscv |
| 270 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:454` | `pte_mkdevmap` | riscv |
| 271 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:665` | `pmd_mkinvalid` | riscv |
| 272 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:665` | `pmd_mkinvalid` | riscv |
| 273 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:381` | `pte_wrprotect` | x86 |
| 274 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:410` | `pte_mkclean` | x86 |
| 275 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:515` | `pmd_wrprotect` | x86 |
| 276 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:549` | `pmd_mkclean` | x86 |
| 277 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:662` | `pud_mkyoung` | x86 |
| 278 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:662` | `pud_mkyoung` | x86 |
| 281 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:706` | `__kmap_local_sched_in` | - |
| 282 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:233` | `vmemmap_remap_pte` | - |
| 283 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:275` | `vmemmap_restore_pte` | - |
| 284 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | - |
| 285 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:475` | `free_initmem` | arm |
| 286 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:785` | `vma_mmu_pagesize` | powerpc |
| 287 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/s390/pci/pci_irq.c:398` | `arch_teardown_msi_irqs` | s390 |
| 314 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:519` | `free_initmem` | mips |
| 315 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
