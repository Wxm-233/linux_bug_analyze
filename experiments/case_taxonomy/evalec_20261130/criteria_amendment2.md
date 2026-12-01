# evalec 判据修订 2

2026-11-30，Claude。写于 `4eb5bbde3ccb` 跑完、看过计分之后。**只加一项补充报告，不改任何关口和计分口径。**

## 为什么加

`4eb5bbde3ccb` 上 official 主表 280 行，其中 EC 42 行。这 42 行的位置（`file`、`func`）**全部是 `arch/*` 头文件里辅助函数的定义**（如 `arch/x86/include/asm/pgtable.h` 的 `pte_write`），调用这些函数的地方只出现在每行的 `evidence` 里。

计分沿用 anyver3 的 `score_dir`，按行的 `file`/`func` 和正样本的修复函数比。所以只要修复不在体系结构的辅助函数本身，EC 行就**按构造不可能**被算作命中。第 4 轮能命中的 x86 `pud_leaf` 正是修复落在辅助函数本身的情形。

本轮选样规则（判据第二节）是“修复函数的函数体里调用了 EC 接口”，选出的两个父版本的修复都在调用方（`perf_get_pgtable_size`；`gup_pmd_range`、`gup_pte_range`、`collapse_huge_page`）。选样口径和计分口径没有对齐，这是我写判据时没有想到的。

## 加什么

补充报告“证据调用点对照”，**不算命中**：

- 对每个正样本，列出 official 里 `evidence` 的调用点函数（`F` 字段里的函数名，文件也相同时记为严格对照）落在修复函数上的 EC 行；
- 对每一条，人工判断这一行报的偏离和修复所改的问题是不是同一件事，写进 README。

计算脚本 `evsupp.py`（只读 `out/<rev12>/official/out/table.json` 和 `score.json`），输出 `out/<rev12>/evsupp.json`。

## 不改什么

G0～G4、计分口径、“命中”定义都不变。G3 的结论仍按原口径报告。
