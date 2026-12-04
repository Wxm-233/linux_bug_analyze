# 修订 3：探针一种输入一个文件（anyverec3_20261202）

2026-12-02，Claude，写于入口已被采用、父版本评测之前。用户：“先拆探针再评测”。原判据 `criteria.md`、修订 1（deef2a70…）、修订 2（67aed15f…）不改，本修订补充。

## 为什么

修订 2 之后 6617da8fb565 G2 过了，但仍有 unavailable：riscv、arm 各 11 个，x86_64、arm64、powerpc 各 44 个（`logs/6617da8fb565_perbuild_diag_amend2.txt`）。原因是一个探针文件（一个接口 × 一种修饰）里放了这个接口的全部输入种类（交换项、迁移项、device 项、uffd 标记……），**只要其中一种输入用到的构造函数在老版本里不存在，整个文件就编不过**，这个接口在这个构建上的全部输入都记 unavailable。6617 和 5c7388bcd59d 都没有 `make_device_exclusive_entry`（开了 DEVICE_PRIVATE 的 x86_64、arm64、powerpc 上每个 pte 探针都用它），所以这三个构建上 pte 接口全部“未知”。5c7388 对应的修复改的正是 `pte_wrprotect`，不拆的话父版本评测在这三个构建上没有依据。

## 改什么

1. **拆文件**：运行时替换 perbuild 的 `run_build`。每个接口 × 修饰的探针源码（`probe_sources` 输出，含修订 2 补的 include）按输入种类拆成多个文件：每个文件 = 原文件的头部（include、pmd 的 `#ifdef`）+ 一种输入的那三行（`#if 条件` / `int probe__<种类>(…)` / `#endif`）+ 原文件的尾部。代码一个字不改，只是分文件。编译命令、编译选项、`read_ir`、`cell`、`votes`、`build_row` 都不改。
2. **合并**：同一接口 × 修饰的各个文件编出的 `.ll` 用原 `read_ir` 读，结果合并成原来的 `{种类: 值}`。**一个文件都没编出来才记 unavailable**（和原来一样）；只有部分种类没编出来时，缺的种类不出现在结果里（和条件为假时一样），并在 `encoding.json` 里另记 `failed_kinds`（构建 → 接口__修饰 → 没编出来的种类），在报告里列出。
3. **G0 加第 10 项**：10a 拆分可以原样拼回原文件、每个文件恰好一个探针、文件数等于探针数；10b 合并夹具：部分种类缺 → 只合并编出来的、缺的记入 failed；全部缺 → unavailable；10c `perbuild_mod` 装上了拆分版 `run_build`。

## 怎么验

- **G1**：df 回归 8 步全部重跑（修订 2 那次的输出移到 `out/df_regress_run3/`，G1 键另存为 `_run3`）。df 上原来 unavailable 为 0，每个文件都编得出来，拆分后的合并结果必须与原来逐字段相同——G1a～G1d 不变，任何差异都算不过。另报 df 上 `failed_kinds` 应为空。
- **G2**：6617 把修订 2 那次的 perbuild、pathall、final 输出和 G2 键另存为 `_run2`，然后 `FROM=perbuild bash batch.sh 6617da8fb565`（补建树、续跑、g2pre、删树、g2check）。G2a～G2e 定义不变。另报每个构建的 unavailable 数、`failed_kinds`、实证格数，和修订 2 那次对比。

代码改动后重记 `code_sha256.txt`（修订 2 的存为 `code_sha256_run3.txt`），G0 重跑。G1 或 G2 不过就停下报告，不改判据凑数。
