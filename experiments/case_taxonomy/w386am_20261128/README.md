# 类型或位宽失配：i386 不开 PAE 扩到 allmodconfig（w386am_20261128）

2026-11-28，Claude。用户：“i386 扩到 allmodconfig”。判据 `criteria.md`（5dd0fbb9…，写于实现前，没有修订）。

统计行：模型调用 0；Codex 调用 1 次（gpt-6.1-sol max 盲审 12 条，**这次在仓库外的空目录运行**，额度 70%）；构建 0（复用 wtrange2 的 i386 allmodconfig）；新确认缺陷 0；新疑点 1 组（APEI、xhci-dbc，和上一轮的 ACPI 疑点同类，都未登记）。

## 结论：回归全过；新簇 43 个，几乎都是“固件给的 64 位物理地址交给 ioremap”这一族；不扩大

1. **规模**：公共单元 24643 个（defconfig 的 9 倍多），边界调用 37 万多处。
2. **回归**：defconfig 的 5 个候选簇在 allmod 上都仍是候选，AMD MMCONFIG 也在。
3. **新簇 43 个**：`ioremap` 一族（`ioremap`、`ioremap_cache`、`ioremap_wc`）38 个；其余 5 个分属 4 个接口：`native_read_msr` 2 个，`div_u64_rem`、`clear_user`、`arch_phys_wc_add` 各 1 个。可达性都只有“类型上界”一档。41 个的宽侧是**类型推断**（x86_64 wide2 没编这些行），2 个是实测。
4. **审查 12 条**（每个接口先取一个）。两人都判“可能”的只有 2 条，都在 APEI，属于 `ioremap` 一族：
   - `drivers/acpi/apei/einj-core.c:438` `__einj_error_trigger`；
   - `drivers/acpi/apei/erst.c:1253` `erst_init`。

   非 ioremap 的 4 个接口族，两人都判“不可能”。扩大条件要求至少 2 个接口族，达不到，**不扩大**。

## 审查结果

| # | 位置 | 截断的是什么 | 我 | Codex |
|---|---|---|---|---|
| 1 | vfio platform calxedaxgmac `reset` | `reg->addr`，来自 `res->start` | 不可能 | 不可能 |
| 2 | APEI EINJ `__einj_error_trigger` | 固件给的触发表地址 | 可能（弱） | 可能（有条件） |
| 3 | qed `qed_init_pci` | `pci_resource_start()` | 不可能 | 不可能 |
| 4 | stm32-dfsdm `parse_of` | 频率的商 | 不可能 | 不可能 |
| 5 | Geode gxfb `probe` | MSR 只用第 3 位 | 不可能 | 不可能 |
| 6 | btrfs `get_csums` | 长度 ≤ 16M | 不可能 | 不可能 |
| 7 | nouveau AGP | 窗口大小 | 不可能 | 不可能 |
| 8 | bna `bnad_init` | `pci_resource_start()` | 不可能 | 不可能 |
| 9 | xhci-dbc `xdbc_init` | 早期直接读出的 64 位 BAR | 可能 | 说不清：更早的 `early_ioremap` 已经截断，第 982 行可达性待证 |
| 10 | pcc-cpufreq | ACPI PCCH 资源地址 | 说不清 | 可能（有条件） |
| 11 | Intel PMC `get_primary_reg_base` | ACPI LPIT 给的地址 | 说不清 | 可能（有条件） |
| 12 | APEI ERST `erst_init` | 固件给的错误记录区地址 | 可能（弱） | 可能（有条件） |

我的判断先冻结（`review/claude_verdicts.json`，29a8247f…）。Codex 只在空目录里运行，没有读仓库；但它**上网查了上游主线源码**，不只看附的片段。

## 新疑点（未登记）：不开 PAE 时，固件给的 64 位物理地址不检查就交给 ioremap

把这一轮和上一轮合起来看，是同一类问题。共同点是：地址由固件或硬件寄存器给出，是 64 位的；不开 PAE 的 i386 上被截成 32 位，然后映射、读写截断后的低地址。

| 位置 | 地址从哪里来 | 有没有检查 |
|---|---|---|
| `arch/x86/kernel/amd_nb.c`（已登记 B-2026-11-20-2） | MSR | 没有 |
| `drivers/acpi/osl.c` `acpi_os_read_memory` / `acpi_os_write_memory`（上一轮） | ACPI GAS | 没有；同文件的 `acpi_os_map_iomem` 有 |
| `drivers/acpi/apei/einj-core.c`、`erst.c`（`bert.c` 也在新簇里） | APEI 固件表 | 没有 |
| `drivers/usb/early/xhci-dbc.c` | 原始 64 位 BAR | 没有 |
| `drivers/edac/i3200_edac.c`、`x38_edac.c`、`ie31200_edac.c` | 原始 MCHBAR | **有**：`if (u.mchbar != (resource_size_t)u.mchbar)` 报错返回 |

所以内核作者知道这个隐患，也在一部分地方做了检查，只是没有统一做。影响面都很窄：要求不开 PAE 的 32 位内核，跑在把这些区域放到 4G 以上的机器上。没做上游检索，没有动态验证。是否追下去、是否作为一组登记，等用户定。

## 关口

| 关口 | 结果 |
|---|---|
| G0 自测 | w386 的 20 个夹具全过；新增 4 个类型推断夹具 4/4 |
| G1 空边界 | 0 |
| G2 回归 | defconfig 的 5 个候选簇都在，AMD 在（`out/regress.json`） |
| G3 供给 | 见下 |
| G4 审查 | 12 条（审查集 d07ebf48…）；两人都判“可能”的 2 条在同一接口族；不扩大 |
| G5 冻结 | 通过 |

## G3：各级分母

| 环节 | 数量 |
|---|---|
| 公共单元 / arch/x86 单元 | 24643 / 342；**解析失败 124 个**，几乎都在 `drivers/gpu/drm/amd/` |
| 步骤 1：arch/x86 里有外部链接的函数 | 2490 个，有写回摘要的 44 个 |
| 边界调用 | 372633 |
| 真窄化 | T-down 143759、T-up 789、T-wb 21 |
| 有有意义消费点的 | 399 |
| 窄侧仍可能是候选、要查宽侧的 | 226：实测 44，类型推断 182，推断不了 0 |
| 结论 | 反证 131227、断点 13119、诊断 157、候选 66（宽侧实测 11、推断 55） |
| 簇 | 87679；候选簇 48；新簇 43 |

- 断点几乎都是“没有有意义的消费点”（12650）；
- 诊断 157 个是两边都窄化的通用写法：`readl` 存进 `u8`/`u16`、`div_u64_rem` 的商存进 `unsigned int`、`fls` 一类，不是跨架构问题；
- T-wb 从 defconfig 的 45 降到 21，因为这一轮按判据只收有外部链接的 arch 函数。

## 看出的几点

1. **扩到 allmodconfig 后，供给的形状没变**：新东西几乎都是 `ioremap` 一族“64 位物理地址 → 32 位”，其他接口族的截断都碰不到。
2. **分析器漏认一种保护**：`if (x != (T)x)` 这种“转换回来比较”的可表示性检查。EDAC 的 3 个簇就是因此误报。下一步可以把它加进值域分析，这样既能消掉误报，也能把“同一类代码有的检查、有的不检查”作为证据。
3. **宽侧类型推断够用**：182 个任务都能推断，没有推断不了的。

## 局限

- 只看公共单元；arch/x86 内部的使用者不在范围内；
- 124 个单元解析失败（amdgpu 电源管理一带），没有重试；
- 大部分新簇的宽侧靠类型推断，没有在 x86_64 上实际编译核对；
- 可达性只有类型上界，平台上会不会出现靠人判；
- Codex 上网查了上游源码，所以不是“只看片段”的盲审，但它没读仓库，和我的判断是独立的。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`；
- 代码：`w386am.py`（WSL）、`run.sh`、`logs/`、`fixtures/`；
- 结果：`out/archdefs.json`、`out/tasks.json.gz`、`out/clusters.json`、`out/review_set.json`（d07ebf48…）、`out/regress.json`、`result.json`；
- 审查：`review/`（`claude_verdicts.json` 及 SHA、`codex_prompt.md`、`codex_answers.md`、`call.log`）。

另外，`模型调用测试/codex/run_codex_task.ps1` 加了可选参数 `-Cwd`：给出时在那个目录里运行，并加 `--skip-git-repo-check`；不给时和原来一样。原件备份在草稿目录，原 SHA 6dc830b0…。
