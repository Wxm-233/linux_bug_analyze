# 修订 2：交换格式探针的只读输入改用 PAGE_KERNEL_RO（perbuild_20261201）

2026-12-01，Claude，**写于看过第一次 G1 结果之后**（G1 当时全过）。用户：“先补 riscv”。

## 为什么改

第一次 G1（代码 7518b309…，结果另存在 `run1/`）里，riscv 有 17 格“探针编不过”：交换格式类 5 个接口（`pte_swp_exclusive`、`pte_swp_soft_dirty`、`pte_swp_clear_exclusive`、`pte_swp_clear_soft_dirty`、`pte_swp_mkuffd`）的探针用了 `pfn_pte(P, PAGE_READONLY)`，riscv 没有 `PAGE_READONLY`（`build.log`：`use of undeclared identifier 'PAGE_READONLY'`），整个探针文件编不过。

核对 df 源码：`PAGE_READONLY` 只在 x86、arm64、arm、powerpc 有定义；**`PAGE_KERNEL_RO` 在 5 个架构上都有**。

## 改什么

- 交换格式类接口的 PTE 域外输入 `pres_ro` 由 `pfn_pte(P, PAGE_READONLY)` 改为 `pfn_pte(P, PAGE_KERNEL_RO)`，**5 个构建统一换**（保持同一套输入）。其余输入、读值规则、判定、计票、排序都不变。
- 整轮重跑（探针、格子、性质、表、任务单），旧结果原样留在 `run1/`。

## 关口

全部不变（G0、G1a～f）。另外报告：riscv 那 17 格重跑后的结论；其他 4 个构建上 `pres_ro` 这一类输入的结论和第一次相比有没有变（变了逐个列出）。
