# 第十五次规划第 4 轮：EC 接进父版本的正式出口（anyverec_20261130）

2026-11-30，Claude，写于实现之前。

用户：“第 1 轮和第 4 轮并做”。第十五次规划（`plan15_20261130/README.md`）第 4 轮：让父版本的 EC 覆盖状态在正式出口可见。

## 零、问题

- `anyver2` 对非 df 版本给 EC 接的是空结果（`ec_stub`），`anyver3` 沿用。原因是 `anyver._t3mod` 找的是 `/root/work/ec_cache/r10/<rev12>/<rev12>.json`，而 EC 父版本存档实际放在 `/root/work/ec_cache/r10/p_<rev12>/p_<rev12>.json` 和 `.../p_<rev12>/<rev12>/{laws,deviations}.json`。
- EC 是出缺陷最多的引擎之一，父版本上它为空，召回评测天然低估。EC 存档的 9 个父版本和 anyver3 跑过的 3 个没有交集。
- EC 结果要和那个版本的边界记录一起分派（`task3.dispatch` 用 EC 的接口全集），所以只改路径不够，必须在一个有 EC 存档的父版本上把整条链跑一遍才能验证。

## 一、做法（只读导入 anyver3，原代码不改）

`anyverec.py` 只读导入 `anyver3`（连带 anyver2、anyver），输出目录改为本轮的 `out/<rev12>/`，运行时替换 `_t3mod` 里 EC 的来源：

| 版本 | EC 来源 | 状态 |
|---|---|---|
| df | `r10/df/df.json`、`r10/df/df2908090cda/`（和原来相同） | 已跑有候选 / 已跑无候选 |
| 有存档的父版本 | `r10/p_<rev12>/p_<rev12>.json`，要求 `ok` 为真、`rev` 以 `<rev12>` 开头，`laws.json`、`deviations.json` 都在 | 有候选数 > 0 记“已跑有候选”，否则“已跑无候选” |
| 其余 | 和 anyver2 相同的空结果 | “缺输入”，写明原因（没有存档 / 存档身份不符） |

每个版本写 `out/<rev12>/ec_status.json`：状态、来源路径、存档里的 `rev`、候选数、规律数、偏离数、EC 引擎（`ecarm64_20261124/ec10.py`，SHA 取自它的 `code_sha256.txt`）。

其余步骤照 anyver3：构建 5 棵树（kbuild，失败时 `make -k` 续编）→ oldtable → segA → bres → t3 → task4 → wire → prove → official → EC 计分（本轮自己的）→ g2 → clean（构建树跑完就删）。

## 二、样本

- **端到端验证版本：v6.11 `4dd7724f02ab`**，是 x86 `pud_leaf` 修复 `144bb0aee33a`（`arch/x86/include/asm/pgtable.h` 的 `pud_leaf`）的父版本。EC 存档在这个版本上有 29 个候选，ecarm64 的召回复测里它是命中的。
- 它不在分析集里，所以不按分析集记分，只报告“正式主表里是否出现这一行”。
- 如果这个版本的 5 棵树里有一棵完全编不出编译清单，换下一个 EC 召回命中的父版本 `9160cffd45ee`（修复 `6f74c0ec2095`），最多换一次。

## 三、关口

- **G0 适配层夹具**（不构建）：df 得到和原来完全相同的两个路径；`4dd7724f02ab` 得到 `p_` 存档、状态“已跑有候选”、候选 29；`6617da8fb565` 得到“缺输入”（没有存档）；一个 `rev` 不符的伪造存档得到“缺输入”（身份不符）。全对才算过。
- **G1 端到端**：
  - 链路每一步退出码为 0；
  - t3 的 EC 接口数 > 0；
  - 正式主表里 EC 行数 ≥ 1，并且每一行 EC 的函数都能在存档候选的函数里找到；
  - 报告（不设门槛）：主表里有没有 x86 的 `pud_leaf` 那一行，以及它的优先级和行号。
- **G2 不串版本**：照 anyver2 的 g2。
- **G3 冻结**：开始和结束各一次，`check_frozen` 通过，`/root/repos/linux` 的 HEAD 仍是 df，工作区没有改动；构建树删掉，报告剩余空间。

## 四、往下走的条件

- **G0、G1、G2 都过**：提议以后任意版本的正式出口改用本轮的入口（父版本有 EC 存档就接上），等用户定。
- **否则**：报告原因。

## 五、产出

`anyverec.py`、`batch.sh`、`out/<rev12>/`（含 `ec_status.json`、`ecscore.json`）、`result.json`、`README.md`。
