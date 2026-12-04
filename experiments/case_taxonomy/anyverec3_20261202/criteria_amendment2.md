# 修订 2：探针模板补 include，删树前先查 G2b/c/d（anyverec3_20261202）

2026-12-02，Claude，写于 6617 G2 不过之后、任何改动和重跑之前。用户：“写修订2重跑”。原判据 `criteria.md`（33c32a0a…）、修订 1（deef2a70…）不改，本修订补充。

## 为什么要修订

6617da8fb565 从头跑（代码 e8c11f2d…）：19 步都退出 0，G2a/b/c/e 过，**G2d 不过：5 个构建“实证”0 格**。诊断（`logs/6617da8fb565_perbuild_diag.txt`）：每个构建 83 个探针都编了，但 0 个 `.ll`；报错集中在 `include/linux/swapops.h`（`MAX_SWAPFILES_SHIFT`、`SWP_MIGRATION_*` 未声明）。perbuild 的探针模板只 include `mm.h`、`swapops.h`、`pgtable.h`；df 的 `swapops.h` 自己 include `swap.h`，6617 的不 include，这些宏在 `swap.h` 里。所以是模板只适配新内核，不是判断规则的问题。

另外，`g2check` 排在删树之后，G2d 不过时树已经删了，只能靠探针日志诊断，也没法直接续跑。

## 改什么

1. **探针模板补一行 include**：运行时替换 perbuild 的 `probe_sources`，在它输出的每个源文件里 `#include <linux/swapops.h>` 那一行前面插入 `#include <linux/swap.h>`（已经有就不插）。其余每一行不变；perbuild 原文件不动，`cell`、`votes`、`build_row` 不改。df 的 `swapops.h` 本来就 include `swap.h`，所以 df 上应该没有任何字段变化（由 G1 验证）。
2. **删树前先查一遍**：`batch.sh` 在 `clean` 前加一步 `g2pre`，按原定义算 G2b、G2c、G2d，任一不过就按失败处理（停，树保留）。删树后照旧跑完整的 `g2check`（G2a～G2e，定义不变）。
3. **续跑时补树**：`FROM=<步骤>` 续跑时，如果 5 棵构建树有任一棵没有 `out/.config`，先走同一段构建（同样的 kbuild 配置、`--force`、`make -k` 续编），再从该步续跑。
4. **G0 加第 9 项**：
   - 9a：探针源码里 `swap.h` 紧挨在 `swapops.h` 前，且去掉这一行后与原模板逐字相同；
   - 9b：`batch.sh` 里 `g2pre` 在 `clean` 前，失败走 `fail`；
   - 9c：`FROM` 续跑时树缺失会先构建。

## 怎么重跑

- **G1**：df 回归在本修订的代码下 8 步全部重跑（修订 1 那次的输出移到 `out/df_regress_run2/` 保留），判据 G1a～G1d 不变。
- **G2**：6617 先把修订 1 那次的 perbuild、pathall、final 输出和 `result.json` 的 G2 键另存为 `_run1`，然后 `FROM=perbuild bash batch.sh 6617da8fb565`：先补建 5 棵树，再跑 perbuild、pathall、final、g2pre、clean、g2check。perbuild 之前各步的输出不依赖探针，沿用。G2a～G2e 定义不变。

G1 或 G2 再不过：停下报告，不改判据凑数。代码改动后重记 `code_sha256.txt`（修订 1 的存为 `code_sha256_run2.txt`），G0 重跑。
