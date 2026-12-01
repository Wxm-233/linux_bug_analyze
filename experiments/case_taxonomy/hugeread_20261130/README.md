# 第十五次规划第 3 轮：hugetlb 页表项读法试点（hugeread_20261130）

2026-11-30，Claude。用户：“同意以后在任意版本上出正式结果都改用这一轮的入口，直接做第三轮吧”。判据 `criteria.md`（8ea5b0cb…，写于实现前）+ 修订 1（`criteria_amendment1.md`，c52d5578…，看过第一次 G1 结果后写，是实现错误）。

## 一句话结论

**方法本身成立，但 df 上没有新问题。** 检查器在已知修复的父版本 `3a01af828138` 上把后来被修的 5 个函数全部报出，而且那个版本上大页项的普通读取一共就这 5 处，没有多报。在 df 上 0 行候选：36 处读大页项都用了 `huge_ptep_get`，另外 6 处普通读取在“大页走另一个分支”的路径上。按判据，**B 线的 hugetlb 这一支不扩大**。检查器保留：它只读 git 源码、不用编译、一个版本约 27 秒，第 6 轮做父版本评测时可以一起跑。

## 要找的问题

大页的页表项有专门的读法 `huge_ptep_get()`。通用实现直接返回 `ptep_get()`，但有 5 个架构自己定义了它，读出来的值和普通读法不一样：

| 架构 | 自己的读法做了什么（检查器从定义体机械读出） | 会改变的属性 | 21 种变体里真正用上的 |
|---|---|---|---|
| arm64 | 连续项上把各项的 dirty/young 汇总（`pte_mkdirty`/`pte_mkyoung`） | dirty、young | arm64 |
| riscv | 同上，只在开 SVNAPOT 时 | dirty、young | riscv64、riscv64_thp |
| s390 | 段表项格式转换（`__rste_to_pte`） | 全部 | s390 |
| powerpc 8xx | 8M 页时改读另一个表项（条件 `ptep_is_8m_pmdp`） | 全部 | ppc8xx |
| arm 三级页表 | 非零项补上有效位（`\|= L_PTE_VALID`） | present、valid | 无（arm_lpae 变体没开 `HUGETLB_PAGE`） |

公共代码对大页项用普通读法，而后面用到的属性正好被这个架构改变，就是一个候选。例如只看 `pte_none` 的读法，在 arm64 上无所谓（汇总不影响“是不是空”），在 s390 上就不行。

## 怎么做的（全自动，只读源码）

1. 找大页对象：
   - 变量来自 `hugetlb_walk`/`huge_pte_offset`/`huge_pte_alloc`；
   - `.hugetlb_entry` 回调的参数；
   - 走表函数 `page_vma_mapped_walk` 的出参 `pvmw.pte`：只有调用方自己有大页分支时才算；
   - 以上对象再往同文件的静态函数里传一层。
2. 找这些对象被怎么读：`huge_ptep_get` 算等价读取；`ptep_get`、`ptep_get_lockless`、`*p`、`READ_ONCE(*p)` 算普通读取。
3. 普通读取如果在 `folio_test_hugetlb`/`is_vm_hugetlb_page` 的 else 分支里，或在大页提前退出之后，就排除。
4. 看读出的值后面用到哪些属性，和每个架构会改变的属性求交集。

## 结果

| 关口 | 结果 |
|---|---|
| G0 夹具 | 14/14：5 个架构的读法表、有效配置、6 个合成例子，加上修订 1 补的 `#ifdef` 回归例子 |
| G1 校准（开发校准，不当评测） | `3a01af828138` 上 5/5：try_to_unmap_one、try_to_migrate_one、check_pte 各 3 行（arm 无现成配置、ppc8xx、s390），remove_migration_pte、prot_none_hugetlb_entry 各 2 行（ppc8xx、s390）。df 上这 5 个函数 0 行 |
| G2 对照 | df：等价读取 36 处 → 0 行；上层分支排除 6 处 → 0 行；没有覆盖的架构 → 0 行 |
| G3 冻结 | 4 次（两次运行的开始和结束）都过：`/root/repos/linux` HEAD 仍是 df，工作区没有改动 |

**df 的情况**：
- 读入 17 个文件，大页对象来源 50 个（a 19、b 12、c 6、d 13）；
- 读取 42 处：等价读取 36 处，上层分支排除 6 处（page_vma_mapped_walk 两处、check_pte、try_to_unmap_one、try_to_migrate_one、remove_migration_pte），**普通读取 0 处**。

**“来源未知” 7 处**：调用了走表函数但自己没有大页分支，检查器不下结论。我读了源码：
- DAMON 的两处、page_idle 都要求页在 LRU 上；`folio_referenced_one` 只从 vmscan 调用。大页不在 LRU 上，进不来；
- `page_mapped_in_vma` 自己不读表项；
- KSM 的 `write_protect_page`、`page_vma_mkclean_one` 按用途也碰不到大页，但这两处我没有逐条追到底。

**校准里没出现 arm64、riscv 的行**：那 5 处要的是 pfn、present、swap，arm64/riscv 的汇总不影响这些。其中 mprotect 那一条（`399cfd133f88`）的提交说明写明：当时只有 x86 走得到这条路径，修复是为了用对接口。其余 4 条的说明我没有逐条读。

## 修订 1（实现错误）

第一次运行时，df 上已修好的 `rmap.c:2558 try_to_migrate_one`、`migrate.c:378 remove_migration_pte` 仍然出了行，G1 不过。原因是路径判断去掉预处理行时把它们换成了空串，后面的偏移全部错开，判断位置落到了下一条语句上。这两个函数在读取前都有 `#ifdef CONFIG_ARCH_HAS_PMD_SOFTLEAVES`。改成等长空格，并加了夹具 5c 后重跑，规则没变。第一次的结果在 `out_run1/`、`g0_run1.json`、`g1_run1.json`、`logs_run1/`。

## 局限

- 通用 `huge_pte_alloc` 里 `ptep_get_lockless(pte)` 读的是函数自己要返回的大页项，检查器没把“返回大页项的函数自身”当来源，所以没看。它只用在一个 `BUG_ON` 里，且只有 arm LPAE 用通用 `huge_pte_alloc`；
- 有效配置按 df 的 21 种变体判断，老版本沿用这些取值；
- arm 的属性推导只看同前缀宏的位重叠，`pte_pfn` 这类带移位的访问函数不在推导范围里；
- “整体传出”只记函数名，不往下追。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`、`criteria_amendment1.md`、`criteria_amendment1_sha256.txt`
- 代码：`hugeread.py`（2a146eb7…；第一次 e489f3b3… 在 `code_sha256_run1.txt`）、`run.sh`（ef40f5c7…）
- 结果：`result.json`、`g0.json`、`g1.json`、`g3.json`、`out/<rev12>/{archtab,rows,controls}.json`、`logs/`
