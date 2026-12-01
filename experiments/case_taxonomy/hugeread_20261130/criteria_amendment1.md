# hugeread 判据修订 1

2026-11-30，Claude。写于看过第一次 G1 结果之后。

## 发生了什么

第一次运行：G0 13/13；G1 校准 5/5 都出了候选；但 df 上 5 个已修函数里有 2 个仍出行（`mm/rmap.c:2558 try_to_migrate_one`、`mm/migrate.c:378 remove_migration_pte`），G1 判为不过。G2 过。

查下来是**实现错误**，规则本身没问题：`path_excluded` 去掉预处理行时把它们换成了空串，这之后的所有偏移都往后错开。这两个函数里在读取之前都有 `#ifdef CONFIG_ARCH_HAS_PMD_SOFTLEAVES … #endif`，于是判断位置偏到了后一条语句 `if (likely(pte_present(…)))` 里，没认出读取所在的 `if (folio_test_hugetlb(folio)) … else ptep_get(…)` 结构。df 上这两处是“大页用 `huge_ptep_get`，否则用 `ptep_get`”的正确写法，本该判“上层分支排除”。

## 改什么

1. 预处理行换成等长的空格，偏移不变（只改这一行，规则不变）。
2. G0 加一个夹具 5c：读取前有 `#ifdef … #endif`，后面是无括号的 `if (folio_test_hugetlb(folio)) … else e = ptep_get(…)` → 0 行。
3. 重跑全部关口。第一次的输出保留在 `out_run1/`，G0、G1 记录保留为 `g0_run1.json`、`g1_run1.json`，代码 SHA 保留为 `code_sha256_run1.txt`。

关口条件都不变。
