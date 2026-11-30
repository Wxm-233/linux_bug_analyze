# 改进第 5 项第 1 轮：截断扫描的小修补（wfix_20261129）

2026-11-29 开始、11-30 完成，Claude。判据 `criteria.md`（SHA 6213b844…），写于实现之前，之后没有修订。

## 一句话结论

三条小修补都接上了，7 种构建上的变化都对，8 处真缺陷都还在：
- **转成 bool**：899 条“断点 / 诊断 / 候选”改判为反证，抽 10 条核对，全对；
- **跨函数值域**：只翻转 5 条，全部核对，全对；
- w32 的 9 个新簇里，转 bool 的 4 个没了，剩 5 个。

关口 G0、G1、G2、G3、G5 全过。按判据，提议以后的截断扫描改用本轮的入口 `wfix.py`，等用户定。

## 做了什么

照 wscan 的办法，在 wscan 已经替换过的 `widthscan.side_of`、`wb_summary` 外面再包一层。wscan、w32 的代码只读导入，没有改。

| 规则 | 内容 |
|---|---|
| 1 转成 bool | 截断的目标类型是 `_Bool` 或 `bool` 时记反证。C 里转成 `_Bool` 只看是否非零，不会丢真假。返回值、实参、写回三个方向都适用 |
| 2 跨函数值域 | 截断经原有判断后仍是候选，并且被截断的值就是本函数的形参时，在同一编译单元里找本函数的全部调用处。每处传进来的实参都能证明放得下，才记反证。只看一层 |
| 3 函数指针保守 | 函数不是 `static`（可能被别的单元调用），或在本单元里被取过地址（可能经函数指针调用），就看不全调用方，不证 |

一个例子（规则 2，i386）：

```c
static int ggtt_probe_common(struct i915_ggtt *ggtt, u64 size)
{
	...
	ggtt->gsm = ioremap(phys_addr, size);   /* u64 → unsigned long，32 位上截断 */
```

原来只看到 `size` 是 64 位，判“候选”。现在去看这个 static 函数的两个调用方：传进来的 `size` 都来自返回 `unsigned int` 的 `gen6/gen8_get_total_gtt_size()`，32 位放得下，判反证。

## 结果

### G1：7 种构建逐条对照

| 构建 | 任务数 | 变化 | 规则 1 / 规则 2 | 原结论（断点 / 诊断 / 候选）→ 反证 | 候选簇 旧 → 新 |
|---|---|---|---|---|---|
| arm | 635 | 13 | 13 / 0 | 12 / 1 / 0 | 9 → 9 |
| i386 | 10391 | 18 | 16 / 2 | 9 / 7 / 2 | 5 → 3 |
| i386am | 144569 | 394 | 391 / 3 | 377 / 14 / 3 | 45 → 43 |
| arm32 | 1024 | 350 | 350 / 0 | 321 / 27 / 2 | 4 → 2 |
| mips32 | 718 | 78 | 78 / 0 | 69 / 7 / 2 | 6 → 4 |
| ppc32 | 628 | 34 | 34 / 0 | 29 / 3 / 2 | 7 → 5 |
| rv32 | 9818 | 17 | 17 / 0 | 8 / 5 / 4 | 5 → 1 |

- 每种构建的任务集合都和原轮次完全相同；
- 变化只有“→ 反证”，而且理由都是两条新规则之一。没有需要单独解释的变化。

### G2：变化都对

- **规则 2**：一共 5 条，全部核对，5/5 对。
  - 4 条是上面的 `ggtt_probe_common`（i386、i386am 各 2 处）；
  - 1 条是 `drivers/soc/fsl/dpaa2-console.c` 的 `dpaa2_generic_console_open`：两个调用方都传 16MB 常量。
- **规则 1**：一共 899 条，用种子 20261129 抽 10 条，10/10 对。
  - 都是整数转成 `bool`。例如 `local_irq_disable` 宏里的 `bool was_disabled = raw_irqs_disabled();`、`trace_*_enabled()` 返回的 `__builtin_expect`、`kprobe_page_fault` 返回的 `int`。
- 逐条判断见 `review/claude_review.json`，源码上下文见 `review/context.txt`。

### G3：回归

8 处真缺陷的位置都仍是候选：arm 1 处（crash 收缩），i386 1 处（AMD MMCONFIG），i386am 6 处（AMD MMCONFIG、ACPI、APEI 三处、xhci-dbc）。

### G4：簇

- 消失的簇都是“转成 bool”，或者是 ggtt 那一个：
  - `pte_dirty` → `bool`：`smaps_pte_entry`、`can_change_shared_pte_writable`、`set_tlb_ubc_flush_pending`；
  - `__builtin_expect` → `bool`：`is_timers_nohz_active`、`sched_asym_cpucap_active`；
  - `test_and_set_bit_lock`；
  - i915 `ggtt_probe_common` 的 `ioremap`、`ioremap_wc`。
- **w32 的 9 个新簇剩 5 个**。去掉的是 4、5、6、9 号，正是 w32 README 里说的 4 个“转成 bool”误报。剩下的是 raid5、offb 两处、of/address 两处，上一轮两人都没判“可能”。
- 没有新增的簇。

### 规则 3：因此没证的有多少

扫描时，计数器在多进程的子进程里累加，主进程写出的 `wfix_stats.json` 是空的，这是实现上的疏漏。所以事后按源码文本补了统计（`rule3_stats.py` → `out/rule3_stats.json`），对象是 7 种构建里剩下的 86 条候选：

| 归类 | 条数 |
|---|---|
| 被截断的值不是形参（是算式、字段、返回值等），规则 2 不适用 | 77 |
| 是形参，但函数不是 static（规则 3） | 3 |
| 是形参，static，但被取了地址（规则 3） | 1 |
| 是形参，static，没被取地址，但调用方没证出来 | 5 |

这是文本近似，不是扫描时的精确计数。

### G5：冻结

- 11-30 补跑之前核对过：`/root/repos/linux` 的 HEAD 是 df，工作区干净，`wfix.py`、`run.sh` 的哈希和 `frozen_sha256.txt` 一致；
- 结束时 `check_frozen` 通过，HEAD 仍是 df，工作区没有改动，代码哈希没变。

## 怎么理解

1. **转成 bool 是这条线上最大的一类误报**：7 种构建合计 899 条，接上之后就清掉了。
2. **跨函数值域的收益很小**：只翻 5 条。剩下的候选里，77/86 被截断的值不是一个干净的形参，而是 `base + offset` 这样的算式、结构体字段、别的函数的返回值。要再往下压，需要区间运算和字段值域，不是再加一层调用方就能解决的。
3. **函数指针的保守处理影响很小**：只有 4 条因此没证。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`；代码冻结在 `frozen_sha256.txt`（`wfix.py`、`run.sh`）；
- 代码：`wfix.py`（`selftest | scan <模式> | compare`）、`run.sh`、`batch.sh`（11-29，被用户叫停）、`batch2.sh`（11-30 补跑 5 种）；
- 收尾脚本：`review_pick.py`（G2 抽样）、`rule3_stats.py`（规则 3 事后统计）、`finish.py`（G2–G5 写进 `result.json`）；
- 结果：`out/<模式>/`（tasks、clusters、changes）、`out/compare.json`、`out/rule3_stats.json`、`review/`、`result.json`；
- 耗时：arm 502 秒、i386 861 秒（11-29）；arm32 1428 秒、mips32 416 秒、ppc32 383 秒、rv32 661 秒、i386am 4841 秒（11-30，i386am 和其余并行）。
