# “不开 PAE 时 4G 以上物理地址被截断”这组疑点的上游检索（pae4g_upstream_20261128）

2026-11-28，Claude。用户：“查这组疑点的上游”。只读检索：本地 git 历史（`/root/repos/linux`，df2908090cda）、GitHub 上的主线 master（当天访问），以及 lore.kernel.org。lore 的机器人验证页由用户在浏览器窗格里通过，我只读页面。

## 这组疑点（来自 `w386_20261128`、`w386am_20261128`，都未登记）

不开 PAE 的 i386 上，`phys_addr_t`、`resource_size_t` 只有 32 位。下面几处拿到的是固件或硬件给出的 64 位物理地址，不检查能不能放进 32 位，就交给 `ioremap` 一类函数，结果映射、读写的是截断后的低地址。

| # | 位置 | 地址从哪里来 | 盲审（我 / Codex） |
|---|---|---|---|
| 1 | `drivers/acpi/osl.c` `acpi_os_read_memory()` / `acpi_os_write_memory()` → `acpi_os_ioremap()` | ACPI GAS 寄存器地址 | 可能（弱）/ 没有有效盲审 |
| 2 | `drivers/acpi/apei/einj-core.c` `__einj_error_trigger()` | 固件执行 `GET_TRIGGER_TABLE` 返回的地址 | 可能 / 可能（有条件） |
| 3 | `drivers/acpi/apei/erst.c` `erst_init()` | 固件执行 `GET_ERROR_RANGE` 返回的地址 | 可能 / 可能（有条件） |
| 4 | `drivers/acpi/apei/bert.c` `bert_init()` | BERT 表里的 `address` | 没审（在新簇里，没抽中） |
| 5 | `drivers/usb/early/xhci-dbc.c` `xdbc_map_pci_mmio()` / `xdbc_init()` | 直接从配置空间读出、拼成 64 位的 BAR | 可能 / 说不清（第一次截断在 `early_ioremap`） |
| 已登记 | `arch/x86/kernel/amd_nb.c` `amd_get_mmconfig_range()`（B-2026-11-20-2） | MSR | — |

**同一类、已经做了检查的对照**：
- `drivers/acpi/osl.c` `acpi_os_map_iomem()`：`if (phys > ULONG_MAX)`，打印 “Cannot map memory that high”；
- `drivers/edac/i3200_edac.c`、`x38_edac.c`、`ie31200_edac.c`：`if (u.mchbar != (resource_size_t)u.mchbar)`，报错返回。

## 检索结果

### 1. 本地 git 历史（df 版本）

- osl.c、einj-core.c、erst.c、bert.c、xhci-dbc.c 的提交说明里，**没有**和 4G、PAE、截断、32 位地址相关的修复。
- 已有的检查都是一开始就写好的：
  - `acpi_os_map_iomem` 的 `phys > ULONG_MAX`，在 `1da177e4c3f4`（2005 年，git 的第一个版本）里就有；
  - EDAC 三个驱动的检查，分别从首次合入时就有：`df8bc08c192f`（x38，2008）、`dd8ef1db87a4`（i3200，2009）、`7ee40b897d18`（ie31200，2014）。
- **上游先例**：
  - **`000f6d588a8f` `of: address: Report error on resource bounds overflow`（2024-09）**：
    - 问题：设备树给出 64 位地址，`struct resource` 的 `start`、`end` 可能只有 32 位，过去会无声截断；
    - 修法：用 `overflows_type()` 检查，放不下时返回 `-EOVERFLOW`；
    - 提交说明写的触发条件是：为开 PAE 的内核生成的设备树，实际跑的是不开 PAE 的内核。这一条带 `Cc: stable`，由 Rob Herring 合入。
    - **和我们这组形状一样，只是地址来源从设备树换成了 ACPI、APEI 固件和 PCI BAR。**
  - `16459fe7e0ca` `x86/kfence: fix booting on 32bit non-PAE systems`（2026-01）：说明上游现在仍在修只在不开 PAE 时出现的问题。

### 2. 最新主线（GitHub torvalds/linux master，2026-11-28 访问）

| 文件 | 和 df 比 |
|---|---|
| `drivers/acpi/osl.c` | 一样：`acpi_os_map_iomem` 第 337 行有检查，`acpi_os_read_memory`（758 行）、`acpi_os_write_memory`（789 行）没有 |
| `drivers/acpi/apei/einj-core.c` | 一样：`trigger_paddr` 直接交给 `request_mem_region`（429）、`ioremap_cache`（438、469） |
| `drivers/acpi/apei/erst.c` | 一样：`range->base`（403）直接交给 `request_mem_region`（1243）、`ioremap_cache`（1252） |
| `drivers/acpi/apei/bert.c` | 一样：`bert_tab->address` 直接交给 `apei_resources_add`（150）、`ioremap_cache`（157） |
| `drivers/usb/early/xhci-dbc.c` | 一样：`val64` 拼上高 32 位（65）后直接交给 `early_ioremap`（88），后面 `ioremap`（982） |
| `arch/x86/kernel/amd_nb.c` | 一样：`res->start = base`（166） |
| `drivers/acpi/apei/apei-base.c` | 公共层的 `apei_check_gar` 只检查地址非零、宽度合法，不检查能否放进 32 位 |

### 3. lore.kernel.org

| 检索 | 结果 |
|---|---|
| `trigger_paddr` | 都是 EINJv2、触发动作等无关补丁 |
| `APEI PAE`、`erst truncat 32-bit` 等全文检索 | 只命中各版本的发布邮件（里面带着整份提交列表），无关 |
| 标题含 `non-PAE`（60 条） | KVM、kfence、hugetlb、s2ram、Xen 等，**没有一条涉及 ACPI、APEI、xhci-dbc、AMD MMCONFIG** |
| `dfn:`（补丁改动的文件）加 PAE、`resource_size_t`、`ULONG_MAX` 等，对 erst.c、einj-core.c、bert.c、osl.c、xhci-dbc.c、amd_nb.c | 没有相关结果；命中的是发布邮件、memremap 改造、日志清理等 |
| `xdbc_map_pci_mmio`、标题含 `early: xhci-dbc` | 一串关于 `early_ioremap` 映射大小、DbC 能力结构偏移越界的补丁（最近一组是 2026-06 的 RFC）；**都不涉及 4G 以上的 BAR** |
| `erst_get_erange`、`s:APEI s:overflow`、`s:EINJ s:32-bit` | ERST 超时、符号类型、GHES 池溢出、EINJ 错误类型宽度等，无关 |
| `amd_get_mmconfig_range truncat` | 无关（11-20 已检索过一次） |

## 结论

- **没找到任何报告或补丁**：这组问题上游没人报过，也没人修过，主线上至今未变。
- **上游接受同类修复**：`of: address` 那一条形状几乎一样，带 `Cc: stable` 合入。
- 影响面很窄：要求不开 PAE 的 32 位 x86 内核，跑在把这些区域放到 4G 以上的机器上。都**没有动态验证**。
- 要注意：
  - xhci-dbc 这一带 2026-06 还有人在改，发补丁前要先对齐；
  - APEI 三处（EINJ、ERST、BERT）可以按 `of: address` 的写法，在第一次把地址交给 32 位类型之前用 `overflows_type()` 检查；osl.c 可以照同文件的 `acpi_os_map_iomem` 补上同样的检查。

是否登记、怎样登记（一组还是逐条）、是否写补丁，等用户定。
