# 类型或位宽失配：i386 不开 PAE 扩到 allmodconfig（w386am_20261128）

2026-11-28，Claude，写于实现之前。用户：“i386 扩到 allmodconfig”。上一轮 `w386_20261128`（defconfig，2614 个公共单元）把 AMD MMCONFIG 接了回来，新簇只有 `ioremap` 一族；这一轮把同一套规则用到 allmodconfig 上。

## 零、要回答的问题

在 i386 不开 PAE 的 allmodconfig 上，用 w386 的同一套规则，能不能找出 defconfig 和以前各轮都没有的、跨架构的新截断线索；特别是**至少 2 个不同接口族**各有可信的新簇。

## 一、不变的东西

- 旧目录只读。只读导入 `w386`（再经它导入 `widthscan`、`widthchain`）的函数；九个引擎不动；`scan3.check_frozen()` 通过；HEAD 是 df。
- **窄构建**：wtrange2 留下的 i386 allmodconfig（`/root/work/wtrange2/i386_allmod`）。已核对：`X86_32=y`、`HIGHMEM4G=y`、不开 PAE、`AMD_NB=y`、`PNP=y`、`ACPI=y`；编译清单 25325 条，公共单元 24765 个，有 `.o.cmd`。**不新构建**。
- **规则**：边界、头文件指派、T-up、T-down、T-wb、返回形参别名、结论和聚簇，都同 w386 判据第二、三节。只改下面两处。

## 二、两处改动

1. **按名字认边界时更严格**（allmod 里 arch/x86 定义的函数更多，同名的静态函数会误认）：
   - 步骤 1 的名单只收 arch/x86 `.c` 里**有外部链接**（非 `static`）的函数；
   - “名字在名单里”这条，只在被调函数在本单元里**没有定义**时才用。
2. **宽侧加一档“类型推断”**。x86_64 没有 allmodconfig 构建，wide2 只编了 allmod 公共单元里的 2753 个。
   - **能实测的**（x86_64 wide2 编入了这一行）：照旧实测，记“宽侧实测”。
   - **不能实测的**：在 i386 的同一单元里，沿目标类型的 typedef 链推断它在 x86_64 上的宽度，记“宽侧推断”。T-wb 用写回字段的类型。
     - 链上遇到 `phys_addr_t`、`dma_addr_t`、`resource_size_t`、`size_t`、`ssize_t`、`ptrdiff_t`、`uintptr_t`、`intptr_t`、`__kernel_size_t`、`__kernel_ssize_t`、`__kernel_ptrdiff_t`：这些在 x86_64 上是 64 位 → 不窄化；
     - 链的终点是 `long`、`unsigned long` 或指针 → 64 位 → 不窄化；
     - 链经过 `arch/` 下定义的其他 typedef，并且终点不是上面两种 → 推断不了，记断点；
     - 其他情况（终点是 `int`、`u32` 一类定宽类型）→ x86_64 上同样窄化，按 widthscan 的规则记“诊断”。
   - 候选按“宽侧实测 / 宽侧推断”分开报告。

## 三、旧集合

widthscan 的旧集合（正式主表加对照表）、widthscan 的 arm 候选簇，再加 **w386 defconfig 的全部候选簇**（AMD、hpet、i915 GGTT 两处、`acpi_os_ioremap`）。不在旧集合里的候选簇是新簇。

## 四、关口

- **G0 自测**：
  - w386 的 20 个夹具仍然全部通过；
  - 新增 4 个类型推断夹具：目标是 `phys_addr_t`（i386 上 typedef 成 `u32`）→ 不窄化；目标是 `unsigned long` 的 typedef → 不窄化；目标是 `u32` 的 typedef → 窄化；目标是 `arch/x86/` 下定义成 `unsigned short` 的 typedef → 推断不了。
- **G1 空边界**：没有公共单元时，任务数为 0。
- **G2 回归**：w386 的 5 个候选簇在 allmod 上都应当仍是候选。至少 AMD 一簇必须在，否则先查原因、改正后重跑；其余几簇不在的，写明原因。
- **G3 供给**：报告各级分母：公共单元、解析失败、边界调用、真窄化（按方式分）、有意义消费点、宽侧实测和推断各多少、结论分布、候选簇、新簇（按实测和推断、按可达性分档）。不设门槛。新簇为 0 就停在这里。
- **G4 审查和扩大条件**：
  - 新簇按可达性分档，同一接口族先每族取一个，档内用种子 20261128 打乱，最多取 12 个；冻结、记 SHA；
  - 我先判并冻结，再请 Codex（gpt-6.1-sol max，新会话，附源码片段，请它不另读源码）盲审。**Codex 要在看不到仓库的目录里运行**（上一轮的教训）；
  - **至少 2 个不同的接口族各有 1 个两人都判“可能”的新簇**，或者 1 个后来经独立证据确认的根因，才申请扩大，例如把 i386 正式加进构建矩阵。否则按“供给报告”交付。
- **G5 冻结**：`check_frozen` 通过，HEAD 是 df。

## 五、产出

本目录下：
- 代码：`w386am.py`（WSL）、`run.sh`、`logs/`、`fixtures/`；
- 结果：
  - `out/archdefs.json`、`out/tasks.json.gz`、`out/clusters.json`；
  - `out/review_set.json`（冻结）、`out/regress.json`（G2）；
- 审查：`review/`；
- `result.json`、`README.md`。
