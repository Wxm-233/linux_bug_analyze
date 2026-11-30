# 类型或位宽失配：加一个 i386 不开 PAE 的构建（w386_20261128）

2026-11-28，Claude。用户：“C：加 i386 构建”。判据 `criteria.md`（88b930e0…，写于实现前）；修订 1 `criteria_amendment1.md`（ed878731…，**看过结果后写**：AMD 一簇算回归、不算新簇，见下）。

统计行：模型调用 0；Codex 调用 3 次，**没有一次有效的独立盲审**（见 `review/codex_runs.md`，额度 69%）；构建 0（复用 wtrange 的 i386 defconfig）；新确认缺陷 0；新疑点 1（ACPI，见“新疑点”，未登记）。

## 结论：覆盖恢复，AMD MMCONFIG 接回来了；新簇只有 `ioremap` 一个接口族，不扩大

1. **回归通过**：正式流程第一次自动报出 AMD MMCONFIG（B-2026-11-20-2）。在 `drivers/pnp/quirks.c:301` 上，`amd_get_mmconfig_range` 被判为 T-wb 候选：
   - 写回摘要求出 `arch/x86/kernel/amd_nb.c:166` 把最多 48 位的 `base` 写进 32 位的 `res->start`；
   - 通过新加的**返回形参别名**，接到 `mmconfig->start` 的三处比较（第 307、308、314 行）；
   - x86_64 上同名字段是 64 位，不窄化。

   widthscan（arm 扫描）断在“调用方通过返回的指针读字段”这一步，这一轮补上了。
2. **新簇 4 个**（字面 5 个，去掉回归簇），全部属于 `ioremap` 一族，可达性都只有“类型上界”一档：

   | # | 位置 | 截断的是什么 | 我的判断 |
   |---|---|---|---|
   | 1 | `drivers/char/hpet.c:930` `hpet_resources` | ACPI 64 位地址描述符的 `minimum`、`address_length` 传给 `ioremap` | 说不清：代码不检查，但 x86 的 HPET 固定在 0xFED00000 一带，没见过描述到 4G 以上的固件 |
   | 2 | `drivers/gpu/drm/i915/gt/intel_ggtt.c:1214` | `ioremap_wc` 的 `size`（u64 → unsigned long） | 不可能：GGTT 页表最大几 MB |
   | 4 | `include/acpi/acpi_io.h:13` `acpi_os_ioremap` | `acpi_physical_address`（i386 上是 u64）→ 32 位物理地址 | **可能（弱，依赖平台）**，见下 |
   | 5 | `intel_ggtt.c:1216` | 同 2，`ioremap` | 不可能 |

   第 3 条是 AMD（正对照），我判“可能”。
3. **G4 不扩大**：扩大条件要求至少 2 个不同接口族各有 1 个两人都判“可能”的新簇；这里只有一个接口族，不论 Codex 怎么判都达不到。

## 新疑点（未登记，只有读代码的判断）：ACPI 读写内存寄存器时不检查 4G 以上的地址

- `drivers/acpi/osl.c` 的 `acpi_os_map_iomem()` 先检查 `phys > ULONG_MAX`，打印 “Cannot map memory that high” 后返回 NULL（第 337 行）；
- 同一文件的 `acpi_os_read_memory()`、`acpi_os_write_memory()`（第 745～795 行）在查不到已有映射时，**不检查**就把 64 位的 `phys_addr` 交给 `acpi_os_ioremap()`，在不开 PAE 的 i386 上被截成 32 位；
- 调用者是 ACPICA 读写 GAS 寄存器（`hwregs.c`、`hwgpe.c`，以及 CPPC、APEI）：寄存器在 SystemMemory 空间并且地址在 4G 以上时，会映射截断后的低地址并读写那里；如果低地址落在 RAM 上，x86 的 `ioremap` 会拒绝，返回 `AE_BAD_ADDRESS`。
- 和 AMD MMCONFIG 是同一类：不开 PAE 的 32 位内核跑在把 MMIO 放到 4G 以上的机器上。**影响面同样很窄**；没有做上游检索，没有动态验证。是否追下去、是否登记，等用户定。

## 关口

| 关口 | 结果 |
|---|---|
| G0 自测 | widthscan 的 12 + 6 个夹具全过；新增 2 个返回别名夹具（窄化字段 → 候选；同宽字段 → 无窄化）2/2 |
| G1 空边界 | 0 个任务 |
| G2 AMD 回归 | **接回**（`out/amd.json`） |
| G3 供给 | 见下 |
| G4 审查 | 审查集 5 条（SHA 9d0580a9…），我先判并冻结（`review/claude_verdicts.json`，a10b8844…）；Codex 无有效盲审；不扩大 |
| G5 冻结 | `check_frozen` 通过，HEAD 是 df |

## G3：各级分母

| 环节 | 数量 |
|---|---|
| i386 编译单元 | 2979；公共单元 2614，arch/x86 单元 282；解析失败 0 |
| 步骤 1：arch/x86 `.c` 里定义的函数 | 5069 个，有写回摘要的 70 个 |
| 公共单元里的边界调用 | 47272 处 |
| 真窄化 | T-down 10287、T-up 59、T-wb 45 |
| 有有意义消费点的 | 150 |
| 窄侧仍可能是候选、到 x86_64 对照的 | 36；x86_64 上不窄化 7 |
| 结论 | 反证 9867、断点 493、诊断 25、候选 6 |
| 簇 | 9603；候选簇 5；新簇 5（去掉回归 4），全部是“类型上界待证”一档 |

- **反证**主要来自常量求值和值域（例如 `int` → `u8` 的寄存器偏移、布尔值）；
- **断点**主要是“没有有意义的消费点”（374 + 传给别处 67 等）；
- **诊断 25 个**（i386 和 x86_64 都窄化）看过，全部是通用写法：`pte_write()` 一类返回 `int` 存进 `bool`、PCI 配置空间偏移存进 `u8`、`fls64` 的拆分等，没有跨架构问题；`timekeeping_debug.c:52` 的 `fls(t->tv_sec)` 是两边都截断的通用写法。

## 局限

- **只看公共单元**：`arch/x86/` 里面的使用者不在范围内。例如 AMD 缺陷的另一个使用者 `arch/x86/pci/amd_bus.c` 的 `early_root_info_init()` 就没报出来；
- **只用 defconfig**：allmodconfig（25325 个单元）没用；
- **可达性只有类型上界**：4 个新簇都没有更强的值域证据，所以只能靠人判平台上会不会出现；
- **Codex 盲审没做成**：脚本的工作目录固定是仓库，Codex 会去读仓库里的判定文件；加“不读文件”的要求后又被内容过滤拦下。下次要么换一个看不到仓库的目录运行，要么不做盲审。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`、`criteria_amendment1.md`、`criteria_amendment1_sha256.txt`；
- 代码：`w386.py`（WSL）、`run.sh`、`logs/`、`fixtures/`（widthscan 的 18 个加 `alias0.c`、`alias1.c`）；
- 结果：`out/archdefs.json`、`out/tasks.json.gz`、`out/clusters.json`、`out/review_set.json`（9d0580a9…）、`out/amd.json`、`result.json`；
- 审查：`review/`（`claude_verdicts.json` 及 SHA、`codex_prompt.md`、`codex_prompt_run2.md`、`codex_runs.md`、`codex_answers_run2_not_independent.md`、三次调用的日志）。
