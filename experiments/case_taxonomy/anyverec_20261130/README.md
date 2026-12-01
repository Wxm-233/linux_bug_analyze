# 第十五次规划第 4 轮：EC 接进父版本的正式出口（anyverec_20261130）

2026-11-30，Claude。用户：“第 1 轮和第 4 轮并做”。中途用户要求“保存停点”“停下来吧”，之后“继续吧”。判据 `criteria.md`（3236cfb5…，写于实现前）+ 修订 1（`criteria_amendment1.md`，ccc5462f…，task4 失败后、看到任何主表之前写）。

## 一句话结论

**G0～G3 全过。** 在 v6.11（x86 `pud_leaf` 修复前的版本）上从编译跑到正式出口，EC 的父版本存档接上了：正式主表 306 行里 29 行是 EC，每一行都能在存档候选里找到；**x86 `pud_leaf` 那一行出现了**（第 280 行，优先级 1，分在“资源检查缺失”，情形是“架构判别不完整”）。按判据，我提议以后任意版本的正式出口都用本轮的入口，等用户定。

## 问题是什么

`anyver2`/`anyver3` 在非 df 版本上给 EC 接的是空结果。原因是 `anyver._t3mod` 去 `ec_cache/r10/<rev12>/` 找存档，而父版本存档实际在 `ec_cache/r10/p_<rev12>/`。EC 是出缺陷最多的引擎之一，父版本上它为空，用父版本做召回评测就会低估。

## 做了什么

`anyverec.py` 只读导入 anyver3，运行时换掉 EC 的来源（`ec_source`），并给每个版本写 `ec_status.json`：状态分“已跑有候选 / 已跑无候选 / 缺输入”三种，记下来源、存档 rev、候选数、规律数、偏离数和 EC 引擎 SHA。其余步骤和 anyver3 完全相同。

## 结果

| 关口 | 结果 |
|---|---|
| G0 适配层夹具（4 项） | 4/4：df 路径不变；v6.11 用 `p_` 存档、29 个候选；6617 没有存档 → 缺输入；rev 不符的伪造存档 → 缺输入 |
| G1 端到端 | 5 个构建 rc=0（riscv 177 秒、x86_64 245、arm64 312、arm 227、powerpc 205）；oldtable、segA、bres、t3 退出 0；task4 第一次退出 1（见下），按修订 1 补缓存后 task4、wire、prove、official、ecscore、g2 全部退出 0。t3：EC 接口 2035，存档规律 1798 条全部满足，候选 29 个全保留。正式主表 306 行（去重前 315），**EC 29 行，全部能在存档候选里找到** |
| 报告：x86 `pud_leaf` | **在**：第 280 行，优先级 1，`arch/x86/include/asm/pgtable.h:1078`，签名 `EC|PT|pud_leaf|true→false|…|构建 x86_64`，检查类“资源检查缺失”，情形“架构判别不完整（判断函数漏认一种合法状态）” |
| G2 不串版本 | 过：边界记录全部来自 v6.11；抽 20 处都在 v6.11 源码里；输出里没有 df 树的路径 |
| G3 冻结 | 前后 6 次检查全过；`/root/repos/linux` HEAD 仍是 df，工作区没有改动；构建树已删，WSL 剩 48G |

正式主表 306 行按检查类：资源检查缺失 247、资源更新缺失 34、资源格式不匹配 25。EC 的 29 行全是优先级 1、判定“候选”：资源更新缺失 25、资源格式不匹配 2、资源检查缺失 2。按架构：x86 8、loongarch 6、arm64 4、riscv 4、mips 3、hexagon 2、powerpc 2。

旧的 anyver3 在这个版本上给 EC 接的是空结果，EC 必然是 0 行（这一点由代码决定，没有另跑）；现在是 29 行，其中有那个真缺陷。

## 过程中出的两个问题（修订 1）

1. **task4 缺缓存**。task4 的四个查找类引擎（TLB、CTX3、WK、XA2）读的是单版本缓存 `/root/work/commitmode_cache/<引擎>/<rev>.json`。之前跑过的 5 个版本恰好都有这四份，v6.11 一份都没有。这是“任意版本”链路原有的缺口，不是本轮引起的。用各引擎自己的单版本入口补上：TLB 7 个候选（20 秒）、CTX3 12 个（65 秒）、WK 6 个（83 秒）、XA2 1 个（5 秒），四份 `ok` 都为真。这些入口只读一个版本的源码，不编译，也不比较前后提交。
2. **我的脚本失误**：`resume.sh` 失败后照样做了 clean，删掉了构建树。后面的步骤只用 riscv 树的源码（编译清单、行号表在 segA 已经存下来），所以按 kbuild 自己的做法从 `pristine/4dd7724f02ab` 硬链接重建了源码，没有重编。`resume2.sh` 改成只在全部成功后才 clean。

**以后的“任意版本”链要先补这四份缓存再跑 task4**，否则新版本会在 task4 断掉。

## 还要注意的

- `pud_leaf` 这一行的证据样本是 5 个 riscv 构建里的公共用点（`perf_get_pgtable_size`、`follow_pud_mask`、`walk_pud_range` 等）。偏离发生在 x86_64 构建上，用点是公共代码，在哪个构建里取样都一样。读这行时要知道这一点。
- v6.11 不在分析集里，这一行只说明“修复前的版本上，正式出口报出了这个缺陷”，不按分析集计分。
- 时间：oldtable 1 秒（复用）、segA 525 秒、bres 2807 秒、t3 142 秒、task4 202 秒、wire 355 秒，其余各几秒；加上编译约 20 分钟。中途停过一次。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`、`criteria_amendment1.md`、`criteria_amendment1_sha256.txt`
- 代码：`anyverec.py`（a3b27a4e…）、`batch.sh`（8f177bf4…）、`resume.sh`（904419f2…）、`resume2.sh`（65dd9043…），SHA 在 `code_sha256.txt`
- 结果：`result.json`、`g3.json`、`out/4dd7724f02ab/`（`ec_status.json`、`ecscore.json`、`g2.json`、`clean.json`、`official/out/table.{json,md,csv}`、`times.json`）、`logs/`、三次运行的输出 `batch_/resume_/resume2_4dd7724f02ab.txt`
