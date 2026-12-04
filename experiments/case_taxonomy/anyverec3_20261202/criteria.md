# 任意版本入口带上新字段（轻量版，anyverec3_20261202）

2026-12-02，Claude，写于实现之前、任何新运行之前。用户：“让任意版本入口带上新字段”，又定“先做轻量版”（不带截断扫描 WS，不为每个版本建调用图）。不调用大模型。

## 零、已知的事实（只读核对过）

- 任意版本正式入口 `anyverec2_20261201/batch.sh <rev12>` 只做到 `official`（三类 `check`、`evidence`，没有 `check3`、四列证据、`sites`/`properties`/`path`/`per_build`/`dir_scan`），最后删构建树。
- df 正式主表 `pathall_20261202/out/table.json`（301 行）的链：official_20261128 → cls2（两类，`check3` 存原三类）→ evid4（四列证据）→ pathchk/mark（人工核对后把 116、117 的“路径保护”标成“有”）→ wsmain（接 WS 78 行）→ outfix（C1/C2/C3 改正和结构化字段）→ perbuild（5 个主构建探针）→ pathall（pathchk 规则扩到 P1/XV）。
- 这几步里写死 df 的地方：
  - cls2：表的部分只是改类名；它另外读的复核台账、簇、分析集评分、任务单都是 df 的人工复核产物。
  - evid4：读 cls2 的任务单（`定位.consumers`、`差分对照`、`前置状态.guards`）、p1xvprove 的 `proved.json`、widthchain 的 `chains.json`。我核对过：它用到的这几节任务单内容**都不用调用图**——消费点来自行的边界证据（EC 来自 5 个构建的边界记录），差分对照来自证据里的绑定、EC 存档的偏离、ORD 的页缓存上限组合、CTX 的架构，前置状态守卫来自证据。用调用图的是“触发配置、到达路径、运行时开关、观测点、前置状态入口、平台需求”，evid4 和后面各步都不读。
  - widthchain：读 `/root/work/task4` 的编译数据库和行图、df 的 official 表，解析用构建树里的源码。
  - outfix：`SRC=/root/repos/linux`，接口提升逐层追用 `git grep`；`outcome_of` 按行号把 116、117 写成“已证明满足”；C3 只改第 212 行（XA 行号为 0）。6617 的 official 表也有一行同样的 XA 行号为 0（第 261 行 `pmdp_huge_get_and_clear_full`）。
  - perbuild：`TREES` 写死 df 的 5 棵主构建树。
  - pathchk/pathall：`ROOT` 是 `/root/repos/linux`，找调用方用 `git grep`；pathall 的 G1 写死 df 的行号。

## 一、做什么（新目录，旧目录只读）

程序 `anyverec3.py`（WSL）只读导入 anyverec2（以及它带进来的 anyverec、anyver3/2/1）和上面各步的模块，只在运行时替换路径、版本常量，**各步的判断规则不改**。输出到 `anyverec3_20261202/out/<rev12>/`。新入口 `batch.sh <rev12>`：anyverec2 原有各步（caches…g2）→ 下面的新步骤 → 全过才删构建树（任一步失败就停，树保留）。

新步骤（每步一个子目录，可以从任一步续跑）：

1. **cls2**：official 表逐行改两类、`check3` 存原三类（调用 cls2 的 `row2`）；任务列表同样改。df 的复核台账、簇、分析集评分不做（别的版本没有）。
2. **cards（轻量任务单）**：只生成 evid4 和后面各步要用的四节——`定位`、`资源与性质`、`前置状态`、`差分对照`，算法照抄 taskcard（含 taskcard3 的 `fix_row`、`Recs`，taskcard2 的 CTX 差分对照）。EC 消费点用本版本 5 个构建的边界记录；EC 偏离用本版本的 EC 存档；ORD 用 orddom 对本版本源码算的页缓存上限组合。不生成用调用图的各节。
3. **wchain**：widthchain 的逐行截断使用链，编译数据库和行图换成本版本的（`/root/work/anyver/<rev12>/`），判断函数不改。
4. **evid4**：调用 evid4 的 `build`，输入换成本版本的 cls2 表、轻量任务单、p1xvprove `proved.json`、wchain 结果。
5. **outfix**：调用 outfix 的 `build`。源码根换成本版本源码（riscv 构建树的 `src`）；逐层追的定义查找把 `git grep` 换成对同一组目录的 `grep -rn`（模式、过滤不变）；`outcome_of` 去掉按行号的 116、117（路径结论由第 7 步给）；C3 推广为“XA 行行号为 0 时，在函数体里找 `VM_BUG_ON(… _present(`”。
6. **perbuild**：探针放到 `/root/work/perbuild_any/<rev12>/`，对本版本 5 棵主构建树编 IR；`cell`、`votes`、`build_row` 不改。
7. **pathall**：pathchk 规则不改、层数 3；`ROOT` 换成本版本源码；找调用方的 `git grep -n -w` 换成同样输出格式的 `grep -rn -w --include=*.c --include=*.h`；P1/XV 取任务和结论映射用 pathall 的。**“路径保护”列不改**（df 上 116、117 的“有”是人工核对后标的，别的版本没有人工核对）。
8. **final**：写 `out/<rev12>/table.json`、`cards/`、`table.md`、优先清单（未找到保护且 `n_need` > 0）。

**df 回归模式**：`anyverec3.py df <步骤>` 从 df 的 `official_20261128/out/table.json` 出发，边界记录、编译数据库用主链当时的 `/root/work/task4`，源码用 df 的 riscv 主构建树 `src`，构建树用 df 的 5 棵主构建树；输出到 `out/df_regress/`。这样输入和主链相同，差异只能来自上面这几步的版本参数化。

## 二、G0：夹具（不读真实主表）

1. 调用方查找替换：临时目录建一个小 git 仓库，若干 `.c`/`.h` 文件（含 `.txt` 干扰），同一名字用替换后的 `grep` 和原来的 `git grep -n -w -- *.c *.h` 得到相同的命中列表（路径、行号、文本，顺序也相同：按路径字节序、再按行号）。
2. 定义查找替换：在 df 上任取 10 个接口名、2 个构建，`grep` 版本（对 df riscv 构建树 `src`）和原 `git_resolver`（对 `/root/repos/linux`）结果相同。
3. `outcome_of` 不再看行号：行号 116、内容普通 → 未知；含“可达（”且不含“不可达” → 可能不满足。
4. C3 推广：XA 行行号为 0、函数体里有 `VM_BUG_ON(… pud_present(` → 改成那一行；非 XA 行或找不到 → 不改。
5. 轻量任务单：P1、XV、EC、ORD、CTX、TLB 各一个假行，四节的形状和取值来源对（P1 的 `前置状态.guards` 来自证据、EC 的 `差分对照.deviant` 来自签名里的构建、CTX 的 `deviant` 是报告的架构）。
6. 版本参数：假版本 X 的探针目录、构建树、`ROOT` 都是 X 的；df 回归模式用 `/root/work/task4` 和 df 主构建树。
7. 入口顺序：`batch.sh` 里新步骤都在 `clean` 之前，任一步失败不 `clean`。

## 三、G1：df 回归（和正式主表比，去掉 WS 78 行）

在 df 回归模式下跑完 8 步，与 `pathall_20261202/out/table.json` 的 223 行非 WS 行逐行逐字段比：

- **G1a 行**：223 行，`no`、`row_key` 顺序相同。
- **G1b 字段**：除下面**事先声明的差异**外，每行每个字段完全相同。事先声明的差异只有一类：
  - D1：pathchk/mark 人工标过的行（116、117）的 `路径保护`，以及由它派生的 `path.evidence_level`（outfix 从 `路径保护.状态` 取）。
- **G1c 任务单**：223 行轻量任务单的四节，与 `pathall_20261202/out/cards/` 对应四节完全相同。
- **G1d 环境**：`/root/repos/linux` HEAD df、前后干净；df 构建树的 `.config`、`vmlinux` 前后 SHA 不变。

出现 D1 以外的任何差异，G1 不过：停下报告差异和原因，不改判据凑数。

## 四、G2：6617da8fb565 从头跑

1. **G2a 跑通**：anyverec2 原有 11 步和新 8 步都退出 0，之后才删构建树；删完 5 棵树都不在。
2. **G2b official 部分回归**：official 表与 `anyverec2_20261201/out/6617da8fb565/official/out/table.json` 行数、按引擎行数、键集合相同（同 anyverec2 的 G1b）。
3. **G2c 字段齐全**：每行有 `check`（两类之一）、`check3`、四列证据（状态 ∈ 有/部分/缺，内容非空）、`sites`、`properties`、`path`（`outcome` ∈ 已证明满足/未找到保护/可能不满足/未知/不适用）、`dir_scan`；每个 P1/XV 行有 5 格 `per_build`（verdict ∈ 实证/未知/不适用，带 why）和 `path.check`。
4. **G2d 没有整步空转**：5 个构建每个至少有一格“实证”（探针真编过）；pathchk 停在“找不到函数”的 P1/XV 行不超过 10%；有证据的行 `定位.consumers` 非空。
5. **G2e 环境**：HEAD df、前后干净；报告剩余空间。

**另外报告（不作关口）**：各字段的分布、路径结论 × `n_need` 交叉、优先清单；和 df 同一接口的逐构建处理对比；C3 推广是否改了第 261 行。

## 五、顺序和停止

写判据并记 SHA → 实现 → 记 `code_sha256.txt` → G0 → df 回归（G1）→ 6617 从头跑（G2）。G0 不过就改代码（改了写修订）；G1 或 G2 任一不过就停下报告，不改判据凑数。

## 六、结论怎么说

全过：`anyverec3_20261202/batch.sh` 作为新的任意版本正式入口，输出和 df 正式主表的字段一致（WS、调用图各节除外）。不过：报告卡在哪里。
