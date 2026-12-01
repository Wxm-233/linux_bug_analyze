# 主表（新三类，4eb5bbde3ccb）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 1 | 0 | 1 |
| 资源格式不匹配 | WT | 3 | 21 | 24 |
| 资源检查缺失 | CTX | 4 | 5 | 9 |
| 资源检查缺失 | EC | 2 | 0 | 2 |
| 资源检查缺失 | ORD | 35 | 0 | 35 |
| 资源检查缺失 | P1 | 97 | 0 | 97 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 67 | 0 | 67 |
| 资源更新缺失 | EC | 39 | 0 | 39 |
| 资源更新缺失 | TLB | 7 | 0 | 7 |
| 资源更新缺失 | WK | 3 | 2 | 5 |
| **合计** | | | | **287** |

## 资源格式不匹配（25 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/libfs.c:36` | `simple_getattr` | - |
| 2 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/proc/meminfo.c:28` | `show_val_kb` | - |
| 3 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `mm/zsmalloc.c:426` | `zs_zpool_total_size` | - |
| 215 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 260 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/buffer.c:996` | `grow_buffers` | - |
| 261 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2756` | `ext4_writepages` | - |
| 262 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2757` | `ext4_writepages` | - |
| 263 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1551` | `journal_reset` | - |
| 264 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1552` | `journal_reset` | - |
| 265 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:352` | `nfs_direct_read_schedule_iovec` | - |
| 266 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:819` | `nfs_direct_write_schedule_iovec` | - |
| 267 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:596` | `mmap_vmcore` | - |
| 268 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:591` | `__bpf_prog_run` | - |
| 269 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:246` | `of_read_ulong` | - |
| 270 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:922` | `update_prog_stats` | - |
| 271 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/ring_buffer.c:224` | `__perf_output_begin` | - |
| 272 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | - |
| 273 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:961` | `build_map_info` | - |
| 274 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:151` | `snapshot_read` | - |
| 275 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2219` | `rcu_do_batch` | - |
| 276 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/resource.c:461` | `walk_system_ram_range` | - |
| 277 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:228` | `get_timestamp` | - |
| 278 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/filemap.c:2899` | `mapping_seek_hole_data` | - |
| 279 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/shmem.c:2728` | `shmem_fallocate` | - |
| 280 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:2880` | `read_swap_header` | - |

## 资源检查缺失（211 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/filemap.c:2969` | `do_sync_mmap_readahead` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:655` | `__do_huge_pmd_anonymous_page` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:782` | `do_huge_pmd_anonymous_page` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1632` | `zap_huge_pmd` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2026` | `__split_huge_pmd_locked` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:550` | `__collapse_huge_page_isolate` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:681` | `__collapse_huge_page_copy` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1388` | `collapse_pte_mapped_thp` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1599` | `collapse_file` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1963` | `khugepaged_scan_file` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2058` | `khugepaged_scan_mm_slot` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:32` | `memfd_tag_pins` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:75` | `memfd_wait_for_pins` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:4218` | `do_set_pmd` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/mprotect.c:343` | `change_pmd_range` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:477` | `shmem_is_huge` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1531` | `shmem_alloc_hugefolio` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1571` | `shmem_alloc_and_acct_folio` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1838` | `shmem_getpage_gfp` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2531` | `shmem_write_end` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2702` | `shmem_fallocate` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:353` | `lock_cluster` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:455` | `swap_cluster_schedule_discard` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:483` | `swap_do_scheduled_discard` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:558` | `inc_cluster_info_page` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:578` | `dec_cluster_info_page` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:599` | `scan_swap_map_ssd_cluster_conflict` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:622` | `scan_swap_map_try_ssd_cluster` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:798` | `scan_swap_map_slots` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:999` | `swap_alloc_cluster` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1031` | `swap_free_cluster` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1044` | `get_swap_pages` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1332` | `put_swap_page` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1546` | `swap_page_trans_huge_swapped` | - |
| 38 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2906` | `setup_swap_map_and_extents` | - |
| 39 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:533` | `follow_fault_pfn` | - |
| 40 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:536` | `follow_fault_pfn` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:600` | `smaps_pmd_entry` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:600` | `smaps_pmd_entry` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/userfaultfd.c:342` | `userfaultfd_must_wait` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/huge_mm.h:236` | `pmd_trans_huge_lock` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/pgtable.h:1422` | `pmd_devmap_trans_unstable` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:132` | `userfaultfd_pte_wp` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:138` | `userfaultfd_huge_pmd_wp` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `kernel/events/uprobes.c:194` | `__replace_page` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:39` | `damon_ptep_mkold` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:44` | `damon_ptep_mkold` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:65` | `damon_pmdp_mkold` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:70` | `damon_pmdp_mkold` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:101` | `__damon_pa_young` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:106` | `__damon_pa_young` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/vaddr.c:438` | `damon_young_pmd_entry` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/vaddr.c:441` | `damon_young_pmd_entry` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:940` | `get_gate_page` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:2486` | `__gup_device_huge_pmd` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:181` | `pmd_to_hmm_pfn_flags` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:204` | `hmm_vma_handle_pmd` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:500` | `hmm_vma_walk_hugetlb_entry` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:853` | `insert_pfn_pmd` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1037` | `follow_devmap_pmd` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1048` | `follow_devmap_pmd` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1795` | `change_huge_pmd` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1907` | `__pmd_trans_huge_lock` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2040` | `__split_huge_pmd_locked` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2121` | `__split_huge_pmd_locked` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2123` | `__split_huge_pmd_locked` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2124` | `__split_huge_pmd_locked` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2125` | `__split_huge_pmd_locked` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2126` | `__split_huge_pmd_locked` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2259` | `__split_huge_pmd` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3186` | `set_pmd_migration_entry` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3188` | `set_pmd_migration_entry` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3195` | `set_pmd_migration_entry` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:524` | `release_pte_pages` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:688` | `__collapse_huge_page_copy` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:691` | `__collapse_huge_page_copy` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1205` | `khugepaged_scan_pmd` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1215` | `khugepaged_scan_pmd` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1228` | `khugepaged_scan_pmd` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1292` | `khugepaged_scan_pmd` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1067` | `write_protect_page` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1067` | `write_protect_page` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1103` | `write_protect_page` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1184` | `replace_page` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:615` | `vm_normal_page` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:618` | `vm_normal_page` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:626` | `vm_normal_page` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:679` | `vm_normal_page_pmd` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:701` | `vm_normal_page_pmd` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1158` | `copy_pmd_range` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1548` | `zap_pmd_range` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2154` | `insert_pfn` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2155` | `insert_pfn` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2670` | `apply_to_pmd_range` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:5328` | `follow_pfn` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5350` | `follow_phys` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5354` | `follow_phys` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5396` | `generic_access_phys` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5398` | `generic_access_phys` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:197` | `migrate_vma_collect_pmd` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:216` | `migrate_vma_collect_pmd` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:566` | `migrate_vma_insert_page` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:647` | `migrate_vma_insert_page` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:46` | `can_change_pte_writable` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:48` | `can_change_pte_writable` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:52` | `can_change_pte_writable` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:367` | `change_pmd_range` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:379` | `change_pmd_range` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:514` | `prot_none_pte_entry` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:522` | `prot_none_hugetlb_entry` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:539` | `move_page_tables` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:149` | `__page_table_check_pte_clear` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:162` | `__page_table_check_pmd_clear` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:189` | `__page_table_check_pte_set` | - |
| 118 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:191` | `__page_table_check_pte_set` | - |
| 119 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:204` | `__page_table_check_pmd_set` | - |
| 120 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:206` | `__page_table_check_pmd_set` | - |
| 121 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:233` | `__page_table_check_pte_clear_range` | - |
| 122 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:139` | `walk_pmd_range` | - |
| 123 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:967` | `page_vma_mkclean_one` | - |
| 124 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:967` | `page_vma_mkclean_one` | - |
| 125 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:970` | `page_vma_mkclean_one` | - |
| 126 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:981` | `page_vma_mkclean_one` | - |
| 127 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:981` | `page_vma_mkclean_one` | - |
| 128 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1534` | `try_to_unmap_one` | - |
| 129 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1581` | `try_to_unmap_one` | - |
| 130 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1597` | `try_to_unmap_one` | - |
| 131 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1611` | `try_to_unmap_one` | - |
| 132 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1883` | `try_to_migrate_one` | - |
| 133 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1914` | `try_to_migrate_one` | - |
| 134 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1959` | `try_to_migrate_one` | - |
| 135 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1965` | `try_to_migrate_one` | - |
| 136 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:537` | `smaps_pte_entry` | - |
| 137 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:582` | `smaps_pmd_entry` | - |
| 138 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `fs/proc/task_mmu.c:731` | `smaps_hugetlb_range` | - |
| 139 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1416` | `pte_to_pagemap_entry` | - |
| 140 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1420` | `pte_to_pagemap_entry` | - |
| 141 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `fs/proc/task_mmu.c:1476` | `pagemap_pmd_range` | - |
| 142 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1486` | `pagemap_pmd_range` | - |
| 143 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1572` | `pagemap_hugetlb_range` | - |
| 144 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:29` | `pte_swp_clear_flags` | - |
| 145 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:30` | `pte_swp_clear_flags` | - |
| 146 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:31` | `pte_swp_clear_flags` | - |
| 147 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:32` | `pte_swp_clear_flags` | - |
| 148 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:409` | `pmd_to_swp_entry` | - |
| 149 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:410` | `pmd_to_swp_entry` | - |
| 150 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:46` | `damon_ptep_mkold` | - |
| 151 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:72` | `damon_pmdp_mkold` | - |
| 152 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | - |
| 153 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | - |
| 154 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:857` | `insert_pfn_pmd` | - |
| 155 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1026` | `touch_pmd` | - |
| 156 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1104` | `copy_huge_pmd` | - |
| 157 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1111` | `copy_huge_pmd` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1164` | `copy_huge_pmd` | - |
| 159 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:1670` | `zap_huge_pmd` | - |
| 160 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1800` | `change_huge_pmd` | - |
| 161 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1815` | `change_huge_pmd` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2111` | `__split_huge_pmd_locked` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2117` | `__split_huge_pmd_locked` | - |
| 164 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/huge_memory.c:3217` | `remove_migration_pmd` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:3220` | `remove_migration_pmd` | - |
| 166 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4688` | `is_hugetlb_entry_migration` | - |
| 167 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4701` | `is_hugetlb_entry_hwpoisoned` | - |
| 168 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层（体内架构配置）） | XV | `mm/hugetlb.c:5066` | `__unmap_hugepage_range` | - |
| 169 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:6372` | `hugetlb_change_protection` | - |
| 170 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/madvise.c:218` | `swapin_walk_pmd_entry` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5544` | `mc_handle_swap_pte` | - |
| 172 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5753` | `get_mctgt_type` | - |
| 173 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:725` | `restore_exclusive_pte` | - |
| 174 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:728` | `restore_exclusive_pte` | - |
| 175 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:2158` | `insert_pfn` | - |
| 176 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:202` | `remove_migration_pte` | - |
| 177 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/migrate.c:208` | `remove_migration_pte` | - |
| 178 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:225` | `remove_migration_pte` | - |
| 179 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/migrate.c:299` | `__migration_entry_wait` | - |
| 180 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/migrate.c:328` | `__migration_entry_wait_huge` | - |
| 181 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/migrate.c:347` | `pmd_migration_entry_wait` | - |
| 182 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:126` | `mincore_pte_range` | - |
| 183 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:132` | `mincore_pte_range` | - |
| 184 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mprotect.c:198` | `change_pte_range` | - |
| 185 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:214` | `change_pte_range` | - |
| 186 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:232` | `change_pte_range` | - |
| 187 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:43` | `map_pte` | - |
| 188 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:83` | `check_pte` | - |
| 189 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:94` | `check_pte` | - |
| 190 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/page_vma_mapped.c:222` | `page_vma_mapped_walk` | - |
| 191 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:833` | `folio_referenced_one` | - |
| 192 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:847` | `folio_referenced_one` | - |
| 193 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:972` | `page_vma_mkclean_one` | - |
| 194 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:987` | `page_vma_mkclean_one` | - |
| 195 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/rmap.c:1984` | `try_to_migrate_one` | - |
| 196 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:1997` | `try_to_migrate_one` | - |
| 197 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swap_state.c:810` | `swap_vma_readahead` | - |
| 198 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1764` | `pte_same_as_swp` | - |
| 199 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1818` | `unuse_pte` | - |
| 200 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1827` | `unuse_pte` | - |
| 201 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1860` | `unuse_pte_range` | - |
| 202 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/userfaultfd.c:113` | `mfill_atomic_install_pte` | - |
| 206 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:479` | `pmd_dirty` | arm64 |
| 236 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:127` | `pte_dirty` | x86 |
| 255 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pmdp_huge_get_and_clear_full` | powerpc |
| 256 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1141` | `flush_dcache_page` | sh |
| 257 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3097` | `__kernel_map_pages` | riscv |
| 258 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3097` | `__kernel_map_pages` | riscv |
| 259 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/highmem.c:674` | `set_pte_at` | riscv |
| 283 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | riscv |
| 284 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | s390 |
| 285 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4247` | `pte_alloc_one` | m68k |
| 286 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4247` | `pte_alloc_one` | s390 |
| 287 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4247` | `pte_alloc_one` | sparc |

## 资源更新缺失（51 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 203 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:125` | `pte_dirty` | arm64 |
| 204 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 205 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 207 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:485` | `pmd_wrprotect` | arm64 |
| 208 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 209 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 210 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:502` | `pmd_write` | arm64 |
| 211 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:509` | `pmd_mkdevmap` | arm64 |
| 212 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:517` | `pfn_pmd` | arm64 |
| 213 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite` | hexagon |
| 214 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | hexagon |
| 216 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 217 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 218 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:257` | `pte_mkspecial` | mips |
| 219 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:281` | `pte_write` | mips |
| 220 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:294` | `pte_mkclean` | mips |
| 221 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:303` | `pte_mkold` | mips |
| 222 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | mips |
| 223 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | mips |
| 224 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | mips |
| 225 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | mips |
| 226 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:334` | `pte_mkyoung` | mips |
| 227 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:56` | `pte_user` | powerpc |
| 228 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:398` | `pte_write` | powerpc |
| 229 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:452` | `pfn_pte` | powerpc |
| 230 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:464` | `pte_wrprotect` | powerpc |
| 231 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:494` | `pte_mkwrite` | powerpc |
| 232 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1158` | `pmd_mkwrite` | powerpc |
| 233 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:358` | `pte_mkyoung` | riscv |
| 234 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | riscv |
| 235 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | riscv |
| 237 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:157` | `pte_write` | x86 |
| 238 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:308` | `pte_mkclean` | x86 |
| 239 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:318` | `pte_wrprotect` | x86 |
| 240 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:318` | `pte_wrprotect` | x86 |
| 241 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:338` | `pte_mkwrite` | x86 |
| 242 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:409` | `pmd_mkclean` | x86 |
| 243 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:414` | `pmd_wrprotect` | x86 |
| 244 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:577` | `pfn_pte` | x86 |
| 245 | 架构钩子没让维护对这段映射生效 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | TLB | `arch/riscv:0` | `flush_cache_vmap` | - |
| 246 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:674` | `__kmap_local_sched_in` | - |
| 247 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:252` | `vmemmap_remap_pte` | - |
| 248 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:290` | `vmemmap_restore_pte` | - |
| 249 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | - |
| 250 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/vmalloc.c:127` | `vmap_pte_range` | - |
| 251 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/vmalloc.c:481` | `vmap_pages_pte_range` | - |
| 252 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:474` | `free_initmem` | arm |
| 253 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | powerpc |
| 254 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | s390 |
| 281 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:510` | `free_initmem` | mips |
| 282 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
