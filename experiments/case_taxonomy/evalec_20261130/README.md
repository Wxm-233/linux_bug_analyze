# 第十五次规划第 6 轮：补 EC 的任意版本入口，再评父版本（evalec_20261130）

2026-11-30，Claude。用户：“做第 6 轮”→“先补 EC 入口”→（第 1 个父版本因老内核编不过失败后）“先跑 4eb5bbde3ccb”。

判据 `criteria.md`（1096d2ed…）；修订 1 `criteria_amendment1.md`（4170edd6…，G0 改判口径）；修订 2 `criteria_amendment2.md`（7c4ac4b9…，加一项补充报告，不改关口）。冻结代码见 `code_sha256.txt`（ecany.py、ev6.py、batch.sh、select.py、run.sh，两次批跑开始时都核对一致）；修订 2 的 `evsupp.py` 见 `criteria_amendment2_sha256.txt`。

## 一句话结论

- **EC 现在能在任意版本上从头出存档**（`ecany.py`）：v6.0-rc3 上 18 种变体、42 条候选、27 分钟；第 4 轮的正式出口直接读得进去，正式主表里 EC 42 行全部来自存档。
- **两个父版本只有 1 个有效**：`4eb5bbde3ccb` 端到端跑通（G1、G2、G4 过），正样本 `2667f50e8b81`（修复 70cbc3cc78a9）**没命中**，旧表本来也没有；`560dabbdf68b`（2020 年）5 个内核有 4 个没编出来，结果作废。
- **发现一个设计缺口**：EC 的行全部定位在体系结构头文件里辅助函数的定义上，计分按修复所在函数比，所以修复只要在调用方，EC 就按构造命中不了。本轮的选样规则（“修复函数调用了 EC 接口”）和计分口径没对齐，是我写判据时漏想的。按证据调用点对照，有 2 条 EC 行的调用点正好落在修复函数上，但报的偏离都和这个缺陷无关。

## 一、EC 任意版本入口（`ecany.py`）

一个版本三步：`mkvariants3.sh` 做 21 种头文件变体 → 在 ec10 环境里 `ec4.pipeline` 从头挖、投票 → `ec5.revote` 写成第 4 轮能读的 `r10/p_<rev12>/` 存档（已有就拒绝覆盖）。

**G0（入口复现，修订 1）**：在已有存档的 `9160cffd45ee` 上从头跑，候选 19 条、键集合完全相同；规律 1752 对 1763、x86_64 有 3 条偏离键互换。逐构建查清：原存档 21 个构建里只有 3 个是 ec10 跑的，其余 18 个沿用上一版引擎 ec9 的行为文件；凡是 ec10 跑过的构建，`ecany.py` 逐字节复现，差异全部出在沿用 ec9 的 x86_64、arm、arm_lpae、ppc32s 上。修订 1 把 G0 改为“ec10 跑过的构建完全相同、候选键集合相同”，按此通过。**顺带更正第 4 轮**：v6.11 存档里 x86_64 也是沿用 ec9 的，那条 x86 `pud_leaf` 行严格说是“ec9 的 x86_64 行为 + ec10 投票”，用 ec10 从头跑是否还在没验证过。

## 二、选样（只用标注）

分析集 21 个正样本中 anyver3 没跑过的 18 个，看修复函数在父版本上的函数体是否调用 df EC 规律里的接口（121 个标识符）。适用的 3 个，按判据排序取前 2 个父版本：`560dabbdf68b`（`51b646b2d9f8`、`8d97e71811aa`，都修在 `perf_get_pgtable_size`）和 `4eb5bbde3ccb`（`2667f50e8b81`，修在 `gup_pmd_range`、`gup_pte_range`、`collapse_huge_page`，函数体调用了 9 个 EC 接口）。见 `select.json`。

## 三、`560dabbdf68b`：作废（老内核编不过）

- EC 存档成功：13 种变体、34 条候选、1090 秒。
- 5 个内核：riscv、arm64、arm、powerpc 十秒左右就失败，x86_64 只编出一部分。原因是 `tools/kbuild/kbuild.py` 用 `make ARCH=.. LLVM=1`、不给 `CROSS_COMPILE`，2020 年的内核在这种情况下不会把目标架构告诉 clang，clang 按 x86 编，报 `-mcmodel=medany`、`power8`、`-mabi` 不支持。生成变体的 `mkvariants2/3.sh` 早就用 `CROSS_COMPILE=<三元组>- LLVM_IAS=1` 加 ld 包装解决过，kbuild 没有。另外 arm64 还出现了一个寄存器约束错误，修好交叉前缀后可能还有老内核与新 clang 的其他不兼容。
- 链路照常跑到 g2 时报“抽样数大于总体”停下（只有 x86_64 有边界记录）。按“失败不清理”留了构建树（共约 1.7G），没有计分。正式主表 154 行（EC 34 行）只当排错参考。

## 四、`4eb5bbde3ccb`（v6.0-rc3）：有效

| 项 | 结果 |
|---|---|
| G1 EC | 变体 18/21（loongarch、ppc44x、ppc64e 失败，和 9160 上相同）；规律 2057、偏离 309、候选 42；状态“已跑有候选”；1633 秒 |
| 构建 | arm64、arm、powerpc 一次编过；riscv、x86_64 首次 rc=4，按 anyver3 用 `make -k` 续编（cmd 文件 2963、2762） |
| G2 链路 | caches → oldtable → segA → bres → t3 → task4 → wire → prove → official → ecscore → g2 → hugeread → score 全部退出码 0；共约 1 小时 3 分（bres 44 分钟） |
| 正式主表 | 280 行（优先级 1 共 252）；按引擎 P1 95、XV 62、**EC 42**、ORD 35、WT 24、CTX 9、TLB 7、WK 5、XA 1；EC 行不在存档里的 0 条 |
| hugeread | 4 行，全在没开 HUGETLB_PAGE 的 arm 或是“未知”；有效实现上的候选 0 |
| G4 | anyverec g2 通过（记录全来自本版本、抽样 20 条源码都在本版本、输出里没有 df 树路径）；开始、结束 `/root/repos/linux` HEAD 都是 df、工作区干净；构建树已删，剩余 44G |
| **G3 计分** | `2667f50e8b81` 在旧八引擎表、task4、对照表、接线、official 里**两种口径都没命中**（“引擎没报，旧表、task4 都没有”） |

### 为什么没命中

修复 70cbc3cc78a9 说的是：fast GUP 改成通用的 RCU 版本以后，在**不用 IPI 广播 TLB 刷新**的架构上，fast GUP 看到有效的 PMD、正在处理 PTE 时，另一个 CPU 可能已经把这个 PMD 合并成大页；修复是在 `gup_pte_range` 拿到页以后**再检查一次 PMD 有没有变**。这是一个并发时序问题，跨架构的差别在于“TLB 刷新是否带 IPI”，不是某个页表辅助函数的返回值在各架构不一致，所以不在 EC 的检测范围内。选样时“函数体里调用了 EC 接口”只说明用得上同名接口，不说明缺陷的性质相同。

### 补充报告：证据调用点对照（修订 2，不算命中）

EC 42 行的 `file` 全部是 `arch/*` 头文件，计分按 `file`/`func` 比修复函数，所以修复在调用方时 EC 不可能命中（第 4 轮的 `pud_leaf` 修复正好在辅助函数本身）。按证据里的调用点补查，`evsupp.py` 找到 2 条：

| 行 | 报的偏离 | 调用点 | 和本缺陷的关系 |
|---|---|---|---|
| 212 arm64 `pfn_pmd` | `pfn_pmd()` 对 `pmd_savedwrite()` 的影响和多数架构不同 | `mm/khugepaged.c:997 collapse_huge_page` | 无关（savedwrite 语义，不是合并与 GUP 的竞争） |
| 227 ppc64le `pte_user` | `pte_user()` 的结果和多数架构不同 | `mm/gup.c:2348 gup_pte_range`（经 `pte_access_permitted`） | 无关（权限位语义，不是 PMD 变化检查） |

所以即便放宽到调用点，EC 对这个缺陷也没有有效线索。

## 五、对后续的意义

1. **EC 覆盖问题解决了**：任意父版本 30 分钟左右就能有 EC 存档，第 4 轮入口能直接用。
2. **按函数名评 EC 的召回不合适**：EC 的行在辅助函数定义上，评它应该用“修复是否改了体系结构辅助函数本身”的正样本，或者把调用点纳入计分口径（要先写判据，再在没看结果的样本上用）。这一轮的两个样本都是调用方修复，样本选得不对路。
3. **老内核编译**：2020 年前后的父版本都会撞上 kbuild 缺交叉前缀的问题，要在 kbuild 里（或外面包一层）按 mkvariants 的做法补上，才能评这些版本。
4. 本轮只有 1 个有效父版本、0 命中，不能当整体召回。

## 文件

- `ecany.py`、`run.sh`、`select.py`、`select.json`、`ev6.py`、`batch.sh`、`evsupp.py`
- `g0.json`、`repro_out.txt`（G0）；`g3.json`（冻结检查）
- `batch_560dabbdf68b.txt`、`out/560dabbdf68b/`（作废，含 failed.json）
- `batch_4eb5bbde3ccb.txt`、`out/4eb5bbde3ccb/`（score.json、ecscore.json、ec_status.json、evsupp.json、official/out/table.json、hugeread/ 等）
- `result.json`、`logs/`
- WSL：`/root/work/ec_cache/r10/p_560dabbdf68b`、`p_4eb5bbde3ccb`（新存档）；G0 留下的 `v10/any_9160cffd45ee`、`r10/any_9160cffd45ee`；`/root/work/kbuild/trees/560dabbdf68b_*`（失败保留，约 1.7G）
