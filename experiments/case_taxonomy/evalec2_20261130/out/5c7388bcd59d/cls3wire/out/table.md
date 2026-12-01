# 主表（新三类，5c7388bcd59d）

按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。

| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |
|---|---|---|---|---|
| 资源格式不匹配 | EC | 1 | 0 | 1 |
| 资源格式不匹配 | WT | 4 | 24 | 28 |
| 资源检查缺失 | CTX | 3 | 5 | 8 |
| 资源检查缺失 | ORD | 33 | 0 | 33 |
| 资源检查缺失 | P1 | 100 | 0 | 100 |
| 资源检查缺失 | XA | 1 | 0 | 1 |
| 资源检查缺失 | XV | 72 | 0 | 72 |
| 资源更新缺失 | EC | 17 | 0 | 17 |
| 资源更新缺失 | TLB | 5 | 0 | 5 |
| 资源更新缺失 | WK | 3 | 2 | 5 |
| **合计** | | | | **270** |

## 资源格式不匹配（29 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 1 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/iomap/buffered-io.c:914` | `iomap_write_delalloc_scan` | - |
| 2 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/libfs.c:37` | `simple_getattr` | - |
| 3 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `fs/proc/meminfo.c:28` | `show_val_kb` | - |
| 4 | 移位后再扩宽，高位已丢 | 原文形态 | 上行 | 上行 | WT | `mm/zsmalloc.c:483` | `zs_zpool_total_size` | - |
| 217 | 编码后字段被截断（多数架构原样保留） | 原文形态 | 下行+上行 | 下行+上行 | EC | `arch/mips/include/asm/pgtable-32.h:188` | `pfn_pte` | mips |
| 240 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/buffer.c:996` | `grow_buffers` | - |
| 241 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2806` | `ext4_do_writepages` | - |
| 242 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/ext4/inode.c:2807` | `ext4_do_writepages` | - |
| 243 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/isofs/compress.c:291` | `zisofs_fill_pages` | - |
| 244 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1557` | `journal_reset` | - |
| 245 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/jbd2/journal.c:1558` | `journal_reset` | - |
| 246 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:352` | `nfs_direct_read_schedule_iovec` | - |
| 247 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/nfs/direct.c:819` | `nfs_direct_write_schedule_iovec` | - |
| 248 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `fs/proc/vmcore.c:596` | `mmap_vmcore` | - |
| 249 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `include/linux/filter.h:597` | `__bpf_prog_run` | - |
| 250 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层-配置差异，绑定：公共层-配置差异 in） | WT | `include/linux/of.h:246` | `of_read_ulong` | - |
| 251 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/bpf/trampoline.c:902` | `update_prog_stats` | - |
| 252 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/ring_buffer.c:224` | `__perf_output_begin` | - |
| 253 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:133` | `offset_to_vaddr` | - |
| 254 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/events/uprobes.c:964` | `build_map_info` | - |
| 255 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/power/user.c:154` | `snapshot_read` | - |
| 256 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | WT | `kernel/rcu/tree.c:2220` | `rcu_do_batch` | - |
| 257 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/resource.c:461` | `walk_system_ram_range` | - |
| 258 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `kernel/watchdog.c:228` | `get_timestamp` | - |
| 259 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/filemap.c:2934` | `mapping_seek_hole_data` | - |
| 260 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:768` | `bdi_set_min_bytes` | - |
| 261 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/page-writeback.c:787` | `bdi_set_max_bytes` | - |
| 262 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/shmem.c:2762` | `shmem_fallocate` | - |
| 263 | 架构来源的值在公共侧被窄化 | 原文形态 | 上行 | 上行 | WT | `mm/swapfile.c:2883` | `read_swap_header` | - |

## 资源检查缺失（214 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 5 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/filemap.c:3004` | `do_sync_mmap_readahead` | - |
| 6 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:654` | `__do_huge_pmd_anonymous_page` | - |
| 7 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:780` | `do_huge_pmd_anonymous_page` | - |
| 8 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:1682` | `zap_huge_pmd` | - |
| 9 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/huge_memory.c:2080` | `__split_huge_pmd_locked` | - |
| 10 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:538` | `__collapse_huge_page_isolate` | - |
| 11 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:678` | `__collapse_huge_page_copy` | - |
| 12 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1440` | `collapse_pte_mapped_thp` | - |
| 13 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:1762` | `collapse_file` | - |
| 14 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2134` | `hpage_collapse_scan_file` | - |
| 15 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/khugepaged.c:2252` | `khugepaged_scan_mm_slot` | - |
| 16 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:32` | `memfd_tag_pins` | - |
| 17 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memfd.c:75` | `memfd_wait_for_pins` | - |
| 18 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/memory.c:4211` | `do_set_pmd` | - |
| 19 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/mprotect.c:361` | `change_pmd_range` | - |
| 20 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:473` | `shmem_is_huge` | - |
| 21 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1543` | `shmem_alloc_hugefolio` | - |
| 22 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:1577` | `shmem_alloc_and_acct_folio` | - |
| 23 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/shmem.c:2563` | `shmem_write_end` | - |
| 24 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:357` | `lock_cluster` | - |
| 25 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:459` | `swap_cluster_schedule_discard` | - |
| 26 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:487` | `swap_do_scheduled_discard` | - |
| 27 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:562` | `inc_cluster_info_page` | - |
| 28 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:582` | `dec_cluster_info_page` | - |
| 29 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:603` | `scan_swap_map_ssd_cluster_conflict` | - |
| 30 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:626` | `scan_swap_map_try_ssd_cluster` | - |
| 31 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:801` | `scan_swap_map_slots` | - |
| 32 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1002` | `swap_alloc_cluster` | - |
| 33 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1034` | `swap_free_cluster` | - |
| 34 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1047` | `get_swap_pages` | - |
| 35 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1336` | `put_swap_folio` | - |
| 36 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:1531` | `swap_page_trans_huge_swapped` | - |
| 37 | 各架构派生的阶数不同，公共页缓存不与上限比较就用 | 原文形态 | 上行 | 上行 | ORD | `mm/swapfile.c:2909` | `setup_swap_map_and_extents` | - |
| 38 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:532` | `follow_fault_pfn` | - |
| 39 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `drivers/vfio/vfio_iommu_type1.c:535` | `follow_fault_pfn` | - |
| 40 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:610` | `smaps_pmd_entry` | - |
| 41 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/proc/task_mmu.c:610` | `smaps_pmd_entry` | - |
| 42 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `fs/userfaultfd.c:358` | `userfaultfd_must_wait` | - |
| 43 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/huge_mm.h:238` | `pmd_trans_huge_lock` | - |
| 44 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/pgtable.h:1445` | `pmd_devmap_trans_unstable` | - |
| 45 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:132` | `userfaultfd_pte_wp` | - |
| 46 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `include/linux/userfaultfd_k.h:138` | `userfaultfd_huge_pmd_wp` | - |
| 47 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `kernel/events/uprobes.c:196` | `__replace_page` | - |
| 48 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:39` | `damon_ptep_mkold` | - |
| 49 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:44` | `damon_ptep_mkold` | - |
| 50 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:65` | `damon_pmdp_mkold` | - |
| 51 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/ops-common.c:70` | `damon_pmdp_mkold` | - |
| 52 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:100` | `__damon_pa_young` | - |
| 53 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/damon/paddr.c:105` | `__damon_pa_young` | - |
| 54 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:868` | `get_gate_page` | - |
| 55 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/gup.c:2471` | `__gup_device_huge_pmd` | - |
| 56 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/hmm.c:499` | `hmm_vma_walk_hugetlb_entry` | - |
| 57 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:851` | `insert_pfn_pmd` | - |
| 58 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1035` | `follow_devmap_pmd` | - |
| 59 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1047` | `follow_devmap_pmd` | - |
| 60 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1408` | `can_change_pmd_writable` | - |
| 61 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1422` | `can_change_pmd_writable` | - |
| 62 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:1961` | `__pmd_trans_huge_lock` | - |
| 63 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2094` | `__split_huge_pmd_locked` | - |
| 64 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2176` | `__split_huge_pmd_locked` | - |
| 65 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2180` | `__split_huge_pmd_locked` | - |
| 66 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2181` | `__split_huge_pmd_locked` | - |
| 67 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2182` | `__split_huge_pmd_locked` | - |
| 68 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:2183` | `__split_huge_pmd_locked` | - |
| 69 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/huge_memory.c:2300` | `__split_huge_pmd` | - |
| 70 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3235` | `set_pmd_migration_entry` | - |
| 71 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3237` | `set_pmd_migration_entry` | - |
| 72 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3243` | `set_pmd_migration_entry` | - |
| 73 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3245` | `set_pmd_migration_entry` | - |
| 74 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/huge_memory.c:3248` | `set_pmd_migration_entry` | - |
| 75 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:511` | `release_pte_pages` | - |
| 76 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:685` | `__collapse_huge_page_copy` | - |
| 77 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:688` | `__collapse_huge_page_copy` | - |
| 78 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1175` | `hpage_collapse_scan_pmd` | - |
| 79 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1187` | `hpage_collapse_scan_pmd` | - |
| 80 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1200` | `hpage_collapse_scan_pmd` | - |
| 81 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/khugepaged.c:1266` | `hpage_collapse_scan_pmd` | - |
| 82 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:431` | `break_ksm_pmd_entry` | - |
| 83 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1071` | `write_protect_page` | - |
| 84 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1071` | `write_protect_page` | - |
| 85 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/ksm.c:1107` | `write_protect_page` | - |
| 86 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/ksm.c:1199` | `replace_page` | - |
| 87 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:568` | `vm_normal_page` | - |
| 88 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:571` | `vm_normal_page` | - |
| 89 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:579` | `vm_normal_page` | - |
| 90 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:632` | `vm_normal_page_pmd` | - |
| 91 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:654` | `vm_normal_page_pmd` | - |
| 92 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1107` | `copy_pmd_range` | - |
| 93 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:1498` | `zap_pmd_range` | - |
| 94 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2117` | `insert_pfn` | - |
| 95 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2118` | `insert_pfn` | - |
| 96 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:2633` | `apply_to_pmd_range` | - |
| 97 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/memory.c:5401` | `follow_pfn` | - |
| 98 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5423` | `follow_phys` | - |
| 99 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5427` | `follow_phys` | - |
| 100 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5469` | `generic_access_phys` | - |
| 101 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/memory.c:5471` | `generic_access_phys` | - |
| 102 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:204` | `migrate_vma_collect_pmd` | - |
| 103 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/migrate_device.c:223` | `migrate_vma_collect_pmd` | - |
| 104 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:599` | `migrate_vma_insert_page` | - |
| 105 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/migrate_device.c:680` | `migrate_vma_insert_page` | - |
| 106 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:55` | `can_change_pte_writable` | - |
| 107 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:80` | `can_change_pte_writable` | - |
| 108 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:385` | `change_pmd_range` | - |
| 109 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:397` | `change_pmd_range` | - |
| 110 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:532` | `prot_none_pte_entry` | - |
| 111 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mprotect.c:540` | `prot_none_hugetlb_entry` | - |
| 112 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/mremap.c:541` | `move_page_tables` | - |
| 113 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:154` | `__page_table_check_pte_clear` | - |
| 114 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:167` | `__page_table_check_pmd_clear` | - |
| 115 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:194` | `__page_table_check_pte_set` | - |
| 116 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:196` | `__page_table_check_pte_set` | - |
| 117 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:209` | `__page_table_check_pmd_set` | - |
| 118 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:211` | `__page_table_check_pmd_set` | - |
| 119 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/page_table_check.c:238` | `__page_table_check_pte_clear_range` | - |
| 120 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/pagewalk.c:139` | `walk_pmd_range` | - |
| 121 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:826` | `folio_referenced_one` | - |
| 122 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | - |
| 123 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:966` | `page_vma_mkclean_one` | - |
| 124 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:969` | `page_vma_mkclean_one` | - |
| 125 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | - |
| 126 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:980` | `page_vma_mkclean_one` | - |
| 127 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1523` | `try_to_unmap_one` | - |
| 128 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1585` | `try_to_unmap_one` | - |
| 129 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1598` | `try_to_unmap_one` | - |
| 130 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1612` | `try_to_unmap_one` | - |
| 131 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1886` | `try_to_migrate_one` | - |
| 132 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1917` | `try_to_migrate_one` | - |
| 133 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/rmap.c:1977` | `try_to_migrate_one` | - |
| 134 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | —（记录里没有对应的实参） | P1 | `mm/rmap.c:1983` | `try_to_migrate_one` | - |
| 135 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3848` | `get_pte_pfn` | - |
| 136 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3867` | `get_pmd_pfn` | - |
| 137 | present 专用接口用在可能非 present 的项上 | 代理证据 | 下行 | 下行 | P1 | `mm/vmscan.c:3929` | `walk_pte_range` | - |
| 138 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:547` | `smaps_pte_entry` | - |
| 139 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `fs/proc/task_mmu.c:592` | `smaps_pmd_entry` | - |
| 140 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `fs/proc/task_mmu.c:742` | `smaps_hugetlb_range` | - |
| 141 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `fs/proc/task_mmu.c:1430` | `pte_to_pagemap_entry` | - |
| 142 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `fs/proc/task_mmu.c:1434` | `pte_to_pagemap_entry` | - |
| 143 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `fs/proc/task_mmu.c:1500` | `pagemap_pmd_range` | - |
| 144 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `fs/proc/task_mmu.c:1514` | `pagemap_pmd_range` | - |
| 145 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（体内架构配置） | XV | `fs/proc/task_mmu.c:1600` | `pagemap_hugetlb_range` | - |
| 146 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:74` | `pte_swp_clear_flags` | - |
| 147 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:75` | `pte_swp_clear_flags` | - |
| 148 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:76` | `pte_swp_clear_flags` | - |
| 149 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:77` | `pte_swp_clear_flags` | - |
| 150 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:504` | `pmd_to_swp_entry` | - |
| 151 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `include/linux/swapops.h:505` | `pmd_to_swp_entry` | - |
| 152 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:46` | `damon_ptep_mkold` | - |
| 153 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/damon/ops-common.c:72` | `damon_pmdp_mkold` | - |
| 154 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:234` | `hmm_vma_handle_pte` | - |
| 155 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hmm.c:244` | `hmm_vma_handle_pte` | - |
| 156 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:855` | `insert_pfn_pmd` | - |
| 157 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1024` | `touch_pmd` | - |
| 158 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1104` | `copy_huge_pmd` | - |
| 159 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1111` | `copy_huge_pmd` | - |
| 160 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/huge_memory.c:1164` | `copy_huge_pmd` | - |
| 161 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:1720` | `zap_huge_pmd` | - |
| 162 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层（部分架构） | XV | `mm/huge_memory.c:1846` | `change_huge_pmd` | - |
| 163 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:1861` | `change_huge_pmd` | - |
| 164 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/huge_memory.c:2165` | `__split_huge_pmd_locked` | - |
| 165 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/huge_memory.c:2172` | `__split_huge_pmd_locked` | - |
| 166 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/huge_memory.c:3270` | `remove_migration_pmd` | - |
| 167 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/huge_memory.c:3273` | `remove_migration_pmd` | - |
| 168 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4928` | `is_hugetlb_entry_migration` | - |
| 169 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:4941` | `is_hugetlb_entry_hwpoisoned` | - |
| 170 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层（体内架构配置）） | XV | `mm/hugetlb.c:5296` | `__unmap_hugepage_range` | - |
| 171 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层-配置差异，绑定：公共层 include） | XV | `mm/hugetlb.c:6696` | `hugetlb_change_protection` | - |
| 172 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/ksm.c:1109` | `write_protect_page` | - |
| 173 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/madvise.c:216` | `swapin_walk_pmd_entry` | - |
| 174 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5627` | `mc_handle_swap_pte` | - |
| 175 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memcontrol.c:5848` | `get_mctgt_type` | - |
| 176 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:678` | `restore_exclusive_pte` | - |
| 177 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/memory.c:681` | `restore_exclusive_pte` | - |
| 178 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/memory.c:2121` | `insert_pfn` | - |
| 179 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:212` | `remove_migration_pte` | - |
| 180 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/migrate.c:218` | `remove_migration_pte` | - |
| 181 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/migrate.c:239` | `remove_migration_pte` | - |
| 182 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/migrate.c:313` | `__migration_entry_wait` | - |
| 183 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层 includ） | XV | `mm/migrate.c:342` | `__migration_entry_wait_huge` | - |
| 184 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（部分架构），绑定：公共层（部分架构） ） | XV | `mm/migrate.c:361` | `pmd_migration_entry_wait` | - |
| 185 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:126` | `mincore_pte_range` | - |
| 186 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mincore.c:132` | `mincore_pte_range` | - |
| 187 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/mprotect.c:210` | `change_pte_range` | - |
| 188 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:226` | `change_pte_range` | - |
| 189 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/mprotect.c:244` | `change_pte_range` | - |
| 190 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:43` | `map_pte` | - |
| 191 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:83` | `check_pte` | - |
| 192 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/page_vma_mapped.c:94` | `check_pte` | - |
| 193 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层（部分架构） includ） | XV | `mm/page_vma_mapped.c:222` | `page_vma_mapped_walk` | - |
| 194 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:832` | `folio_referenced_one` | - |
| 195 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/rmap.c:846` | `folio_referenced_one` | - |
| 196 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:971` | `page_vma_mkclean_one` | - |
| 197 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:986` | `page_vma_mkclean_one` | - |
| 198 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层（体内架构配置），绑定：公共层 incl） | XV | `mm/rmap.c:2002` | `try_to_migrate_one` | - |
| 199 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | —（记录里没有对应的实参） | XV | `mm/rmap.c:2015` | `try_to_migrate_one` | - |
| 200 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swap_state.c:810` | `swap_vma_readahead` | - |
| 201 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1752` | `pte_same_as_swp` | - |
| 202 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1814` | `unuse_pte` | - |
| 203 | 接口定义域（present / 交换项）未保证 | 代理证据 | 下行 | 下行 | XV | `mm/swapfile.c:1823` | `unuse_pte` | - |
| 204 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/swapfile.c:1858` | `unuse_pte_range` | - |
| 205 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（两端不全（F：公共层，绑定：公共层 include/linu） | XV | `mm/userfaultfd.c:114` | `mfill_atomic_install_pte` | - |
| 206 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:3959` | `walk_pte_range` | - |
| 207 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:4032` | `walk_pmd_range_locked` | - |
| 208 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:4040` | `walk_pmd_range_locked` | - |
| 209 | 经包装函数传入的项，定义域未保证 | 代理证据 | 下行 | —（包装记录里没有把形参交给该接口的映射） | XV | `mm/vmscan.c:4685` | `lru_gen_look_around` | - |
| 236 | 架构实现断言 present，公共调用方可能传非 present | 代理证据 | 下行 | 下行 | XA | `arch/powerpc/mm/book3s64/pgtable.c:0` | `pmdp_huge_get_and_clear_full` | powerpc |
| 237 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `fs/aio.c:1142` | `flush_dcache_page` | sh |
| 238 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `include/linux/mm.h:3336` | `__kernel_map_pages` | riscv |
| 239 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/highmem.c:693` | `set_pte_at` | riscv |
| 266 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | riscv |
| 267 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `kernel/power/snapshot.c:70` | `set_memory_rw` | s390 |
| 268 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4240` | `pte_alloc_one` | m68k |
| 269 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4240` | `pte_alloc_one` | s390 |
| 270 | 调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI） | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | CTX | `mm/memory.c:4240` | `pte_alloc_one` | sparc |

## 资源更新缺失（27 行）

| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |
|---|---|---|---|---|---|---|---|---|
| 210 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 211 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:183` | `pte_mkwrite` | arm64 |
| 212 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 213 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:487` | `pmd_mkwrite` | arm64 |
| 214 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/arm64/include/asm/pgtable.h:509` | `pmd_mkdevmap` | arm64 |
| 215 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/hexagon/include/asm/pgtable.h:300` | `pte_mkwrite` | hexagon |
| 216 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | —（这一行没有边界证据） | EC | `arch/hexagon/include/asm/pgtable.h:307` | `pte_mkexec` | hexagon |
| 218 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:312` | `pte_mkwrite` | mips |
| 219 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/mips/include/asm/pgtable.h:323` | `pte_mkdirty` | mips |
| 220 | 多数架构保持的位，本架构改了（非预期改动） | 扩展形态 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:358` | `pte_mkyoung` | riscv |
| 221 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:571` | `pmd_mkinvalid` | riscv |
| 222 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/riscv/include/asm/pgtable.h:571` | `pmd_mkinvalid` | riscv |
| 223 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:325` | `pte_mkclean` | x86 |
| 224 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:335` | `pte_wrprotect` | x86 |
| 225 | 修改 / 构造后的状态与多数架构不同 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:355` | `pte_mkwrite` | x86 |
| 226 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:426` | `pmd_mkclean` | x86 |
| 227 | 多数架构会改的位，本架构没改 | 代理证据 | 上行 | 上行 | EC | `arch/x86/include/asm/pgtable.h:431` | `pmd_wrprotect` | x86 |
| 228 | 架构钩子没让维护对这段映射生效 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | TLB | `arch/riscv:0` | `flush_cache_vmap` | - |
| 229 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/highmem.c:693` | `__kmap_local_sched_in` | - |
| 230 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:260` | `vmemmap_remap_pte` | - |
| 231 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/hugetlb_vmemmap.c:302` | `vmemmap_restore_pte` | - |
| 232 | 公共侧改了内核页表，没发起刷新 | 扩展形态 | 下行 | —（被查对象不是边界记录里的资源） | TLB | `mm/sparse-vmemmap.c:171` | `vmemmap_pte_populate` | - |
| 233 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/arm/mm/init.c:474` | `free_initmem` | arm |
| 234 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/mm/book3s64/slice.c:787` | `vma_mmu_pagesize` | powerpc |
| 235 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/s390/pci/pci_irq.c:368` | `arch_teardown_msi_irqs` | s390 |
| 264 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/mips/mm/init.c:510` | `free_initmem` | mips |
| 265 | 弱定义的架构覆盖实现在某些路径上少了默认效果 | 代理证据 | 上行 | —（被查对象不是边界记录里的资源） | WK | `arch/powerpc/kernel/pci-common.c:242` | `pcibios_reset_secondary_bus` | powerpc |
