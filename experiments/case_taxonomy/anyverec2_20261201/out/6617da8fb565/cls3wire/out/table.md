# 主表（新三类，6617da8fb565）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 1 | 0 | 1 |
| 资源格式不匹配 | WT | 3 | 22 | 25 |
| 资源检查缺失 | CTX | 4 | 5 | 9 |
| 资源检查缺失 | EC | 2 | 0 | 2 |
| 资源检查缺失 | ORD | 33 | 0 | 33 |
| 资源检查缺失 | P1 | 101 | 0 | 101 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 71 | 0 | 71 |
| 资源更新缺失 | EC | 41 | 0 | 41 |
| 资源更新缺失 | TLB | 5 | 0 | 5 |
| 资源更新缺失 | WK | 3 | 2 | 5 |
| **合计** | | | | **294** |

## 资源格式不匹配（26 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/libfs.c:37` | `simple_getattr` | - |
| 2 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/proc/meminfo.c:28` | `show_val_kb` | - |
| 3 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `mm/zsmalloc.c:426` | `zs_zpool_total_size` | - |
| 221 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 266 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/buffer.c:996` | `grow_buffers` | - |
| 267 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2763` | `ext4_writepages` | - |
| 268 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2764` | `ext4_writepages` | - |
| 269 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | - |
| 270 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1557` | `journal_reset` | - |
| 271 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1558` | `journal_reset` | - |
| 272 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:352` | `nfs_direct_read_schedule_iovec` | - |
| 273 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:819` | `nfs_direct_write_schedule_iovec` | - |
| 274 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:596` | `mmap_vmcore` | - |
| 275 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:597` | `__bpf_prog_run` | - |
| 276 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:246` | `of_read_ulong` | - |
| 277 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:899` | `update_prog_stats` | - |
| 278 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/ring_buffer.c:224` | `__perf_output_begin` | - |
| 279 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | - |
| 280 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:964` | `build_map_info` | - |
| 281 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:154` | `snapshot_read` | - |
| 282 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2224` | `rcu_do_batch` | - |
| 283 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/resource.c:461` | `walk_system_ram_range` | - |
| 284 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:228` | `get_timestamp` | - |
| 285 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/filemap.c:2914` | `mapping_seek_hole_data` | - |
| 286 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/shmem.c:2750` | `shmem_fallocate` | - |
| 287 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:2875` | `read_swap_header` | - |

## 资源检查缺失（217 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 4 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/filemap.c:2984` | `do_sync_mmap_readahead` | - |
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:654` | `__do_huge_pmd_anonymous_page` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:780` | `do_huge_pmd_anonymous_page` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1638` | `zap_huge_pmd` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2038` | `__split_huge_pmd_locked` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:538` | `__collapse_huge_page_isolate` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:678` | `__collapse_huge_page_copy` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1411` | `collapse_pte_mapped_thp` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1697` | `collapse_file` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2064` | `hpage_collapse_scan_file` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2182` | `khugepaged_scan_mm_slot` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:32` | `memfd_tag_pins` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:75` | `memfd_wait_for_pins` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:4247` | `do_set_pmd` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/mprotect.c:352` | `change_pmd_range` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:467` | `shmem_is_huge` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1535` | `shmem_alloc_hugefolio` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1569` | `shmem_alloc_and_acct_folio` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2551` | `shmem_write_end` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:357` | `lock_cluster` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:459` | `swap_cluster_schedule_discard` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:487` | `swap_do_scheduled_discard` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:562` | `inc_cluster_info_page` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:582` | `dec_cluster_info_page` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:603` | `scan_swap_map_ssd_cluster_conflict` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:626` | `scan_swap_map_try_ssd_cluster` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:802` | `scan_swap_map_slots` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1003` | `swap_alloc_cluster` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1035` | `swap_free_cluster` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1048` | `get_swap_pages` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1336` | `put_swap_folio` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1531` | `swap_page_trans_huge_swapped` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2901` | `setup_swap_map_and_extents` | - |
| 37 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:532` | `follow_fault_pfn` | - |
| 38 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:535` | `follow_fault_pfn` | - |
| 39 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:603` | `smaps_pmd_entry` | - |
| 40 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:603` | `smaps_pmd_entry` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/userfaultfd.c:343` | `userfaultfd_must_wait` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/huge_mm.h:238` | `pmd_trans_huge_lock` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/pgtable.h:1441` | `pmd_devmap_trans_unstable` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:132` | `userfaultfd_pte_wp` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:138` | `userfaultfd_huge_pmd_wp` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `kernel/events/uprobes.c:196` | `__replace_page` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:39` | `damon_ptep_mkold` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:44` | `damon_ptep_mkold` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:65` | `damon_pmdp_mkold` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:70` | `damon_pmdp_mkold` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:100` | `__damon_pa_young` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:105` | `__damon_pa_young` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:959` | `get_gate_page` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:2558` | `__gup_device_huge_pmd` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:181` | `pmd_to_hmm_pfn_flags` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/hmm.c:204` | `hmm_vma_handle_pmd` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:500` | `hmm_vma_walk_hugetlb_entry` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:851` | `insert_pfn_pmd` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1035` | `follow_devmap_pmd` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1046` | `follow_devmap_pmd` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1801` | `change_huge_pmd` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1919` | `__pmd_trans_huge_lock` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2052` | `__split_huge_pmd_locked` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2134` | `__split_huge_pmd_locked` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2138` | `__split_huge_pmd_locked` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2139` | `__split_huge_pmd_locked` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2140` | `__split_huge_pmd_locked` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2141` | `__split_huge_pmd_locked` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2286` | `__split_huge_pmd` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3216` | `set_pmd_migration_entry` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3218` | `set_pmd_migration_entry` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3224` | `set_pmd_migration_entry` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3226` | `set_pmd_migration_entry` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3229` | `set_pmd_migration_entry` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:511` | `release_pte_pages` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:685` | `__collapse_huge_page_copy` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:688` | `__collapse_huge_page_copy` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1166` | `hpage_collapse_scan_pmd` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1178` | `hpage_collapse_scan_pmd` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1191` | `hpage_collapse_scan_pmd` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1264` | `hpage_collapse_scan_pmd` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1043` | `write_protect_page` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1043` | `write_protect_page` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1080` | `write_protect_page` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1172` | `replace_page` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:615` | `vm_normal_page` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:618` | `vm_normal_page` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:626` | `vm_normal_page` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:679` | `vm_normal_page_pmd` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:701` | `vm_normal_page_pmd` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1158` | `copy_pmd_range` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1541` | `zap_pmd_range` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2160` | `insert_pfn` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2161` | `insert_pfn` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2676` | `apply_to_pmd_range` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:5396` | `follow_pfn` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5418` | `follow_phys` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5422` | `follow_phys` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5464` | `generic_access_phys` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5466` | `generic_access_phys` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:204` | `migrate_vma_collect_pmd` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:223` | `migrate_vma_collect_pmd` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:599` | `migrate_vma_insert_page` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:680` | `migrate_vma_insert_page` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:47` | `can_change_pte_writable` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:49` | `can_change_pte_writable` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:53` | `can_change_pte_writable` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:376` | `change_pmd_range` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:388` | `change_pmd_range` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:523` | `prot_none_pte_entry` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:531` | `prot_none_hugetlb_entry` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:541` | `move_page_tables` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:153` | `__page_table_check_pte_clear` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:166` | `__page_table_check_pmd_clear` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:193` | `__page_table_check_pte_set` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:195` | `__page_table_check_pte_set` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:208` | `__page_table_check_pmd_set` | - |
| 118 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:210` | `__page_table_check_pmd_set` | - |
| 119 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:237` | `__page_table_check_pte_clear_range` | - |
| 120 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:139` | `walk_pmd_range` | - |
| 121 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:826` | `folio_referenced_one` | - |
| 122 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | - |
| 123 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | - |
| 124 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:969` | `page_vma_mkclean_one` | - |
| 125 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | - |
| 126 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | - |
| 127 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1531` | `try_to_unmap_one` | - |
| 128 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1593` | `try_to_unmap_one` | - |
| 129 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1606` | `try_to_unmap_one` | - |
| 130 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1620` | `try_to_unmap_one` | - |
| 131 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1894` | `try_to_migrate_one` | - |
| 132 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1925` | `try_to_migrate_one` | - |
| 133 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1985` | `try_to_migrate_one` | - |
| 134 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1991` | `try_to_migrate_one` | - |
| 135 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3808` | `get_pte_pfn` | - |
| 136 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3827` | `get_pmd_pfn` | - |
| 137 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3889` | `walk_pte_range` | - |
| 138 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:540` | `smaps_pte_entry` | - |
| 139 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:585` | `smaps_pmd_entry` | - |
| 140 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `fs/proc/task_mmu.c:734` | `smaps_hugetlb_range` | - |
| 141 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1424` | `pte_to_pagemap_entry` | - |
| 142 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1428` | `pte_to_pagemap_entry` | - |
| 143 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `fs/proc/task_mmu.c:1494` | `pagemap_pmd_range` | - |
| 144 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1508` | `pagemap_pmd_range` | - |
| 145 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1594` | `pagemap_hugetlb_range` | - |
| 146 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:72` | `pte_swp_clear_flags` | - |
| 147 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:73` | `pte_swp_clear_flags` | - |
| 148 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 149 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 150 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:531` | `pmd_to_swp_entry` | - |
| 151 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:532` | `pmd_to_swp_entry` | - |
| 152 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:46` | `damon_ptep_mkold` | - |
| 153 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:72` | `damon_pmdp_mkold` | - |
| 154 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | - |
| 155 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | - |
| 156 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:855` | `insert_pfn_pmd` | - |
| 157 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1024` | `touch_pmd` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1102` | `copy_huge_pmd` | - |
| 159 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1109` | `copy_huge_pmd` | - |
| 160 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1162` | `copy_huge_pmd` | - |
| 161 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:1676` | `zap_huge_pmd` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1806` | `change_huge_pmd` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1821` | `change_huge_pmd` | - |
| 164 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2123` | `__split_huge_pmd_locked` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2130` | `__split_huge_pmd_locked` | - |
| 166 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/huge_memory.c:3251` | `remove_migration_pmd` | - |
| 167 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:3254` | `remove_migration_pmd` | - |
| 168 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4752` | `is_hugetlb_entry_migration` | - |
| 169 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4765` | `is_hugetlb_entry_hwpoisoned` | - |
| 170 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（体内架构） | XV | `mm/hugetlb.c:5127` | `__unmap_hugepage_range` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:6463` | `hugetlb_change_protection` | - |
| 172 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/madvise.c:219` | `swapin_walk_pmd_entry` | - |
| 173 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5612` | `mc_handle_swap_pte` | - |
| 174 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5821` | `get_mctgt_type` | - |
| 175 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:725` | `restore_exclusive_pte` | - |
| 176 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:728` | `restore_exclusive_pte` | - |
| 177 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:2164` | `insert_pfn` | - |
| 178 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:203` | `remove_migration_pte` | - |
| 179 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/migrate.c:209` | `remove_migration_pte` | - |
| 180 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:230` | `remove_migration_pte` | - |
| 181 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/migrate.c:304` | `__migration_entry_wait` | - |
| 182 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/migrate.c:333` | `__migration_entry_wait_huge` | - |
| 183 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/migrate.c:352` | `pmd_migration_entry_wait` | - |
| 184 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:126` | `mincore_pte_range` | - |
| 185 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:132` | `mincore_pte_range` | - |
| 186 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/mprotect.c:205` | `change_pte_range` | - |
| 187 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:221` | `change_pte_range` | - |
| 188 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:239` | `change_pte_range` | - |
| 189 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:43` | `map_pte` | - |
| 190 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:83` | `check_pte` | - |
| 191 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:94` | `check_pte` | - |
| 192 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/page_vma_mapped.c:222` | `page_vma_mapped_walk` | - |
| 193 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:832` | `folio_referenced_one` | - |
| 194 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:846` | `folio_referenced_one` | - |
| 195 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:971` | `page_vma_mkclean_one` | - |
| 196 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:986` | `page_vma_mkclean_one` | - |
| 197 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/rmap.c:2010` | `try_to_migrate_one` | - |
| 198 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:2023` | `try_to_migrate_one` | - |
| 199 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swap_state.c:813` | `swap_vma_readahead` | - |
| 200 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1752` | `pte_same_as_swp` | - |
| 201 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1807` | `unuse_pte` | - |
| 202 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1816` | `unuse_pte` | - |
| 203 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1850` | `unuse_pte_range` | - |
| 204 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/userfaultfd.c:113` | `mfill_atomic_install_pte` | - |
| 205 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3919` | `walk_pte_range` | - |
| 206 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3992` | `walk_pmd_range_locked` | - |
| 207 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:4000` | `walk_pmd_range_locked` | - |
| 208 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:4648` | `lru_gen_look_around` | - |
| 212 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:479` | `pmd_dirty` | arm64 |
| 244 | 架构判别不完整（判断函数漏认一种合法状态） | 扩展形态 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:127` | `pte_dirty` | x86 |
| 261 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pmdp_huge_get_and_clear_full` | powerpc |
| 262 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1138` | `flush_dcache_page` | sh |
| 263 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3199` | `__kernel_map_pages` | riscv |
| 264 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3199` | `__kernel_map_pages` | riscv |
| 265 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/highmem.c:693` | `set_pte_at` | riscv |
| 290 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | riscv |
| 291 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | s390 |
| 292 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4276` | `pte_alloc_one` | m68k |
| 293 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4276` | `pte_alloc_one` | s390 |
| 294 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4276` | `pte_alloc_one` | sparc |

## 资源更新缺失（51 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 209 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:125` | `pte_dirty` | arm64 |
| 210 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 211 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 213 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:485` | `pmd_wrprotect` | arm64 |
| 214 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 215 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 216 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:502` | `pmd_write` | arm64 |
| 217 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:509` | `pmd_mkdevmap` | arm64 |
| 218 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:517` | `pfn_pmd` | arm64 |
| 219 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite` | hexagon |
| 220 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | hexagon |
| 222 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 223 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 224 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:257` | `pte_mkspecial` | mips |
| 225 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:281` | `pte_write` | mips |
| 226 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:294` | `pte_mkclean` | mips |
| 227 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:303` | `pte_mkold` | mips |
| 228 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | mips |
| 229 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | mips |
| 230 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | mips |
| 231 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | mips |
| 232 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:334` | `pte_mkyoung` | mips |
| 233 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:56` | `pte_user` | powerpc |
| 234 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:378` | `pte_write` | powerpc |
| 235 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:432` | `pfn_pte` | powerpc |
| 236 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:444` | `pte_wrprotect` | powerpc |
| 237 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:449` | `pte_exprotect` | powerpc |
| 238 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:449` | `pte_exprotect` | powerpc |
| 239 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/32/pgtable.h:474` | `pte_mkwrite` | powerpc |
| 240 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/powerpc/include/asm/book3s/64/pgtable.h:1141` | `pmd_mkwrite` | powerpc |
| 241 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:358` | `pte_mkyoung` | riscv |
| 242 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | riscv |
| 243 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:568` | `pmd_mkinvalid` | riscv |
| 245 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:158` | `pte_write` | x86 |
| 246 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:309` | `pte_mkclean` | x86 |
| 247 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:319` | `pte_wrprotect` | x86 |
| 248 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:319` | `pte_wrprotect` | x86 |
| 249 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:339` | `pte_mkwrite` | x86 |
| 250 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:410` | `pmd_mkclean` | x86 |
| 251 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:415` | `pmd_wrprotect` | x86 |
| 252 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:578` | `pfn_pte` | x86 |
| 253 | 架构钩子没让维护对这段映射生效 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | TLB | `arch/riscv:0` | `flush_cache_vmap` | - |
| 254 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:693` | `__kmap_local_sched_in` | - |
| 255 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:253` | `vmemmap_remap_pte` | - |
| 256 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:295` | `vmemmap_restore_pte` | - |
| 257 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | - |
| 258 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:474` | `free_initmem` | arm |
| 259 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | powerpc |
| 260 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | s390 |
| 288 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:510` | `free_initmem` | mips |
| 289 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
