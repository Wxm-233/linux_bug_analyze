# 任意版本入口带上新字段（轻量版）——anyverec3_20261202

2026-12-02，Claude。用户：“让任意版本入口带上新字段”“OK，那先做轻量版”“写修订1再跑6617”。

**结论：修订 2 后 G0、G1、G2 全过。** 第一次 6617 运行卡在 G2d（perbuild 探针在老版本上全编不过，整步空转），按判据停下；用户“写修订2重跑”，修订 2 给探针模板补 `#include <linux/swap.h>`、删树前先查 G2b/c/d、续跑时补树，df 回归不变，6617 G2 全过。按判据第六节，**用户 12-02 定“采用新入口”：以后任意版本出正式结果用 `anyverec3_20261202/batch.sh <rev12>`**（取代 anyverec2，AGENTS.md 已改）。之后用户“先拆探针再评测”：**修订 3 把探针拆成一种输入一个文件**，df 回归不变，6617 实证从 193 格增到 347 格，G2 仍全过。5c7388bcd59d 用新入口从头跑时停在 g2pre（G2b 参照表写死 anyverec2，它没跑过这个版本），用户“写修订4续跑”：**修订 4** 改用 evalec2 同版本参照表，续跑 G2 全过。

## 做了什么

新入口 `batch.sh <rev12>` = anyverec2 原有 11 步（caches…g2）+ 8 个新步骤，全过才删构建树：

| 步骤 | 做什么 | 换掉的 df 写死处 |
|---|---|---|
| cls2 | 改两类，`check3` 存原三类 | 不做复核台账、簇、评分（别的版本没有） |
| cards | 轻量任务单四节（定位、资源与性质、前置状态、差分对照），不用调用图 | 边界记录、EC 存档、orddom 都换本版本 |
| wchain | 截断使用链 | 编译数据库、行图换 `/root/work/anyver/<rev12>/` |
| evid4 | 四列证据 | 输入换本版本 |
| outfix | C1/C2/C3 和结构化字段 | 源码根换本版本源码；`git grep` 换同输出的 `grep -rn`（GrepShim）；`outcome_of` 去掉按行号；C3 推广到所有 XA 行号为 0 的行 |
| perbuild | 5 个主构建编探针 | 构建树、探针目录换本版本 |
| pathall | pathchk 规则（层数 3） | `ROOT` 换本版本源码，`git grep` 换 `grep` |
| final | `table.json`、`cards/`、`table.md`、优先清单 | — |

程序只读导入各步原模块，运行时替换路径和常量，判断规则一个不改。

## 判据

- `criteria.md` 33c32a0a…；`criteria_amendment1.md` deef2a70…（G1 首跑后写：第 64 行 pathchk 记的保护判断 `why` 随 Python 哈希种子变——用原 pathall 换 6 个种子验证过，结论不变；加声明差异 D2、入口固定 `PYTHONHASHSEED=0`、G0 加第 8 项）。
- `criteria_amendment2.md` 67aed15f…（6617 G2d 不过之后写）：探针模板补 include、`g2pre` 在删树前、`FROM` 续跑时缺树先构建、G0 加第 9 项。
- `criteria_amendment3.md` 9f9f814d…（采用后、父版本评测前写）：探针一种输入一个文件，合并结果，全缺才 unavailable，缺的种类记 `failed_kinds`；G0 加第 10 项。
- `criteria_amendment4.md` 9d1c4664…（5c7388 停在 g2pre 之后写）：G2b 参照表 anyverec2 没跑过的版本改用 evalec2 同版本 official 表、都没有记“无参照”算不过；`FROM=g2pre` 只做 g2pre → 删树 → g2check；G0 加第 11 项。
- 代码冻结：`code_sha256.txt`（修订 4：anyverec3.py 15761c2e…、batch.sh 9cdf1cb1…）；修订 3 的在 `code_sha256_run4.txt`（880b6016…、e1a3c2f1…）；修订 2 的在 `code_sha256_run3.txt`（24d56f73…）；修订 1 的在 `code_sha256_run2.txt`（e8c11f2d…、96dede4c…），修订前的在 `code_sha256_run1.txt`。

## 5c7388bcd59d 用新入口从头跑（修订 3 代码，修订 4 续跑）

- 第一次（`batch_5c7388bcd59d_run1.txt`，15:10～16:34）：5 个构建、19 步都退出 0，停在 g2pre：`FileNotFoundError`，G2b 写死的参照表 `anyverec2_20261201/out/5c7388bcd59d/official/out/table.json` 不存在（anyverec2 只跑过 6617；`logs/5c7388bcd59d_g2pre_run1.log`）。按判据停下、树保留，报告用户。停下后只读诊断过一次（临时脚本，不写 `result.json`）：参照表换成 evalec2 同版本 official 表时 G2b/c/d 都过。
- 用户“写修订4续跑”：修订 4 后 G0 15 行全过（`logs_g0_amend4.txt`），`FROM=g2pre` 续跑（`batch_5c7388bcd59d.txt`，17:35～17:36）：G2pre 过、删 5 棵树（37.5G → 42.1G）、**g2check G2 全过**。
- 265 行；逐构建实证 riscv 43、x86_64 101、arm64 60、arm 42、powerpc 98；unavailable 只有 x86_64、arm64、powerpc 各 12（和 6617 一样是老版本缺构造函数的整类）；路径结论 未找到保护 84 / 未知 63 / 已证明满足 20；优先清单 35 行。
- 父版本评测（6617 + 5c7388）见 `../pareval_20261202/README.md`：E1 过、E2 不过。

## 修订 3 之后（拆探针，当前正式结果）

- G0：14 行全过（`logs_g0_amend3.txt`；第 10 项拆成 10a/10b/10c，10a 用 6 个接口 100 个拆分文件验证可原样拼回）。
- G1 df 回归全过（`logs/df_g1run_amend3.log`、`logs/df_g1_amend3.log`）：223 行只差声明的 D1，任务单四节全同；拆分后 df 逐构建结果与拆分前完全相同（实证 347 / 不适用 103 / 未知 75），unavailable 0、`failed_kinds` 0。perbuild 一步从 36 秒变成 236 秒（每个构建约 800 个小文件）。修订 2 那次的 df 回归在 `out/df_regress_run3/`。
- G2 6617 全过（`batch_6617da8fb565_amend3.txt`，14:47～15:10，补建树后从 perbuild 续跑）：
  - 实证格 riscv 44、x86_64 **102**、arm64 **60**、arm 43、powerpc **98**，合计 **347**（修订 2 时 193）；逐构建 835 格 = 实证 347 / 未知 191 / 不适用 297；
  - unavailable：riscv、arm 0，x86_64、arm64、powerpc 各 11——都是 uffd 修饰（包装函数 `pte_swp_mkuffd` 在 6617 里不存在，整类编不出来，正确）；`failed_kinds` 记了缺的种类（riscv、arm 53 个，另外三个 119 个，主要是 `make_device_exclusive_entry` 那一种和 uffd 修饰）；
  - 优先清单 36 行（修订 2 时 27 行）；和 df 同一接口比 16 个一致、6 个有构建不同（`pte_young`、`pte_special`、`pte_soft_dirty`、`pte_mkold`、`pte_mkyoung`、`pte_wrprotect`），没逐个核对。
- 修订 2 那次 6617 的输出在 `out/6617da8fb565_run2/`、日志 `logs/run2_6617da8fb565/`，`result.json` 键带 `_run2`。

## 结果（修订 2 之后）

- **G0 11 行全过**（`logs_g0_amend2.txt`，第 9 项拆成 9a/9b/9c）。
- **G1 df 回归全过**（`out/df_regress/`，`logs/df_g1run_amend2.log`）：223 行只差声明的 D1，任务单四节全同，树和仓库不变；补 include 后 df 逐构建结果不变（实证 347 / 不适用 103 / 未知 75，unavailable 0）。修订 1 那次在 `out/df_regress_run2/`。
- **G2 6617da8fb565 全过**（`batch_6617da8fb565_amend2.txt`，12:38～12:58：补建 5 棵树约 18 分钟，perbuild、pathall、final、g2pre、clean、g2check）：
  - G2a 树已删；G2b official 289 行与 anyverec2 相同；G2c 字段齐全；
  - **G2d 实证格：riscv 44、x86_64 52、arm64 4、arm 43、powerpc 50**；pathchk 找不到函数 0；有证据缺消费点 0；
  - G2e HEAD df、干净，剩 43G。
- 另外报告：逐构建 835 格 = 实证 193 / 未知 345 / 不适用 297；路径结论 未知 180 / 未找到保护 90 / 已证明满足 18 / 可能不满足 1；**优先清单 27 行**（未找到保护且 n_need>0）；C3 推广改第 261 行（0→137）；和 df 同一接口比，17 个一致、5 个在 riscv/arm 上不同（如 riscv `pte_wrprotect`：df 上改坏交换项，6617 上不改；看起来是版本间真实差异，没逐个核对）。
- **局限（`logs/6617da8fb565_perbuild_diag_amend2.txt`）**：仍有 unavailable——riscv/arm 各 11 个、x86_64/arm64/powerpc 各 44 个。原因是老版本真的没有这些接口：6617 没有 `pte_swp_mkuffd`（当时叫 `pte_swp_mkuffd_wp`），也没有 `make_device_exclusive_entry`（开了 DEVICE_PRIVATE 的 x86_64、arm64、powerpc 每个 pte 探针都用它）。探针是一个文件含多种输入，一个调用不存在整个文件就编不过，所以这三个构建上 pte 接口都记“未知”。以后可以把每种输入拆成单独文件或按版本守卫，这次没改。

## 修订 1 时的运行（6617 第一次，G2 不过，留作记录）

输出在 `out/6617da8fb565_run1/`、日志在 `logs/run1_6617da8fb565/`，`result.json` 键带 `_run1`。

- **G0 8/8 过**（`logs_g0_amend1.txt`）。
- **G1 df 回归过**（种子 0，`out/df_regress/`；首跑在 `out/df_regress_run1/`）：223 行逐字段相同，只有声明的 D1（116、117 的路径保护和 `path.evidence_level`：人工标“有”vs 规则“部分”）；任务单四节 223 份全同；df 树 `.config`/`vmlinux` 和仓库前后不变。
- **G2 6617da8fb565 从头跑**（`batch_6617da8fb565.txt`，10:58～12:26，`logs/6617da8fb565_g2check.log`）：
  - G2a 过：19 步全部退出 0，删完 5 棵树都不在。
  - G2b 过：official 289 行，按引擎行数、键集合与 anyverec2 相同。
  - G2c 过：289 行字段齐全。
  - **G2d 不过：5 个构建“实证”格数都是 0**（逐构建 835 格 = 不适用 297 + 未知 538）。pathchk 找不到函数 0 行、有证据缺消费点 0 行，这两项是过的。
  - G2e 过：HEAD df、干净，剩余 43G。

## G2d 为什么不过（`logs/6617da8fb565_perbuild_diag.txt`）

探针在 5 个构建上都编了（各 83 个），但**一个 `.ll` 也没生成**：每个构建 1300～1500 处报错都在 `include/linux/swapops.h`（`MAX_SWAPFILES_SHIFT`、`SWP_MIGRATION_*` 未声明）。

原因：perbuild 的探针模板只 `#include <linux/mm.h>`、`<linux/swapops.h>`、`<linux/pgtable.h>`。df（7.3-rc2）的 `swapops.h` 自己 include `swap.h`；6617（2022-11）的 `swapops.h` 不 include，这些宏定义在 `swap.h`。所以模板只在新内核上能编。另外 6617 里没有 `pte_swp_mkuffd*`，arm 的 uffd 探针即使修好 include 也会失败（按单个探针记 unavailable，是正确的）。

这正是 G2d 要抓的“整步空转”：unavailable 会被悄悄归成“未知/不适用”，表看起来字段齐全，其实没有逐构建证据；由它派生的 `n_need` 全是 0，所以优先清单是空的。

## 另外报告（不作关口；perbuild 空转，下面和逐构建有关的数字不可信）

- 路径结论：未知 180、未找到保护 90、已证明满足 18、可能不满足 1。
- 检查：资源状态失配 263、类型或位宽失配 26。
- outfix：C1 67、C2 42、C3 2（第 261 行 `pmdp_huge_get_and_clear_full` 行号 0→137，C3 推广生效）。
- 和 df 同一接口的逐构建对比：22 个相同（两边都只剩“不适用”时也算相同，所以没有意义）。

## 当时建议的修法（已由修订 2 采用）

1. 探针模板在 `<linux/swapops.h>` 前补 `#include <linux/swap.h>`（运行时替换 `probe_sources` 的输出，perbuild 原文件不动）。df 上 `swapops.h` 本来就 include `swap.h`，IR 不应变；df 回归重跑 perbuild 以后几步验证。
2. 把 `g2check` 挪到删树之前（G2 也过了才删），这次删完树才发现，只能靠探针日志诊断。
3. 6617 重编 5 棵树（约 20 分钟）后从 perbuild 续跑，再判 G2。
