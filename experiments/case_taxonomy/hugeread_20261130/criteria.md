# 第十五次规划第 3 轮：hugetlb 页表项读法试点（hugeread_20261130）

2026-11-30，Claude，写于实现之前。用户：“同意以后在任意版本上出正式结果都改用这一轮的入口，直接做第三轮吧”。规划见 `plan15_20261130/README.md` 第四节第 3 轮、`astra_plan.md` 第三节。

## 零、要找的问题

大页（hugetlb）的页表项有自己的读法 `huge_ptep_get(mm, addr, ptep)`。通用实现（`include/asm-generic/hugetlb.h`）直接返回 `ptep_get(ptep)`；5 个架构自己定义了它（`__HAVE_ARCH_HUGE_PTEP_GET`）：

- arm64、riscv（要开 SVNAPOT）：连续项上把各项的 dirty/young 汇总到返回值；
- s390：把段表项格式转换成通用页表项；
- powerpc 8xx：8M 页时改读另一个表项；
- arm 三级页表：非零项补上有效位。

公共代码如果对一个大页项用普通读法（`ptep_get`、`ptep_get_lockless`、`*ptep`、`READ_ONCE(*ptep)`），而这个架构的大页读法会改变后面要用的那个属性，就可能出错。只有“读法差异改变了消费者依赖的属性”才报；普通 PTE、只用原始值以外属性不受影响、上层分支已经排除大页的路径，都不报。

已知的同类修复（只作开发校准，不计新增，也不当评测）：Dev Jain 2026-07-03 的一组 5 个提交（`f5407e9b697c` try_to_unmap_one、`9be12ffa78cd` try_to_migrate_one、`ac1ec50d71b9` remove_migration_pte、`e87df0d5d696` page_vma_mapped 的 check_pte、`399cfd133f88` prot_none_hugetlb_entry），它们的共同父版本 `3a01af828138` 上 5 处都还没修。

## 一、做法（全自动、只读源码、不编译、不用大模型）

`hugeread.py <rev>` 只从 `/root/repos/linux` 用 `git grep`、`git show <rev>:<file>` 读这个版本的源码（不检出、不改工作区），对任意版本都能跑。

1. **架构读法表**：在 `arch/` 下找定义 `__HAVE_ARCH_HUGE_PTEP_GET` 的架构和它的 `huge_ptep_get` 定义体（头文件内联，或 `arch/<a>/mm/*.c`），记下定义所在文件的 `#if` 条件。按定义体机械判断“会改变哪些属性”：
   - 调 `pte_mk<X>()` → 属性 X（dirty、young、write…）；
   - 对值或某个位做 `|=` 一个宏 M → 该架构头文件里定义中引用 M、或引用与 M 同前缀且位重叠的宏的访问函数（如 `pte_present`）对应的属性；
   - 改了指针再读（如 8xx 换表项）或调用格式转换函数（如 s390 `__rste_to_pte`）→ 全部属性；
   - 其他看不懂的写法 → 全部属性，标“未解析”。
2. **哪些配置真的用上**：用 EC 已有的 21 种 df 头文件变体的 `.config`：要求 `CONFIG_HUGETLB_PAGE=y`，并满足定义所在的 `#if` 条件。满足的记“有效实现”；源码有覆盖、但 21 种变体里没有一种开了的，记“无现成配置”，单独列，不计入关口。老版本沿用 df 变体的配置取值（近似，结果里写明）。
3. **大页对象的来源**（公共代码 = `arch/` 以外）：
   - a. 赋值来自 `hugetlb_walk()`、`huge_pte_offset()`、`huge_pte_alloc()` 的变量或字段；
   - b. 注册为 `.hugetlb_entry =` 的回调的第一个参数；
   - c. 某个函数把 `P->pte` 赋成大页项（a 类），而 P 是它的参数：调用它时传入的 `&v`/`v`，在调用方里 `v.pte`/`v->pte` 算“可能是大页项”。**只有调用方函数自己有大页分支（出现 `folio_test_hugetlb`、`is_vm_hugetlb_page`、`hugetlb`）才算来源成立**，否则记“来源未知”，不报；
   - d. 一层传递：静态函数在大页路径上被调用、实参是 a～c 类对象（或含它的结构），被调函数里对应的形参（或形参的 `->pte`）也算。
4. **读法**：对象被 `huge_ptep_get(..., X)` 读 → 等价读取（对照）；被 `ptep_get(X)`、`ptep_get_lockless(X)`、`*X`（不在赋值左边）、`READ_ONCE(*X)` 读 → 普通读取。
5. **路径**：普通读取所在位置如果在 `if (<含 folio_test_hugetlb / is_vm_hugetlb_page>)` 的 else 分支里，或在 `if (!<同上>)` 的分支里，或前面有 `if (<同上>) { … return/continue/goto/break }` 这样的提前退出，记“上层分支排除”，不报。
6. **消费者要的属性**：读出的值赋给变量 v（或直接作参数）后，本函数里对 v 用到的访问函数：`pte_present`→present、`pte_none`/`huge_pte_none`→none、`pte_dirty`/`huge_pte_dirty`→dirty、`pte_young`→young、`pte_write`/`huge_pte_write`→write、`pte_pfn`/`pte_page`→pfn、`pte_huge`→huge、`pte_same`/`pte_val`→整个值；v 整体传给别的函数记“整体传出”。
7. **出行**：对每处普通读取 × 每个架构实现：消费属性和该架构会改变的属性有交集（“整个值”和“全部属性”与一切相交）→ 一行“候选”；只有“整体传出”、没有直接属性 → 一行“未知”。每行写明：架构、适用配置、对象来源（类别和行号）、读法、所需属性、该架构改变的属性、路径条件。

## 二、关口

- **G0 夹具**（不碰真实结论）：
  1. 在 df 真实定义体上，读法表得到：arm64 {dirty, young}；riscv {dirty, young}，条件含 `CONFIG_RISCV_ISA_SVNAPOT`；s390 全部（转换）；ppc 8xx 全部（换表项）；arm 含 present；
  2. 合成代码：`p = hugetlb_walk(...); e = ptep_get(p); if (pte_dirty(e))` → arm64、riscv、s390、8xx 各一行候选；
  3. 同上改用 `huge_ptep_get` → 0 行；
  4. 只用 `pte_none(e)` → arm64、riscv 不报，s390、8xx 报；
  5. 普通读取在 `if (is_vm_hugetlb_page(vma)) … else …` 的 else 里 → 0 行；提前 return 的守卫之后 → 0 行；
  6. `.hugetlb_entry` 回调参数 `ptep_get` 后取 `pte_pfn` → s390、8xx 报，arm64 不报；
  7. 调用方没有大页分支的 `pvmw.pte` 读取 → 来源未知，0 行候选。
  全对才算过。
- **G1 校准**（开发校准，不当评测）：在 `3a01af828138` 上，5 个已修函数中至少 4 个出“候选”行（漏的要说明原因）；在 df 上这 5 个函数 0 行候选。
- **G2 对照**：df 上所有被 `huge_ptep_get` 读的大页对象 0 行；所有“上层分支排除”的普通读取 0 行；没有覆盖的架构（x86 等）0 行。
- **G3 冻结**：开始、结束各一次：`/root/repos/linux` HEAD 仍是 df，`git status --porcelain` 为空。

## 三、往下走的条件（按规划：只给出架构名单或原始读写位置就停）

- df 上的候选我逐条读源码判断（最多 8 条）。**至少 2 个独立的公共消费函数、在至少 2 种有效实现上，有我判为“可能”的候选**，才提议把它接进整版扫描和正式出口；
- 否则 B 线 hugetlb 这一支不扩大。工具保留：它能在任意版本上运行，可以在第 6 轮父版本评测时作为一个检查一起跑。
- 无论哪种情况，df 的候选、“未知”和“来源未知”的数量都如实报告。

## 四、产出

`hugeread.py`、`run.sh`、`out/<rev12>/{archtab,rows,controls}.json`、`result.json`、`README.md`。
