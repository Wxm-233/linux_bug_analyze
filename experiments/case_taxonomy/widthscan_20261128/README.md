# 第十二次规划第 3 轮：从全树边界找新的截断点（widthscan_20261128）

2026-11-28，Claude。用户：“开始第 3 轮”。判据 `criteria.md`（d7e81aa0…，写于实现前，没有修订）。

统计行：模型调用 0；Codex 调用 1（gpt-6.1-sol max 盲审 9 条，额度 55%）；构建 0；新确认缺陷 0；**新疑点 1**（单方判“可能”，未验证）。

## 结论：没有两人都判“可能”的新簇，不扩大，按“证据增强”交付

| 关口 | 结果 |
|---|---|
| G0 自测 | **通过**：第 2 轮的 12 个夹具在新规则下仍然 12/12；新增 6 个（上行、下行、写回、物理地址宽度、宏常量求值）6/6 |
| G1 空边界 | 通过：没有边界记录时任务数为 0 |
| G2 供给 | 见下表；新簇 9 个，全审 |
| G3 审查 | 9 条里两人一致 7 条；**两人都判“可能”的 0 条**，不扩大 |
| G4 AMD（i386 矩阵扩展） | **断点**：写回求出来了，消费点没接上（见下） |
| G5 冻结 | 通过 |

## G2：各级分母（arm，主矩阵）

| 环节 | 数量 |
|---|---|
| 公共层调用架构层的边界记录 | 39447 条，2098 个单元 |
| 定位到调用 | 39396 条（51 条在单元里没有 F 的定义） |
| 真窄化 | 635 处：下行 575、上行 59、写回 1 |
| 有有意义的消费点 | 62 处 |
| 进入宽构建对照 | 56 处，其中宽侧不窄化 9 处 |
| 结论 | 反证 305、断点 313、诊断（两边都窄）8、**候选 9** |
| 候选簇 / 新簇 | 9 / 9，全部是“只有类型上界”这一档，全部是下行 |

主要的去向：
- **反证：放得下 303 处**，多数是常量或位数已知的值传进 32 位形参；
- **断点：被调的架构函数只在内联汇编里用这个形参 123 处**，例如 I/O 访问函数；
- **断点：返回给调用方 69 处**；
- **断点：再往下传、超出深度，约 40 处**；
- **断点：64 位构建上没编入或找不到这次调用 39 处**。

上行只有 59 处窄化，没有一处成为候选。`virt_to_phys` 一类按物理地址宽度判定后，只剩 6 处窄化，都没有接到有意义的消费点。

## G3：9 条的审查

审查集冻结在 `out/review_set.json`（17634b76…）。我的判定先冻结（`review/claude_verdicts.json`，98938f49…），再请 Codex 盲审（`review/codex_prompt.md` → `review/codex_answers.md`）。

| # | 位置 | 截断 | 我 | Codex |
|---|---|---|---|---|
| 1 | `lib/devres.c:42 __devm_ioremap` | `ioremap` 的长度 resource_size_t → size_t | 说不清 | 说不清 |
| 2 | `drivers/pci/devres.c:193 devm_pci_remap_cfgspace` | `pci_remap_cfgspace` 的长度 | 不可能（ECAM 窗口最多 256MB） | 说不清 |
| 3 | `drivers/pci/pci.c:234 __pci_ioremap_resource` | `ioremap_wc` 的长度 | 说不清 | 说不清 |
| 4 | `fs/proc/task_mmu.c:3153 pagemap_scan_get_args` | `access_ok` 的 `end - start` | 不可能 | 不可能 |
| 5 | `kernel/crash_core.c:469 __crash_shrink_memory` | `crash_free_reserved_phys_range` 的物理地址 resource_size_t → unsigned long | **可能（依赖平台）** | 说不清 |
| 6 | `drivers/pci/iomap.c:54 pci_iomap_range` | `ioremap` 的长度 | 说不清 | 说不清 |
| 7 | `drivers/pci/pci.c:236 __pci_ioremap_resource` | `ioremap` 的长度 | 说不清 | 说不清 |
| 8 | `drivers/pci/iomap.c:102 pci_iomap_wc_range` | `ioremap_wc` 的长度 | 说不清 | 说不清 |
| 9 | `lib/devres.c:48 __devm_ioremap` | `ioremap_wc` 的长度 | 说不清 | 说不清 |

- **ioremap 一类（7 条）**：只有 32 位 LPAE 平台上有长度 ≥4GB 的资源时才会截断，后果是本应失败的映射变成一段很短的成功映射。硬件条件太边缘，两人都说不清。
- **第 4 条**：`start` 和 `end` 在前面已经各自转换成 `unsigned long` 再存回去。只有 end < start 时差值才超过 32 位，而这时在 32 位上 access_ok 仍然失败，行为和 64 位一致。分析器不知道字段的值已经被限在 32 位以内，所以误报。
- **第 5 条（新疑点）**：
  - **路径**：arm 自动放置 crashkernel 时（`arch/arm/kernel/setup.c:1013～1019`），上限取的是低端内存的物理上限。在 Keystone 这类内存整体位于 4GB 以上的 LPAE 平台上，`crashk_res` 可以在 4GB 以上。之后写 `/sys/kernel/kexec_crash_size` 缩小保留区时，通用的 `crash_free_reserved_phys_range(unsigned long begin, unsigned long end)`（`include/linux/kexec.h:505`，arm 没有覆盖它）会把物理地址截成 32 位，对错误的页调用 `free_reserved_page`。
  - **两人判定不一致的原因**：Codex 判“说不清”，理由是附的片段里看不出 arm 的 crashkernel 能放在 4GB 以上。这段证据是我另外读 `setup.c` 才看到的，没附进材料，所以它的判断是合理的。
  - **现状**：**未验证，未登记**，也没有查上游。QEMU 的 arm virt 机器内存不在 4GB 以上，动态验证不容易。

## G4：AMD MMCONFIG 在 i386 上接不回来

在 wtrange2 的 i386 allmodconfig（不开 PAE）上：
- **写回**：求出来了。`amd_get_mmconfig_range` 在 `arch/x86/kernel/amd_nb.c:166/167` 把 `base`（按掩码最多 48 位）写进 `res->start`、`res->end`，而 `resource_size_t` 只有 32 位；
- **调用方**：找到了，是 `drivers/pnp/quirks.c:301 quirk_amd_mmconfig_area`；
- **断在哪一步**：调用方不是通过实参 `mmconfig_res.start` 读字段，而是通过函数返回的指针 `mmconfig->start` 读。这个返回值就是传进去的那个对象的地址，而 T-wb 只认“同一个实参表达式”，所以没接上。

要接回来，需要再认“函数原样返回指针形参”这种别名。这一轮没有做。

## 看出的几点

1. **在当前版本、当前矩阵上，跨架构的边界截断几乎找干净了**：从 39447 条边界记录出发，只剩 9 个候选，而且全是只有类型上界的“长度 / 地址传给架构函数”。这和第 3～5 轮（11-28 白天）的结论一致。
2. **反证规则消掉了大部分**：放得下 303 处。剩下的误报主要来自不知道字段或变量的实际值域，第 4 条就是例子。
3. **断点最多的两处**：
   - **内联汇编**（123 处）：截断后的值进了架构的汇编，要判断它是否有害，得懂汇编语义；
   - **返回给调用方**（69 处）：要再往上追一层。

   这两处是下一步提高覆盖的地方，但预计收益不大。
4. **32 位构建只有 arm 一个**：i386 不开 PAE 时 `phys_addr_t`、`resource_size_t` 都是 32 位，会有完全不同的一批截断，AMD 就在其中。正式矩阵里没有它。

## 局限

- 只看调用点处的第一步转换，例如“先存进 64 位变量，后面再截断”就看不到。
- 消费点只追一层直接调用。
- 写回只认同一实参表达式，不认别名。
- 宽侧对照只看同一处是否窄化；写回只看同名字段的位宽。

## 过程中的实现错误（都在审查之前改正）

- **选审代码丢簇**：第一次扫描的选审代码有错，同一接口族的第二个簇被丢掉，只选出 5 个。我在任何人看之前改正（`reselect`），重新冻结为 9 个。第一次的 SHA 是 8157fef3…，已作废。
- **G4 第一次运行**：没建 `out/` 目录，报错，补上后重跑。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`；
- 代码：`widthscan.py`、`run.sh`、`logs/`、`fixtures/`；
- 结果：
  - `out/tasks.json.gz`：635 处窄化，含两侧和结论；
  - `out/clusters.json`；
  - `out/review_set.json` 和 `review_set_sha256.txt`；
  - `out/amd.json`；
- 审查：`review/`（`claude_verdicts.json` 和它的 SHA、`codex_prompt.md`、`codex_answers.md`、`call.log`）；
- `result.json`。
