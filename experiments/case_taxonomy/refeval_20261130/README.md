# 第十五次规划第 1 轮：参照求值的供给核对（refeval_20261130）

2026-11-30，Claude。用户：“第 1 轮和第 4 轮并做”。判据 `criteria.md`（def98800…，写于实现前）+ 修订 1（d40f35e5…，看过第一次结果后写）。

## 一句话结论

**按判据两种口径都过关，但能真正比到“运行时实现”的地方很少，而且一处差异都没有。** 我建议不做第 2 轮的全树试点，直接按规划转第 3 轮（hugetlb 读法），等用户定。

## 做了什么

在 EC 已经准备好的 21 种 df 头文件变体上（x86_64、i386、i386_pae、arm64、arm、arm_lpae、riscv64、riscv64_thp、rv32_abi、ppc 六种、mips 三种、s390、loongarch、hexagon），用各自编译 `mm/memory.c` 的真实命令，对 4 族 13 个接口：
1. 看实际用上的定义写在哪：`arch/` 下记“架构”，`include/` 下记“通用”（同源，不可比）；
2. 每个输入写一个小函数，`-O2` 编成 LLVM IR，看能不能化简成一个常数；
3. 和独立参照比（只作预览）：位扫描、hweight、校验和按写明的定义用 Python 算；除法用 `lib/math/test_div64.c` 的 12×12 期望表；`fls` 一路另用 `lib/tests/bitops_kunit.c` 的 `get_count_order` 期望表；
4. 在 df 5 个构建的边界记录里数公共用点。

## 结果

| 族 | 接口 | 用架构定义的配置 | 其中能折叠 | 严格口径（定义体里没有常量分派） | 公共用点 | 预览差异 |
|---|---|---:|---:|---|---:|---:|
| F1 位扫描 | `ffs` | 10 | 9 | 3（mips 三种） | 55 | 0 |
| | `fls` | 16 | 15 | 0 | 166 | 0 |
| | `__ffs` | 10 | 9 | 3（mips 三种） | 109 | 0 |
| | `__fls` | 10 | 9 | 0 | 40 | 0 |
| | `ffz` | 4 | 3 | 0 | 10 | 0 |
| | `fls64` | 4 | 4 | 0 | 40 | 0 |
| | `get_count_order` | 0 | — | — | 8 | 0 |
| F2 hweight | `hweight8/16/32/64` | 各 7 | 0 | 0 | 5～75 | 0 |
| F3 校验和 | `csum_fold` | 16 | 11 | 11（arm64、loongarch、mips32 两种、ppc 六种、s390） | 163 | 0 |
| | `csum_tcpudp_magic` | 12 | 4 | 4（ppc64 三种、s390） | 22 | 0 |
| F4 除法 | `do_div` | 2 | 0 | 0 | 0 | 0 |

- **G0 小夹具**：7/7。第一次跑时第 3b 项其实是空过（`get_count_order` 期望表一条没解析出来，`all()` 对空表恒真），改了解析并要求表非空后才真正通过。
- **G1 供给关口**（≥2 族、≥4 个可绑定接口、每族有公共用点）：
  - 原判据口径：**过**，F1、F3 两族，8 个接口；
  - 严格口径（修订 1）：**也过**，但刚好够线：`ffs`、`__ffs`（只在 mips 上）、`csum_fold`、`csum_tcpudp_magic`。
- **G2 冻结**：开始、结束都通过；重导的源码副本已删。WSL 剩余 46G（第 4 轮的构建正在占用）。

## 怎么理解

1. **大多数“架构自己的定义”在常量输入下走的是常量分支**。例如 x86 的 `ffs` 是 `__builtin_constant_p(x) ? __builtin_ffs(x) : variable_ffs(x)`，常量时用编译器内建，运行时用汇编；我们折叠出来的只是前者。riscv、x86 的位扫描全是这样。
2. **能算到运行时路径的只有两处**：
   - mips 的位扫描：`__fls` 里的 `__builtin_constant_p` 判的是“CPU 有没有 clz 指令”，不是输入；这些配置没有 clz，所以算出来的就是运行时的 C 实现。严格口径把 mips 的 `fls`、`__fls` 排除了，在这里偏保守；
   - 校验和：arm64、ppc、s390、loongarch、mips 的 `csum_fold` 和 ppc64、s390 的 `csum_tcpudp_magic` 是纯 C，算的就是真实实现。
3. **hweight、除法基本没有供给**：各架构的 `__arch_hweight` 是汇编或调库函数；`do_div` 只有 2 种配置用架构定义，32 位上走的是 `lib/math/div64.c` 里的函数，折叠不了。
4. **一处差异都没有**。而且预览已经覆盖了这些接口在 21 种配置上的整个输入集（位扫描的边界值、校验和的进位情形、除法的 144 组）。第 2 轮的“全树试点”对这几族来说，能新增的主要只是更多输入，找到问题的可能性很小。

## 修订 1 改了什么（看过第一次结果后写，理由见 `criteria_amendment1.md`）

1. **实现错误**：loongarch、ppc32s、ppc44x、ppc8xx 的编译命令后面用 `;` 串着 objtool，我没截断，第一次这四种配置一项结果都没有。修好后它们的 `csum_fold` 都能比了。
2. **补报严格口径**：绑定检查从“只看定义第一行”改成看完整定义体，记下有没有 `__builtin_constant_p` 和内联汇编。

第一次的结果留在 `out/run1/`。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`、`criteria_amendment1.md`、`criteria_amendment1_sha256.txt`；
- 代码：`refeval.py`（`g0 | supply | g2`）、`run.sh`（`src` 重导源码、`rmsrc` 删除），代码 SHA 在 `code_sha256.txt`（第一次的在 `out/run1/code_sha256_run1.txt`）；
- 结果：`out/supply.json`（逐配置逐接口的绑定、完整定义体特征、折叠数、预览差异，以及公共用点）、`out/summary.json`、`result.json`、`g2.json`、`logs/`。
