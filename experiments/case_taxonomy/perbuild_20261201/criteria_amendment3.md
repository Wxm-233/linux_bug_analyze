# 修订 3：两种只读输入都保留；证据不全的构建不投支持票（perbuild_20261201）

2026-12-01，Claude，**写于看过修订 2 的重跑结果之后**（G1 全过）。用户：“写修订 3”。

## 为什么改

修订 2 重跑（代码 4ee599db…，结果另存在 `run2/`）：

1. riscv 原来编不过的 17 格里 16 格变成“实证”，但结论**只来自空项**这一类输入；两种 present 输入（`PAGE_KERNEL`、`PAGE_KERNEL_RO`）在 riscv 上编出来不是常量（页保护位有运行时分支）。按原判据“至少一类输入读到常量就算实证、没有处理不当就投支持票”，riscv 给“对 present 项、空项都读出 0”投了支持票，说过头了。
2. arm64 换成 `PAGE_KERNEL_RO` 后这一类输入也不是常量，原来用 `PAGE_READONLY` 能读出的值丢了（8 格结论方向没变）。

## 改什么

1. **交换格式类的 PTE 域外输入**：`pres_k`（`PAGE_KERNEL`）、`pres_ro`（`PAGE_READONLY`，只在该架构定义了这个宏时编，用 `#if defined(PAGE_READONLY)`）、`pres_kro`（`PAGE_KERNEL_RO`）、`none`（空项），四种都编。PMD 不变。
2. **输入分类**：
   - 交换格式类接口：“present 项”（pres_k、pres_ro、pres_kro）、“空项”（none）两类；
   - present 类接口：“交换项”（swap）、“迁移项”（mig_r、mig_re、mig_w）、“device 项”（dp_r、dp_w、dexcl）、“uffd 标记”（marker）四类（PMD 只有迁移项、device 项）。
   - 某一类在这个构建上一个探针函数都没有（条件编译没编进来），这一类不算缺；有探针但全部不是常量，这一类算“没结果”。
3. **格子**：结论仍是 实证 / 未知 / 不适用。实证格多记一项“证据全不全”（每一类都有结果才算全）。
4. **计票**：**证据全**、且没有处理不当的架构才投支持票（`n_support`）；只要有处理不当（不论证据全不全）就记为反对，并计入硬约束的 `n_need`。证据不全又没发现处理不当的架构单列（`partial_archs`），不投票。
5. 整轮重跑，旧结果在 `run1/`（修订 1）、`run2/`（修订 2）。

## 关口

G0 另加夹具：只有空项有结果的格子记“证据不全”，不投支持票；证据不全但有处理不当，照样记反对；`#if defined(PAGE_READONLY)` 和 `PAGE_KERNEL_RO` 两种输入都在探针里。G1 各项不变。另外报告：riscv 那 17 格、arm64 那 8 格的结论，`n_support` 分布和 run1、run2 的对比。
