# 改进第 4 项第 1 轮：架构钩子的“效果”多数表决（majeff_20261129）

2026-11-29，Claude。用户：“标上并转第 4 项”。判据 `criteria.md`（b7251450…，写于实现之前，没有修订）。

统计行：模型调用 0；Codex 调用 0（没有判“可能”的）；构建 0；新确认缺陷 0；新疑点 0。

## 结论

| 关口 | 结果 |
|---|---|
| G0 小夹具 | **12/12** |
| G1 开发集召回 | **0/2**：TA riscv `arch_uprobe_copy_ixol`、TB riscv `ftrace_init_nop` 都没报出 |
| G2 精度（df 抽 40/940） | 可能 0、说不清 1、不可能 39 |
| G3 参照（WK 的 arm `free_initmem`） | 没报出 |
| G4 冻结 | 开始、结束都通过；父版本导出目录跑完已删 |

**按判据第四节：不接进正式出口。建议第 4 项到此为止。**

**一句话**：架构钩子的“效果”在文本上看不出来。各架构往往把缓存和 TLB 维护藏在自己命名的 helper 里，或者经函数指针、IPI 回调调用，名字规则既认不全，也凑不成多数。“调用了哪个公共函数”的差异，几乎都是各架构的代码组织不同，不是缺陷。

## 做了什么

- 在 df 全部架构的源码上（58602 个文件、72 万个函数），找出至少 3 个架构都有实现的同名函数，共 1316 个钩子；
- 对每个实现，按名字认出它的效果：icache 维护、dcache 维护、TLB 刷新、屏障、写形参字段、写全局变量、调用公共层函数；同一架构里的 helper 往里展开 2 层；每个效果再分“必经”和“条件”；
- 多数（≥ 60%）实现都有、少数实现没有的，就是候选；icache 和 dcache 维护在 x86、s390、um 上豁免；写字段这类效果，还要公共层在调用后确实读了这个字段。

## G1：为什么两个目标都没中

- **TB `ftrace_init_nop`**：6 个实现里一个也没认出 icache 维护。各架构的维护都在 `ftrace_modify_code`、`patch_insn_write`、`s390_kernel_write` 这类打补丁函数的深处，名字规则看不到，所以根本形不成“多数有 icache 维护”。
- **TA `arch_uprobe_copy_ixol`**：
  - 7 个实现（arm、arm64、loongarch、mips、riscv、sparc、通用默认）里，在函数体里直接认出 icache 维护的只有 4 个：arm64、loongarch、mips，以及 df 上已经修好的 riscv；
  - arm 和 sparc 的 icache 维护在本架构的 helper 里，要往里展开才能看到；通用默认实现本来就只刷 dcache；
  - 在父版本上没有形成 60% 的多数，所以没报。父版本里具体差在哪个实现，我没有逐个追。

## G2：40 条为什么几乎全错

| 原因 | 例子 |
|---|---|
| “调用公共层函数”的差异是代码组织不同（大多数） | s390 和 sh 自己展开写了 `sigsp` 的逻辑；arm64 用 `clear_ti_thread_flag` 代替 `clear_tsk_thread_flag`；powerpc 在平台回调里才调 `idle_task_exit` |
| 功能不支持 | loongarch 不支持页表检查；m68k 不支持审计系统调用 |
| TLB 和缓存维护经函数指针，或用了别的名字 | `on_each_cpu(ipi_flush_tlb_kernel_range)`；arm 的 `__cpuc_*` |
| 通用默认实现本来就是空的 | `flush_icache_pages`、`efi_poweroff_required` |

唯一“说不清”的一条：nios2 的 `die()` 不调用 `oops_exit`，oops 时少一次 kmsg_dump。不在我们的 5 个架构里，影响小。

## 和以前几次的关系

`outparam`、`wbpath`、`callbelief` 加上这一轮，四次从不同角度做“同一钩子各架构的差异”，结论一致：
- 文本或 5 个构建上能看到的差异，绝大多数来自代码组织、功能开关和空桩，不来自架构语义；
- 真正的跨架构语义差异，比如 riscv 少了 fence.i，藏在架构私有的实现细节里。要比较，得先有每个实现的语义摘要，例如“这个函数执行后，指令缓存是否与数据一致”。这需要逐个架构建模，或者动态验证，已经超出纯文本静态分析。

## 文件

- `majeff.py`（只读导入 recvreq、recvchk、pathchk）、`fixtures.py`、`run_parents.sh`；
- `out/df/`、`out/121f34341d39/`、`out/46cad6cd9b10/`、`out/recall.json`；
- `sample.json`、`review/claude_verdicts.json`、`g0.json`、`g4.json`、`result.json`。
