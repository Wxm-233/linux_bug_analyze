# 主表（新三类，c67ddf59ac44）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | WT | 4 | 20 | 24 |
| 资源检查缺失 | CTX | 5 | 0 | 5 |
| 资源检查缺失 | ORD | 36 | 0 | 36 |
| 资源检查缺失 | P1 | 108 | 0 | 108 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 90 | 0 | 90 |
| 资源更新缺失 | TLB | 4 | 0 | 4 |
| 资源更新缺失 | WK | 5 | 2 | 7 |
| **合计** | | | | **275** |

## 资源格式不匹配（24 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/iomap/buffered-io.c:1138` | `iomap_write_delalloc_scan` | - |
| 2 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/libfs.c:38` | `simple_getattr` | - |
| 3 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/proc/meminfo.c:30` | `show_val_kb` | - |
| 4 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `mm/zsmalloc.c:404` | `zs_zpool_total_size` | - |
| 254 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2608` | `ext4_do_writepages` | - |
| 255 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2609` | `ext4_do_writepages` | - |
| 256 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | - |
| 257 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1722` | `journal_reset` | - |
| 258 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1723` | `journal_reset` | - |
| 259 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:595` | `mmap_vmcore` | - |
| 260 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:654` | `__bpf_prog_run` | - |
| 261 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:248` | `of_read_ulong` | - |
| 262 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:891` | `update_prog_stats` | - |
| 263 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:132` | `offset_to_vaddr` | - |
| 264 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:961` | `build_map_info` | - |
| 265 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:154` | `snapshot_read` | - |
| 266 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2167` | `rcu_do_batch` | - |
| 267 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/resource.c:516` | `walk_system_ram_range` | - |
| 268 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:355` | `get_timestamp` | - |
| 269 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/filemap.c:3021` | `mapping_seek_hole_data` | - |
| 270 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:768` | `bdi_set_min_bytes` | - |
| 271 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:787` | `bdi_set_max_bytes` | - |
| 272 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/shmem.c:3115` | `shmem_fallocate` | - |
| 273 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:2899` | `read_swap_header` | - |

## 资源检查缺失（240 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:1809` | `dax_iomap_pmd_fault` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `fs/dax.c:1930` | `dax_insert_pfn_mkwrite` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `include/linux/rmap.h:364` | `folio_dup_file_rmap_pmd` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/filemap.c:3092` | `do_sync_mmap_readahead` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:86` | `__thp_vma_allowable_orders` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:870` | `__do_huge_pmd_anonymous_page` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:997` | `do_huge_pmd_anonymous_page` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1883` | `zap_huge_pmd` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2434` | `__split_huge_pmd_locked` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:3041` | `split_huge_page_to_list_to_order` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:546` | `__collapse_huge_page_isolate` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:691` | `__collapse_huge_page_copy_succeeded` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1482` | `collapse_pte_mapped_thp` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1798` | `collapse_file` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2225` | `hpage_collapse_scan_file` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2333` | `khugepaged_scan_mm_slot` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2705` | `madvise_collapse` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:4573` | `do_set_pmd` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/rmap.c:1493` | `folio_add_file_rmap_pmd` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:546` | `shmem_is_huge` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1614` | `shmem_alloc_hugefolio` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1643` | `shmem_alloc_and_add_folio` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:360` | `lock_cluster` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:462` | `swap_cluster_schedule_discard` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:490` | `swap_do_scheduled_discard` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:565` | `inc_cluster_info_page` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:585` | `dec_cluster_info_page` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:606` | `scan_swap_map_ssd_cluster_conflict` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:629` | `scan_swap_map_try_ssd_cluster` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:808` | `scan_swap_map_slots` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1009` | `swap_alloc_cluster` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1041` | `swap_free_cluster` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1054` | `get_swap_pages` | - |
| 38 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1352` | `put_swap_folio` | - |
| 39 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1523` | `swap_page_trans_huge_swapped` | - |
| 40 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2925` | `setup_swap_map_and_extents` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `drivers/vfio/vfio_iommu_type1.c:542` | `follow_fault_pfn` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `drivers/vfio/vfio_iommu_type1.c:545` | `follow_fault_pfn` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/dax.c:1738` | `dax_iomap_pte_fault` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/dax.c:1860` | `dax_iomap_pmd_fault` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:602` | `smaps_pmd_entry` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:602` | `smaps_pmd_entry` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `fs/proc/task_mmu.c:2178` | `pagemap_scan_pmd_entry` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `fs/proc/task_mmu.c:2194` | `pagemap_scan_pmd_entry` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `fs/userfaultfd.c:343` | `userfaultfd_must_wait` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/huge_mm.h:322` | `pmd_trans_huge_lock` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:201` | `userfaultfd_pte_wp` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:207` | `userfaultfd_huge_pmd_wp` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `kernel/events/uprobes.c:195` | `__replace_page` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/ops-common.c:42` | `damon_ptep_mkold` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/ops-common.c:57` | `damon_pmdp_mkold` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/paddr.c:92` | `__damon_pa_young` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/damon/paddr.c:97` | `__damon_pa_young` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/gup.c:900` | `get_gate_page` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:2724` | `__gup_device_huge_pmd` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:514` | `hmm_vma_walk_hugetlb_entry` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1068` | `insert_pfn_pmd` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1247` | `follow_devmap_pmd` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1254` | `follow_devmap_pmd` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1613` | `can_change_pmd_writable` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1627` | `can_change_pmd_writable` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2312` | `__pmd_trans_huge_lock` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2421` | `__split_huge_zero_page_pmd` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2450` | `__split_huge_pmd_locked` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2472` | `__split_huge_pmd_locked` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2474` | `__split_huge_pmd_locked` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2534` | `__split_huge_pmd_locked` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2538` | `__split_huge_pmd_locked` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2539` | `__split_huge_pmd_locked` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2540` | `__split_huge_pmd_locked` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2541` | `__split_huge_pmd_locked` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2668` | `__split_huge_pmd` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3698` | `set_pmd_migration_entry` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3700` | `set_pmd_migration_entry` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3706` | `set_pmd_migration_entry` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3708` | `set_pmd_migration_entry` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3711` | `set_pmd_migration_entry` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3713` | `set_pmd_migration_entry` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:144` | `folio_pte_batch` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/internal.h:153` | `folio_pte_batch` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/internal.h:164` | `folio_pte_batch` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:515` | `release_pte_pages` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:699` | `__collapse_huge_page_copy_succeeded` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:701` | `__collapse_huge_page_copy_succeeded` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:799` | `__collapse_huge_page_copy` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1304` | `hpage_collapse_scan_pmd` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1316` | `hpage_collapse_scan_pmd` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1329` | `hpage_collapse_scan_pmd` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1394` | `hpage_collapse_scan_pmd` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1306` | `write_protect_page` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1306` | `write_protect_page` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1341` | `write_protect_page` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1442` | `replace_page` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:585` | `vm_normal_page` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:588` | `vm_normal_page` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:596` | `vm_normal_page` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:659` | `vm_normal_page_pmd` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:681` | `vm_normal_page_pmd` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1225` | `copy_pmd_range` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1697` | `zap_pmd_range` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2284` | `insert_pfn` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:2285` | `insert_pfn` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2779` | `apply_to_pmd_range` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5952` | `follow_pfn` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5974` | `follow_phys` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5978` | `follow_phys` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:6020` | `generic_access_phys` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:6022` | `generic_access_phys` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mempolicy.c:512` | `queue_folios_pmd` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:199` | `migrate_vma_collect_pmd` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:219` | `migrate_vma_collect_pmd` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:597` | `migrate_vma_insert_page` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:665` | `migrate_vma_insert_page` | - |
| 118 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:55` | `can_change_pte_writable` | - |
| 119 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:80` | `can_change_pte_writable` | - |
| 120 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:392` | `change_pmd_range` | - |
| 121 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:549` | `prot_none_pte_entry` | - |
| 122 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/mprotect.c:558` | `prot_none_hugetlb_entry` | - |
| 123 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:613` | `move_page_tables` | - |
| 124 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:158` | `__page_table_check_pte_clear` | - |
| 125 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:169` | `__page_table_check_pmd_clear` | - |
| 126 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:196` | `__page_table_check_ptes_set` | - |
| 127 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:196` | `__page_table_check_ptes_set` | - |
| 128 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:207` | `__page_table_check_pmd_set` | - |
| 129 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:208` | `__page_table_check_pmd_set` | - |
| 130 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:233` | `__page_table_check_pte_clear_range` | - |
| 131 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:154` | `walk_pmd_range` | - |
| 132 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/pgtable-generic.c:294` | `__pte_offset_map` | - |
| 133 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:680` | `set_tlb_ubc_flush_pending` | - |
| 134 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:872` | `folio_referenced_one` | - |
| 135 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1022` | `page_vma_mkclean_one` | - |
| 136 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1022` | `page_vma_mkclean_one` | - |
| 137 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1025` | `page_vma_mkclean_one` | - |
| 138 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1036` | `page_vma_mkclean_one` | - |
| 139 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1036` | `page_vma_mkclean_one` | - |
| 140 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1682` | `try_to_unmap_one` | - |
| 141 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1770` | `try_to_unmap_one` | - |
| 142 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:2023` | `try_to_migrate_one` | - |
| 143 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2039` | `try_to_migrate_one` | - |
| 144 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:2133` | `try_to_migrate_one` | - |
| 145 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/userfaultfd.c:1655` | `move_pages` | - |
| 146 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/userfaultfd.c:1664` | `move_pages` | - |
| 147 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3265` | `get_pte_pfn` | - |
| 148 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3283` | `get_pmd_pfn` | - |
| 149 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:540` | `smaps_pte_entry` | - |
| 150 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:584` | `smaps_pmd_entry` | - |
| 151 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `fs/proc/task_mmu.c:735` | `smaps_hugetlb_range` | - |
| 152 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1421` | `pte_to_pagemap_entry` | - |
| 153 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1425` | `pte_to_pagemap_entry` | - |
| 154 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `fs/proc/task_mmu.c:1491` | `pagemap_pmd_range` | - |
| 155 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1505` | `pagemap_pmd_range` | - |
| 156 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1592` | `pagemap_hugetlb_range` | - |
| 157 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `fs/proc/task_mmu.c:1803` | `pagemap_page_category` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1807` | `pagemap_page_category` | - |
| 159 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1812` | `pagemap_page_category` | - |
| 160 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1869` | `pagemap_thp_category` | - |
| 161 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:1873` | `pagemap_thp_category` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1921` | `pagemap_hugetlb_category` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1923` | `pagemap_hugetlb_category` | - |
| 164 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1943` | `make_uffd_wp_huge_pte` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 166 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 167 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - |
| 168 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:77` | `pte_swp_clear_flags` | - |
| 169 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:513` | `pmd_to_swp_entry` | - |
| 170 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:514` | `pmd_to_swp_entry` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/damon/ops-common.c:47` | `damon_ptep_mkold` | - |
| 172 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/damon/ops-common.c:62` | `damon_pmdp_mkold` | - |
| 173 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | - |
| 174 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | - |
| 175 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:765` | `maybe_pmd_mkwrite` | - |
| 176 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1072` | `insert_pfn_pmd` | - |
| 177 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1236` | `touch_pmd` | - |
| 178 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1312` | `copy_huge_pmd` | - |
| 179 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1319` | `copy_huge_pmd` | - |
| 180 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1373` | `copy_huge_pmd` | - |
| 181 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:1924` | `zap_huge_pmd` | - |
| 182 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1966` | `move_soft_dirty_pmd` | - |
| 183 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:2052` | `change_huge_pmd` | - |
| 184 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:2067` | `change_huge_pmd` | - |
| 185 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2074` | `change_huge_pmd` | - |
| 186 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2467` | `__split_huge_pmd_locked` | - |
| 187 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2522` | `__split_huge_pmd_locked` | - |
| 188 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2529` | `__split_huge_pmd_locked` | - |
| 189 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/huge_memory.c:3736` | `remove_migration_pmd` | - |
| 190 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:3739` | `remove_migration_pmd` | - |
| 191 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:5348` | `is_hugetlb_entry_migration` | - |
| 192 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:5361` | `is_hugetlb_entry_hwpoisoned` | - |
| 193 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层（体内架构配置）） | XV | `mm/hugetlb.c:5725` | `__unmap_hugepage_range` | - |
| 194 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:6495` | `hugetlb_fault` | - |
| 195 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:7025` | `hugetlb_change_protection` | - |
| 196 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:100` | `__pte_batch_clear_ignored` | - |
| 197 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:102` | `__pte_batch_clear_ignored` | - |
| 198 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/internal.h:103` | `__pte_batch_clear_ignored` | - |
| 199 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 mm/internal.） | XV | `mm/internal.h:154` | `folio_pte_batch` | - |
| 200 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（体内架构配置） incl） | XV | `mm/khugepaged.c:1293` | `hpage_collapse_scan_pmd` | - |
| 201 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/ksm.c:1343` | `write_protect_page` | - |
| 202 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/madvise.c:194` | `swapin_walk_pmd_entry` | - |
| 203 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5914` | `mc_handle_swap_pte` | - |
| 204 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:6121` | `get_mctgt_type` | - |
| 205 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:718` | `restore_exclusive_pte` | - |
| 206 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:721` | `restore_exclusive_pte` | - |
| 207 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:2288` | `insert_pfn` | - |
| 208 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/memory.c:3588` | `do_wp_page` | - |
| 209 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/migrate.c:215` | `remove_migration_pte` | - |
| 210 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:220` | `remove_migration_pte` | - |
| 211 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/migrate.c:241` | `remove_migration_pte` | - |
| 212 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/migrate.c:324` | `migration_entry_wait` | - |
| 213 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/migrate.c:361` | `migration_entry_wait_huge` | - |
| 214 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/migrate.c:374` | `pmd_migration_entry_wait` | - |
| 215 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:125` | `mincore_pte_range` | - |
| 216 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:131` | `mincore_pte_range` | - |
| 217 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mprotect.c:197` | `change_pte_range` | - |
| 218 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:213` | `change_pte_range` | - |
| 219 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:229` | `change_pte_range` | - |
| 220 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/mremap.c:131` | `move_soft_dirty_pte` | - |
| 221 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:63` | `map_pte` | - |
| 222 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:105` | `check_pte` | - |
| 223 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:116` | `check_pte` | - |
| 224 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/page_vma_mapped.c:248` | `page_vma_mapped_walk` | - |
| 225 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:877` | `folio_referenced_one` | - |
| 226 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:881` | `folio_referenced_one` | - |
| 227 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1027` | `page_vma_mkclean_one` | - |
| 228 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1042` | `page_vma_mkclean_one` | - |
| 229 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/rmap.c:2153` | `try_to_migrate_one` | - |
| 230 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:2166` | `try_to_migrate_one` | - |
| 231 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swap_state.c:848` | `swap_vma_readahead` | - |
| 232 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1750` | `pte_same_as_swp` | - |
| 233 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:1823` | `unuse_pte` | - |
| 234 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/swapfile.c:1832` | `unuse_pte` | - |
| 235 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1876` | `unuse_pte_range` | - |
| 236 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/userfaultfd.c:212` | `mfill_atomic_install_pte` | - |
| 237 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3449` | `walk_pmd_range_locked` | - |
| 238 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3457` | `walk_pmd_range_locked` | - |
| 248 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pmdp_huge_get_and_clear_full` | powerpc |
| 249 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1153` | `flush_dcache_page` | sh |
| 250 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3758` | `__kernel_map_pages` | riscv |
| 251 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:71` | `set_memory_rw` | riscv |
| 252 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4601` | `pte_alloc_one` | m68k |
| 253 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4601` | `pte_alloc_one` | sparc |

## 资源更新缺失（11 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 239 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:695` | `__kmap_local_sched_in` | - |
| 240 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:228` | `vmemmap_remap_pte` | - |
| 241 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:270` | `vmemmap_restore_pte` | - |
| 242 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | - |
| 243 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:474` | `free_initmem` | arm |
| 244 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm64/kernel/module.c:122` | `module_alloc` | arm64 |
| 245 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm64/kernel/module.c:127` | `module_alloc` | arm64 |
| 246 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | powerpc |
| 247 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | s390 |
| 274 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:518` | `free_initmem` | mips |
| 275 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
