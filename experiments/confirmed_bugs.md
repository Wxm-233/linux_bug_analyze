# 本地确认缺陷登记

只在本地记录，**不对外报告**（交接文档第六节）。每条都要有：在哪、哪些架构、怎么触发、后果、证据、是怎么发现的、当前状态。确认由用户决定。

旧方向里还有两个经运行确认的 RISC-V 问题（kexec 关机、patch_map 与 EXECMEM），见 `../../交接文档.md` 第七节和当时的实验目录，这里不重复。

---

## B-2026-11-15-1：smaps 在 THP 迁移期间读迁移项的 young/dirty（S1）

- **确认**：2026-11-15，用户确认（“都记为确认”）。
- **位置**：`fs/proc/task_mmu.c`，`smaps_pmd_entry()` 调用 `smaps_account(mss, page, true, pmd_young(*pmd), pmd_dirty(*pmd), locked, present)` 那一行（`df2908090cda` 第 1129 行）。
- **问题**：PMD 不 present 时（THP 迁移项；开了 device-private 时还有 device-private 项），仍对它调用只对 present 项有定义的 `pmd_young()`、`pmd_dirty()`。同文件的 PTE 路径 `smaps_pte_entry()` 只在 `pte_present()` 时才读这两位。
- **架构**：riscv、x86_64、arm64 都受影响，读错的位各不相同：
  - arm64：AF（第 10 位）是交换类型的最高位，迁移项类型 27 的这一位是 1，所以 Referenced 被多算；
  - riscv：`_PAGE_DIRTY`（第 7 位）是交换类型的第 0 位，读成脏；
  - x86_64：`pmd_dirty` 包含第 58 位 `_PAGE_SAVED_DIRTY`，它落在取反后的偏移里，读成脏。

  riscv、x86_64 读成脏页后，LazyFree 被少算，Shared_Dirty 被多算。
- **触发**：一边迁移 THP（`move_pages` 在 NUMA 节点间来回迁移），一边读 `/proc/<pid>/smaps`。
- **后果**：迁移进行期间，smaps 的 Referenced、LazyFree、Shared_Dirty 短暂失真；迁移结束后恢复。属于统计错误，不破坏数据。
- **证据**：`case_taxonomy/p1dyn_20261115/`。三个架构的 plain 内核各 3/3 复现；修复变异 F1（改成 `present && pmd_young/dirty`）后 0/3；对照变异 F2 仍 3/3。
- **发现路径**：依赖缺失样本 `depmine_20261115`（P1 类）→ P1 静态检查 `p1check_20261115`（当前版本 O1 第 1、2 条，我和 Codex 盲判都判“可能”）→ 动态验证 `p1dyn_20261115`。
- **状态**：只测了 v7.3-rc2（`df2908090cda`），不知道上游之后是否已修。未对外报告。
- **上游状态（2026-11-16 联网只读核对）**：**未修**。主线 v7.4-rc3（2026-11-15）、linux-next、akpm/mm 的 `mm-unstable` 和 `mm-new` 里，相关函数都和 v7.3-rc2 一样，没有排队的修复补丁。lore.kernel.org 有人机验证，邮件列表上有没有人报告过、或交过还没进任何树的补丁，没有查到。
- **邮件列表核对（2026-11-17，lore.kernel.org）**：**已有人交了相同的补丁**。Usama Arif《[PATCH v2 3/4] fs/proc/task_mmu: don't read young/dirty from a non-present PMD in smaps》（https://lore.kernel.org/all/20261116063624.1382944-4-usama.arif@linux.dev/ ，2026-11-16；v1 是 2026-11-11），修法和我们的 F1 一样，`Fixes:` 也是 c94b6923fa0a，抄送 stable，已有 Lorenzo Stoakes、Baolin Wang、Zi Yan 的 Reviewed-by 和 David Hildenbrand 的 Acked-by。他的说明只写了 x86_64 device-private 的情况；我们在 arm64（Referenced 失真）和 riscv（dirty 失真）上用迁移项复现过，这部分是他没有的。**结论：不再发我们的补丁 0002，改为回复他的补丁，补充测试结果并给 Tested-by。** 我们的发现（11-15）晚于他的 v1（11-11），属于独立重新发现，不算首次发现。

## B-2026-11-15-2：回收时清 device-exclusive 页表项的访问位，arm64 上把它改成坏交换项（S2）

- **确认**：2026-11-15，用户确认（“都记为确认”）。
- **位置**：`mm/rmap.c`，`folio_referenced_one()`。`page_vma_mapped_walk()` 在非迁移模式下会返回 device-exclusive 项（`check_pte()`），这里不查 present，就走 `clear_flush_young_ptes_notify()` → `ptep_clear_flush_young()` → 架构的 `ptep_test_and_clear_young()`。
- **问题**：对非 present 的 device-exclusive 项调用了只对 present 项有定义的“清访问位”接口。同一系列补丁修过 `page_idle`、`try_to_unmap_one` 等相似路径（如 `3faa3ebc89c1`、`65529295607f`），这里没修。
- **架构**：
  - **arm64 受影响**：`__ptep_test_and_clear_young()` 无条件清 AF（第 10 位）。这一位是 device-exclusive 类型 30（11110）的最高位，清掉后变成 14（01110），成了交换文件 14 的普通交换项；
  - riscv 不受影响：它先查 young，而这一位在 device-exclusive 项里是 0；
  - x86_64 不受影响：访问位（第 5 位）在交换项里恒为 0；
  - loongarch 用通用实现（也是先查 young），没测。
- **触发**：用到 `make_device_exclusive()` 的驱动（实验里用 `lib/test_hmm` 的 `HMM_DMIRROR_EXCLUSIVE`）把页设成 device-exclusive，之后发生经典 LRU 的内存回收（实验里用 cgroup v2 的 `memory.reclaim`，配 zram 交换，关 MGLRU）。
- **后果**：这些页表项变成指向不存在交换文件的交换项。进程再访问这些页时，内核反复打印 `get_swap_device: Bad swap file entry 38000000000xxxxx`，缺页处理返回后立刻再次缺页，进程卡在死循环里；原来那一页也找不回来了。
- **证据**：`case_taxonomy/p1dyn_20261115/`。arm64 plain 3/3 复现，回收后 64 页全部从类型 30 变成 14，看门狗超时；修复变异 F2（非 present 项不清访问位）后 0/3；对照变异 F1 仍 3/3。riscv、x86_64 的 plain 都是 0/3。
- **发现路径**：P1 静态检查 `p1check_20261115` 当前版本 O1 第 6 条。我判“说不清”，Codex 盲判给出了经 `folio_referenced_one` 的具体路径，我核实代码后裁定为“可能”。之后在 `p1dyn_20261115` 动态验证。
- **状态**：只测了 v7.3-rc2（`df2908090cda`），不知道上游之后是否已修；真实驱动里的可达性没有评估；MGLRU 打开时走 `lru_gen_look_around`，已于 11-16 验证并单独登记为 B-2026-11-16-2（只修经典分支修不掉它）。未对外报告。
- **上游状态（2026-11-16 联网只读核对）**：**已在上游修复**。修复提交是 `f3c493d2f42b` mm/rmap: handle device-exclusive entries in folio_referenced_one()（作者 David Hildenbrand，2026-10-31 写成，2026-11-02 合入主线，抄送 stable，`Reported-by: Josef Bacik`）。这个修复同时处理了三处：经典分支（B-2026-11-15-2）、MGLRU 分支（B-2026-11-16-2）、`folio_pte_batch` 的 VM_WARN（S5）。修复日期早于我们的发现日期，属于**在旧版本上独立重新发现**，不是首次发现。主线 v7.4-rc3 已包含该修复。
- **同根的 S5（调试构建）**：`s5dyn_20261116` 动态验证。在开 `CONFIG_DEBUG_VM` 的 riscv、arm64 内核上，大页中的 device-exclusive 项经 `folio_pte_batch` 先报 `mm/internal.h:420` WARNING，再在 422 行对读错的 pfn 取 `struct page` 导致 Oops；x86_64 没能触发到。上游同一提交已修，不单独登记。

## B-2026-11-16-1：DAX 文件上的 uffd-wp 标记被当成已映射页，写缺页误报 SIGBUS、读缺页无限重试（S3）

- **确认**：2026-11-16，用户确认（“记为确认”）。
- **位置**：`mm/memory.c`，`insert_page_into_pte_locked()`（`df2908090cda` 第 2490～2498 行）。函数以 `!pte_none(pteval)` 判断“已经映射”，没有查 present：读时返回 `-EBUSY`，写时对它调用 `pte_pfn()`（2494、2495 行）。
- **问题**：页表项是 uffd-wp 标记（非 present）时，被当成已映射的页处理；对标记调用只对 present 项有定义的 `pte_pfn()`，读出无意义的页框号。
- **架构**：与架构无关（各架构的 `pte_pfn` 对标记都读不出页框号）。只在 x86_64 上测过。
- **触发**：ext4（或其他支持 fsdax 的文件系统）以 DAX 挂载，进程对文件做 `MAP_SHARED` 可写映射，用 userfaultfd 注册写保护并开 `UFFD_FEATURE_WP_ASYNC`（`vma_can_userfault()` 只在这种情况下放行 DAX），对还没映射的位置 `UFFDIO_WRITEPROTECT`（装上 uffd-wp 标记），然后访问这一页。路径：`handle_pte_marker` → `pte_marker_handle_uffd_wp` → `do_pte_missing` → `ext4_dax_huge_fault` → `dax_iomap_fault` → `dax_fault_iter` / `dax_load_hole` → `vmf_insert_page_mkwrite` → `insert_page_into_pte_locked`。
- **后果**：
  - 写：`WARN_ON_ONCE`（`mm/memory.c:2495`）、返回 `-EFAULT`，进程收到 SIGBUS；
  - 读：返回 `-EBUSY` → `VM_FAULT_NOPAGE`，标记不被替换，进程无限重新缺页（20 秒约 350 万次），没有进展，但可以被杀掉。
  用 uffd 异步写保护做脏页跟踪（如 `PAGEMAP_SCAN`）的程序在 DAX 文件上会被杀掉或卡死。
- **证据**：`case_taxonomy/s3dyn_20261116/`。kbuild `dax` 档 x86_64，QEMU `memmap=256M!512M` 模拟持久内存：plain 内核上写（已分配页、空洞页）SIGBUS 3/3＋WARN 3/3，读卡住 3/3；修复变异 F3（非 present 项当空项处理）全部正常 3/3；不注册 uffd 的 DAX、注册 uffd 的 shmem 两个对照在两个内核上都正常。访问前 pagemap 显示 uffd-wp 位 1、present 位 0。
- **发现路径**：P1 与契约挖掘的受限接口调用点 → 可达性过滤 `reach_20261115`（编码表排序第 25 名）→ 新前 30 两人盲判：我判“不可能”（漏了 uffd 标记），Codex 给出这条路径，我核实后裁定“可能”→ `reachf4`、`reachf1` 后仍在前 30（第 26 名）→ 动态验证 `s3dyn_20261116`。
- **状态**：只测了 v7.3-rc2（`df2908090cda`）x86_64，不知道上游之后是否已修；同形态的 `insert_pfn()`（`mm/memory.c:2824-2825`）和 PMD 级插入没测；F3 只用于归因，不是正确修法（会丢写保护状态）。不算典型的跨架构缺陷。未对外报告。
- **上游状态（2026-11-16 联网只读核对）**：**未修**。主线 v7.4-rc3（2026-11-15）、linux-next、akpm/mm 的 `mm-unstable` 和 `mm-new` 里，相关函数都和 v7.3-rc2 一样，没有排队的修复补丁。lore.kernel.org 有人机验证，邮件列表上有没有人报告过、或交过还没进任何树的补丁，没有查到。 另外，主线新加的 `vma_is_mm_backed()` 不拦 DAX 映射，`vma_can_userfault()` 在 WP_ASYNC 下仍放行，触发路径还在（只做了静态核对，没在主线上运行）。
- **邮件列表核对（2026-11-17，lore.kernel.org）**：没有找到 DAX + uffd-wp 标记的报告或补丁。相关的只有 David Hildenbrand 2025-06-17 的 RFC《mm: compare pfns only if the entry is present when inserting pfns/pages》（https://lore.kernel.org/all/20250617154345.2494405-4-david@redhat.com/ ），它在 `insert_page_into_pte_locked()` 里加了 `|| !pte_present(pteval)` 返回 -EBUSY，当时说法是“预计实践中没造成实际危害，更像清理”，这个改动没有进主线（v7.3-rc2 仍触发 WARN）。即使合入，写缺页也会从 SIGBUS 变成和读缺页一样的无限重试，并不能解决问题。
- **已报告（2026-11-17 20:17，作者本人发出）**：缺陷报告《[BUG] mm: uffd-wp marker on a DAX file mapping: SIGBUS on write, endless refaults on read》，lore 链接 https://lore.kernel.org/linux-mm/?q=s:%22uffd-wp+marker+on+a+DAX%22（Message-ID 记在外层进度日志）。To：Andrew Morton、David Hildenbrand、Mike Rapoport、Peter Xu；Cc：Dan Williams、Matthew Wilcox、Jan Kara、Alistair Popple、linux-mm、nvdimm、linux-fsdevel、linux-kernel。没有附补丁，等待维护者回复。
- **维护者已发修复（2026-11-17 23:58）**：userfaultfd 维护者 Mike Rapoport 回复了一个 3 个补丁的系列，收件人是 Andrew Morton、David Hildenbrand，抄送原报告的全部收件人：
  - 1/3《mm/memory: install new PTEs first in insert_page_into_pte_locked()》：调整代码结构，不改变行为；
  - **2/3《mm/memory: replace uffd-wp markers in insert_page_into_pte_locked()》**：用新 PTE 替换 uffd-wp 标记，并用 `pte_mkuffd_wp` 保留写保护，正是我们报告里建议的第一种修法。`Fixes: d61ea1cb0095 ("userfaultfd: UFFD_FEATURE_WP_ASYNC")`，**`Reported-by:` 作者本人**，`Closes:` 指向我们的报告；
  - 3/3《mm/memory: don't upgrade non-present PTEs in insert_page_into_pte_locked()》：同一处 `!pte_none` 写法的另一个变体，guard 标记竞争，`Fixes: f807123d578d`，由维护者自己发现。
  
  - 封面信 0/3《mm/memory: fix handling of PTE markers in insert_page_into_pte_locked()》开头写明是我们报告的问题，引用了报告链接；两个问题都在 ext4 dax=always 的模拟 pmem 上复现，并验证了修复。
  - **2026-11-18 00:22，David Hildenbrand（mm 核心维护者）回复封面信**：他手上有一个补丁，要在 DAX 上**完全禁用 userfaultfd**（原话：“It's completely broken”），本来准备和别的补丁一起发，可以单独发出。这对应我们报告里的第二种修法（在 `vma_can_userfault()` 里拒绝 DAX）。最终合入的可能是 Mike 的修复，也可能是 David 的禁用补丁，或者两者都有。
  - 2026-11-18 03:31 Mike 回复 David：不需要另发补丁，但 3/3（DAX 上的 MADV_GUARD_INSTALL）与 uffd 无关；04:19 David 回复：明天看 3/3，**1、2 应该改为直接拒绝在 DAX 上注册 uffd**（即我们报告里的第二种修法）。
  - **2026-11-18 18:03 David Hildenbrand 发出最终修法《[PATCH] mm/userfaultfd: reject DAX mappings》**：在 `vma_can_userfault()` 里对 `vma_is_dax()` 返回 false，让 UFFDIO_REGISTER 失败（EINVAL）；`Fixes: d61ea1cb0095`；**`Reported-by:` 作者本人**（另一位 Reported-by 是 Chris Mason）；`Closes:` 指向我们的报告。说明里还补充了 PAGEMAP_SCAN 的 DAX PMD 写保护、device DAX 的问题。
  - 同日 18:05 David 对 Mike 的 3/3（DAX 上 guard 标记，由本报告引出）给了 Reviewed-by，并说会收下。
  - **2026-11-18 晚的进展**：
    - David 的《mm/userfaultfd: reject DAX mappings》又收到两个 Reviewed-by：Gregory Price（22:12）、Mike Rapoport（22:58）。
    - Mike 的 3/3《mm/memory: don't upgrade non-present PTEs in insert_page_into_pte_locked()》：
      - 22:27 Lorenzo Stoakes 给了 Reviewed-by；
      - 22:47 David 发现它依赖 Andrew 树里一些不该有的改动；
      - **22:56 David 只把 3/3 收进 mm/core.git 的 `core-7.5.misc` 分支（提交 3fa9917a，可能因变基而变），1/3、2/3 没收**，uffd 这一侧由“拒绝 DAX”补丁处理。
    - 23:59 Sashiko AI 审阅机器人对 2/3、3/3 各提了一个中等问题：
      - 读缺页先把 uffd-wp 标记换成带写保护位的只读 present 项，并发的写缺页随后看到 present 项，`maybe_mkwrite()` 置了可写位，却没检查 uffd-wp；
      - 结果是页表项同时可写又带写保护位，触发 page_table_check 的 WARN，WP_ASYNC 写跟踪失效。
      - 这个场景要求 DAX 上能注册 uffd，David 的拒绝补丁合入后不会出现；2/3 本来也没被收。（同一个审阅机器人也是 18a4e5cf 那个 arm64 缺陷的发现者。）
  - 2026-11-19 又收到两封（`提交/19.6.14.pdf`、`19.20.11.pdf`），都是对 David《mm/userfaultfd: reject DAX mappings》的 Reviewed-by：Jose A. Perez de Azpillaga（06:14，“LGTM”）、Pankaj Gupta（AMD，20:11）。Pankaj 另问 David 能否改用 `vmf_insert_page_mkwrite`，这是问作者的，我们不用回复。这个补丁现在共有 4 个 Reviewed-by（Gregory Price、Mike Rapoport、Jose、Pankaj）。20:23 David 回复 Pankaj（`提交/19.20.23.pdf`）：`vmf_insert_mixed_mkwrite()` 正在被另外的改动删除，所以这个提交里用哪个都无所谓，补丁不改，并感谢审阅。
  状态：两个修复都有 Reviewed-by。guard 标记那半已进 mm/core 分支；“拒绝 DAX”补丁有 4 个 Reviewed-by，等待收进树。合入主线后补记提交号。
- **上游状态（2026-11-24，联网只读，kernel.googlesource 镜像读源码）**：guard 标记那半（Mike 3/3，`insert_page_into_pte_locked()` 里 `!mkwrite || !pte_present(pteval)`）已在 mm 新树 `mm/linux.git` 的 `for-next` 和 linux-next（next-20261123）里，主线 v7.4-rc4 还没有；David《mm/userfaultfd: reject DAX mappings》在主线、linux-next、`mm/linux.git` 的 for-next/for-next-fixes/for-test、akpm/mm 各分支都**还没有**（`vma_can_userfault()` 里没有 DAX 判断）。
- **“拒绝 DAX”补丁已进 -mm（2026-11-24 17:50，`提交/24.17.50.pdf`）**：Andrew Morton 的 mm-commits 通知：`mm-userfaultfd-reject-dax-mappings.patch` 已加入 akpm/mm 的 `mm-new` 分支。补丁带 David 和 Andrew 的 Signed-off-by，**`Reported-by:` 作者本人**（另一位是 Chris Mason），`Closes:` 指向我们的报告，`Fixes: d61ea1cb0095`，4 个 Reviewed-by（Pankaj Gupta、Jose A. Perez de Azpillaga、Gregory Price、Mike Rapoport）。改动只有 3 行：在 `vma_can_userfault()` 里加 `if (vma_is_dax(vma)) return false;`。mm-new 是暂存区，不进 linux-next；测几天没问题会移到 mm-unstable，再进 linux-next。
  状态：两半都已进维护者的树。guard 标记那半在 mm/core（及 linux-next）；“拒绝 DAX”在 akpm/mm 的 mm-new。进主线后补记提交号。

## B-2026-11-16-2：MGLRU 回收时清 device-exclusive 页表项的访问位，arm64 上把它改成坏交换项（S4，B-2026-11-15-2 的 MGLRU 变体）

- **确认**：2026-11-16，用户确认（“记为确认”）。
- **位置**：`mm/rmap.c`，`folio_referenced_one()` 的 MGLRU 分支（`df2908090cda` 第 982～984 行）。在 `lru_gen_enabled() && !lru_gen_switching() && pvmw.pte` 时调用 `lru_gen_look_around(&pvmw, nr)`，不查 present；`mm/vmscan.c:4279` 随即对 `pvmw->pte` 调 `test_and_clear_young_ptes_notify()`。
- **问题**：`page_vma_mapped_walk()` 在非迁移模式下会返回 device-exclusive 项。MGLRU 分支对这种非 present 项调用了只对 present 项有定义的“清访问位”接口。它和 B-2026-11-15-2 同一个根源（`folio_referenced_one` 不处理非 present 的 PFN 交换项），但走另一条代码路径。**只修经典分支（如 p1dyn 的 F2）修不掉它。**
- **架构**：
  - **arm64 受影响**：`test_and_clear_young_ptes()` → `__ptep_test_and_clear_young()`（`arch/arm64/include/asm/pgtable.h:1306-1320`）不管原值，用 cmpxchg 写回 `pte_mkold` 的结果，清掉 AF（第 10 位）。这一位是 device-exclusive 类型 30 的最高位，清掉后变成 14；
  - riscv、x86_64 不受影响：页被正常换出到 zram，原因同 B-2026-11-15-2。
- **触发**：用到 `make_device_exclusive()` 的驱动（实验里用 `lib/test_hmm` 的 `HMM_DMIRROR_EXCLUSIVE`）把页设成 device-exclusive，之后在**开着 MGLRU**（`CONFIG_LRU_GEN_ENABLED=y` 或运行时写 `/sys/kernel/mm/lru_gen/enabled`）时发生内存回收（实验里用 cgroup v2 的 `memory.reclaim`，配 zram 交换）。很多发行版默认开 MGLRU。
- **后果**：同 B-2026-11-15-2。这些页表项变成指向不存在的交换文件 14 的交换项，进程再访问时内核反复打印 `get_swap_device: Bad swap file entry 38000000000xxxxx`，缺页死循环；原来那一页也找不回来了。
- **证据**：`case_taxonomy/s4dyn_20261116/`。kbuild `mglru` 档，24 次全部有效，8 格预测全中：
  - MGLRU 开：arm64 plain 3/3、F2（只守经典分支）3/3 复现，F4（只守 MGLRU 分支）0/3；
  - MGLRU 关：plain 3/3、F4 3/3 复现，F2 0/3；
  - x86_64、riscv 开 MGLRU：0/3。
- **发现路径**：静态分析“接口提升”`xvlift_20261116`。辅助函数链 `test_and_clear_young_ptes_notify` → … → `ptep_test_and_clear_young` 上提到调用者，在提升候选里排第 4 名。我和 Codex 各自判“可能”（我知道 B-2 的结论，不算盲判；Codex 是盲判）。之后在 `s4dyn_20261116` 做动态验证。
- **状态**：只测了 v7.3-rc2（`df2908090cda`），不知道上游之后是否已修；真实驱动里的可达性没有评估。正确修法应在 `folio_referenced_one` 里统一跳过非 present 项，同时覆盖两个分支；F2、F4 都只用于归因。未对外报告。
- **上游状态（2026-11-16 联网只读核对）**：**已在上游修复**。修复提交是 `f3c493d2f42b` mm/rmap: handle device-exclusive entries in folio_referenced_one()（作者 David Hildenbrand，2026-10-31 写成，2026-11-02 合入主线，抄送 stable，`Reported-by: Josef Bacik`）。这个修复同时处理了三处：经典分支（B-2026-11-15-2）、MGLRU 分支（B-2026-11-16-2）、`folio_pte_batch` 的 VM_WARN（S5）。修复日期早于我们的发现日期，属于**在旧版本上独立重新发现**，不是首次发现。主线 v7.4-rc3 已包含该修复。

## B-2026-11-16-3：匿名共享内存在 force 模式下造出超过页缓存上限的 folio，arm64 64K 页上拆分报 WARN 并失败（S6）

- **确认**：2026-11-16，用户确认（“记为确认”）。
- **位置**：`mm/shmem.c`，`shmem_allowable_huge_orders()` 第 1865～1866 行（`df2908090cda`）。`shmem_huge == SHMEM_HUGE_FORCE` 时直接 `return READ_ONCE(huge_shmem_orders_inherit);`，没有像函数末尾那样和 `THP_ORDERS_ALL_FILE_DEFAULT` 求交。
- **问题**：页缓存（xarray）能拆分的 folio 最多 `MAX_PAGECACHE_ORDER` 阶。arm64 64K 页上它是 11，而 `huge_shmem_orders_inherit` 默认是 `BIT(HPAGE_PMD_ORDER)` = `BIT(13)`（`shmem_init`，第 5418 行）。force 分支把 13 阶交给匿名 shmem，于是造出 512MB 的页缓存 folio。
  - 这是同类修复漏掉的位置：9fd154ba 修过 tmpfs 路径（现在第 632 行的 `maybe_pmd_order`）；b66b1b71 只修了这个函数最后一个 return。force 分支由 `e7a2ab7b3bb5`（2024-06）引入。
- **架构**：
  - **arm64 64K 页受影响**：`MAX_PAGE_ORDER` 是 13，13 阶分配能成功；
  - loongarch 64K、mips 64K 同样越过上限，但伙伴系统最大阶小于 13，分配回退，潜伏；
  - 4K、16K 页不越界。
- **触发**：
  1. root 把 `/sys/kernel/mm/transparent_hugepage/shmem_enabled` 设成 `force`；
  2. 进程用 `MAP_SHARED | MAP_ANONYMOUS` 映射一段 512MB 对齐的区域并缺页，机器上需要有空闲的 512MB 连续内存；
  3. 之后拆分这个 folio。换出时一定会拆（arm64 64K 没有 THP_SWAP，`shmem_writeout` 先 `split_folio_to_list`）。
- **后果**：`xas_split_alloc()` 在 `lib/xarray.c:1051` 报 `WARN_ON`（13 阶超出支持范围）并返回失败，拆分不了，这块大页始终换不出去。现象和 9fd154ba 当年报告的一样。数据不丢，读回正确。
- **证据**：`case_taxonomy/s6dyn_20261116/`。kbuild `pg64k` 档，QEMU `cortex-a72`、4G 内存，12 次全部有效，4 格预测全中：
  - 64K plain force：3/3 拿到 512MB folio（`ShmemPmdMapped` 524288 kB），并报 `WARNING: lib/xarray.c:1051 at xas_split_alloc`；
  - 修复变异 F6（force 分支加 `THP_ORDERS_ALL_FILE_DEFAULT &`）force：0/3；
  - 64K plain always：0/3；
  - 4K plain force：0/3（2MB folio 拆分正常）。
- **发现路径**：效果依赖线扩到新接口族 `orddom_20261116`（页大小派生阶数 × 页缓存上限：15 个“架构 × 页大小”组合的常量表 + 词法纵向规则）。前 30 条候选两人盲判时，我判“不可能”，Codex 顺着第 20、23、24 条（shmem）的调用链指出 force 分支，我读源码后裁定“可能”。之后在 `s6dyn_20261116` 动态验证。
- **状态**：只测了 v7.3-rc2（`df2908090cda`），不知道上游之后是否已修（未联网核对）。触发需要 root 设置 force（主要用于测试）。F6 只用于归因。未对外报告。
- **上游状态（2026-11-17 联网只读核对）**：**未修**。kernel.googlesource 镜像上的主线 v7.4-rc3、linux-next，以及 akpm/mm 的 `mm-unstable`、`mm-new`、`mm-stable`、`mm-hotfixes-unstable`、`mm-hotfixes-stable`、`mm-everything`：`shmem_allowable_huge_orders()` 的 force 分支仍是 `return READ_ONCE(huge_shmem_orders_inherit);`，没有和 `THP_ORDERS_ALL_FILE_DEFAULT` 求交；`huge_shmem_orders_inherit` 默认仍是 `BIT(HPAGE_PMD_ORDER)`；`MAX_PAGECACHE_ORDER` 的定义和 `lib/xarray.c` 都没变（`xas_split_alloc` 的 WARN 仍在第 1051 行），触发链完整。该函数相对 v7.3-rc2 只多了一处改动：开头的早返回加了 `|| shmem_huge_force`（强制合并忽略 sysfs 配置），不影响缺页路径。邮件列表有没有人报告过、或交过还没进任何树的补丁查不了：lore.kernel.org 是人机验证页（未绕过），WebSearch 工具不可用。
- **邮件列表核对（2026-11-17，lore.kernel.org，用户在浏览器面板里通过了人机验证）**：没有人报告过这个问题，也没有修它的补丁。注意两处相关的进行中工作：① Luiz Capitulino 的系列《mm: thp: always enable mTHP support》v8 14/14（https://lore.kernel.org/all/752f528f0fed5cdc9de12b54260b0495d4e5a6cb.1789695931.git.luizcap@redhat.com/ ，2026-09-18，还在审）改的就是 force 分支这一行（改成 `& ~disabled_orders`），也没加 `THP_ORDERS_ALL_FILE_DEFAULT`，我们的补丁会和它有上下文冲突；② Baolin Wang 的 `ignore sysfs configs for shmem forced collapse` 已合入，就是上面说的 `|| shmem_huge_force`，与本问题无关。
- **已报告（2026-11-17 20:16，作者本人用 git send-email 发出）**：补丁《[PATCH] mm: shmem: limit forced anonymous shmem huge orders to MAX_PAGECACHE_ORDER》，lore 链接 https://lore.kernel.org/linux-mm/?q=s:%22limit+forced+anonymous+shmem%22（Message-ID 记在外层进度日志），基于主线 666539eecdf4。To：Hugh Dickins、David Hildenbrand、Andrew Morton；Cc：Baolin Wang、Luiz Capitulino、stable、linux-mm、linux-kernel。等待维护者回复；进入 mm 树或主线后记提交号。
- **审阅（2026-11-18 10:31）**：shmem 审阅人 Baolin Wang 回复 **“LGTM. Reviewed-by: Baolin Wang”**，同时对 `Assisted-by: LLM` 这一行说 “Please drop this tag.”。这一点与 `Documentation/process/coding-assistants.rst`（要求加 Assisted-by）有冲突，由作者本人决定怎么回复。
- **v2 已发出（2026-11-18 10:45，作者本人）**：《[PATCH v2] mm: shmem: limit forced anonymous shmem huge orders to MAX_PAGECACHE_ORDER》，删掉 Assisted-by，带 Reviewed-by: Baolin Wang；Luiz Capitulino 回复说他的 mTHP 系列会晚于本补丁合入。Message-ID 记在外层进度日志。等待 Andrew 收进 mm 树。
- **v2 审阅（2026-11-18 17:31）**：David Hildenbrand 建议改写法：force 分支里改为 `mask = READ_ONCE(huge_shmem_orders_inherit);` 并 goto 到函数末尾的 `return THP_ORDERS_ALL_FILE_DEFAULT & mask;`（“Avoiding the goto means more churn I guess”）。需要发 v3。
- **v3 已发出（2026-11-18 18:22，作者本人）**：按 David 的建议改用 goto 写法（Baolin 回复赞同），保留 Baolin 的 Reviewed-by；发送前用 `s6v3_20261118` 重测：原内核 3/3 复现，v3 内核 0/3。Message-ID 记在外层进度日志。等待 Andrew 收进 mm 树。
- **v3 审阅（2026-11-18 18:26）**：David Hildenbrand（shmem 维护者之一）给出 Reviewed-by，并说 “I'll queue this later.”。补丁已有两个 Reviewed-by，维护者表示会收下。
- **已收进树（2026-11-24，联网只读，kernel.googlesource 镜像读源码）**：v3 的改法（force 分支 `mask = READ_ONCE(huge_shmem_orders_inherit); goto out;`）已在 mm 新树 `mm/linux.git` 的 `for-next`（David 维护，linux-next 的 mm 来源）和 linux-next（next-20261123）里；主线 v7.4-rc4、akpm/mm 各分支还没有。提交号未取（googlesource 的历史页要登录），进主线后补记。
- **维护者正式收下（2026-11-20 01:12，`提交/20.1.12.pdf`）**：David Hildenbrand 回复 v3：“Applied, thanks!”。收进 `mm/core.git` 的 `shmem-7.5.misc` 分支，提交 `a0dc4b77`（https://git.kernel.org/mm/core/c/a0dc4b77 ，变基后可能变），随后进 mm-next、linux-next。按分支名，预计在 7.5 合并窗口进主线。进主线后补记最终提交号。

## B-2026-11-20-1：arm32 原子 DMA 池再分配时不清零，返回上一个使用者留下的内容（E-ZERO 第 1 条）

- **确认**：2026-11-20，用户确认（“先记录下来吧”）。**属于独立重新发现的已知问题**：上游 2018 年起已有人报过、交过补丁，一直没合入。
- **位置**：`arch/arm/mm/dma-mapping.c`，`__alloc_from_pool()`（`df2908090cda` 第 355～374 行）。从 genalloc 原子池取块后直接返回，不清零；`__free_from_pool()` 只把块还给池。
- **问题**：`518a2f1925c3`（2018-12，“dma-mapping: zero memory returned from dma_alloc_*”）定下 DMA 分配器返回的内存必须清零（可能映射给用户态，防止残留数据泄漏）。arm32 其他分配器经 `__dma_clear_buffer` 清零，通用池 `kernel/dma/pool.c` 第 318 行也清零，唯独 arm32 自己的原子池没有。arm64 在 2015 年因同一问题修过（`6829e274a623`）。
- **架构**：arm32（有 MMU）。走到的路径：dma-direct → `arch_dma_alloc` → `__dma_alloc`，非一致性设备、不能睡眠的分配（`GFP_ATOMIC`）用 `pool_allocator`；IOMMU 路径 `arm_iommu_alloc_attrs` → `__iommu_alloc_simple` 也会用到。所以影响**所有非一致性设备上的原子 DMA 分配**。
- **触发**：驱动在原子上下文里对非一致性设备调 `dma_alloc_coherent(…, GFP_ATOMIC)`，释放后同样大小再分配。
- **后果**：拿到的缓冲区是上一个使用者的数据。依赖缓冲区为零的驱动（描述符环、状态区）会读到垃圾；缓冲区经 `dma_mmap_*` 映射给用户态时会泄漏内核数据。
- **证据**：`case_taxonomy/zeroleads_20261120/`。`multi_v7_defconfig`、QEMU `virt`/`cortex-a15`，开机自测 8 轮：修复前原子路径第 1～7 轮每轮 4096/4096 字节都是上一轮写入的 `0xA5`（同一地址），`GFP_KERNEL` 对照全零；加上游那一行 `memset(ptr, 0, size);` 后全零。
- **发现路径**：效果依赖版实现一致性检查 `effzero_20261120`（E-ZERO，同一接口多数实现清零、少数不清零）在当前版本报第 1 条 `arm_iommu_alloc_attrs`（来源函数 `__alloc_from_pool`）→ 我判确认、Codex 判可能，裁定“可能（强）”→ 上游检索和 QEMU 验证 `zeroleads_20261120`。
- **上游状态（2026-11-20，lore.kernel.org 只读检索）**：**已知，未合入**。
  - 2018-07 YueHaibing《ARM: dma-mapping: always clear allocated buffers》（两版）；
  - 2019-03 YueHaibing《ARM: dma-mapping: always clear allocated buffers in __alloc_from_pool》，Christoph Hellwig 回复观察正确，希望 Russell King 也审；
  - 2022-12 Igor Klochko《arch/arm/mm/dma-mapping.c: fix __alloc_from_pool returning a dirty buffer》（https://lore.kernel.org/all/43ef46fc-2fbc-31b7-d683-f7496b39dae5@gmail.com/T/ ，带 `Fixes: 36d0fd2198da`），Hellwig 认可，Russell King 担心弄脏缓存行，Robin Murphy 解释池是非缓存映射没有问题；线程停在 2023-01-03。
  - `df2908090cda`（2026-09）里仍没有这行。我们的发现晚于这些报告，不算首次发现。
- **状态**：未对外报告。QEMU 复现可以作为补充证据回复到 2022 年的线程，是否回复、以谁的名义由用户决定。
- **v7.4-rc3 核对（2026-11-20，`incscan_20261120`）**：E-ZERO 在 v7.4-rc3 上仍把这条报为第 1 条，`__alloc_from_pool` 仍不清零，上游仍未修。

## B-2026-11-20-2：x86_32 不开 PAE 时 `amd_get_mmconfig_range()` 截断 MMCONFIG 地址，pnp quirk 和 amd_bus 用错地址（证据卡第 1 条）

- **确认**：2026-11-20，用户要求登记（“把这个缺陷记下来吧”）。**只有静态证据，没有动态验证**；用户决定验证不了就先不追（“验证不了的话就先不管它了”）。
- **位置**：`arch/x86/kernel/amd_nb.c`，`amd_get_mmconfig_range()`（`df2908090cda` 第 160～167 行）。
- **问题**：从 `MSR_FAM10H_MMIO_CONF_BASE`（0xC0010058）取基址，掩码是 `0xfffffff << 20`，占第 20～47 位，最多 48 位。这个值直接写进 `res->start`、`res->end`（类型 `resource_size_t`），不检查放不放得下。x86_32 不开 PAE 时没选 `PHYS_ADDR_T_64BIT`，`resource_size_t` 只有 32 位，高位丢掉。
- **架构**：只有不开 PAE 的 x86_32。`i386_defconfig` 就是这样，而且 `AMD_NB`、`PNP`、`PCI_MMCONFIG` 都编入。x86_64 和开 PAE 的 x86_32 不受影响。
- **触发**：上面这种内核跑在 AMD Fam10h 及以后（或 Hygon）的机器上，BIOS 打开了 MMCONFIG，并把基址放在 4G 以上。64 位内核在 BIOS 没开 MMCONFIG 时，会主动把它设到 4G 以上（`arch/x86/kernel/mmconf-fam10h_64.c`，只在 64 位上编译）；32 位内核只认 BIOS 设的位置。
- **后果**：两个使用者都拿截断后的低地址做事：
  - `drivers/pnp/quirks.c` 的 `quirk_amd_mmconfig_area()`（挂在 `PNP0c01` 上）：按这个范围判断重叠，并用 `pnp_add_mem_resource()` 补加保留区，保留的是错误的低地址；
  - `arch/x86/pci/amd_bus.c` 的 `early_root_info_init()`（`postcore_initcall`）：用它从根总线的 MMIO 范围里扣除、调整 MMIO 窗口，扣掉的是错误的低地址范围。

  可能的结果是低地址的一段 MMIO 被误保留、PCI 窗口被错误切分。会不会进一步导致设备分配失败，没有评估。
- **证据**：`case_taxonomy/amdmmcfg_20261121/`，包括 `i386_defconfig.config`（配置事实）和读代码记录。同一个 `amd_bus.c` 第 54 行已有 `cap_resource()`（第 317 行在用），说明作者处理过别处的位宽问题，但 MMCONFIG 的范围在传进来之前就已经截断了。**没有动态验证**：QEMU 没有 AMD 北桥 PCI 设备，也不提供这个 MSR，代码会提前返回；伪造这两样只能证明 C 语言的截断规则。
- **发现路径**：WT 检查（64 位的值在 32 位上被截断）的当前版本候选 → 证据卡排序 `evcard_20261121`，新排序前 12 → 我和 Codex 盲判都判“完整线索” → 上游检索和配置核对 `amdmmcfg_20261121`，判“可能（强）”。
- **上游状态（2026-11-20，git 历史和 lore.kernel.org 只读检索）**：函数 2012 年由 `24d25dbfa63c` 分出，之后的改动（`de6bd0835ac1`、`c6babb5806b7`、`14cb5d83068e` 和 MSR 函数改名）都与位宽无关。没找到相关报告或补丁。只核对了 `df2908090cda`，没看最新主线。
- **可能的修法（没写补丁）**：仿照 `e820__reserve_resources()` 的 `if (end != (resource_size_t)end)`，范围放不进 `resource_size_t` 时返回 NULL。
- **状态**：未对外报告。影响面很窄：不开 PAE 的 32 位内核跑在新的 AMD 机器上本来就少见。

## B-2026-11-22-1：arm LPAE（flatmem）上物理地址 64GB 以上的页，迁移项会截断页帧号，迁移后迁移项残留、进程卡死（第五轮逐位求值、第六轮 QEMU 确认）

- **确认**：2026-11-22，用户要求登记（“登记”）。QEMU 动态确认，平台是合成的（见“触发”）。
- **位置**：架构编码 `arch/arm/include/asm/pgtable.h:279-293`（交换项偏移从第 8 位开始，32 位页表项里只剩 24 位；注释写的是“64GB per swap file”，只考虑了交换区大小）；公共层 `include/linux/swapops.h:37-43`（`SWP_PFN_BITS`）、`include/linux/leafops.h:358`（只有 `BUILD_BUG_ON(SWP_TYPE_SHIFT < SWP_PFN_BITS)`，检查公共表示放不放得下，不检查架构编码）。版本 `df2908090cda`。
- **问题**：迁移项、hwpoison、设备私有项在交换项偏移里存页帧号，需要 `SWP_PFN_BITS` 位。arm 在 flatmem 下没有 `MAX_PHYSMEM_BITS`，`SWP_PFN_BITS` 按 `phys_addr_t`（LPAE 下 64 位）回退为 min(52, 26) = 26，而 arm 的交换项编码只能保持 24 位。页帧号 ≥ 2^24（物理地址 ≥ 64GB，4K 页）时，高位被丢掉。
- **架构**：32 位 arm、`ARM_LPAE=y`、flatmem（`multi_v7_defconfig` 加 LPAE 时的默认值）。开 sparsemem 时 `MAX_PHYSMEM_BITS = 36`，64GB 以上内存不会被使用，不受影响。逐位求值的 20 个构建里，同类截断还有 mips32 XPA（23 位，物理地址 ≥ 32GB，未动态验证）；ppc44x（物理地址只有 36 位）、mips64（实际物理地址约 48 位）编码同样窄于 `SWP_PFN_BITS`，但碰不到。
- **触发**：物理地址 64GB 以上有内存，并且这些页参与迁移（拆分大页、内存压缩、内存热插拔等）。QEMU 复现：`-M virt,highmem=on -cpu cortex-a15 -m 64G`，内核参数 `mem=1G@0x40000000 mem=512M@0x1000000000`，用户程序建 THP 后写 `/sys/kernel/debug/split_huge_pages` 强制拆分。现实中没找到在 64GB 以上放内存的 ARM LPAE 平台（TI Keystone2 的高端内存在 32～40GB）。
- **后果**：拆分时迁移项里的页帧号被截断（实测 0x1000a00 → 0xa00），`remove_migration_ptes()` 对不上原来的页，迁移项残留在页表里。之后读 `/proc/self/pagemap` 触发 `WARNING: include/linux/leafops.h:400 at softleaf_to_page`；进程访问这些页时触发 `WARNING ... at softleaf_entry_wait_on_locked`（`do_swap_page`→`migration_entry_wait`），然后进程永久卡死，那块内存也拿不回来。不开 `DEBUG_VM` 时没有告警，只会无声卡死。截断后的页帧号指向 RAM 之外（flatmem 下是 `mem_map` 之前的伪 `struct page`），可能还有更坏的后果，没有评估。
- **证据**：`case_taxonomy/lpaeqemu_20261122/`：`logs/run_nohighpte_test.log`（实验组：拆分后 pagemap 变成类型 30 `SWP_MIGRATION_WRITE`、偏移 0xa00 的条目，两次告警、超时）、`logs/run_nohighpte_ctrl.log`（同一内核、第二段内存放在 32GB 的对照组：拆分后正常、1024 页校验通过）、`kernel_nohighpte.config`、`init.c`、`run.sh`。内核和 initramfs 在 WSL `/root/work/lpaeqemu/keep/`，`K=nohighpte bash run.sh test|ctrl` 可复现。静态部分：`case_taxonomy/pfnswap_20261121/`（`pfn_arm_lpae.json`：P3 违反，第 24 位开始丢失，clang 折叠复现）。
- **发现路径**：交换项编解码保持性的逐位求值（`swapsym_20261121`，第三、四轮，20 个构建）→ 换到 PFN 交换项（`pfnswap_20261121`，第五轮），发现 4 个构建 `SWP_PFN_BITS` 大于架构编码容量 → QEMU 动态验证（`lpaeqemu_20261122`，第六轮）。
- **上游状态（2026-11-22，本地 git 只读，未联网）**：同类问题 `630dc25e43da mm/swap: fix SWP_PFN_BITS with CONFIG_PHYS_ADDR_T_64BIT on 32bit`（2022-12，David Hildenbrand）修过：当时 8GB x86 PAE 上公共层 `SWP_PFN_BITS` 只算到 20 位，后果同上（迁移项残留，读 pagemap 触发 BUG_ON）。那次只改了公共层，x86 PAE 的编码有 26 位正好够，arm LPAE 的 24 位不够，缺口留到现在。本地最新主线 `65e4fd942f72`（11-19）上 `SWP_PFN_BITS` 的定义和 arm 交换项布局都没改。没查邮件列表。
- **可能的修法（没写补丁）**：让 `SWP_PFN_BITS` 不超过架构交换项偏移的位数（例如由架构声明偏移位数）；或者在启动时发现 `max_pfn` 超出编码容量就告警，并不使用超出部分的内存。
- **另记（不是本条缺陷）**：同一 QEMU 环境里，`HIGHPTE=y` 时只要用户页表页落在 4GB 以上，exec 写用户栈就缺页死循环（`handle_mm_fault`→`flush_tlb_page`）；关 `HIGHPTE` 后正常。是 QEMU 还是内核的问题没有追。
- **状态**：未对外报告。影响面取决于有没有 ARM LPAE 平台在 64GB 以上放内存，目前没找到。
- **复核（2026-11-22，`case_taxonomy/swaprev_20261122/`）**：Codex 盲判同样判“真实问题”；它审查 QEMU 实验后判“基本确认（有可补的漏洞）”。据此更正上文：“永久卡死”“内存拿不回来”应为“300 秒内没有完成”；“不开 `DEBUG_VM` 时只会无声卡死”是推断，没测过；“清除迁移项时对不上”是由源码和 pagemap 输出推出的，日志没有直接记录。对照组同时改变了 `mem_map` 跨度，更硬的对照是同一段内存跨过 64GB、比较 2^24 两侧的页。另，上文“同类截断还有 mips32 XPA（23 位，物理地址 ≥ 32GB）”有误：该配置是 16K 页，截断从 128GB 开始，且 Malta 内存都在 32 位物理地址内，判不可达。

## B-2026-11-22-2：arm LPAE 的 `pmd_mkinvalid()` 不满足通用约定，THP 拆分失效后 `pmd_present`/`pmd_leaf` 变假（低危；编码一致性引擎第三轮、QEMU 确认约定违反）

- **确认**：2026-11-22，用户要求登记为低危（“登记为低危”）。约定违反已在运行时确认；**实际后果没有观察到**。
- **位置**：`arch/arm/include/asm/pgtable-3level.h`（`df2908090cda`）：`:180` `#define pmd_present(pmd) (pmd_isset((pmd), L_PMD_SECT_VALID))`；`:217-220` `pmd_mkinvalid()` 清掉 `L_PMD_SECT_VALID`（第 0 位）；`:121` `pmd_leaf = pmd_sect`（类型位为 01，清掉第 0 位后变 00）。这几处不受 THP 开关影响。
- **约定**：`mm/debug_vm_pgtable.c:913-930` 写明，THP 拆分去掉在场位时，`pmd_trans_huge()`、`pmd_present()` 必须仍为真，并断言 `pmd_trans_huge/pmd_present/pmd_leaf(pmd_mkinvalid(pmd_mkhuge(pmd)))`（只对没定义 `__HAVE_ARCH_PMDP_INVALIDATE` 的架构，arm 在内）。约定来自 `027ef6c87853`（2012，x86），2020 年改名时（`86ec2da037b8`）写进说明。arm LPAE 上 `pmd_trans_huge` 仍为真，`pmd_present`、`pmd_leaf` 变假。
- **架构**：32 位 arm、`ARM_LPAE=y`、`TRANSPARENT_HUGEPAGE=y`（`arch/arm/Kconfig:100` 在 LPAE 下支持 THP）。arm64（`b65399f6111b`，2020）、loongarch（`ddc1729b07cc`，2023，说明原话 “otherwise it would be treated as a swap pmd”）都已按这条约定改过；arm32 现在的写法来自 `624531886987`（2016，那时的语义是“失效后不在场”），之后没跟上。
- **触发**：THP 拆分经 `mm/huge_memory.c:2761` → `pmdp_invalidate()`（`mm/pgtable-generic.c:205`）写入 `pmd_mkinvalid()` 后的项，到拆分完成前的窗口里有人读这个 PMD。
- **后果**：
  - 确定的：公共自测 `debug_vm_pgtable` 在 arm LPAE 上会报两条 WARNING（arm 不选 `ARCH_HAS_DEBUG_VM_PGTABLE`，所以平时从不运行，没人发现）；语义与其他架构不一致。
  - 没观察到的：数据错误或进程异常。现在的公共代码在窗口里读到“不在场”的 PMD 时，大多让调用者重试（缺页返回 0、GUP 走 `no_page_table`、`__pte_offset_map` 不映射），或者先查仍为真的 `pmd_trans_huge` 再加锁。只测了下面这些路径，不能证明没有后果。
- **证据**：
  - 静态：`case_taxonomy/ecnoise_20261122/`（引擎自动比出，`review/` 里我和 Codex 盲审，裁定完整线索）。
  - 动态：`case_taxonomy/lpaeinv_20261122/`。只改 `arch/arm/Kconfig` 让 arm LPAE 选 `ARCH_HAS_DEBUG_VM_PGTABLE`：启动时 `debug_vm_pgtable.c:929`、`:930` 报 WARNING，`:928` 不报（`logs/run_inv_run1.log`、`run_inv_run2.log`）。QEMU `-smp 2` 并发压力 480 秒（PMD 拆分 8332 次、`MADV_COLLAPSE` 成功 1229 次、`process_vm_readv` 12498 轮、pagemap 检查），0 异常。内核与 initramfs 在 WSL `/root/work/lpaeinv/keep/`，`K=inv bash run.sh <tag>` 可复现。
- **发现路径**：编码一致性引擎（整版扫描第 9 个引擎 EC）第三轮加上“大页项先过 `pmd_mkhuge`”后，`pmd_present/pmd_leaf(pmd_mkinvalid(pmd_mkhuge(pfn_pmd(...))))` 在 arm_lpae 上为假、多数构建为真 → 两人盲审 → QEMU 验证。前两轮的组合方式比不出来。
- **上游状态（2026-11-22，本地 git 只读，未联网）**：本地最新主线 `65e4fd942f72`（11-19）上 `pmd_present`、`pmd_mkinvalid` 没改。没查邮件列表。
- **邮件列表核对（2026-11-24，lore.kernel.org）**：**已有人交过补丁，未合入**。Karl Mehltretter《[PATCH] ARM: mm: LPAE: Change THP helpers to comply with generic MM semantics》（https://lore.kernel.org/all/20260824055938.27594-1-kmehltretter@gmail.com/ ，2026-08-24；2026-09-19 再发一次 https://lore.kernel.org/all/20260919052344.23653-1-kmehltretter@gmail.com/ ），`Fixes: 624531886987`、Cc stable，仿 arm64 `b65399f6111b`：留一个软件位（第 56 位）表示“失效但仍在场”，让 `pmd_present` 认它和 `L_PMD_SECT_NONE`。他给出的后果比我们记的重：PROT_NONE 的大页同样被当成不在场，`zap_huge_pmd` 找不到页，**普通用户每做一次 mprotect(PROT_NONE)+munmap 泄漏 2MB**（QEMU 1GB 内存 400 次后 MemFree 981→160MB）。讨论串里没有回复、没有 Reviewed-by；主线 v7.4-rc4、linux-next（next-20261123）的 `pmd_present` 都没改。我们的发现（11-22）晚于他的补丁，属于独立重新发现。
- **可能的修法（没写补丁）**：仿照 arm64、loongarch，`pmd_mkinvalid()` 清有效位的同时置一个软件位（“在场但无效”），`pmd_present()`、`pmd_leaf()` 认这个软件位；之后可让 arm LPAE 选 `ARCH_HAS_DEBUG_VM_PGTABLE`。
- **状态**：低危，未对外报告。

## B-2026-11-24-1：riscv 上 PROT_NONE 的 1GB（PUD）大页不再被认作大页，munmap 报 bad pud，改回可读写时内核崩溃（EC 引擎线索、QEMU 确认）

- **确认**：2026-11-24，用户确认（“登记一下吧”）。
- **位置**：`arch/riscv/include/asm/pgtable-64.h`（`df2908090cda`）：`pud_present` 只看 `_PAGE_PRESENT`；`pud_leaf = pud_present(pud) && (pud_val(pud) & _PAGE_LEAF)`；`pgtable.h` 里 `pud_trans_huge` 等于 `pud_leaf`；`PAGE_NONE = _PAGE_PROT_NONE | _PAGE_READ`，不带 `_PAGE_PRESENT`。PMD 级的 `pmd_present` 专门把 `_PAGE_PROT_NONE` 算作在位，PUD 级没跟上。
- **问题**：1GB 大页经 `mprotect(PROT_NONE)` 由 `change_huge_pud` → `pud_modify(PAGE_NONE)` 写回后，`pud_leaf`/`pud_trans_huge` 变假。之后：
  - `munmap`：`zap_pud_range` 走 `pud_none_or_clear_bad`，打印 `bad pud` 并清掉这一项（不走 `zap_huge_pud`）；
  - 再 `mprotect` 回可读写：`change_pud_range` 把叶子项当 PMD 表，`change_pmd_range` 按叶子项里的物理地址去读“页表”，地址不在线性映射里时内核 Oops、panic。
- **架构**：riscv64，v6.16 起（`c3cc2a4a3a23` 引入 PUD 大页、`ARCH_SUPPORTS_PUD_PFNMAP`）。x86 的同一问题已由 `144bb0aee33a` 修过（`pud_leaf` 只看 PSE 位）。
- **触发**：需要 1GB 的 PUD 级映射：VFIO 设备 BAR（`vfio_pci_mmap_huge_fault` → `vmf_insert_pfn_pud`），或 1GB 对齐的 device-dax。然后 `mprotect(PROT_NONE)` → `munmap`（bad pud），或 `mprotect(PROT_NONE)` → `mprotect(PROT_READ|PROT_WRITE)`（崩溃）。
- **证据**：`case_taxonomy/rvpud_20261124/`。QEMU ivshmem-plain 2GB BAR 经 vfio-pci（no-IOMMU）映射 1GB，每次先确认 `order = 18 ... 0x100`：原内核 bad pud 3/3、崩溃 3/3（`change_protection+0x470` 访问 BAR 起点的线性映射地址 `ff60000380000000`）；只读对照 0/3；`pud_leaf` 只看 `_PAGE_LEAF` 的修复 0/3，改回可读写后数据读写正常。
- **怎么发现的**：EC 引擎（编码一致性检查）`ecunreach_20261123` 在 df 上报 riscv PAGE_NONE 的 PUD `pud_leaf` 为假、其他架构为真（规则 4），盲审裁定可能·强；`rvpud_20261124` 动态确认。
- **上游状态（2026-11-24 联网只读核对）**：主线 v7.4-rc4、linux-next、riscv 树 for-next/fixes、mm 各树都没修；lore 上没有报告或补丁。看来是首次发现。
- **复核（2026-11-24，主线 65e4fd942f72，开 DEBUG_VM/DEBUG_VM_PGTABLE/PAGE_TABLE_CHECK）**：bad pud 3/3、崩溃 3/3、只读对照 0/3；修复后 0/3、数据读写正常，开机自检和页表检查无报错；x86_64 对照正常。修复后“PROT_NONE 改回可读写”会触发 `pudp_invalidate` 的 `VM_WARN_ON_ONCE(!pud_present)`，x86 主线同样触发，属另一处已有问题（只在 DEBUG_VM 下）。
- **已报告（2026-11-24 16:05，作者本人用 git send-email 发出，返回 250）**：补丁《[PATCH] riscv: mm: make pud_leaf() only care about the leaf bits》，Message-ID 记在外层进度日志，基于主线 8d7fe9885c62。To：Paul Walmsley、Palmer Dabbelt、Albert Ou；Cc：Alexandre Ghiti、linux-riscv、linux-kernel、David Hildenbrand、linux-mm、stable。无 Assisted-by（用户决定）。等待维护者回复；进入 riscv 树或主线后记提交号。

## B-2026-11-28-1：32 位内核上 RCU 回调批处理的时间上限失效：一半时间每批卡在 32 个，一半时间完全不限时（第 4 轮盲审线索、QEMU 确认）

- **确认**：2026-11-28，用户确认（“RCU登记进 confirmed_bugs.md”）。动态确认是 2026-11-26 在 `reviewq_20261126/dyn/` 做的，判据在运行前写定。
- **位置**：`kernel/rcu/tree.c`（`df2908090cda`，主线现在行号相同）：第 2585 行 `long tlimit = 0;`，第 2621 行 `tlimit = local_clock() + rrn;`，第 2558 行 `rcu_do_batch_check_time(long count, long tlimit, …)`，第 2566 行 `local_clock() >= tlimit`。
- **问题**：`local_clock()` 返回 64 位纳秒数，32 位内核上 `long` 只有 32 位，`tlimit` 被截成 32 位有符号数，比较时又符号扩展回 64 位：
  - 截断后的值最高位是 0 时，`tlimit` 是个很小的正数，第一次检查（每 32 个回调查一次）就判超时，这一批恰好处理 32 个就停；
  - 最高位是 1 时，`tlimit` 扩展成接近 2^64，永远不超时，这一批只受数量上限 `blimit` 约束。
  - 开机约 2.1 秒后，两种情况每 2.1 秒（2^31 纳秒）交替一次。
- **架构**：所有 32 位内核（arm、i386、ppc32、mips32、riscv32 等）；64 位不受影响。v5.4 起（`cfcdef5e3046`《rcu: Allow rcu_do_batch() to dynamically adjust batch sizes》引入 `long tlimit`），2023 年 `fea1c1f01017`、`f51164a808b5` 改写这段时类型沿用至今。
- **触发**：要走设置时间上限的分支：就绪回调数 `bl > 100`（默认要积压约 12800 个以上回调），或者开了 `RCU_DOUBLE_CHECK_CB_TIME`。大量 `call_rcu` 即可，例如 tmpfs 里成批建删文件。
- **后果**：不崩溃，是行为错误。正窗口里回调处理被限死在每批 32 个，回调积压、吞吐下降；负窗口里软中断里的回调处理不受时间限制，3 ms 的上限（`rcutree.rcu_resched_ns`）形同虚设，可能拖长软中断延迟。实际的延迟和内存影响没有量化。
- **证据**：`case_taxonomy/reviewq_20261126/dyn/`（plan.md 运行前写定判定规则，`result.json`）。QEMU TCG，2 CPU，`rcutree.blimit=1000`，16 轮在 tmpfs 建删 20000 个文件，用 `rcu:rcu_batch_start/end` 跟踪点记每批回调数：

  | 构建 | 正窗口恰为 32 | 正窗口 >32 | 负窗口 >32 |
  |---|---|---|---|
  | arm（`widearm2`，32 位 LPAE） | 9168 | **0** | 379 |
  | x86_64（`wide2`，对照） | 0 | 678 | 539 |

  arm 的 22 个窗口严格交替；x86_64 的批次大小和窗口无关。
- **怎么发现的**：九引擎主表第 220 行（WT 引擎：架构返回值流到窄化），第十次规划第 4 轮（`reviewq_20261126`）的聚簇盲审中，我和 Codex 都判为完整线索（Codex 判“确认”，我判“完整待核”），随后按预先写定的方案做了动态验证。按新三类属于**资源格式不匹配**（64 位的值存进 32 位变量）。冻结的任务单在这条上只对上 1/7 个字段。
- **上游状态（2026-11-28 联网只读核对，见 `case_taxonomy/rcutl_20261128/README.md`）**：主线 torvalds/linux.git、linux-next、RCU 树（rcu/linux.git）的 `next` 和 `7.4-rcu-fixes` 分支里都还是 `long tlimit`；主线这个文件最近 12 个提交（到 2026-10-12）没有一个涉及 `tlimit`。**lore.kernel.org 这次有机器人检测（Anubis），没有检索邮件列表**，还不知道有没有人报过或发过补丁。
- **未对外报告**。

## B-2026-11-28-2：32 位 arm LPAE 上缩小 4GB 以上的 crashkernel 保留区，物理地址被截成 32 位，释放了错误的页（第十二次规划第 3 轮线索、QEMU 确认；补丁已被维护者合入 kexec-7.5 分支）

- **确认**：2026-11-28，用户确认（“登记”）。动态确认是同一天在 `case_taxonomy/crashshrink_20261128/` 做的。判据在运行前写定；修订 1 写于结果之后，只把“Normal zone”改成“低端内存所在的 zone”，原因是这个 arm 构建的低端内存在 DMA zone，Normal 为空。两种读法都写在该目录的 README 里。
- **位置**（`df2908090cda`，主线和 linux-next 相同）：
  - `kernel/crash_core.c:469`，`__crash_shrink_memory()` 调用 `crash_free_reserved_phys_range(ram_res->start, ram_res->end)`；
  - `include/linux/kexec.h:501`，通用版本 `static inline void crash_free_reserved_phys_range(unsigned long begin, unsigned long end)`，对每页调用 `free_reserved_page(boot_pfn_to_page(addr >> PAGE_SHIFT))`。
- **问题**：`ram_res->start` 和 `end` 是 `resource_size_t`，LPAE 上是 64 位，而形参是 `unsigned long`，只有 32 位，高位被丢掉。arm64、powerpc、s390 都自己重写了这个函数，**arm 没有**，用的是通用版本。
- **架构**：32 位 arm，开 `ARM_LPAE`，并且 4GB 以上有内存。原则上，任何 `phys_addr_t` 是 64 位、`unsigned long` 是 32 位、又没有覆盖这个函数的架构都一样（例如 i386 PAE），但只在 arm 上验证过。通用版本来自 2011 年的 `c0bb9e45f3a7`（v2.6.39），后来只做过拆文件、去掉 weak 之类的重构。
- **触发**：
  1. crashkernel 保留区位于 4GB 以上：
     - 显式写 `crashkernel=size@offset` 时，`arch/arm/kernel/setup.c` 对位置没有任何限制；
     - 自动放置时，上限是 `min(idmap_to_phys(0xffffffff), 低端内存物理上限)`，这只在 Keystone 这类有启动别名的平台上超过 4GB；
  2. 没有加载 crash 内核时，root 往 `/sys/kernel/kexec_crash_size` 写入一个更小的值。
- **后果**：
  - 4GB 以上本该释放的保留页一直留着，相当于泄漏；
  - 低端内存里另外一批、本来不属于保留区的页，被 `free_reserved_page` 强行置为空闲，所在 zone 的 managed 计数也被算多了；
  - 这些页如果正在使用，会被重复分配，造成内存损坏。这次没有查那些页原来的状态，运行中也没有出现报错，**实际损坏没有验证**。
- **证据**：`case_taxonomy/crashshrink_20261128/`（`criteria.md`、`criteria_amendment1.md`、`result.json`、`logs/`）。QEMU，复用 kbuild 镜像，没有新构建；两边都是 `-m 6G`，保留 64MB @ 0x1_5000_0000，然后往 `kexec_crash_size` 写 0：

  | 构建 | 保留区所在 zone 的 managed | 低端内存 zone 的 managed | meminfo |
  |---|---|---|---|
  | arm（`widearm2`，加 `mem=1G@0x40000000 mem=512M@0x140000000`） | **HighMem 180224 → 180224（不变）** | **DMA 167058 → 183442（+16384 页 = 64MB）** | `LowTotal` +64MB，`HighTotal` 不变 |
  | x86_64（`wide2`，对照） | Normal 742130 → 758514（+16384） | DMA、DMA32 不变 | `MemTotal` +64MB |

  两边的 `/proc/iomem` 都显示保留区已经变回 `System RAM`，都没有报错，正常关机。
- **怎么发现的**：
  - 第十二次规划第 3 轮（`case_taxonomy/widthscan_20261128`）从 arm 的全树边界记录自动找下行实参截断，这一条是 9 个新候选里的第 5 个；
  - 盲审时我判“可能”，Codex 判“说不清”，因为附的材料里没有 arm `setup.c` 的 crashkernel 放置代码；
  - 随后按预先写定的方案做了动态验证。

  按新三类属于**资源格式不匹配**（下行：64 位物理地址传进 32 位形参）。
- **相关问题（没有验证，不算进本条）**：在有启动别名的平台上（Keystone，`arch_phys_to_idmap_offset` ≠ 0），arm 的 `boot_pfn_to_page()` 期待的是别名下的页帧号，而通用函数传进去的是真实物理地址，所以即使不截断也会算错页。QEMU 模拟不了 Keystone 的别名。
- **上游状态（2026-11-28 只读核对）**：
  - 本地主线 `65e4fd942f72` 没改；
  - linux-next 用内置浏览器只读打开 git.kernel.org 的 plain 文件：`include/linux/kexec.h` 的通用版本、`kernel/crash_core.c:469` 都没变，`arch/arm/include/asm/kexec.h` 没有覆盖这个函数；
  - **lore（2026-11-28 由用户在浏览器窗格里通过 Anubis 检测后，我只读检索）**：
    - 没找到有人报过或修过这个截断；
    - 搜 `crash_free_reserved_phys_range` 共约 560 条，标题里没有相关的；
    - 搜 `crash_free_reserved_phys_range AND phys_addr_t` 共 94 条，没有相关的；
    - 搜 `crash_free_reserved_phys_range AND LPAE`，0 条；
    - 搜 `kexec_crash_size AND LPAE` 共 30 条、`crash_shrink_memory AND highmem` 共 34 条，都没有相关的；
    - 2025-11 Sourabh Jain 的《crash: fix crashkernel resource shrink》修的是另一个问题：高、低两块保留区时改错了资源对象。df 已包含这个修复。
  - **来历**：
    - 2016 年 Russell King 的 Keystone2 kexec 系列（《kexec: allow architectures to override boot mapping》）把这个函数里的 `pfn_to_page` 改成了 `boot_pfn_to_page`，“相关问题”里的真实地址和别名地址错位就是从这里开始的。当时 Baoquan He 的回复只讨论了命名；
    - 同一系列里，Russell King 为 LPAE 把 `paddr_vmcoreinfo_note()` 改成了返回 `phys_addr_t`，但没有改这个函数的 `unsigned long` 形参。
- **补丁（2026-11-28 写好，本地验证过，未发送）**：`case_taxonomy/crashfix_20261128/0001-kexec-use-phys_addr_t-in-generic-crash_free_reserved_phys_range.patch`。
  - 改动：通用版本的形参和循环变量改成 `phys_addr_t`，页帧号用 `PHYS_PFN()`；
  - 验证（kbuild 变异，QEMU）：
    - arm 保留区在 4GB 以上：HighMem +16384、低端内存不变；
    - arm 保留区在 4GB 以下：改前、改后一致；
    - x86_64：和改前一样；
  - 签名是占位符，要用户换成自己的；
  - 收件人见那个目录的 README（get_maintainer：KEXEC 维护者，以及 kexec 和 LKML 两个列表）。
- **已由用户发出（2026-11-28 16:19 +0800）**：
  - 发送方式：用户在 WSL 里用 `git send-email` 发送，SMTP 返回 250；
  - 补丁：基于主线 `7cd8495c0f16`，本地提交 `11cc72722283`，`/root/work/sendpatch` 的 `crashfix-phys-addr` 分支；
  - 标题：`[PATCH] kexec: use phys_addr_t in generic crash_free_reserved_phys_range()`；
  - Message-ID：`<20261128081908.391-1-1045704958@qq.com>`；
  - To（12 人，由 get_maintainer 生成）：
    - KEXEC 维护者 Andrew Morton、Baoquan He、Mike Rapoport、Pasha Tatashin、Pratyush Yadav；
    - 近期改过这段代码的 Shradha Gupta、Thomas Huth、Sourabh Jain、Pingfan Liu；
    - Fixes 提交的作者 Benjamin Herrenschmidt、Anton Blanchard；
    - 用户自己。
  - Cc：kexec、LKML、Russell King、linux-arm-kernel。
  - 发出前先发给自己试过一次，用导出的 .eml 逐字节核对补丁一致、制表符完好。
  - 退信：只有 anton@samba.org 一个，对方服务器拒收 qq.com（`550 disposable mail domains forbidden`）。他是 Fixes 提交（2011）的作者，不影响审阅；其他收件人没有收到退信。piliu@redhat.com 自动回复“邮箱已停用”（近期改过这段代码的人，不是维护者），不影响。
  - **注意**：QQ 的 SMTP 会改写 Message-ID。收件方看到的 v1 Message-ID 是 `<tencent_0EE98A1C2110785434DE9692533FF737DD07@qq.com>`（见 Mike 回信的 In-Reply-To），不是上面 git send-email 生成的那个。
- **审阅（2026-11-29 11:59 +0200）**：
  - KEXEC 维护者 Mike Rapoport 回复（Message-ID `<awv3eVjAiS-5bdk2@kernel.org>`）：“Other than nits in the changelog the patch looks good, thanks!”。没有给出正式的 Reviewed-by 标签。
  - 他对提交说明提了两个问题：
    - “do not provide their own helper”指哪个 helper？答：自己实现 `crash_free_reserved_phys_range()` 的只有 arm64、powerpc、s390，其余架构用 `<linux/kexec.h>` 里的通用版；
    - x86_64 和这件事有什么关系？答：只是作对照，无关，v2 删掉。
- **用户回信并发出 v2（2026-11-29 18:28 +0800）**：在 WSL 里用 `git send-email` 发出，两封都返回 250，原件在 `提交/v2/`。
  - 回信：Message-ID `<20261129102804.1007-1-1045704958@qq.com>`，In-Reply-To 是 Mike 那封信，收件人同他那封信。
  - v2：`[PATCH v2] kexec: use phys_addr_t in generic crash_free_reserved_phys_range()`，Message-ID `<20261129102809.1022-1-1045704958@qq.com>`（QQ 可能改写）。
    - 只改了提交说明，代码和 v1 相同；
    - checkpatch 0 错误 0 警告；
    - 作为新线程发出，`---` 下有 v2 改动和 v1 的 lore 链接；
    - To 是 Andrew Morton、Baoquan He、Mike Rapoport，其余同 v1。
  - 退信：回信和 v2 都只被 anton@samba.org 退回（smtp.samba.org 拒收 qq.com，同 v1），其他收件人和三个列表没有退信。
  - 没有核实的一点：powerpc 自己那份实现的参数也是 `unsigned long`。如果 32 位 powerpc 开了 64 位物理地址，可能有同样的截断。没有写进回信。
  - 等回复。
- **第二位审阅（2026-11-30 09:29 +0800）**：华为的 Jinjie Ruan 回复 v2，确认“arm32 开 LPAE 会选 `PHYS_ADDR_T_64BIT`，`resource_size_t` 是 u64”（引了 `types.h` 的 `phys_addr_t` 定义和 `ARM_LPAE` 的 Kconfig），给出 **`Reviewed-by: Jinjie Ruan <ruanjinjie@huawei.com>`**（“LGTM”）。
- **维护者合入（2026-11-30 15:48 +0800）**：Mike Rapoport 回复“Applied to kexec-7.5 branch of liveupdate/linux.git tree, thanks!”：
  - 树 `https://git.kernel.org/pub/scm/linux/kernel/git/liveupdate/linux`，分支 `kexec-7.5`；
  - 提交 `1d33d7e3c7866646436cb493311b5ddfd6477121`；
  - 这是维护者分支，按惯例会随 7.5 合并窗口进主线，**目前还不在主线**。以上来自邮件（用户存的 PDF：`提交/30.9.29.pdf`、`提交/30.15.48.pdf`），我没有去 git.kernel.org 核实这个提交。
  - 两封都不需要回信。

## B-2026-11-28-3（一组）：x86_32 不开 PAE 时，固件或硬件给出的 4G 以上物理地址不检查就交给 ioremap，被截成 32 位（i386 位宽扫描线索，只有静态证据）

- **确认**：2026-11-28，用户要求作为一组登记（“作为一组登记”）。**只有静态证据，没有动态验证**：QEMU 造不出“固件把这些区域放到 4G 以上”的场景，伪造只能证明 C 语言的截断规则（同 B-2026-11-20-2）。
- **共同问题**：不开 PAE 的 x86_32 上没有选 `PHYS_ADDR_T_64BIT`，`phys_addr_t` 和 `resource_size_t` 都只有 32 位。下面几处拿到的是 64 位的物理地址，来自 ACPI 表、固件执行的 APEI 动作，或者直接从 PCI 配置空间读出的 BAR，**不检查能不能放进 32 位**，就交给 `ioremap`、`ioremap_cache`、`early_ioremap`、`request_mem_region` 这类形参为 32 位的函数。高位被丢掉，映射、读写的是截断后的低地址。
- **位置**（`df2908090cda`；2026-11-28 核对 GitHub 主线 master，相同）：

  | # | 位置 | 地址从哪里来 | 截断在哪 |
  |---|---|---|---|
  | 1 | `drivers/acpi/osl.c`，`acpi_os_read_memory()`（758 行）、`acpi_os_write_memory()`（789 行） | ACPICA 读写 SystemMemory 空间的 GAS 寄存器（`hwregs.c`、`hwgpe.c`，以及 CPPC 等），`acpi_physical_address` 在 i386 上是 u64 | `acpi_os_ioremap()` → `ioremap_cache()` |
  | 2 | `drivers/acpi/apei/einj-core.c`，`__einj_error_trigger()`（429、438、459、469 行） | 固件执行 `ACPI_EINJ_GET_TRIGGER_TABLE` 返回的触发表地址（671 行） | `request_mem_region()`、`ioremap_cache()` |
  | 3 | `drivers/acpi/apei/erst.c`，`erst_init()`（1243、1252 行） | 固件执行 `ACPI_ERST_GET_ERROR_RANGE` 返回的错误记录区地址（`erst_get_erange()` 403 行） | `request_mem_region()`、`ioremap_cache()` |
  | 4 | `drivers/acpi/apei/bert.c`，`bert_init()`（150、157 行） | BERT 表的 `address` 字段 | `apei_resources_add()`、`ioremap_cache()` |
  | 5 | `drivers/usb/early/xhci-dbc.c`，`xdbc_map_pci_mmio()`（65、86、88 行）和 `xdbc_init()`（982 行） | 早期直接从配置空间读出、拼上高 32 位的 64 位 BAR，没有经过 PCI 核心的检查 | `early_ioremap()`，之后 `ioremap()` |

- **同一类、已经检查过的地方（说明作者知道这个隐患，只是没有统一处理）**：
  - `drivers/acpi/osl.c` 的 `acpi_os_map_iomem()`（337 行）：`if (phys > ULONG_MAX)` 打印 “Cannot map memory that high” 并返回 NULL，与上面第 1 条同一文件；
  - `drivers/edac/i3200_edac.c`、`x38_edac.c`、`ie31200_edac.c`：`if (u.mchbar != (resource_size_t)u.mchbar)`，报 “mmio space beyond accessible range” 并返回；
  - 通过 PCI 核心取得的地址（`pci_resource_start()`）不受影响，因为 PCI 核心在 32 位 `resource_size_t` 下本来就不接受 4G 以上的 BAR。
- **架构**：只有不开 PAE 的 x86_32（`i386_defconfig` 就是这样）。x86_64、开 PAE 的 x86_32 不受影响。相关配置在 i386 上都可以选：`ACPI_APEI`（含 `erst.o`、`bert.o`）、`ACPI_APEI_EINJ`、`EARLY_PRINTK_USB_XDBC`。i386 allmodconfig 里，`ACPI_APEI=y`、`EARLY_PRINTK_USB_XDBC=y`、`ACPI_APEI_EINJ=m`。
- **触发**：上面这种内核跑在把相应区域放到 4G 以上的机器上：
  - 第 1 条：FADT、GPE 块等 GAS 寄存器位于 SystemMemory 空间、地址在 4G 以上；
  - 第 2～4 条：固件把 EINJ 触发表、ERST 错误记录区、BERT 区域放在 4G 以上；
  - 第 5 条：固件把 xHCI 控制器的 64 位 BAR 放在 4G 以上，并且用 `earlyprintk=xdbc` 启动。
- **后果**（读代码推断，没有验证）：
  - 映射、读写截断后的低地址：读到错误的值，写到不相干的位置；
  - 低地址落在已有资源或 RAM 上时，`request_mem_region()` 或 `ioremap()` 可能失败，功能只是不可用；
  - 落在空洞里时会“成功”，后果取决于那里是什么。第 2 条是错误注入（调试功能），第 3 条是错误记录存储（pstore 后端），第 1 条是 ACPI 寄存器访问，影响较大。
- **影响面**：很窄。不开 PAE 的 32 位内核本来就少，还要跑在把这些区域放到 4G 以上的较新机器上。
- **证据**：
  - `case_taxonomy/w386_20261128/`（i386 defconfig）：`acpi_os_ioremap` 簇，我判“可能（弱）”。当时 Codex 没有有效盲审；11-29 重做（`rereview_20261129`）判“说不清”（不知道 `asm/acpi.h` 是否覆盖默认实现，也没证明高地址可达）；
  - `case_taxonomy/w386am_20261128/`（i386 allmodconfig）：审查 12 条。EINJ、ERST 两条我判“可能”。Codex 的判断：
    - 11-28 那次提示中文乱码，它上网查了上游源码，判“可能（有条件）”；
    - 11-29 用完整提示重做、只看片段，判“说不清”。理由是片段里没有 `trigger_paddr`、`erst_get_erange()` 的取值来源和校验，不是认为没有问题。这两处确实不检查，是在 `pae4g_upstream_20261128` 里对照本地源码和主线核实的；
    - xhci-dbc 我判“可能”，Codex 两次分别判“可达性待证”（第一次截断已在 `early_ioremap`）和“说不清”（缺 `xhci_start` 的初始化和早期映射检查）；
    - BERT 在新簇里，没被抽中审查；
  - 只给代码片段的盲审，对这类依赖平台的问题几乎只判“说不清”：同一轮重做里，已登记的 B-2026-11-20-2（AMD）也被判“说不清”。所以盲审的“说不清”不作为反证；
  - `case_taxonomy/pae4g_upstream_20261128/`：上游检索记录。
- **发现路径**：类型或位宽失配的 i386 不开 PAE 扫描。规则同 widthscan 的 T-down：64 位实参传进 32 位形参，x86_64 上同一处不截断。先在 defconfig 上做（同时把 B-2026-11-20-2 自动报了回来），再扩到 allmodconfig。按两类分类属于**类型或位宽失配**，和 B-2026-11-20-2 是同一类。
- **上游状态（2026-11-28 只读核对）**：
  - 本地 git 历史：上面 5 个文件都没有和 4G、PAE、截断相关的修复；已有的检查是首次合入时就有的（osl.c 2005、EDAC 2008/2009/2014）；
  - GitHub 主线 master：5 处都和 df 相同；APEI 公共层的 `apei_check_gar()` 只检查地址非零、宽度合法；
  - lore（用户在浏览器窗格里通过 Anubis 检测后，我只读检索）：没找到报告或补丁。标题含 “non-PAE” 的 60 条都无关；xhci-dbc 有 2026-06 Umang Jain 的 RFC（`early_ioremap` 映射大小、能力结构越界，Mathias Nyman 回复过），不涉及 4G 以上的 BAR，但改的是同一个函数；
  - **先例**：`000f6d588a8f`《of: address: Report error on resource bounds overflow》（2024-09，Thomas Weißschuh，Rob Herring 合入，`Cc: stable`）。它修的是设备树给出的 64 位地址在不开 PAE 时被截进 `resource_size_t`，用 `overflows_type()` 检查，放不下就返回 `-EOVERFLOW`。和这一组形状几乎一样。
- **可能的修法（没写补丁）**：
  - APEI 三处（第 2～4 条）：在第一次把地址交给 `request_mem_region()`、`apei_resources_add()` 之前，用 `overflows_type()` 或 `addr != (phys_addr_t)addr` 检查，放不下就返回错误；三处可以合成一个补丁；
  - osl.c（第 1 条）：仿照同文件 `acpi_os_map_iomem()` 的 `phys > ULONG_MAX` 检查，或者用 `overflows_type()`；
  - xhci-dbc（第 5 条）：在 `xdbc_map_pci_mmio()` 调用 `early_ioremap()` 之前检查。发之前要先和 2026-06 那组 RFC 对齐。
- **状态**：未对外报告，没有写补丁。
