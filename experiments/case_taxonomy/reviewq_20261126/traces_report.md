# 痕迹摘录（自动生成，供人工核对；ledger_check.json 记核对结论）


## C001 强 ORD PMD 阶 / fs/dax.c  行 [1, 2]

- `outfmt_20261124/README.md`
  >  | 关键资源 | 要观察的性质 | 不算失配的条件 | |---|---|---|---|---| | WT | fs/btrfs/reflink.c:117 copy_inline_to_page | 传给 memcpy_to_folio() 第 4 个参数的值 `datal` | 在 32 位架构上，这个值放得下目标类型，高位不被截掉 | 在所有架构上它的取值都不超过目标类型的范围 | | ORD | fs/dax.c:2011 dax_iomap_pmd_fault | 由页大小派生的阶数 PMD_ORDER | 在每种“架构 × 页大小”下都不超过页缓存上限 MAX_PAGECACHE_ORDER | 所有组合下都不超过上限，或使用前已和上限比较 | | P1 | fs/proc/task_mmu.c:1129 smaps_pmd_entry | 页表项 `*pmd`（交给 pmd_young()） | 调用 pmd_young() 时该项是 present 项 | 调用前已确认 present
- 痕迹文件共 4 个：orddom_20261116/review.json, orddom_20261116/review.txt, outfmt_20261124/review_sample.json, outfmt_20261124/README.md

## C002 强 ORD PMD 阶 / include/linux/rmap.h  行 [3, 4]

- 痕迹文件共 3 个：orddom_20261116/review.json, orddom_20261116/review.txt, outfmt_20261124/review_sample.json

## C003 强 ORD PMD 阶 / mm/debug_vm_pgtable.c  行 [5]

- `p1check_20261115/codex_blind/notes.md`
  >  至 28 条：核对条目的构造来源  第 12 条的 PTE 属于 arena 的内核虚拟地址区（`init_mm`），不能因为用户映射中存在交换、迁移项，就推断该内核 PTE 也有这些状态。现有写入者在 `kernel/bpf/arena.c:172`、`198`、`255` 安装 PAGE_KERNEL 的真实页或 scratch 页；清除得到 none，而 none 会在目标调用前重试。  测试代码也没有按“测试一律忽略”处理。`init_args()` 在 `mm/debug_vm_pgtable.c:1158` 设置可访问的 `page_prot`；各个 advanced 测试每轮用有效 PFN 和这个保护值重新安装 present 项，再改变写、脏、访问位；清除发生在相应断言之后。调用者在 `1341`、`1347`、`1354` 行分别取得页表锁，且该 mm 为测试私有。因此这 12 条按构造判为不可能。  ## 输入校验与复查方式  读取的三个输入文件的 SHA256：
- `covgap_20261125/README.md`
  > ect 才会编进来，判据里写明了本轮不追。  **和第 3 轮逐行对照，三个引擎的候选一行没少**：  | 引擎 | 第 3 轮 | 本轮 | 两边都有 | 第 3 轮有、本轮无 | 本轮新增 | |---|---|---|---|---|---| | P1 | 40 | **52** | 40 | 0 | 12 | | ORD | 57 | **58** | 57 | 0 | 1（`mm/debug_vm_pgtable.c` 的 `init_args`，开了 `DEBUG_VM_PGTABLE` 才编入） | | EC | 40 | 40 | 40 | 0 | 0 |  本轮新增的 13 行全是 df 原表里本来就有、第 3 轮丢掉的行，以前都审过，里面没有已确认的缺陷，所以没有再逐条重审。按来源分：  | 来源 | 行数 | |---|---| | `USERFAULTFD` 开了以后真正的实现编进来了：`userfaultfd_k.h` 4 行，`huge_memory.c` 
  >  df 原表里本来就有、第 3 轮丢掉的行，以前都审过，里面没有已确认的缺陷，所以没有再逐条重审。按来源分：  | 来源 | 行数 | |---|---| | `USERFAULTFD` 开了以后真正的实现编进来了：`userfaultfd_k.h` 4 行，`huge_memory.c` 的 `pmd_uffd` 3 行 | 7 | | 新编入的文件：DAMON 2 行，`page_table_check.c` 1 行，ORD 的 `init_args` 1 行 | 4 | | 体内架构配置改判为公共层：`try_to_migrate_one` 2 行 | 2 |  **与 df 原表对照**： - P1：原表 53 行，两边都有 45 行，比第 3 轮的 33 行多了 12 行；只在原表的就是上面说的 8 行。只在本轮的 7 行和第 3 轮相同，都在 `mm/internal.h`，第 3 轮已经审过。 - ORD：原表 59 行，两边都有 58 行；只差 `swap_cluste
- `task3_20261125/README.md`
  > 不同，整个函数就算架构层。应该改成：体内只是因为架构相关**配置项**而不同的，仍然算公共层，照常记边界；只有体内因为架构**宏**（实现替换）而不同的，才算架构层。 - **配置没开**：配置档应该加上 `USERFAULTFD`、`DAMON`、`PAGE_TABLE_CHECK`。DAX 那个缺陷就和 userfaultfd 有关。  **ORD 只在原表的 2 行**： - `mm/debug_vm_pgtable.c` 的 `init_args`：`DEBUG_VM_PGTABLE` 没开； - `mm/swapfile.c` 的 `swap_cluster_alloc_table`：第五轮就记过，这里找不到 `SWAPFILE_CLUSTER` 的展开。  **P1 只在新表的 7 行**：全部来自 `mm/internal.h`，这个头文件以前 P1 不读。我逐条看过（`sample_new.json`），都不用追： - `folio_pte_batch_flags` 的
- 痕迹文件共 7 个：orddom_20261116/review.json, orddom_20261116/review.txt, p1check_20261115/codex_blind/notes.md, swaprev_20261122/review/packets.md, covgap_20261125/README.md, swapcmp_20261122/README.md, task3_20261125/README.md

## C004 强 ORD PMD 阶 / mm/huge_memory.c  行 [6, 7, 8, 9, 10, 11]

- `reachdead_20261116/README.md`
  > write 恒为 false，if (mkwrite) 执行不到 ```  **按预期没滤掉的**：  - `insert_page_into_pte_locked`（B-2026-11-16-1）：`mkwrite` 来自 `insert_page`，再来自 `vmf_insert_page_mkwrite(…, write)`。后者被导出，又在扫描范围外由 `fs/dax.c` 调用，取值未知。正确，这正是已确认的缺陷路径。 - `insert_pmd`（`mm/huge_memory.c:1609`）：`write` 来自两个导出函数，取值未知。`s3pfn` 里排除它靠的是“DAX 页不迁移、PMD 级没有 uffd 标记”这类语义论证，F7 管不到。  ## 对照参考线  | 参考线 | 结果 | |---|---| | 自测全部正确 | 达到（37/37） | | `mm/memory.c:2824`、`2825` 被 F7 滤掉 | 达到 | | F7 滤掉的都确实执行不到
- `s3pfn_20261116/README.md`
  > _pfn()`（s3pfn_20261116）  2026-11-16，Claude。用户：“测 insert_pfn 同形态”。  统计行：模型调用 0；Codex 调用 0；构建 0；新确认缺陷 0；新疑点 0。  ## 一句话结论  **没法动态测，也不需要测：出问题的那个分支在当前代码里没有任何调用者，是死代码。** 所以 `mm/memory.c:2824-2825` 判“不可能”，不构建、不运行。同理，PMD 级的同形态 `insert_pmd()`（`mm/huge_memory.c:1609`）也判“不可能”。  ## 同形态是什么  `insert_pfn()` 和疑点 3 的 `insert_page_into_pte_locked()` 写法一样：  ```c entry = ptep_get(pte); if (!pte_none(entry)) {         if (mkwrite) {                 if (pte_pfn(entry)
  > is_valid_guard_vma()` 同样拒绝 `VM_SPECIAL`；    - 交换项、迁移项：只可能出现在私有 `VM_MIXEDMAP` 映射里被写时复制出来的匿名页上。对这种项缺页，走的是 `do_swap_page`，不会进驱动的 `->fault`，也就到不了 `insert_pfn`。驱动预先填相邻页时碰到这种项，`mkwrite` 为假，直接跳过，不读 `pte_pfn`，结果无害。 3. **PMD 级的 `insert_pmd()`**（`mm/huge_memory.c:1609`，可达候选第 45 名）写法相同，也要求 PMD 是非空的非 present 项。DAX 和 device-dax 的页不会迁移，没有 PMD 级的 uffd-wp 标记。uffd 对未填充的范围写保护时，`change_pmd_range()` 会先分配 PTE 页表、在 PTE 上装标记，之后的缺页只走 PTE 路径，也就是疑点 3 那条。所以这里同样走不到。  ## 对分析
- 痕迹文件共 10 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt, orddom_20261116/codex_blind/notes.md, orddom_20261116/review.json, orddom_20261116/review.txt, restblind_20261116/codex_blind/notes.md, restblind_20261116/review.json, restblind_20261116/review.txt, reachdead_20261116/README.md, s3pfn_20261116/README.md

## C005 强 ORD PMD 阶 / mm/khugepaged.c  行 [12, 13, 14]

- 痕迹文件共 2 个：orddom_20261116/review.json, orddom_20261116/review.txt

## C006 强 ORD PMD 阶 / mm/memory.c  行 [15]

- 痕迹文件共 2 个：orddom_20261116/review.json, orddom_20261116/review.txt

## C007 强 ORD PMD 阶 / mm/migrate_device.c  行 [16]

- 痕迹文件共 6 个：bres_20261125/sample_run1_review.json, encrank_20261115/codex_blind/notes.md, encrank_20261115/review_new.txt, orddom_20261116/review.json, orddom_20261116/review.txt, archsig_20261118/README.md

## C008 强 ORD 交换簇 / mm/page_io.c  行 [17]

- 痕迹文件共 2 个：orddom_20261116/review.json, orddom_20261116/review.txt

## C009 强 ORD PMD 阶 / mm/rmap.c  行 [18]

- 痕迹文件共 2 个：orddom_20261116/review.json, orddom_20261116/review.txt

## C010 回归 ORD PMD 阶 / mm/shmem.c  行 [19, 20, 21, 22, 23]

- `orddom_20261116/adjudication.json`
  > "how": "分歧，读源码裁定为“可能”（新疑点 S6），采纳 Codex：shmem_allowable_huge_orders() 在 shmem_huge == SHMEM_HUGE_FORCE 时直接 return huge_shmem_orders_inherit（mm/shmem.c:1865-1866），没有和 THP_ORDERS_ALL_FILE_DEFAULT 求交；arm64 64K 上它默认是 BIT(13)（shmem_init:5418），而 MAX_PAGECACHE_ORDER 是 11。匿名 shmem 缺页会按 13 阶分配并加入页缓存，之后拆分（截断、打洞、换出；arm64 64K 没有 THP_SWAP）在 xas_split_alloc 报 WARN 并失败，同 9fd154ba 的现象。force 分支由 e7a2ab7b3bb5 引入，b66b1b71 只修了最后一个 return。真正的位置是 1866 行，所在函数别处出现了守卫词，被函
- `orddom_20261116/codex_blind/notes.md`
  > PMD 必须完全落在映射范围内，页缓存对应区间为空，THP 未被硬件或进程策略禁止。  具体数据流和控制流如下：  1. **来源，第 24 项。** `shmem_init()` 在未显式配置各阶数策略时把 `huge_shmem_orders_inherit` 设为 `BIT(HPAGE_PMD_ORDER)`（`mm/shmem.c:5413-5418`），此处得到 `BIT(13)`。 2. **策略入口，第 20 项。** `shmem_parse_huge()` 在继承掩码恰为 `BIT(HPAGE_PMD_ORDER)` 时允许 `force`（`672-703`）；`shmem_enabled_store()` 将其写入 `shmem_huge`（`5457-5479`）。这个比较的结果决定该策略能否进入后续超限分配路径，因此本项按可达路径判为“可能”。 3. **首次上限检查确实存在。** `shmem_huge_global_enabled()` 计算 `maybe_pmd_or
- 痕迹文件共 8 个：checks_v1_20261108/invalid_run2_opaque/review_sample.json, checks_v1_20261108/review_sample.json, orddom_20261116/adjudication.json, orddom_20261116/codex_blind/notes.md, orddom_20261116/review.json, orddom_20261116/review.txt, orddom_20261116/README.md, scan3_20261119/README.md

## C011 强 ORD 交换簇 / mm/swap.h  行 [24, 25]

- 痕迹文件共 3 个：orddom_20261116/review.json, orddom_20261116/review.txt, swapsupply_20261121/README.md

## C012 强 ORD 交换簇 / mm/swap_state.c  行 [26, 27]

- 痕迹文件共 4 个：incscan_20261120/review/packets.md, orddom_20261116/codex_blind/notes.md, orddom_20261116/review.json, orddom_20261116/review.txt

## C013 强 ORD 交换簇 / mm/swap_table.h  行 [28, 29, 30, 31, 32, 33]

- `evcard_20261121/review/adjudication.json`
  > bp",    "queue": [     "new"    ],    "verdict": "排除"   },   "15": {    "id": "WT:arch/xtensa/mm/cache.c:flush_dcache_folio",    "queue": [     "new"    ],    "verdict": "排除"   },   "16": {    "id": "ORD:mm/swap_table.h:__swap_cgroup_get",    "queue": [     "old"    ],    "verdict": "排除"   },   "17": {    "id": "WT:arch/x86/kernel/amd_nb.c:amd_get_mmconfig_range",    "queue": [     "new"    ],    "verdict": "完整线索"   },   "18": {    "id": "ORD:mm/swapfil
  > ": "我排除、Codex 未决（Integrator 特例的理由未核实）→ 采纳未决"  },  "final": {   "1": {    "id": "WT:arch/x86/kernel/tsc.c:get_loops_per_jiffy",    "queue": [     "new"    ],    "verdict": "排除"   },   "2": {    "id": "ORD:mm/swap_table.h:__swap_cgroup_set",    "queue": [     "old"    ],    "verdict": "排除"   },   "3": {    "id": "ORD:mm/swap_table.h:swap_table_get",    "queue": [     "old"    ],    "verdict": "排除"   },   "4": {    "id": "WT:arch/riscv/kernel/traps_misalig
- `evcard_20261121/review/packets.md`
  > PFILE_CLUSTER);    317  	if (WARN_ON_ONCE(!ci->memcg_table))    318  		return;    319  	do {    320  		ci->memcg_table->id[ci_off++] = id;    321  	} while (--nr);    322  }    323      324  static inline unsigned short __swap_cgroup_get(struct swap_cluster_info *ci,    325  					       unsigned int ci_off)    326  {    327  	lockdep_assert_held(&ci->lock);    328  	VM_WARN_ON_ONCE(ci_off >= SWAPFILE_CLUSTER);    329  	if (unlikely(!ci->memcg_table))   
  >     159  		for (i = 0; i < nr; i++) {    160  			virt = TLBTEMP_BASE_1 + (phys & DCACHE_ALIAS_MASK);    161  			__flush_invalidate_dcache_page_alias(virt, phys);    162   ```  ## [16] ORD（类型一致性）`mm/swap_table.h:326` 函数 `__swap_cgroup_get` - 原始特征：`SWAPFILE_CLUSTER` - 卡片：消费位置 **未知**（报告行没有以阶数宏为实参的调用）；编入 -；架构依据 **有**（大页面配置（如 arm64 64K）下阶数可能超过页缓存上限）；反证 **查过未见补偿**（函数里没有 MAX_PAGECACHE_ORDER 一类检查） ```c    301      302  	VM_WARN_ON(!swp_tb_is_countable(swp_tb));
- 痕迹文件共 5 个：evcard_20261121/review/adjudication.json, evcard_20261121/review/items.json, evcard_20261121/review/packets.md, orddom_20261116/review.json, orddom_20261116/review.txt

## C014 强 ORD 交换簇 / mm/swapfile.c  行 [34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57]

- `evcard_20261121/review/adjudication.json`
  > ",    "queue": [     "old"    ],    "verdict": "排除"   },   "4": {    "id": "WT:arch/riscv/kernel/traps_misaligned.c:set_f64_rd",    "queue": [     "new"    ],    "verdict": "排除"   },   "5": {    "id": "ORD:mm/swapfile.c:alloc_swap_scan_cluster",    "queue": [     "old"    ],    "verdict": "排除"   },   "6": {    "id": "ORD:mm/swapfile.c:cluster_scan_range",    "queue": [     "old"    ],    "verdict": "排除"   },   "7": {    "id": "ORD:mm/swapfile.c:relocate_clust
  > _has_cache",    "queue": [     "old"    ],    "verdict": "排除"   },   "22": {    "id": "ORD:mm/swapfile.c:partial_free_cluster",    "queue": [     "old"    ],    "verdict": "排除"   },   "23": {    "id": "ORD:mm/swapfile.c:cluster_offset",    "queue": [     "old"    ],    "verdict": "排除"   },   "24": {    "id": "WT:arch/riscv/mm/ptdump.c:note_page",    "queue": [     "new"    ],    "verdict": "排除"   }  },  "complete_leads": {   "new": 1,   "old": 0  }, 
- `evcard_20261121/review/packets.md`
  > D（类型一致性）`mm/swapfile.c:761` 函数 `relocate_cluster` - 原始特征：`SWAPFILE_CLUSTER` - 卡片：消费位置 **未知**（报告行没有以阶数宏为实参的调用）；编入 rax；架构依据 **有**（大页面配置（如 arm64 64K）下阶数可能超过页缓存上限）；反证 **查过未见补偿**（函数里没有 MAX_PAGECACHE_ORDER 一类检查） ```c    736  	__free_cluster(si, ci);    737  }    738      739  /*    740   * Must be called after freeing if ci->count != 0, moves the cluster to    741   * nonfull list.    742   */    743  static void partial_free_cluster(struct swap_info_struc
  >     64  	unsigned long fp_reg = (insn >> fp_reg_offset) & 0x1F;     65  	u64 val;     66       67  	get_f64_reg(fp_reg, &val);     68  	regs->status |= SR_FS_DIRTY;     69   ```  ## [5] ORD（类型一致性）`mm/swapfile.c:967` 函数 `alloc_swap_scan_cluster` - 原始特征：`SWAPFILE_CLUSTER` - 卡片：消费位置 **未知**（报告行没有以阶数宏为实参的调用）；编入 rax；架构依据 **有**（大页面配置（如 arm64 64K）下阶数可能超过页缓存上限）；反证 **查过未见补偿**（函数里没有 MAX_PAGECACHE_ORDER 一类检查） ```c    942  		swap_cluster_assert_empty(ci, ci_off, 1, false)
- 痕迹文件共 13 个：checks_v1_20261108/invalid_run2_opaque/review_sample.json, checks_v1_20261108/manual_review.json, checks_v1_20261108/review_sample.json, evcard_20261121/review/adjudication.json, evcard_20261121/review/items.json, evcard_20261121/review/packets.md, orddom_20261116/review.json, orddom_20261116/review.txt, p1dyn_20261115/judge_main.json, s4dyn_20261116/judge_main.json, s4dyn_20261116/judge_smoke.json, xrt_20261125/sample_review.json …

## C015 强 ORD PMD 阶 / mm/vmscan.c  行 [58]

- 痕迹文件共 3 个：checks_v1_20261108/invalid_run2_opaque/review_sample.json, orddom_20261116/codex_blind/notes.md, xvlift_20261116/review.txt

## C016 回归 present 域 fs/proc/task_mmu.c / smaps_pmd_entry  行 [59, 60]

- `outfmt_20261124/review_sample.json`
  > 每引擎随机 2 行（seed 20261124）+ TLB 全部 9 行；Claude 逐行对照源码核对。修订 1 前第 195 行（T2 free_vmap_area_noflush）写成“新建映射”，属规则错误，改规则后正确。",  "rows": [   {    "序号": "78",    "引擎": "P1",    "文件": "fs/proc/task_mmu.c",    "行": "1129",    "函数": "smaps_pmd_entry",    "特征": "pmd_young|*pmd",    "关键资源": "页表项 `*pmd`（交给 pmd_young()）",    "要观察的性质": "调用 pmd_young() 时该项是 present 项（pmd_young 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   
  > md_young() 时该项是 present 项（pmd_young 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "79",    "引擎": "P1",    "文件": "fs/proc/task_mmu.c",    "行": "1129",    "函数": "smaps_pmd_entry",    "特征": "pmd_dirty|*pmd",    "关键资源": "页表项 `*pmd`（交给 pmd_dirty()）",    "要观察的性质": "调用 pmd_dirty() 时该项是 present 项（pmd_dirty 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   
- `p1check_20261115/codex_blind/notes.md`
  >  none”。第 10、11 条同样需区分槽和返回的旧条目；其调用者从 `mm/mprotect.c:357` 的 present 分支进入。  ## 第 1、2 条：PMD 大页锁接受软件叶子项  `pmd_trans_huge_lock()` 使用的是 `pmd_is_huge()`，后者在 present 大页之外也接受非空的软件叶子项（`include/linux/huge_mm.h:446`）。因此锁成功不能排除迁移项。  `smaps_pmd_entry()` 正是为这类项保留了非 present 分支，可从迁移项得到有效 page，然后仍无条件计算 `pmd_young()` 和 `pmd_dirty()`。末尾的 `present` 布尔值是传给记账函数的信息，不是接口实参求值的条件。与它们相反，第 3、4 条中的 `can_gather_numa_stats*()` 明确在非 present 时返回 NULL。  ## 第 12 条和第 17 至 28 条：核对条目的构造来源  
- `p1check_20261115/o1_adjudication.json`
  >   "说不清": 0,    "不可能": 0   },   "说不清": {    "可能": 1,    "说不清": 0,    "不可能": 1   },   "不可能": {    "可能": 0,    "说不清": 0,    "不可能": 25   }  },  "final": {   "可能": 4,   "不可能": 26  },  "suspects": [   "fs/proc/task_mmu.c:1129 smaps_pmd_entry 对非 present PMD 读 pmd_young/pmd_dirty（两人都判可能）",   "include/linux/pgtable.h:534 经 folio_referenced_one 对 device-exclusive PTE 清 young（Codex 提出，我部分核实）"  ],  "rows": [   {    "k": 1,    "loc": "fs/proc/task_mmu.c:1129",    
- 痕迹文件共 8 个：outfmt_20261124/review_sample.json, p1check_20261115/codex_blind/notes.md, p1check_20261115/o1_adjudication.json, p1check_20261115/review_o1.txt, p1check_20261115/review_o1_judgement.json, outfmt_20261124/README.md, p1check_20261115/README.md, xres_20261124/README.md

## C017 强 present 域 include/linux/userfaultfd_k.h / userfaultfd_pte_wp  行 [61]

- `xvlift_20261116/review.txt`
  > 383 	const bool unshare = vmf->flags & FAULT_FLAG_UNSHARE;    4384 	struct vm_area_struct *vma = vmf->vma;    4385 	struct folio *folio = NULL;    4386 	pte_t pte;    4387     4388 	if (likely(!unshare)) { >> 4389 		if (userfaultfd_pte_wp(vma, ptep_get(vmf->pte))) {    4390 			if (!userfaultfd_wp_async(vma)) {    4391 				pte_unmap_unlock(vmf->pte, vmf->ptl);    4392 				return handle_userfault(vmf, VM_UFFD_WP);    4393 			}    4394     4395 			/*    439
- 痕迹文件共 4 个：restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.txt, task3_20261125/README.md

## C018 强 present 域 include/linux/userfaultfd_k.h / userfaultfd_huge_pmd_wp  行 [62]

- 痕迹文件共 3 个：restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.txt

## C019 强 present 域 include/linux/userfaultfd_k.h / userfaultfd_pte_rwp  行 [63]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C020 强 present 域 include/linux/userfaultfd_k.h / userfaultfd_huge_pmd_rwp  行 [64]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C021 强 present 域 mm/damon/vaddr.c / damos_va_filter_young_match  行 [65, 66]

- 痕迹文件共 1 个：p1check_20261115/review_o1.txt

## C022 强 present 域 mm/gup.c / can_follow_write_pmd  行 [67, 116, 117]

- 痕迹文件共 6 个：p1check_20261115/review_o1.txt, restblind_20261116/codex_blind/notes.md, restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C023 强 present 域 mm/gup.c / follow_huge_pmd  行 [68]

- `p1check_20261115/review_o1_judgement.json`
  > _pud_mask 只在无锁读时看过 pud_leaf，加锁后可能已变成非 present。但 pfn 只在 present 判断之后才用，判断失败直接返回，所以无害，只是写法上先读后查。"},   {"k": 30, "loc": "mm/gup.c:713", "verdict": "不可能", "why": "唯一调用者 follow_pmd_mask 加锁重读后先查 !pmd_present 返回、再查 pmd_leaf，才调 follow_huge_pmd。"}  ],  "summary": {"可能": 3, "不可能": 25, "说不清": 2, "可能_有后果": 2, "新疑点": "smaps_pmd_entry 对非 present PMD 读 young/dirty（第 1、2 条）"} } 
- 痕迹文件共 6 个：p1check_20261115/review_o1.txt, p1check_20261115/review_o1_judgement.json, restblind_20261116/codex_blind/notes.md, restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.txt

## C024 强 present 域 mm/gup.c / get_gate_page  行 [69]

- 痕迹文件共 3 个：encrank_20261115/codex_blind/notes.md, reach_20261115/new_review.json, reach_20261115/review_new.txt

## C025 强 present 域 mm/hmm.c / hmm_vma_walk_hugetlb_entry  行 [70]

- `reach_20261115/review_new.txt`
  > lio(*page), 1, gup_flags);    1073 	if (unlikely(ret))    1074 		goto unmap;    1075 out:    1076 	ret = 0; ========================================================================================== [3] mm/hmm.c:578  函数 hmm_vma_walk_hugetlb_entry  接口 pte_pfn  编码表：在 x86_64, loongarch, arm, mips 上对某些非 present 项读错     548      549 #ifdef CONFIG_HUGETLB_PAGE     550 static int hmm_vma_walk_hugetlb_entry(pte_t *pte, unsigned long hmask,     551 				      unsigned lon
- 痕迹文件共 2 个：reach_20261115/new_review.json, reach_20261115/review_new.txt

## C026 强 present 域 mm/huge_memory.c / insert_pmd  行 [71, 119]

- `reachdead_20261116/README.md`
  > write 恒为 false，if (mkwrite) 执行不到 ```  **按预期没滤掉的**：  - `insert_page_into_pte_locked`（B-2026-11-16-1）：`mkwrite` 来自 `insert_page`，再来自 `vmf_insert_page_mkwrite(…, write)`。后者被导出，又在扫描范围外由 `fs/dax.c` 调用，取值未知。正确，这正是已确认的缺陷路径。 - `insert_pmd`（`mm/huge_memory.c:1609`）：`write` 来自两个导出函数，取值未知。`s3pfn` 里排除它靠的是“DAX 页不迁移、PMD 级没有 uffd 标记”这类语义论证，F7 管不到。  ## 对照参考线  | 参考线 | 结果 | |---|---| | 自测全部正确 | 达到（37/37） | | `mm/memory.c:2824`、`2825` 被 F7 滤掉 | 达到 | | F7 滤掉的都确实执行不到
- `s3pfn_20261116/README.md`
  > _pfn()`（s3pfn_20261116）  2026-11-16，Claude。用户：“测 insert_pfn 同形态”。  统计行：模型调用 0；Codex 调用 0；构建 0；新确认缺陷 0；新疑点 0。  ## 一句话结论  **没法动态测，也不需要测：出问题的那个分支在当前代码里没有任何调用者，是死代码。** 所以 `mm/memory.c:2824-2825` 判“不可能”，不构建、不运行。同理，PMD 级的同形态 `insert_pmd()`（`mm/huge_memory.c:1609`）也判“不可能”。  ## 同形态是什么  `insert_pfn()` 和疑点 3 的 `insert_page_into_pte_locked()` 写法一样：  ```c entry = ptep_get(pte); if (!pte_none(entry)) {         if (mkwrite) {                 if (pte_pfn(entry)
  > is_valid_guard_vma()` 同样拒绝 `VM_SPECIAL`；    - 交换项、迁移项：只可能出现在私有 `VM_MIXEDMAP` 映射里被写时复制出来的匿名页上。对这种项缺页，走的是 `do_swap_page`，不会进驱动的 `->fault`，也就到不了 `insert_pfn`。驱动预先填相邻页时碰到这种项，`mkwrite` 为假，直接跳过，不读 `pte_pfn`，结果无害。 3. **PMD 级的 `insert_pmd()`**（`mm/huge_memory.c:1609`，可达候选第 45 名）写法相同，也要求 PMD 是非空的非 present 项。DAX 和 device-dax 的页不会迁移，没有 PMD 级的 uffd-wp 标记。uffd 对未填充的范围写保护时，`change_pmd_range()` 会先分配 PTE 页表、在 PTE 上装标记，之后的缺页只走 PTE 路径，也就是疑点 3 那条。所以这里同样走不到。  ## 对分析
- 痕迹文件共 6 个：orddom_20261116/review.json, orddom_20261116/review.txt, restblind_20261116/review.json, restblind_20261116/review.txt, reachdead_20261116/README.md, s3pfn_20261116/README.md

## C027 强 present 域 mm/huge_memory.c / can_change_pmd_writable  行 [72, 125, 126]

- 痕迹文件共 4 个：restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C028 强 present 域 mm/huge_memory.c / change_huge_pmd  行 [73]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C029 强 present 域 mm/huge_memory.c / __split_huge_zero_page_pmd  行 [74, 75]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C030 强 present 域 mm/huge_memory.c / __split_huge_pmd_locked  行 [76, 77]

- 痕迹文件共 7 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt, orddom_20261116/review.json, orddom_20261116/review.txt, restblind_20261116/codex_blind/notes.md, restblind_20261116/review.json, restblind_20261116/review.txt

## C031 强 present 域 mm/huge_memory.c / __discard_anon_folio_pmd_locked  行 [78, 79]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C032 强 present 域 mm/internal.h / folio_pte_batch_flags  行 [80, 81, 82, 83, 84, 134, 135]

- `task3_20261125/README.md`
  > _pgtable.c` 的 `init_args`：`DEBUG_VM_PGTABLE` 没开； - `mm/swapfile.c` 的 `swap_cluster_alloc_table`：第五轮就记过，这里找不到 `SWAPFILE_CLUSTER` 的展开。  **P1 只在新表的 7 行**：全部来自 `mm/internal.h`，这个头文件以前 P1 不读。我逐条看过（`sample_new.json`），都不用追： - `folio_pte_batch_flags` 的 422、432 行：函数开头有 `VM_WARN_ON_FOLIO(!pte_present(pte))`，调用约定就要求传入 present 项； - `folio_pte_batch_flags` 的 445、447、448 行：在循环里，先用 `pte_same()` 和 present 的期望值比较过，所以必然是 present； - `pmd_needs_soft_dirty_wp`、`pte_needs_soft_d
  > 这里找不到 `SWAPFILE_CLUSTER` 的展开。  **P1 只在新表的 7 行**：全部来自 `mm/internal.h`，这个头文件以前 P1 不读。我逐条看过（`sample_new.json`），都不用追： - `folio_pte_batch_flags` 的 422、432 行：函数开头有 `VM_WARN_ON_FOLIO(!pte_present(pte))`，调用约定就要求传入 present 项； - `folio_pte_batch_flags` 的 445、447、448 行：在循环里，先用 `pte_same()` 和 present 的期望值比较过，所以必然是 present； - `pmd_needs_soft_dirty_wp`、`pte_needs_soft_dirty_wp`：调用方（`gup.c`、`huge_memory.c`、`memory.c`、`mprotect.c`）都在处理 present 项的路径上。我没有逐一深读这些调用方。  这说明一件事：P
- 痕迹文件共 4 个：task4_20261125/g5_review.json, xvlift_20261116/review.txt, task3_20261125/README.md, taskcard2_20261125/README.md

## C033 强 present 域 mm/internal.h / pmd_needs_soft_dirty_wp  行 [85]

- `task3_20261125/README.md`
  > _new.json`），都不用追： - `folio_pte_batch_flags` 的 422、432 行：函数开头有 `VM_WARN_ON_FOLIO(!pte_present(pte))`，调用约定就要求传入 present 项； - `folio_pte_batch_flags` 的 445、447、448 行：在循环里，先用 `pte_same()` 和 present 的期望值比较过，所以必然是 present； - `pmd_needs_soft_dirty_wp`、`pte_needs_soft_dirty_wp`：调用方（`gup.c`、`huge_memory.c`、`memory.c`、`mprotect.c`）都在处理 present 项的路径上。我没有逐一深读这些调用方。  这说明一件事：P1 只看词法上的守卫，认不出“断言式前置条件”和“比较隐含”这两种保护，任务范围一扩大，这类误报就跟着多了。  ## 过程中的问题  第一次运行（结果保留在 `result_run1.json`、
- 痕迹文件共 2 个：xvlift_20261116/review.txt, task3_20261125/README.md

## C034 强 present 域 mm/internal.h / pte_needs_soft_dirty_wp  行 [86]

- `task3_20261125/README.md`
  > _pte_batch_flags` 的 422、432 行：函数开头有 `VM_WARN_ON_FOLIO(!pte_present(pte))`，调用约定就要求传入 present 项； - `folio_pte_batch_flags` 的 445、447、448 行：在循环里，先用 `pte_same()` 和 present 的期望值比较过，所以必然是 present； - `pmd_needs_soft_dirty_wp`、`pte_needs_soft_dirty_wp`：调用方（`gup.c`、`huge_memory.c`、`memory.c`、`mprotect.c`）都在处理 present 项的路径上。我没有逐一深读这些调用方。  这说明一件事：P1 只看词法上的守卫，认不出“断言式前置条件”和“比较隐含”这两种保护，任务范围一扩大，这类误报就跟着多了。  ## 过程中的问题  第一次运行（结果保留在 `result_run1.json`、`out_run1/`）发现三个问题：  1. **
- 痕迹文件共 2 个：xvlift_20261116/review.txt, task3_20261125/README.md

## C035 强 present 域 mm/khugepaged.c / release_pte_pages  行 [87]

- 痕迹文件共 2 个：reach_20261115/new_review.json, reach_20261115/review_new.txt

## C036 强 present 域 mm/ksm.c / replace_page  行 [88]

- `tlbhook2_20261117/adjudication.json`
  > {"agreement": "2/2",  "items": [   {"k": 1, "rule": "T3", "func": "mm/ksm.c:replace_page", "claude": "不可能", "codex": "不可能", "final": "不可能",    "why": "1421 行已排除 PMD 大页，1464 行刷的是单页 PTE，页框号正确。调用在函数顶层，“同一分支”退化成整个函数，是规则实现的弱点。"},   {"k": 2, "rule": "R1", "func": "mm/kasan/shadow.c:__kasan_populate_vmalloc", "cla
  > 补丁（2026-11-02）在 Orange Pi RV2 实机上 2/30 次启动崩溃。Codex 补充触发路径：pcpu_get_vm_areas 建影子后直接 kasan_unpoison_vmap_areas。"}  ],  "head_all": {"R1 kasan": "可能", "T2 zero_pte_populate": "说不清（第一版裁定，保留）", "其余 T2 6 条": "不可能（第一版裁定）", "T3 replace_page": "不可能"}} 
- `tlbhook2_20261117/review.txt`
  > ==================================================================================================== [1] 公共侧：flush_cache_page 所在的同一分支（最内层花括号块及其条件头）里出现 PMD 大页写法，可能在大页上用了按页刷     mm/ksm.c:1464  函数 replace_page  写法 flush_cache_page(vma, addr, pte_pfn(ptep_get(ptep)))    1414 		goto out;    1415 	/*    1416 	 * Some THP functions use the sequence pmdp_huge_clear_flush(), set_pmd_at()    1417 	 * without holding anon_vma lock fo
- `tlbhook2_20261117/README.md`
  > san_populate_vmalloc`**：裁定“可能”。这就是第一版里的新疑点，现在报在调用 `flush_cache_vmap` 的地方，比第一版报在回调 `kasan_populate_vmalloc_pte` 上更准。上游已经有人在实机上证实并提交了补丁。 - **T2 7 条**：都是第一版审过的。`zero_pte_populate` 仍是“说不清”，其余 6 条是“不可能”。 - **T3 `mm/ksm.c` 的 `replace_page`**：新候选，两人都判“不可能”。函数开头已经排除了大页。被报出来，是因为调用写在函数顶层，“同一分支”退化成了整个函数。  第一版有、第二版去掉的 16 条里，15 条在第一版裁定为“不可能”；剩下 1 条是 KASAN，已经改由 R1 报出。**所以降噪没有丢掉真问题。**  ## 不足与下一步  1. **R1 的区域判断靠文件名**：没有归属的调用点算“未知”，不报；当前版本里所有调用点都有归属。新出现的映射区域（例如新的 s
- 痕迹文件共 7 个：outfmt_20261124/review_sample.json, reach_20261115/new_review.json, reach_20261115/review_new.txt, tlbhook2_20261117/adjudication.json, tlbhook2_20261117/review.json, tlbhook2_20261117/review.txt, tlbhook2_20261117/README.md

## C037 强 present 域 mm/memory.c / vm_normal_page  行 [89, 90]

- `encrank_20261115/review_new.txt`
  > ply split the PMD, propagating the    3298 		 * PageAnonExclusive() flag for each PTE by setting it for ========================================================================================== [26] mm/memory.c:829  函数 vm_normal_page  接口 pte_special  编码表：在 riscv, s390 上对某些非 present 项读错/改坏     799 	if (unlikely(pfn > highest_memmap_pfn)) {     800 		/* Corrupted page table entry. */     801 		print_bad_page_map(vma, addr, entry, entry_size, NULL, lev
- `encrank_20261115/review_new_judgement.json`
  > "同 15，pte_access_permitted() 已要求 present。"   },   {    "k": 25,    "loc": "mm/huge_memory.c:3290",    "verdict": "不可能",    "why": "同 14。"   },   {    "k": 26,    "loc": "mm/memory.c:829",    "verdict": "不可能",    "why": "vm_normal_page() 的约定是传入 present 项，调用者都先查过。"   }  ],  "summary": {   "不可能": 24,   "说不清": 2  } }
- 痕迹文件共 6 个：encrank_20261115/codex_blind/notes.md, encrank_20261115/new_review.json, encrank_20261115/review_new.txt, encrank_20261115/review_new_judgement.json, reach_20261115/review_new.txt, restblind_20261116/review.txt

## C038 强 present 域 mm/memory.c / vm_normal_page_pmd  行 [91, 92]

- `reach_20261115/codex_blind/notes.md`
  > ype=0） | 67108864 | `0x07fffff7fffffe00` | 8388608 |  标记 type=31 由 `include/linux/swap.h:55`、`108` 的定义合并得到；其 uffd-wp offset 为 `include/linux/swapops.h:284` 的 BIT(0)。  ## 其余条目的排除证据  | 编号 | 当前源码证据 | |---|---| | 1 | 全树检索了 `vm_normal_page_pmd` 与 `vm_normal_folio_pmd`。显式 present 守卫：`fs/proc/task_mmu.c:1108,2531,3406`、`mm/damon/vaddr.c:403,652,812`、`mm/ksm.c:2552`、`mm/pagewalk.c:980`。`mm/huge_memory.c:2467` 受 `is_present` 守卫，该值在 `2531` 取自 `pmd_present`。NUMA 与 
- `reach_20261115/review_new_judgement.json`
  > {  "_note": "Claude's judgement before reading Codex",  "items": [   {    "k": 1,    "loc": "mm/memory.c:873",    "verdict": "不可能",    "why": "vm_normal_page_pmd 约定调用者传 present 的 PMD，调用点都先查过。",    "extra": false   },   {    "k": 2,    "loc": "mm/gup.c:1068",    "verdict": "不可能",    "why": "gate 区域是内核提供的特殊映射，pte 非空即 present，不会有交换项、迁移项。",    "extra": false   },   {    "k": 3,    "
- 痕迹文件共 6 个：reach_20261115/codex_blind/notes.md, reach_20261115/new_review.json, reach_20261115/review_new.txt, reach_20261115/review_new_judgement.json, restblind_20261116/review.txt, xvlift_20261116/review.txt

## C039 回归 present 域 mm/memory.c / insert_page_into_pte_locked  行 [93, 94, 140]

- `outfmt_20261124/review_sample.json`
  >  "调用 pmd_dirty() 时该项是 present 项（pmd_dirty 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "113",    "引擎": "P1",    "文件": "mm/memory.c",    "行": "2494",    "函数": "insert_page_into_pte_locked",    "特征": "pte_pfn|*pte",    "关键资源": "页表项 `*pte`（交给 pte_pfn()）",    "要观察的性质": "调用 pte_pfn() 时该项是 present 项（pte_pfn 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号
  > 性质": "调用 pte_pfn() 时该项是 present 项（pte_pfn 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "114",    "引擎": "P1",    "文件": "mm/memory.c",    "行": "2495",    "函数": "insert_page_into_pte_locked",    "特征": "pte_pfn|*pte",    "关键资源": "页表项 `*pte`（交给 pte_pfn()）",    "要观察的性质": "调用 pte_pfn() 时该项是 present 项（pte_pfn 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号
- `reach_20261115/new_adjudication.json`
  >    "adjudication": "采纳 Codex。我核实了关键几步：vma_can_userfault() 写明只开 WP 且为 WP_ASYNC 时“允许任何内存类型”；写缺页遇到 uffd-wp 标记时经 pte_marker_handle_uffd_wp→do_pte_missing 进入文件缺页；fs/dax.c:1893 以 write=true 调 vmf_insert_page_mkwrite，此时页表项仍是标记。insert_page_into_pte_locked 对非空的标记调 pte_pfn，读出的值与 DAX 页框号不同，WARN 后返回 -EFAULT，进程收到 SIGBUS。我原判漏了 uffd 标记。各架构上 pte_pfn(标记) 都是无意义值，失败方式一样，不算典型的跨架构缺陷。新疑点 3，未动态验证。"   },   {    "k": 8,    "loc": "mm/memory.c:2495",    "extra": false,    "claude": "不可能",
- `xvdom_20261116/adjudication.json`
  > e": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 28,    "loc": "include/linux/pgtable.h:1034",    "claude": "不可能",    "codex": "说不清",    "final": "不可能",    "how": "分歧，读源码裁定：Codex 担心的路径是 insert_page_into_pte_locked（DAX 写路径）。uffd-wp 标记在 memory.c:2494-2495 的 pte_pfn 比较处已 WARN 并返回 -EFAULT，执行不到 2498 的 maybe_mkwrite；guard 标记不会出现在 DAX 映射上。这个函数的问题已单独确认为 B-2026-11-16-1。"   },   {    "k": 29,    "loc": "include/linux/pgtable.h:885",    "cl
- 痕迹文件共 17 个：outfmt_20261124/review_sample.json, reach_20261115/codex_blind/notes.md, reach_20261115/new_adjudication.json, reach_20261115/new_review.json, reach_20261115/review_new.txt, s3dyn_20261116/judge_main.json, s3dyn_20261116/judge_main.txt, s3dyn_20261116/judge_smoke.json, s3dyn_20261116/judge_smoke.txt, xvdom_20261116/adjudication.json, xvdom_20261116/codex_blind/notes.md, xvlift_20261116/review.json …

## C040 强 present 域 mm/memory.c / apply_to_pmd_range  行 [95]

- `encrank_20261115/review_new_judgement.json`
  > 同 2，vmemmap 内核页表。"   },   {    "k": 4,    "loc": "mm/kasan/shadow.c:207",    "verdict": "不可能",    "why": "KASAN shadow 是内核页表，不会有交换项、迁移项。"   },   {    "k": 5,    "loc": "mm/memory.c:3507",    "verdict": "说不清",    "why": "apply_to_pmd_range 也会走用户 mm（apply_to_existing_page_range）；若遇到 THP 迁移项，loongarch/powerpc 上 pmd_leaf 读成 1 走 WARN+EINVAL，其他架构走 pmd_bad 分支，差异存在但调用者是否会在用户 mm 上碰到迁移项没核实。"   },   {    "k": 6,    "loc": "mm/migrate_device.c:1023",    "verdict": "
- 痕迹文件共 3 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt, encrank_20261115/review_new_judgement.json

## C041 强 present 域 mm/memory.c / numa_rebuild_large_mapping  行 [96]

- 痕迹文件共 2 个：restblind_20261116/review.json, restblind_20261116/review.txt

## C042 强 present 域 mm/migrate_device.c / migrate_vma_insert_page  行 [97, 98]

- 痕迹文件共 5 个：encrank_20261115/codex_blind/notes.md, encrank_20261115/new_review.json, encrank_20261115/review_new.txt, reach_20261115/new_review.json, reach_20261115/review_new.txt

## C043 强 present 域 mm/mprotect.c / can_change_shared_pte_writable  行 [99, 100, 101]

- `outfmt_20261124/review_sample.json`
  > 、HPAGE_PUD_NR",    "要观察的性质": "在每种“架构 × 页大小”下都不超过页缓存上限 MAX_PAGECACHE_ORDER",    "不算失配的条件": "所有组合下都不超过上限，或使用前已和上限比较",    "核对": "正确"   },   {    "序号": "121",    "引擎": "P1",    "文件": "mm/mprotect.c",    "行": "94",    "函数": "can_change_shared_pte_writable",    "特征": "pte_dirty|pte",    "关键资源": "页表项 `pte`（交给 pte_dirty()）",    "要观察的性质": "调用 pte_dirty() 时该项是 present 项（pte_dirty 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   { 
- 痕迹文件共 3 个：outfmt_20261124/review_sample.json, restblind_20261116/review.json, restblind_20261116/review.txt

## C044 强 present 域 mm/mprotect.c / prot_none_pte_entry  行 [102]

- 痕迹文件共 3 个：reach_20261115/new_review.json, reach_20261115/review_new.txt, restblind_20261116/review.txt

## C045 强 present 域 mm/mprotect.c / prot_none_hugetlb_entry  行 [103]

- 痕迹文件共 3 个：reach_20261115/review_new.txt, restblind_20261116/review.json, restblind_20261116/review.txt

## C046 强 present 域 mm/page_table_check.c / __page_table_check_pte_clear_range  行 [104]

- `reachf4_20261116/changes_judgement.json`
  >  {"loc": "mm/page_table_check.c:254", "func": "__page_table_check_pmds_set", "A": "pmd_write", "new_rank": 66, "kernel": "否",    "reach": "不可能（不在前 30，顺带判）", "why": "同上。"},   {"loc": "mm/page_table_check.c:281", "func": "__page_table_check_pte_clear_range", "A": "pmd_leaf", "new_rank": 17, "kernel": "否",    "reach": "不可能", "why": "只有 mm/khugepaged.c:2049、2210 两处调用，传的 pgt_pmd 是 pmdp_collapse_flush() 取下的旧 pmd，原来指向一张 PTE 页表，按构造一定 present。"}  ],  "observation": "其中 8 处的守卫是架构
- 痕迹文件共 3 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt, reachf4_20261116/changes_judgement.json

## C047 强 present 域 mm/pagewalk.c / walk_pmd_range  行 [105]

- 痕迹文件共 2 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt

## C048 强 present 域 mm/rmap.c / set_tlb_ubc_flush_pending  行 [106]

- 痕迹文件共 3 个：restblind_20261116/codex_blind/notes.md, restblind_20261116/review.json, restblind_20261116/review.txt

## C049 强 present 域 mm/rmap.c / try_to_unmap_poisoned_hugetlb_one  行 [107]

- 痕迹文件共 3 个：restblind_20261116/review.json, restblind_20261116/review.txt, xvlift_20261116/review.txt

## C050 强 present 域 mm/rmap.c / try_to_migrate_one  行 [108, 109]

- `outfmt_20261124/review_sample.json`
  > ": "调用 pte_dirty() 时该项是 present 项（pte_dirty 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "128",    "引擎": "P1",    "文件": "mm/rmap.c",    "行": "2625",    "函数": "try_to_migrate_one",    "特征": "pte_dirty|*pvmw.pte",    "关键资源": "页表项 `*pvmw.pte`（交给 pte_dirty()）",    "要观察的性质": "调用 pte_dirty() 时该项是 present 项（pte_dirty 只对 present 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正
- 痕迹文件共 6 个：encrank_20261115/new_review.json, encrank_20261115/review_new.txt, outfmt_20261124/review_sample.json, replay_samples_more_20261105/items.json, restblind_20261116/review.json, restblind_20261116/review.txt

## C051 强 present 域 mm/vmscan.c / get_pte_pfn  行 [110]

- `reach_20261115/review_new_judgement.json`
  >   "loc": "mm/mprotect.c:733",    "verdict": "不可能",    "why": "只对 VM_PFNMAP 区域遍历，pte 要么为空（pte_pfn 为 0，无害），要么 present。",    "extra": false   },   {    "k": 13,    "loc": "mm/vmscan.c:3610",    "verdict": "不可能",    "why": "get_pte_pfn() 先查 pte_present，非 present 返回 -1，被 continue 跳过；守卫在被调函数的返回值里。",    "extra": true   },   {    "k": 14,    "loc": "mm/vmscan.c:4350",    "verdict": "不可能",    "why": "同 13。",    "extra": true   }  ] }
- `reachsum_20261116/README.md`
  > 订 1（`criteria_amendment1.md`）；两者的 SHA 都在 `criteria_sha256.txt`。  统计行：模型调用 0；Codex 调用 0；构建 0；新确认缺陷 0；新疑点 0。  ## 一句话结论  **有效，但有一个摘要算错了。** 可达候选从 65 条降到 61 条，新滤掉的 4 条正是目标：`can_gather_numa_stats`、`can_gather_numa_stats_pmd`、`get_pte_pfn` 守卫的调用点，逐条核对都安全。召回仍 15/15，三个已确认缺陷都还在候选里（B-2 第 1、B-1 第 5、B-2026-11-16-1 第 25）。当前版本得到 14 个摘要，13 个成立；`copy_huge_pmd` 错了，原因是分析器不认 `goto` 标签。这个错摘要没有影响任何过滤结果，但“错误摘要为 0”这条参考线没达到。  ## 做法（说人话）  有些函数在开头查 present，不 present 就返回一个固定
  > k_mmu.c:3440` | `pmd_dirty` | `can_gather_numa_stats_pmd` | `if (page)` 分支里，安全 | | `fs/proc/task_mmu.c:3456` | `pte_dirty` | `can_gather_numa_stats` | `if (!page) continue;` 之后，安全 | | `mm/vmscan.c:3610` | `pte_dirty` | `get_pte_pfn` | `if (pfn == -1) continue;` 之后，安全 | | `mm/vmscan.c:4350` | `pte_dirty` | `get_pte_pfn` | 同上（MGLRU 的 `lru_gen_look_around`） |  后两条就是 `reach_20261115` 里我和 Codex 人工排除的两条 MGLRU 路径，现在由分析器自动排除了。  **摘要核对**（`check.json`）：  - 
- 痕迹文件共 6 个：reach_20261115/codex_blind/notes.md, reach_20261115/review_new.txt, reach_20261115/review_new_judgement.json, restblind_20261116/review.json, restblind_20261116/review.txt, reachsum_20261116/README.md

## C052 强 present 域 fs/proc/task_mmu.c / make_uffd_wp_pte  行 [111]

- 痕迹文件共 4 个：contract_20261115/review_top30.txt, xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.json, xvdom_20261116/review.txt

## C053 强 present 域 include/linux/swapops.h / pte_swp_clear_flags  行 [112, 113, 114, 115]

- 痕迹文件共 5 个：xvdom_20261116/review.json, xvdom_20261116/review.txt, xvlift_20261116/review.txt, swapcmp_20261122/README.md, swapsupply_20261121/README.md

## C054 强 present 域 mm/huge_memory.c / maybe_pmd_mkwrite  行 [118]

- `orddom_20261116/review.txt`
  > (unlikely(!pmd_none(*vmf->pmd)))    5655 		goto out;    5656  >> 5657 	flush_icache_pages(vma, page, HPAGE_PMD_NR);    5658     5659 	entry = folio_mk_pmd(folio, vma->vm_page_prot);    5660 	if (write)    5661 		entry = maybe_pmd_mkwrite(pmd_mkdirty(entry), vma);    5662  >> 5663 	add_mm_counter(vma->vm_mm, mm_counter_file(folio), HPAGE_PMD_NR);    5664 	folio_add_file_rmap_pmd(folio, page, vma);    5665     5666 	/*    5667 	 * deposit and withdraw wit
- `xvlift_20261116/review.txt`
  >     1213 	return 1;    1214     1215 err:    1216 	pr_warn("thp_anon=%s: error parsing string, ignoring setting\n", str);    1217 	return 0;    1218 }    1219 __setup("thp_anon=", setup_thp_anon);    1220     1221 pmd_t maybe_pmd_mkwrite(pmd_t pmd, struct vm_area_struct *vma)    1222 {    1223 	if (likely(vma->vm_flags & VM_WRITE)) >> 1224 		pmd = pmd_mkwrite(pmd, vma);    1225 	return pmd;    1226 }    1227     1228 static inline bool is_transparent_hu
- 痕迹文件共 4 个：orddom_20261116/review.txt, restblind_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C056 强 present 域 mm/huge_memory.c / copy_huge_non_present_pmd  行 [121, 122, 123, 124]

- 痕迹文件共 2 个：xvdom_20261116/review.json, xvdom_20261116/review.txt

## C057 强 present 域 mm/huge_memory.c / set_pmd_migration_entry  行 [127]

- 痕迹文件共 3 个：xvdom_20261116/review.json, xvdom_20261116/review.txt, p1check_20261115/README.md

## C058 强 present 域 mm/huge_memory.c / remove_migration_pmd  行 [128, 129]

- 痕迹文件共 2 个：xvdom_20261116/review.json, xvdom_20261116/review.txt

## C059 强 present 域 mm/internal.h / __pte_batch_clear_ignored  行 [130, 131, 132, 133]

- 痕迹文件共 2 个：task4_20261125/g5_review.json, xvlift_20261116/codex_blind/notes.md

## C060 强 present 域 mm/internal.h / pte_move_swp_offset  行 [136, 137]

- `xvlift_20261116/review.txt`
  > int idx;    4754 	pte_t pte;    4755     4756 	addr = ALIGN_DOWN(vmf->address, nr_pages * PAGE_SIZE);    4757 	idx = (vmf->address - addr) / PAGE_SIZE;    4758 	pte = ptep_get(ptep);    4759     4760 	if (!pte_same(pte, pte_move_swp_offset(vmf->orig_pte, -idx)))    4761 		return false;    4762 	/*    4763 	 * swap_read_folio() can't handle the case a large folio is hybridly    4764 	 * from different backends. And they are likely corner cases. Similar    
  > 读接口）；编码表：pte_swp_exclusive 在 loongarch, arm 上对定义域外的项出错     提升链：swap_pte_batch@2（mm/internal.h，L3）← pte_next_swp_offset@mm/internal.h:526 | pte_next_swp_offset@0（mm/internal.h，L2）← pte_move_swp_offset@mm/internal.h:506 | pte_move_swp_offset@0（mm/internal.h，L1）← pte_swp_exclusive@mm/internal.h:488；pte_swp_soft_dirty@mm/internal.h:486    5040 	vmf->pte = pte_offset_map_lock(vma->vm_mm, vmf->pmd, vmf->address,    5041 			&vmf->ptl);    5042 	if (unlikely(!vmf
- 痕迹文件共 2 个：task4_20261125/g5_review.json, xvlift_20261116/review.txt

## C061 强 present 域 mm/madvise.c / madvise_folio_pte_batch  行 [138]

- 痕迹文件共 2 个：xvlift_20261116/review.json, xvlift_20261116/review.txt

## C062 强 present 域 mm/memory.c / restore_exclusive_pte  行 [139]

- 痕迹文件共 2 个：xvdom_20261116/review.json, xvdom_20261116/review.txt

## C063 强 present 域 mm/memory.c / do_wp_page  行 [141, 142]

- 痕迹文件共 6 个：checks_v1_20261108/invalid_run2_opaque/review_sample.json, xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.json, xvdom_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C064 强 present 域 mm/memory.c / can_swapin_thp  行 [143]

- 痕迹文件共 2 个：xvlift_20261116/review.json, xvlift_20261116/review.txt

## C065 强 present 域 mm/memory.c / do_swap_page  行 [144]

- `xvdom_20261116/codex_blind/notes.md`
  > 的 readable migration PMD。 | | 16、25 | 同一函数的 device-private write 分支，第 1878～1879 行刚构造 readable device-private PMD；后面的 soft-dirty/uffd 标志不会改变其种类。 | | 17 | fork 入口在 `copy_nonpresent_pte` 第 1084 行已确认 device-exclusive；故障入口在 `do_swap_page` 第 4906 行确认 device-exclusive，再由 `remove_device_exclusive_entry` 第 4628～4631 行重新加锁并匹配 orig_pte。 | | 19 | `try_to_unmap_one` 的非迁移 PVMW 保证旧项为 present 或设备 PFN 项；`swp_pte_prepare` 第 2126 行再分离 present，所以第 2133 行只可能处理非空设备项。PTE
- `s3pfn_20261116/README.md`
  > L`：    - userfaultfd：`vma_can_userfault()` 在判断 `WP_ASYNC` 放行之前，就先拒绝了 `VM_SPECIAL`，所以装不上 uffd-wp 标记；    - guard 标记：`is_valid_guard_vma()` 同样拒绝 `VM_SPECIAL`；    - 交换项、迁移项：只可能出现在私有 `VM_MIXEDMAP` 映射里被写时复制出来的匿名页上。对这种项缺页，走的是 `do_swap_page`，不会进驱动的 `->fault`，也就到不了 `insert_pfn`。驱动预先填相邻页时碰到这种项，`mkwrite` 为假，直接跳过，不读 `pte_pfn`，结果无害。 3. **PMD 级的 `insert_pmd()`**（`mm/huge_memory.c:1609`，可达候选第 45 名）写法相同，也要求 PMD 是非空的非 present 项。DAX 和 device-dax 的页不会迁移，没有 PMD 级的 uff
- 痕迹文件共 9 个：checks_v1_20261108/review_sample.json, reach_20261115/codex_blind/notes.md, swaprev_20261122/review/packets.md, xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt, s3pfn_20261116/README.md, swapsupply_20261121/README.md

## C066 强 present 域 mm/migrate.c / try_to_map_unused_to_zeropage  行 [145]

- 痕迹文件共 2 个：xvdom_20261116/review.json, xvdom_20261116/review.txt

## C067 强 present 域 mm/migrate.c / remove_migration_pte  行 [146, 147]

- `xvdom_20261116/codex_blind/notes.md`
  > /device-exclusive，随后匹配 PFN；并非笼统地“只返回 present”。 - PMD 分支：第 257～265 行只有迁移模式才接受迁移 PMD；第 266～274 行只在非迁移模式接受 device-private；present THP 在迁移模式下被排除。  这些判断在对应 PTL 下成立，成功后锁保留到调用者结束本项处理。  | 报告 | 实际保证 | | --- | --- | | 10、11、18 | `remove_migration_pte` 在 `mm/migrate.c:355` 指定 `PVMW_SYNC|PVMW_MIGRATION`；第 374～378 行保存的 old_pte 为迁移项，第 384～385 行把同一个旧值传给 zeropage 辅助函数。后面构造新项不改变这个旧变量。 | | 22、23 | `remove_migration_pte` 第 370 行调用 `remove_migration_pmd`，源 PMD 已经由迁移遍历器验证；`fol
  > 留到调用者结束本项处理。  | 报告 | 实际保证 | | --- | --- | | 10、11、18 | `remove_migration_pte` 在 `mm/migrate.c:355` 指定 `PVMW_SYNC|PVMW_MIGRATION`；第 374～378 行保存的 old_pte 为迁移项，第 384～385 行把同一个旧值传给 zeropage 辅助函数。后面构造新项不改变这个旧变量。 | | 22、23 | `remove_migration_pte` 第 370 行调用 `remove_migration_pmd`，源 PMD 已经由迁移遍历器验证；`folio_mk_pmd` 及 device-private 重编码只改局部 pmde，直到最终 `set_pmd_at` 才覆盖源 PMD。 | | 15、24 | `copy_huge_pmd` 第 1953～1955 行先确认 valid softleaf；被报告的两个修改接口操作第 1865～1866 行刚构造的 reada
- 痕迹文件共 5 个：replay_samples_more_20261105/items.json, swaprev_20261122/review/packets.md, xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.json, xvdom_20261116/review.txt

## C068 强 present 域 mm/mprotect.c / maybe_change_pte_writable  行 [148, 149]

- 痕迹文件共 3 个：restblind_20261116/review.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C069 强 present 域 mm/mprotect.c / prot_commit_flush_ptes  行 [150]

- 痕迹文件共 2 个：xvlift_20261116/review.json, xvlift_20261116/review.txt

## C070 强 present 域 mm/mremap.c / move_ptes  行 [151]

- `r4_20261115/README.md`
  > 都在 `criteria_sha256.txt`。  统计行：模型调用 0；构建 12（第一批 6 次：riscv 基线和 2 个变异成功、x86 基线成功、x86 的 2 个变异失败；修订 1 后 6 次：基线 2 + 变异 4，全部成功）；QEMU 运行 42（有效 30：阴性 9、覆盖 9、阳性 12；第一批阳性 12 次全部无效）；新确认缺陷 0；新疑点 0。  ## 为什么要加 R4  `rulemap2` 发现，静态候选 `move_ptes`（`mm/mremap.c`）依赖的是：搬移页表时，有效的表项被正确搬到新位置，空的表项保持为空。  这一点很重要。如果某个架构的相关接口出错，mremap 之后用户在新地址看到的就是零，原来的数据丢了。但现有的三条规则（R1 清零、R2 旧翻译失效、R3 指令缓存一致）都不检查这一点。  ## R4 和两个模板  **R4**：用 `mremap` 把一段用户内存搬到新地址后，搬过去的内容必须与原来一致，没访问过的页必须读到零。  
  >  | | P2 | 同上，但只写 `i % 3 != 2` 的页，其余页保持没访问过（页表项为空）；搬移后写过的页要等于原值，没写过的要全为零 |  两个模板加在 `propsuite4.c` 里（= `propsuite3.c` + P1、P2），原有 13 个模板没有改动。  ## 怎么验证  1. **变异**：在架构头文件里定义一个有缺陷的 `move_pte`。这个接口本来就允许架构覆盖，sparc 有真实的实现，而且只在 `move_ptes` 里被调用，所以变异只影响搬移这一条路径。    - **R4a**：搬移时丢掉所有有效表项；    - **R4b**：只丢掉页号为奇数的表项。    - 在 riscv、x86_64 上各构建一个。 2. **阴性对照**：未改动的 HEAD 内核，riscv、x86_64、arm64。 3. **覆盖**：在 `kcov_pa` 的当前版本 KCOV 内核上，确认 P1、P2 真的走到了 `move_ptes`。  ## 中途出
- `rulemap2_20261115/README.md`
  > criteria_sha256.txt`），本轮没有修订。  统计行：模型调用 0；构建 0；新确认缺陷 0；新疑点 0。本轮不构建、不运行内核，只用已有的覆盖和判错结果。  ## 背景  流水线把静态候选映射到性质规则（R1 清零、R2 旧翻译失效、R3 指令缓存一致）时，要求候选的共享资源名**原样**等于 `page, folio, pte, vmf, vma, addr` 之一。上一轮 `kcov_pa` 看到 Z9 执行过 `move_ptes`，但它的资源叫 `new_ptep`，对不上，所以仍被归为转人工。  ## 新映射  只改资源名的匹配，效果类别条件和规则顺序不变：  - 名字按 `_` 切词； - `ptep`/`pmdp` 这类去掉指针后缀 `p`； - 任何一个词属于以下三族之一，就算“用户内存资源”：   - 页：`page, pages, folio, folios, pfn`   - 页表项：`pte, ptes, pmd, pud, p4d, pgd`
  >  | **没达到（0/2）** | | 当前版本转人工至少减少 1 条 | 数字上达到（6→5），但靠的是一个不合理的映射 |  ## 结论  1. **放宽资源名不是好办法，不建议采用。** 新映射多出的两条都是“名字碰巧对上、性质对不上”。当前版本转人工减少的那 1 条，实际是把一个没检查过的依赖误报成了“测过没事”。正式流水线继续用旧映射。 2. **真正的瓶颈是规则太少，而不是名字太严。** 有的候选资源名能对上，规则却不对，`move_ptes` 就是例子：它需要的是“内容保持”规则，现有三条规则里没有。 3. **`move_ptes` 可以用很便宜的办法补上**：    - 新增一条规则 R4“mremap 搬移后原内容保持不变”；    - 对应模板只需在 Z9 的基础上，再检查 `q[0..64KB)` 是否仍然是写入的 `0xCC`。        这样 Z9 已经执行到的 `move_ptes`，就有了对得上的性质。 4. **规则映射应当看“被跳过的效果是什么”
- 痕迹文件共 5 个：rulemap2_20261115/judgement.json, xvlift_20261116/review.json, xvlift_20261116/review.txt, r4_20261115/README.md, rulemap2_20261115/README.md

## C071 回归 present 域 mm/rmap.c / folio_referenced_one  行 [152, 153]

- `outfmt_20261124/review_sample.json`
  > ）",    "要观察的性质": "调用 pte_mkwrite_novma() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "174",    "引擎": "XV",    "文件": "mm/rmap.c",    "行": "986",    "函数": "folio_referenced_one",    "特征": "lift|clear_flush_young_ptes_notify@2|pte_mkold|*pvmw.pte",    "关键资源": "页表项 `*pvmw.pte`（经辅助函数 clear_flush_young_ptes_notify() 第 3 个参数传入，clear_flush_young_ptes_notify 内部对它调用 pte_mkold()）",    "要观察的性质": "调用 pte
  > _mkold()）",    "要观察的性质": "调用 pte_mkold() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "175",    "引擎": "XV",    "文件": "mm/rmap.c",    "行": "989",    "函数": "folio_referenced_one",    "特征": "lift|pmdp_clear_flush_young_notify@2|pmd_mkold|*pvmw.pmd",    "关键资源": "页表项 `*pvmw.pmd`（经辅助函数 pmdp_clear_flush_young_notify() 第 3 个参数传入，pmdp_clear_flush_young_notify 内部对它调用 pmd_mkold()）",    "要观察的性质": "调用 pmd
- `xvlift_20261116/adjudication.json`
  >     "k": 15,    "loc": "mm/util.c:1570",    "claude": "说不清",    "codex": "可能",    "final": "可能（仅调试构建）",    "how": "分歧，读源码裁定：make_device_exclusive 用 FOLL_SPLIT_PMD 只拆 PMD 映射、不拆 folio，大页 folio 的某个 PTE 可以是 device-exclusive；folio_referenced_one:969-975 只查 folio_test_large 就把它交给 folio_pte_batch。开 CONFIG_DEBUG_VM 时 mm/internal.h:420 的 VM_WARN_ON_FOLIO(!pte_present) 必然报 WARNING（各架构都会），x86_64 上 422 行还会对 pte_pfn 读错的 pfn（交换项按 L1TF 取反）取 struct page。不开调试选项时批量数仍为 1，没有可
  > io_test_large 就把它交给 folio_pte_batch。开 CONFIG_DEBUG_VM 时 mm/internal.h:420 的 VM_WARN_ON_FOLIO(!pte_present) 必然报 WARNING（各架构都会），x86_64 上 422 行还会对 pte_pfn 读错的 pfn（交换项按 L1TF 取反）取 struct page。不开调试选项时批量数仍为 1，没有可见后果。与第 4、5 条同根：folio_referenced_one 没处理非 present 的 PFN 交换项。"   },   {    "k": 16,    "loc": "mm/mprotect.c:51",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 17,    "loc": "mm/memory.c:4389",    "claude": "不可能
- `outfmt_20261124/README.md`
  > 限 MAX_PAGECACHE_ORDER | 所有组合下都不超过上限，或使用前已和上限比较 | | P1 | fs/proc/task_mmu.c:1129 smaps_pmd_entry | 页表项 `*pmd`（交给 pmd_young()） | 调用 pmd_young() 时该项是 present 项 | 调用前已确认 present，或这条路径上不可能出现非 present 项 | | XV | mm/rmap.c:986 folio_referenced_one | 页表项 `*pvmw.pte`（经 clear_flush_young_ptes_notify() 第 3 个参数传入，内部调用 pte_mkold()） | 调用 pte_mkold() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏） | 调用前已确认是 present 项 | | TLB | mm/vmalloc.c:2796 free_vmap_block | 内核页表的改动：free_vm
- 痕迹文件共 8 个：contract_20261115/review_top30.txt, outfmt_20261124/review_sample.json, p1check_20261115/codex_blind/notes.md, xvlift_20261116/adjudication.json, xvlift_20261116/review.json, xvlift_20261116/review.txt, outfmt_20261124/README.md, xvlift_20261116/README.md

## C072 强 present 域 mm/rmap.c / folio_unmap_pte_batch  行 [154]

- 痕迹文件共 2 个：xvlift_20261116/review.json, xvlift_20261116/review.txt

## C073 强 present 域 mm/rmap.c / swp_pte_prepare  行 [155]

- 痕迹文件共 2 个：xvdom_20261116/review.json, xvdom_20261116/review.txt

## C074 强 present 域 mm/swapfile.c / pte_same_as_swp  行 [156]

- `xvdom_20261116/codex_blind/notes.md`
  > 0、1266、1305、1338 行。  ## clear_flags 的越域读取是否有后果（第 4、5、13、14 条）  `pte_swp_clear_flags` 只有两类直接入口：  1. `include/linux/leafops.h:55` 的 `softleaf_from_pte`：第 59～60 行先拒绝 present 和 none，第 62 行才清理标志。 2. `mm/swapfile.c:2409` 附近的 `pte_same_as_swp`：确实可以拿到尚未筛种类的 PTE，但清理的是按值传递的局部副本，只用于与某个真实交换项作相等比较。  第二类入口不能简单写成“所有调用者都有守卫”。它允许临时读错/改位，排除依据是结果不影响判断：  - arm 的 exclusive 与只读位重叠，但清它不会清掉 present/protnone 判别位。 - loongarch 的 exclusive 位也不覆盖 present/protnone 判别位。 - x86 的 swa
- 痕迹文件共 3 个：xvdom_20261116/codex_blind/notes.md, xvlift_20261116/review.json, xvlift_20261116/review.txt

## C075 强 present 域 mm/swapfile.c / unuse_pte  行 [157, 158]

- 痕迹文件共 4 个：xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.json, xvdom_20261116/review.txt, xvlift_20261116/review.txt

## C076 强 present 域 mm/userfaultfd.c / move_swap_pte  行 [159]

- 痕迹文件共 3 个：xvdom_20261116/codex_blind/notes.md, xvdom_20261116/review.json, xvdom_20261116/review.txt

## C077 强 present 域 mm/util.c / folio_pte_batch  行 [160, 161]

- `xvlift_20261116/adjudication.json`
  > m/rmap.c:1980",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 2,    "loc": "mm/util.c:1570",    "claude": "说不清",    "codex": "不可能",    "final": "不可能",    "how": "分歧，采纳 Codex：folio_pte_batch 固定传 flags=0，底层 pte_write/pte_young/pte_dirty 在 FPB_MERGE_* 分支里，不执行（mm/internal.h:444-448）；pte_pfn 见第 15 条。"   },   {    "k": 3,    "loc": "mm/mremap.c:291",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "
  > 说不清",    "codex": "可能",    "final": "可能（仅调试构建）",    "how": "分歧，读源码裁定：make_device_exclusive 用 FOLL_SPLIT_PMD 只拆 PMD 映射、不拆 folio，大页 folio 的某个 PTE 可以是 device-exclusive；folio_referenced_one:969-975 只查 folio_test_large 就把它交给 folio_pte_batch。开 CONFIG_DEBUG_VM 时 mm/internal.h:420 的 VM_WARN_ON_FOLIO(!pte_present) 必然报 WARNING（各架构都会），x86_64 上 422 行还会对 pte_pfn 读错的 pfn（交换项按 L1TF 取反）取 struct page。不开调试选项时批量数仍为 1，没有可见后果。与第 4、5 条同根：folio_referenced_one 没处理非 present 的
- `xvlift_20261116/README.md`
  > 68。裁定结果：  | 名次 | 位置 | 裁定 | 说明 | |---|---|---|---| | 4 | `mm/vmscan.c:4279` `lru_gen_look_around` | **可能（新疑点 S4）** | 两人都判“可能”，见下 | | 5 | `mm/rmap.c:986` `folio_referenced_one` | 可能 | 就是已确认的 B-2 | | 15 | `mm/util.c:1570` `folio_pte_batch`（`pte_pfn`） | **可能，只影响调试构建（新疑点 S5）** | 分歧，读源码裁定，见下 | | 2 | `mm/util.c:1570`（`pte_young` 等） | 不可能 | 分歧，采纳 Codex：flags 固定为 0，这几个接口所在的分支不执行 | | 其余 19 条 | | 不可能 | 两人一致 |  **S4：B-2 的 MGLRU 变体（arm64）**  - **路径**：`folio_refere
- 痕迹文件共 4 个：xvlift_20261116/adjudication.json, xvlift_20261116/review.json, xvlift_20261116/review.txt, xvlift_20261116/README.md

## C078 强 present 域 mm/vmscan.c / walk_pmd_range_locked  行 [162, 163]

- 痕迹文件共 2 个：xvlift_20261116/review.json, xvlift_20261116/review.txt

## C079 回归 present 域 mm/vmscan.c / lru_gen_look_around  行 [164]

- `outfmt_20261124/review_sample.json`
  > old()）",    "要观察的性质": "调用 pmd_mkold() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "186",    "引擎": "XV",    "文件": "mm/vmscan.c",    "行": "4279",    "函数": "lru_gen_look_around",    "特征": "lift|test_and_clear_young_ptes_notify@2|pte_mkold|*pte",    "关键资源": "页表项 `*pte`（经辅助函数 test_and_clear_young_ptes_notify() 第 3 个参数传入，test_and_clear_young_ptes_notify 内部对它调用 pte_mkold()）",    "要观察的性质": "调用 pte_
- `reachsum_20261116/README.md`
  > _dirty` | `can_gather_numa_stats` | `if (!page) continue;` 之后，安全 | | `mm/vmscan.c:3610` | `pte_dirty` | `get_pte_pfn` | `if (pfn == -1) continue;` 之后，安全 | | `mm/vmscan.c:4350` | `pte_dirty` | `get_pte_pfn` | 同上（MGLRU 的 `lru_gen_look_around`） |  后两条就是 `reach_20261115` 里我和 Codex 人工排除的两条 MGLRU 路径，现在由分析器自动排除了。  **摘要核对**（`check.json`）：  - 7 个有实际意义的摘要都成立：`can_gather_numa_stats`、`can_gather_numa_stats_pmd`、`get_pte_pfn`、`check_ptes_for_batched_move`、`pte_to_hmm_
- `xvlift_20261116/README.md`
  > PTE 那一行），PMD 那一行排第 20 名。这一条必须靠修订 1 的宏提升才连得上。  ### 3. 两人盲判（`claude.json`、`codex_blind/`、`agreement.json`、`adjudication.json`）  原始一致率 91.3%，κ = 0.68。裁定结果：  | 名次 | 位置 | 裁定 | 说明 | |---|---|---|---| | 4 | `mm/vmscan.c:4279` `lru_gen_look_around` | **可能（新疑点 S4）** | 两人都判“可能”，见下 | | 5 | `mm/rmap.c:986` `folio_referenced_one` | 可能 | 就是已确认的 B-2 | | 15 | `mm/util.c:1570` `folio_pte_batch`（`pte_pfn`） | **可能，只影响调试构建（新疑点 S5）** | 分歧，读源码裁定，见下 | | 2 | `mm/util.c:1570`（`pt
  > | | 2 | `mm/util.c:1570`（`pte_young` 等） | 不可能 | 分歧，采纳 Codex：flags 固定为 0，这几个接口所在的分支不执行 | | 其余 19 条 | | 不可能 | 两人一致 |  **S4：B-2 的 MGLRU 变体（arm64）**  - **路径**：`folio_referenced_one` 在 `lru_gen_enabled()` 为真时，不走 B-2 那条分支，改走 `lru_gen_look_around(&pvmw, nr)`（rmap.c:982-984），同样不查 present。 - **出错**：它调用 `test_and_clear_young_ptes_notify` → arm64 的 `test_and_clear_young_ptes` → `__ptep_test_and_clear_young`（arch/arm64/include/asm/pgtable.h:1306-1320），无条件用 cmpxchg 写回
- 痕迹文件共 8 个：outfmt_20261124/review_sample.json, reach_20261115/codex_blind/notes.md, reach_20261115/new_review.json, reach_20261115/review_new.txt, xvlift_20261116/review.json, xvlift_20261116/review.txt, reachsum_20261116/README.md, xvlift_20261116/README.md

## C080 回归 EC arm / 观察 / pmd_mkinvalid / pmd_leaf true→false+pmd_present true→false  行 [165, 166]

- `ecnoise_20261122/README.md`
  > 不变，整表 946 行（EC 8 行）。   - G3 去噪：第二轮那 29 行**全部**被自动消去（门槛 ≥20）；另一行 E16（i386 没有 NX）也被规则 1 消去；E01～E04 都在。   - G4 新候选：新出现 4 行，两人盲审，结论一致 2/4，κ 0.333，分歧已裁定。 - **候选从 34 行降到 8 行；映射族偏离从 353 条降到 80 条。** - **新线索（完整线索，静态）：arm LPAE 的 `pmd_mkinvalid` 不满足通用约定。**THP 拆分时 `pmdp_invalidate` 写入 `pmd_mkinvalid` 后的项，公共层要求之后 `pmd_present`、`pmd_leaf` 仍为真（`mm/debug_vm_pgtable.c:913-930`）。arm LPAE 上两者都变成假：`pmd_present` 只看有效位，而 `pmd_mkinvalid` 清的正是这一位。arm64、loongarch 都把同一问题当缺陷修
  > ≥20）；另一行 E16（i386 没有 NX）也被规则 1 消去；E01～E04 都在。   - G4 新候选：新出现 4 行，两人盲审，结论一致 2/4，κ 0.333，分歧已裁定。 - **候选从 34 行降到 8 行；映射族偏离从 353 条降到 80 条。** - **新线索（完整线索，静态）：arm LPAE 的 `pmd_mkinvalid` 不满足通用约定。**THP 拆分时 `pmdp_invalidate` 写入 `pmd_mkinvalid` 后的项，公共层要求之后 `pmd_present`、`pmd_leaf` 仍为真（`mm/debug_vm_pgtable.c:913-930`）。arm LPAE 上两者都变成假：`pmd_present` 只看有效位，而 `pmd_mkinvalid` 清的正是这一位。arm64、loongarch 都把同一问题当缺陷修过，arm32 没跟上，主线未改；arm 不跑这条自测。这是引擎加上 `pmd_mkhuge` 后自动比出来的
- 痕迹文件共 4 个：ecnoise_20261122/review/packets.md, outfmt_20261124/review_sample.json, ecnoise_20261122/README.md, outfmt_20261124/README.md

## C081 回归 EC arm / 截断:offset  行 [167]

- 痕迹文件共 5 个：ctxeff_20261118/review.txt, ecscan_20261122/review/packets.md, swaprev_20261122/review/packets.md, mech_state_size_inventory_20261101/README.md, swapsupply_20261121/README.md

## C082 强 EC hexagon / 影响 / mkwrite_novma / read / 改变→保持  行 [168]

- `outfmt_20261124/review_sample.json`
  >    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "162",    "引擎": "XV",    "文件": "mm/memory.c",    "行": "2498",    "函数": "insert_page_into_pte_locked",    "特征": "lift|maybe_mkwrite@0|pte_mkwrite_novma|*pte",    "关键资源": "页表项 `*pte`（经辅助函数 maybe_mkwrite() 第 1 个参数传入，maybe_mkwrite 内部对它调用 pte_mkwrite_novma()）",    "要观察的性质": "调用 pte_mkwrite_novma() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项"
  > : "XV",    "文件": "mm/memory.c",    "行": "2498",    "函数": "insert_page_into_pte_locked",    "特征": "lift|maybe_mkwrite@0|pte_mkwrite_novma|*pte",    "关键资源": "页表项 `*pte`（经辅助函数 maybe_mkwrite() 第 1 个参数传入，maybe_mkwrite 内部对它调用 pte_mkwrite_novma()）",    "要观察的性质": "调用 pte_mkwrite_novma() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "174",    "引擎": "XV",    "文件": "mm/rmap.c",    "行": "986",    "函数":
- `xvdom_20261116/codex_blind/notes.md`
  > 73` 起。  但存在无 present 守卫的调用，并不等于已经证明 bug。要判“可能”，仍需给出同时成立的证据：  1. 确实存在可用 DAX 配置及进入该分支的时序，使旧槽为软件 marker 或其他非 present 项。 2. 该项的架构 `pte_pfn` 解码恰好等于本次真实 DAX 页 PFN，因此能通过第 2494 行；不能假设任意人为捏造的 swap 编码能装进这里。 3. 在使用通用包装的某个报告架构上，这次 `pte_mkwrite_novma` 造成错误结果并由后续页表更新产生后果；部分软件标记只取 `PTE_MARKER_MASK` 内的 offset 位（`include/linux/leafops.h:337`），原始值变化未必改变标记语义。  这些条件没有全部证明，也没有全部排除。未取得的具体触发架构、DAX PFN、marker 编码与错误后果均为 `null`，因此第 28 条保留“说不清”，不据此提出已发现缺陷的结论。继续静态核对时应从 `mm/memory.
- 痕迹文件共 6 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, outfmt_20261124/review_sample.json, patchguide_dev_20261109/runs/iter2/review_sample.json, replay_samples_more_20261105/items.json, xvdom_20261116/codex_blind/notes.md

## C083 强 EC hexagon / 影响 / mkexec / exec / 改变→保持  行 [169]

- 痕迹文件共 1 个：ecprot_20261122/review/packets.md

## C084 强 EC loongarch / 影响 / mkyoung / young / 保持→改变  行 [170, 171]

- `ctxeff_20261118/review.txt`
  >       6194 			goto out_ptl;          6195 		} else if (likely(flags & FAULT_FLAG_WRITE)) {          6196 			vmf.orig_pte = huge_pte_mkdirty(vmf.orig_pte);          6197 		}          6198 	}          6199 	vmf.orig_pte = pte_mkyoung(vmf.orig_pte);       >> 6200 	if (huge_ptep_set_access_flags(vma, vmf.address, vmf.pte, vmf.orig_pte,          6201 						flags & FAULT_FLAG_WRITE))          6202 		update_mmu_cache(vma, vmf.address, vmf.pte);          
- `ecsrc_20261123/review/claude_review.json`
  > 6 pmd_wrprotect 清 _PAGE_RW（arch/x86/include/asm/pgtable.h:516 一带），实现正确。输入覆盖假象。"},  {"id": "M4", "verdict": "排除", "reason": "规则误报",   "why": "loongarch 的用户态保护常量 PAGE_NONE/READONLY/SHARED 不带 _PAGE_ACCESSED，pmd_young 修改前为假，pmd_mkyoung 置位后为真，这正是 mkyoung 的语义；其余可比构建（arm64、ppc64le、ppc64le_hash）的保护常量本来就带访问位，pmd_young 恒真，所以“保持”。是输入覆盖造成的反向假象，loongarch 实现正确。"} ] 
- `ecunreach_20261123/review/codex_review.json`
  > 195 的合取仍为假。公共层可更新既有 PUD 的保护（mm/huge_memory.c:2831），但本轮缺少实际平台上该类映射的证据。"   },   {     "id": "R14",     "verdict": "排除",     "reason": "规则误报",     "why": "arch/riscv/include/asm/pgtable.h:169 的 PAGE_NONE 初始未置访问位，第 1077 行通过 pte_mkyoung 设置它。mm/debug_vm_pgtable.c:322 明确要求旧项经 mkyoung 后为 young。多数样本起初已为 young，只覆盖了重复置位的情况。"   },   {     "id": "R15",     "verdict": "可能",     "reason": "",     "why": "arch/riscv/include/asm/pgtable.h:1062 的 wrprotect 清除写权限，PA
- 痕迹文件共 7 个：ctxeff_20261118/review.txt, ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, ecsrc_20261123/review/claude_review.json, ecsrc_20261123/review/packets.md, ecunreach_20261123/review/codex_review.json, fix_strategy_20261104/gpt_review/review_items.md

## C085 强 EC loongarch / 影响 / mkinvalid / dirty / 保持→改变  行 [172]

- 痕迹文件共 4 个：ecnoise_20261122/review/packets.md, ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, outfmt_20261124/review_sample.json

## C086 强 EC mips / 截断:pfn  行 [173]

- `ecscan_20261122/README.md`
  > 三类检查分组的表，EC 和其他引擎一样只写缓存，不需要人工读源码找约定。 - **映射族从 2415 条偏离、369 行收到 353 条、34 行**（修订 1～4），代价是规则多了四条，每条都写在对应运行之前。 - **盲审后 34 行：完整线索 1 行（arm LPAE 交换项截断，即已登记的 B-2026-11-22-1，校准行），其余 33 行排除。**新行里没有可以报的缺陷。唯一的代码层面新发现是 mips32 XPA 的 `pfn_pte` 在 16K/64K 页下丢页帧号第 22～23（或 20～23）位，但树内能开 XPA 的平台都碰不到，判平台不可达（第四节）。 - 33 行排除里约 30 行是同一类原因：多数表决把**配置差异**（THP、软脏只在少数构建开）、**组合缺调用方总会加的一步**（`pfn_pmd` 后不加 `pmd_mkhuge`）、**折叠层级/硬件限制**当成了偏离。这是下一轮要让引擎自动识别的。  ## 一、接入整版扫描（G2）  - 新引
  > mips64 第 40 位），校准行 | 排除：平台不可达 | 可能 | **维持排除**：第八轮已裁定，Codex 没有给出能到达的平台 | | E02 | arm LPAE `__swp_entry` 截断，校准行 | 完整线索 | 可能 | **维持完整线索**：Codex 的位数分析与我一致，只缺 64GB 以上内存的证据；按设计它看不到 QEMU 实验（B-2026-11-22-1 已观察到） | | E04 | mips `pfn_pte` 截断（mips32xpa 第 22 位、mips64 第 51 位） | 可能 | 排除：平台不可达 | **采纳 Codex，我判错了**：同一构建的 E01 我判不可达，E04 却判可能，口径不一致；树内能开 XPA 的只有 Malta 和通用内核的 32 位板子 |  另有 6 条结论相同、排除原因不同（E06、E16、E17、E19、E20、E22：“规则误报”与“合理的实现差异”之分），不影响结论。  **最终**：完整线
- 痕迹文件共 2 个：ecscan_20261122/review/packets.md, ecscan_20261122/README.md

## C087 强 EC mips / 截断:offset  行 [174]

- `ecscan_20261122/README.md`
  > 去掉 3 条校准行 | 0.968（30/31） | 0.968 | 0（Codex 31 条全判排除，κ 退化） |  κ 低不是分歧多，而是类别极不均衡：双方都把 32 条判为排除，偶然一致的期望就有 0.888。  **三处结论分歧与裁定**（`review/adjudication.json`）：  | 编号 | 对象 | 我 | Codex | 裁定 | |---|---|---|---|---| | E01 | mips `__swp_entry` 截断（mips32xpa 第 23 位、mips64 第 40 位），校准行 | 排除：平台不可达 | 可能 | **维持排除**：第八轮已裁定，Codex 没有给出能到达的平台 | | E02 | arm LPAE `__swp_entry` 截断，校准行 | 完整线索 | 可能 | **维持完整线索**：Codex 的位数分析与我一致，只缺 64GB 以上内存的证据；按设计它看不到 QEMU 实验（B-2026-11-22-1 
  > *（`review/adjudication.json`）：  | 编号 | 对象 | 我 | Codex | 裁定 | |---|---|---|---|---| | E01 | mips `__swp_entry` 截断（mips32xpa 第 23 位、mips64 第 40 位），校准行 | 排除：平台不可达 | 可能 | **维持排除**：第八轮已裁定，Codex 没有给出能到达的平台 | | E02 | arm LPAE `__swp_entry` 截断，校准行 | 完整线索 | 可能 | **维持完整线索**：Codex 的位数分析与我一致，只缺 64GB 以上内存的证据；按设计它看不到 QEMU 实验（B-2026-11-22-1 已观察到） | | E04 | mips `pfn_pte` 截断（mips32xpa 第 22 位、mips64 第 51 位） | 可能 | 排除：平台不可达 | **采纳 Codex，我判错了**：同一构建的 E01 我判不可达，E04 却
- 痕迹文件共 3 个：ecscan_20261122/review/packets.md, swaprev_20261122/review/packets.md, ecscan_20261122/README.md

## C088 强 EC mips / 影响 / mkwrite_novma / write / 改变→保持  行 [175]

- `outfmt_20261124/review_sample.json`
  >    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "162",    "引擎": "XV",    "文件": "mm/memory.c",    "行": "2498",    "函数": "insert_page_into_pte_locked",    "特征": "lift|maybe_mkwrite@0|pte_mkwrite_novma|*pte",    "关键资源": "页表项 `*pte`（经辅助函数 maybe_mkwrite() 第 1 个参数传入，maybe_mkwrite 内部对它调用 pte_mkwrite_novma()）",    "要观察的性质": "调用 pte_mkwrite_novma() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项"
  > : "XV",    "文件": "mm/memory.c",    "行": "2498",    "函数": "insert_page_into_pte_locked",    "特征": "lift|maybe_mkwrite@0|pte_mkwrite_novma|*pte",    "关键资源": "页表项 `*pte`（经辅助函数 maybe_mkwrite() 第 1 个参数传入，maybe_mkwrite 内部对它调用 pte_mkwrite_novma()）",    "要观察的性质": "调用 pte_mkwrite_novma() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "174",    "引擎": "XV",    "文件": "mm/rmap.c",    "行": "986",    "函数":
- `xvdom_20261116/codex_blind/notes.md`
  > 73` 起。  但存在无 present 守卫的调用，并不等于已经证明 bug。要判“可能”，仍需给出同时成立的证据：  1. 确实存在可用 DAX 配置及进入该分支的时序，使旧槽为软件 marker 或其他非 present 项。 2. 该项的架构 `pte_pfn` 解码恰好等于本次真实 DAX 页 PFN，因此能通过第 2494 行；不能假设任意人为捏造的 swap 编码能装进这里。 3. 在使用通用包装的某个报告架构上，这次 `pte_mkwrite_novma` 造成错误结果并由后续页表更新产生后果；部分软件标记只取 `PTE_MARKER_MASK` 内的 offset 位（`include/linux/leafops.h:337`），原始值变化未必改变标记语义。  这些条件没有全部证明，也没有全部排除。未取得的具体触发架构、DAX PFN、marker 编码与错误后果均为 `null`，因此第 28 条保留“说不清”，不据此提出已发现缺陷的结论。继续静态核对时应从 `mm/memory.
- 痕迹文件共 6 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, outfmt_20261124/review_sample.json, patchguide_dev_20261109/runs/iter2/review_sample.json, replay_samples_more_20261105/items.json, xvdom_20261116/codex_blind/notes.md

## C089 强 EC mips / 影响 / mkdirty / dirty / 改变→保持  行 [176]

- `outfmt_20261124/review_sample.json`
  > t 项有定义）",    "不算失配的条件": "调用前已确认 present，或这条路径上不可能出现非 present 项",    "核对": "正确"   },   {    "序号": "139",    "引擎": "XV",    "文件": "include/linux/pgtable.h",    "行": "1680",    "函数": "modify_prot_start_ptes",    "特征": "dom|pte_mkdirty|*ptep",    "关键资源": "页表项 `*ptep`（交给 pte_mkdirty()）",    "要观察的性质": "调用 pte_mkdirty() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "194",    "引擎": "TLB",    
  > 可能出现非 present 项",    "核对": "正确"   },   {    "序号": "139",    "引擎": "XV",    "文件": "include/linux/pgtable.h",    "行": "1680",    "函数": "modify_prot_start_ptes",    "特征": "dom|pte_mkdirty|*ptep",    "关键资源": "页表项 `*ptep`（交给 pte_mkdirty()）",    "要观察的性质": "调用 pte_mkdirty() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "194",    "引擎": "TLB",    "文件": "mm/sparse-vmemmap.c",    "行": "179",    
- 痕迹文件共 6 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, fix_strategy_20261104/gpt_review/review_items.md, outfmt_20261124/review_sample.json, patchguide_dev_20261109/runs/iter2/review_sample.json, xvdom_20261116/codex_blind/notes.md

## C090 强 EC powerpc / 影响 / mkwrite_novma / protnone / 保持→改变  行 [177, 183]

- 痕迹文件共 4 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, ecsrc_20261123/review/packets.md, replay_samples_more_20261105/items.json

## C091 强 EC powerpc / 观察 / pud_mkclean+pud_mkdirty+pud_mkold+pud_mkwrite+pud_wrprotect / pud_present false→true  行 [178, 179, 180, 181, 182]

- 痕迹文件共 2 个：ecscan_20261122/review/packets.md, ecunreach_20261123/review/packets.md

## C092 强 EC powerpc / 截断:offset  行 [184]

- 痕迹文件共 2 个：ecscan_20261122/review/packets.md, swaprev_20261122/review/packets.md

## C093 强 EC powerpc / 影响 / wrprotect / read / 保持→改变  行 [185]

- `ecprot_20261122/review/claude_review.json`
  > 不精确），pte_mkclean 无可清。输入覆盖造成的假象：本构建上能求得确定值的保护常量里，观察的值本来就等于修改要设的值（或修改要清的位本来就没有），所以“保持”；其余构建有起始状态相反的保护常量，所以“改变”。不是实现不一致"  },  {   "id": "N4",   "verdict": "排除",   "reason": "规则误报",   "why": "x86 能确定的都已不可写（PAGE_SHARED 等不精确），pte_wrprotect 无可清。输入覆盖造成的假象：本构建上能求得确定值的保护常量里，观察的值本来就等于修改要设的值（或修改要清的位本来就没有），所以“保持”；其余构建有起始状态相反的保护常量，所以“改变”。不是实现不一致"  },  {   "id": "N5",   "verdict": "排除",   "reason": "合理的实现差异",   "why": "book3s64 的 protnone 编码是“在场但无 RWX”，加写位后自然不再是 p
  > 修改要清的位本来就没有），所以“保持”；其余构建有起始状态相反的保护常量，所以“改变”。不是实现不一致"  },  {   "id": "N11",   "verdict": "可能",   "reason": "",   "why": "ppc8xx（arch/powerpc/include/asm/nohash/32/pte-8xx.h:46-47,87-96,127）：PAGE_NONE 用 _PAGE_NA(0x200) 表示，pte_wrprotect/ptep_set_wrprotect 或上 _PAGE_RO(0x600)，NA 变成 RO，pte_read 由假变真，即写保护让不可访问的项变成只读可读。与 5d9cea8a552e（8xx PAGE_NONE 的 pte_read）同一编码问题的另一面。常见调用方（fork 的 COW 只对 pte_write 为真的项写保护，PAGE_NONE 的 pte_write 为假）碰不到，没找到对 PROT_NONE 项写保护的路径
- `ecprot_20261122/README.md`
  > 增 14 行，两人盲审结论一致 14/14（κ 1.0）；可能 1 行，排除 13 行。**   - 排除的主要原因是“输入覆盖”假象（8 行）：某构建能求得确定值的保护常量，观察值本来就等于修改要设的值，于是被算成“保持”。例如 mips 只有内核保护值求得确定，它们本来就带脏位，`pte_mkdirty` 自然改不了什么。其余是各架构编码不同（影子栈、protnone 的表示）。   - **可能（N11）**：ppc8xx 的 `pte_wrprotect`/`ptep_set_wrprotect` 或上 `_PAGE_RO`(0x600)，而 `PAGE_NONE` 用 `_PAGE_NA`(0x200) 表示，写保护后变成可读的只读项（`arch/powerpc/include/asm/nohash/32/pte-8xx.h:46-47,87-96,127`）。与第四轮样本 `5d9cea8a552e`（8xx `PAGE_NONE` 的 `pte_read`）是同一编码问题的另一面
- 痕迹文件共 3 个：ecprot_20261122/review/claude_review.json, ecprot_20261122/review/packets.md, ecprot_20261122/README.md

## C094 回归 EC riscv / 观察 / pud_leaf+pud_mkclean+pud_mkdirty+pud_mkold+pud_mkwrite+pud_mkyoung+pud_wrprotect / pud_leaf true→false  行 [186, 191, 192, 194, 195, 196, 197]

- `ecunreach_20261123/README.md`
  > 1144 条）、ppc64le_hash（2184 条）的行为变了（`results/changed_df.json`）。   - ppc64le：原来“依赖运行时”的 PUD 组合变成确定值（936 条）或“不适用”。   - ppc64le_hash：“不支持”变为“不适用”。   - 其他 19 个构建一条没变，运行时组合里也没有遇到不可达。 - **G3 开发集召回：4/8，没有提高**。`144bb0aee33a`（x86 `pud_leaf`）仍未中，原因查清了：   - v6.11 上，PAGE_NONE 的 PUD 大页 `pud_leaf`：x86_64 修复前为假、打上修复后为真，修复确实翻转了它；ppc64le 为真；arm64 是“不精确”。   - 所以这一格只有 2 个构建可比，凑不够规则 4 要求的 3 个。   - 剩下的障碍是 arm64 在 PAGE_NONE 下的 `pud_leaf` 算不准。 - **G4 df 噪声**：候选 25 → 42
  > .json`）。   - ppc64le：原来“依赖运行时”的 PUD 组合变成确定值（936 条）或“不适用”。   - ppc64le_hash：“不支持”变为“不适用”。   - 其他 19 个构建一条没变，运行时组合里也没有遇到不可达。 - **G3 开发集召回：4/8，没有提高**。`144bb0aee33a`（x86 `pud_leaf`）仍未中，原因查清了：   - v6.11 上，PAGE_NONE 的 PUD 大页 `pud_leaf`：x86_64 修复前为假、打上修复后为真，修复确实翻转了它；ppc64le 为真；arm64 是“不精确”。   - 所以这一格只有 2 个构建可比，凑不够规则 4 要求的 3 个。   - 剩下的障碍是 arm64 在 PAGE_NONE 下的 `pud_leaf` 算不准。 - **G4 df 噪声**：候选 25 → 42 行，新增 17 行、没有消失的。   - 盲审：我先封存结论（`review/claude_review
- `rvpud_20261124/README.md`
  > 接崩溃**（T4，3/3）：内核把这 1GB 叶子项当成下一级页表去遍历，按叶子项里的物理地址（设备 BAR，0x400000000）去读“页表”，而线性映射里没有这段地址，于是在 `change_protection` 里访问出错（Oops），init 被杀，内核 panic。  对照：  - 改成只读而不是 PROT_NONE（T2）：0/3 出现 `bad pud`。 - 仿照 x86 的修复 `144bb0aee33a`，把 `pud_leaf` 改成只看叶子位（T3、T5）：`bad pud` 0/3，崩溃 0/3。改回可读写后能读回原来写进去的数据，写入也正常。  每次运行都先在内核日志里确认 1GB 映射已经建好（`vfio_pci_mmap_huge_fault(,order = 18) BAR 2 ...: 0x100`），15 次全部可评。  ## 怎么做的  - **1GB 映射从哪来**：QEMU 接一块 `ivshmem-plain` 共享内存设备（2GB 
- 痕迹文件共 5 个：cross_arch_sample_set_20261102/items.json, ecscan_20261122/review/packets.md, ecunreach_20261123/review/packets.md, ecunreach_20261123/README.md, rvpud_20261124/README.md

## C095 强 EC riscv / 影响 / mkwrite_shstk / dirty / 改变→保持  行 [187]

- 痕迹文件共 2 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md

## C096 强 EC riscv / 影响 / mkyoung / young / 保持→改变  行 [188, 193]

- `ctxeff_20261118/review.txt`
  >       6194 			goto out_ptl;          6195 		} else if (likely(flags & FAULT_FLAG_WRITE)) {          6196 			vmf.orig_pte = huge_pte_mkdirty(vmf.orig_pte);          6197 		}          6198 	}          6199 	vmf.orig_pte = pte_mkyoung(vmf.orig_pte);       >> 6200 	if (huge_ptep_set_access_flags(vma, vmf.address, vmf.pte, vmf.orig_pte,          6201 						flags & FAULT_FLAG_WRITE))          6202 		update_mmu_cache(vma, vmf.address, vmf.pte);          
- `ecunreach_20261123/review/codex_review.json`
  > 195 的合取仍为假。公共层可更新既有 PUD 的保护（mm/huge_memory.c:2831），但本轮缺少实际平台上该类映射的证据。"   },   {     "id": "R14",     "verdict": "排除",     "reason": "规则误报",     "why": "arch/riscv/include/asm/pgtable.h:169 的 PAGE_NONE 初始未置访问位，第 1077 行通过 pte_mkyoung 设置它。mm/debug_vm_pgtable.c:322 明确要求旧项经 mkyoung 后为 young。多数样本起初已为 young，只覆盖了重复置位的情况。"   },   {     "id": "R15",     "verdict": "可能",     "reason": "",     "why": "arch/riscv/include/asm/pgtable.h:1062 的 wrprotect 清除写权限，PA
- 痕迹文件共 6 个：ctxeff_20261118/review.txt, ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, ecunreach_20261123/review/codex_review.json, ecunreach_20261123/review/packets.md, fix_strategy_20261104/gpt_review/review_items.md

## C097 强 EC riscv / 观察 / pmd_mkinvalid / pmd_leaf true→false+pmd_present true→false  行 [189, 190]

- 痕迹文件共 4 个：ecnoise_20261122/review/packets.md, ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, outfmt_20261124/review_sample.json

## C098 强 EC x86 / 影响 / wrprotect / write / 改变→保持  行 [198, 201, 204]

- `ecsrc_20261123/review/claude_review.json`
  > 4le、ppc64le_hash）是因为它们有保护常量本身带脏位。x86 pmd_mkclean 清 _PAGE_DIRTY_BITS（含 SAVED_DIRTY），实现正确。输入覆盖假象。"},  {"id": "M3", "verdict": "排除", "reason": "规则误报",   "why": "x86 能确定的保护常量（PAGE_READONLY、PAGE_COPY 等）本身不可写，pmd_write 修改前就是假，pmd_wrprotect 只能“保持”；可写的 PAGE_SHARED、PAGE_KERNEL 在 x86 上 imprecise（影子栈相关的 _PAGE_SAVED_DIRTY 处理使求值不精确），不参加。x86 pmd_wrprotect 清 _PAGE_RW（arch/x86/include/asm/pgtable.h:516 一带），实现正确。输入覆盖假象。"},  {"id": "M4", "verdict": "排除", "reason": "规
  > ", "verdict": "排除", "reason": "规则误报",   "why": "x86 能确定的保护常量（PAGE_READONLY、PAGE_COPY 等）本身不可写，pmd_write 修改前就是假，pmd_wrprotect 只能“保持”；可写的 PAGE_SHARED、PAGE_KERNEL 在 x86 上 imprecise（影子栈相关的 _PAGE_SAVED_DIRTY 处理使求值不精确），不参加。x86 pmd_wrprotect 清 _PAGE_RW（arch/x86/include/asm/pgtable.h:516 一带），实现正确。输入覆盖假象。"},  {"id": "M4", "verdict": "排除", "reason": "规则误报",   "why": "loongarch 的用户态保护常量 PAGE_NONE/READONLY/SHARED 不带 _PAGE_ACCESSED，pmd_young 修改前为假，pmd_mkyoung 置位后
- 痕迹文件共 7 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, ecsrc_20261123/review/claude_review.json, ecsrc_20261123/review/packets.md, ecunreach_20261123/review/packets.md, patchguide_dev_20261109/runs/iter2/review_sample.json, tlbhook_20261117/review.txt

## C099 强 EC x86 / 影响 / mkclean / dirty / 改变→保持  行 [199, 202, 203]

- `ecsrc_20261123/review/claude_review.json`
  > write（写权限由 pmd_modify/maybe_pmd_mkwrite 按 vma 给出）。输入覆盖假象。"},  {"id": "M2", "verdict": "排除", "reason": "规则误报",   "why": "x86 的用户态保护常量都不带 _PAGE_DIRTY（arch/x86/include/asm/pgtable_types.h），能确定的 9～10 个常量上 pmd_dirty 修改前本来就是假，pmd_mkclean 自然“保持”；带脏位的内核常量在 x86 上是 imprecise（不参加）。多数“改变”的构建（arm64、loongarch、ppc64le、ppc64le_hash）是因为它们有保护常量本身带脏位。x86 pmd_mkclean 清 _PAGE_DIRTY_BITS（含 SAVED_DIRTY），实现正确。输入覆盖假象。"},  {"id": "M3", "verdict": "排除", "reason": "规则误报",   
  >  "x86 的用户态保护常量都不带 _PAGE_DIRTY（arch/x86/include/asm/pgtable_types.h），能确定的 9～10 个常量上 pmd_dirty 修改前本来就是假，pmd_mkclean 自然“保持”；带脏位的内核常量在 x86 上是 imprecise（不参加）。多数“改变”的构建（arm64、loongarch、ppc64le、ppc64le_hash）是因为它们有保护常量本身带脏位。x86 pmd_mkclean 清 _PAGE_DIRTY_BITS（含 SAVED_DIRTY），实现正确。输入覆盖假象。"},  {"id": "M3", "verdict": "排除", "reason": "规则误报",   "why": "x86 能确定的保护常量（PAGE_READONLY、PAGE_COPY 等）本身不可写，pmd_write 修改前就是假，pmd_wrprotect 只能“保持”；可写的 PAGE_SHARED、PAGE_KERNEL
- 痕迹文件共 7 个：ecprot_20261122/review/packets.md, ecscan_20261122/review/packets.md, ecsrc_20261123/review/claude_review.json, ecsrc_20261123/review/packets.md, ecunreach_20261123/review/packets.md, outfmt_20261124/review_sample.json, tlbhook_20261117/review.txt

## C100 强 EC x86 / 影响 / mkexec / protnone / 改变→保持  行 [200]

- 痕迹文件共 1 个：ecprot_20261122/review/packets.md

## C101 强 TLB T2|set_pte_at(&init_mm) / mm/highmem.c  行 [205]

- `tlbhook_20261117/adjudication.json`
  > T2",    "loc": "mm/highmem.c:291",    "func": "map_new_virtual",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 10,    "rule": "T2",    "loc": "mm/highmem.c:707",    "func": "__kmap_local_sched_in",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 11,    "rule": "T2",    "loc": "mm/hugetlb_vmemmap.c:232",    "func": "vmemmap_remap_pte",    "claude": "不可能",    "codex": "不
- 痕迹文件共 5 个：ctxeff_20261118/review.txt, outfmt_20261124/review_sample.json, tlbhook_20261117/adjudication.json, tlbhook_20261117/review.json, tlbhook_20261117/review.txt

## C102 强 TLB T2|set_pte_at(&init_mm) / mm/hugetlb_vmemmap.c  行 [206, 207]

- `tlbhook_20261117/adjudication.json`
  >  "mm/highmem.c:707",    "func": "__kmap_local_sched_in",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 11,    "rule": "T2",    "loc": "mm/hugetlb_vmemmap.c:232",    "func": "vmemmap_remap_pte",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 12,    "rule": "T2",    "loc": "mm/hugetlb_vmemmap.c:259",    "func": "vmemmap_restore_pte",    "claude": "不可能",    "codex": 
  > /hugetlb_vmemmap.c:232",    "func": "vmemmap_remap_pte",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 12,    "rule": "T2",    "loc": "mm/hugetlb_vmemmap.c:259",    "func": "vmemmap_restore_pte",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 13,    "rule": "T2",    "loc": "mm/kasan/init.c:103",    "func": "zero_pte_populate",    "claude": "不可能",    "codex": "说不清", 
- `tlbhook_20261117/review.txt`
  > 9  ==================================================================================================== [11] 公共侧：建立或修改内核映射后，这个函数和它的调用者里都没有找到 flush_cache_vmap / flush_tlb_kernel_range 等刷新     mm/hugetlb_vmemmap.c:232  函数 vmemmap_remap_pte  写法 set_pte_at(&init_mm)     相关钩子不为空的架构：arc, arm, m68k, mips, nios2, riscv, sh, sparc, um, xtensa     207 	/* Remapping the head page requires r/w */     208 	if (unlikely(walk->nr_walked == 0 && walk->vmemmap_head)) { 
- 痕迹文件共 4 个：outfmt_20261124/review_sample.json, tlbhook_20261117/adjudication.json, tlbhook_20261117/review.json, tlbhook_20261117/review.txt

## C103 强 TLB T2|set_pte_at(&init_mm) / mm/sparse-vmemmap.c  行 [208]

- `outfmt_20261124/review_sample.json`
  >   "要观察的性质": "调用 pte_mkdirty() 时该项是 present 项（修改接口，用在非 present 项上会把项改坏）",    "不算失配的条件": "调用前已确认是 present 项",    "核对": "正确"   },   {    "序号": "194",    "引擎": "TLB",    "文件": "mm/sparse-vmemmap.c",    "行": "179",    "函数": "vmemmap_pte_populate",    "特征": "T2|set_pte_at(&init_mm)",    "关键资源": "内核页表的改动：set_pte_at(&init_mm)（建立、改动或释放内核映射）",    "要观察的性质": "改动后本函数或调用链（向上至多 8 层）调用了 TLB/缓存刷新钩子，使改动在需要刷新的架构上生效",    "不算失配的条件": "调用链上有刷新，或这项改动在被使用前已由其他机制保证生效（例如延迟统一刷新）",   
- `tlbhook_20261117/adjudication.json`
  >  "mm/secretmem.c:231",    "func": "secretmem_free_folio",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 19,    "rule": "T2",    "loc": "mm/sparse-vmemmap.c:179",    "func": "vmemmap_pte_populate",    "claude": "不可能",    "codex": "不可能",    "final": "不可能",    "how": "两人一致"   },   {    "k": 20,    "rule": "T2",    "loc": "mm/vmalloc.c:135",    "func": "vmap_pte_range",    "claude": "不可能",    "codex": "不可能",    "fi
- 痕迹文件共 4 个：outfmt_20261124/review_sample.json, tlbhook_20261117/adjudication.json, tlbhook_20261117/review.json, tlbhook_20261117/review.txt

## C104 强 WK free_initmem / arm  行 [209]

- `evcard_20261121/review/adjudication.json`
  > ueue": [     "new"    ],    "verdict": "排除"   },   "11": {    "id": "WK:arch/powerpc/mm/book3s64/slice.c:vma_mmu_pagesize",    "queue": [     "new"    ],    "verdict": "排除"   },   "12": {    "id": "WK:arch/arm/mm/init.c:free_initmem",    "queue": [     "new"    ],    "verdict": "未决"   },   "13": {    "id": "WT:arch/x86/kernel/tsc.c:quick_pit_calibrate",    "queue": [     "new"    ],    "verdict": "排除"   },   "14": {    "id": "WK:arch/x86/kernel/upr
- 痕迹文件共 4 个：evcard_20261121/review/adjudication.json, evcard_20261121/review/items.json, evcard_20261121/review/packets.md, task4_20261125/README.md

## C105 强 WK vma_mmu_pagesize / powerpc  行 [210]

- `evcard_20261121/review/adjudication.json`
  >   ],    "verdict": "未决"   },   "10": {    "id": "WT:arch/sparc/kernel/of_device_32.c:build_device_resources",    "queue": [     "new"    ],    "verdict": "排除"   },   "11": {    "id": "WK:arch/powerpc/mm/book3s64/slice.c:vma_mmu_pagesize",    "queue": [     "new"    ],    "verdict": "排除"   },   "12": {    "id": "WK:arch/arm/mm/init.c:free_initmem",    "queue": [     "new"    ],    "verdict": "未决"   },   "13": {    "id": "WT:arch/x86/kernel/tsc.c:quick_p
- 痕迹文件共 4 个：evcard_20261121/review/adjudication.json, evcard_20261121/review/items.json, evcard_20261121/review/packets.md, outfmt_20261124/review_sample.json

## C106 强 WK set_swbp / x86  行 [211]

- `evcard_20261121/review/adjudication.json`
  > queue": [     "new"    ],    "verdict": "未决"   },   "13": {    "id": "WT:arch/x86/kernel/tsc.c:quick_pit_calibrate",    "queue": [     "new"    ],    "verdict": "排除"   },   "14": {    "id": "WK:arch/x86/kernel/uprobes.c:set_swbp",    "queue": [     "new"    ],    "verdict": "排除"   },   "15": {    "id": "WT:arch/xtensa/mm/cache.c:flush_dcache_folio",    "queue": [     "new"    ],    "verdict": "排除"   },   "16": {    "id": "ORD:mm/swap_table.h:__
- 痕迹文件共 3 个：evcard_20261121/review/adjudication.json, evcard_20261121/review/items.json, evcard_20261121/review/packets.md

## C107 强 XA pudp_huge_get_and_clear_full / powerpc  行 [212]

- 痕迹文件共 2 个：outfmt_20261124/review_sample.json, outfmt_20261124/README.md

## C108 强 CTX flush_dcache_folio / sh / 调用点 fs/aio.c:1200 aio_complete  行 [213]

- 痕迹文件共 2 个：ctxeff_20261118/review.json, ctxeff_20261118/review.txt

## C109 强 WT fs/jbd2/journal.c / journal_reset  行 [214, 215]

- 痕迹文件共 2 个：widthtrunc3_20261117/review.json, widthtrunc3_20261117/review.txt

## C111 强 WT arg:u64_stats_add#1 / duration  行 [217, 219]

- 痕迹文件共 2 个：widthtrunc3_20261117/review.json, widthtrunc3_20261117/review.txt

## C115 强 WK free_initmem / mips  行 [222]

- `outfmt_20261124/README.md`
  > t 项（修改接口，用在非 present 项上会把项改坏） | 调用前已确认是 present 项 | | TLB | mm/vmalloc.c:2796 free_vmap_block | 内核页表的改动：free_vmap_area_noflush | 改动后调用链（至多 8 层）调用了 TLB/缓存刷新钩子 | 调用链上有刷新，或改动在被使用前已由其他机制保证生效 | | WK | arch/mips/mm/init.c:499 free_initmem | 弱定义 free_initmem() 默认实现的效果：调用 free_initmem_default() | mips 的覆盖实现在所有路径上都完成这项效果（它只在 `!(free_init_pages_eva)` 时才做） | 条件不满足的情形在该架构上本就不需要这项效果 | | XA | arch/powerpc/mm/book3s64/pgtable.c pudp_huge_get_and_clear_full | 该函数收
  > t 项上会把项改坏） | 调用前已确认是 present 项 | | TLB | mm/vmalloc.c:2796 free_vmap_block | 内核页表的改动：free_vmap_area_noflush | 改动后调用链（至多 8 层）调用了 TLB/缓存刷新钩子 | 调用链上有刷新，或改动在被使用前已由其他机制保证生效 | | WK | arch/mips/mm/init.c:499 free_initmem | 弱定义 free_initmem() 默认实现的效果：调用 free_initmem_default() | mips 的覆盖实现在所有路径上都完成这项效果（它只在 `!(free_init_pages_eva)` 时才做） | 条件不满足的情形在该架构上本就不需要这项效果 | | XA | arch/powerpc/mm/book3s64/pgtable.c pudp_huge_get_and_clear_full | 该函数收到的页表项（powerpc 实现） |
- 痕迹文件共 2 个：outfmt_20261124/review_sample.json, outfmt_20261124/README.md

## C116 强 CTX set_memory_rw / loongarch / 调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page  行 [223]

- 痕迹文件共 3 个：ctxeff_20261118/review.json, ctxeff_20261118/review.txt, tlbhook_20261117/review.txt

## C117 强 CTX set_memory_rw / riscv / 调用点 kernel/power/snapshot.c:71 hibernate_restore_unprotect_page  行 [224]

- 痕迹文件共 3 个：ctxeff_20261118/review.json, ctxeff_20261118/review.txt, tlbhook_20261117/review.txt