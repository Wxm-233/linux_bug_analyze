# 核实 crash 收缩疑点（crashshrink_20261128）

2026-11-28，Claude。用户：“核实 crash 疑点”。疑点来自第十二次规划第 3 轮 `widthscan_20261128` 第 5 条（我判“可能”，Codex 判“说不清”）。

- 判据：`criteria.md`（2b2792c9…，写于任何动态运行之前）。
- 修订 1：`criteria_amendment1.md`，**写于看到结果之后**，只把“Normal zone”改成“低端内存所在的 zone”。原因：这个 arm 构建把低端内存全放在 DMA zone，Normal 是空的。

统计行：模型调用 0；Codex 调用 0；构建 0（复用 kbuild 镜像）；QEMU 运行 2 次；**新确认缺陷 1 项：B-2026-11-28-2**（用户 11-28：“登记”）。

## 结论：确认

在 32 位 arm LPAE 内核上，crashkernel 保留区位于 4GB 以上时，写 `/sys/kernel/kexec_crash_size` 缩小保留区，**释放的是物理地址截成 32 位之后的那些页**：
- **4GB 以上真正该释放的页**：一直留着，仍是保留页；
- **低端内存里另外一批不属于保留区的页**：被当作保留页释放了一遍（`free_reserved_page`），所在 zone 的 managed 计数也被算多了。

x86_64 在同样的布局下是正确的。

## 静态链路

1. **调用链**：`kernel/kexec_core.c:1292` 处理 `kexec_crash_size` 的写入 → `crash_shrink_memory()` → `kernel/crash_core.c:469 __crash_shrink_memory()` → `crash_free_reserved_phys_range(ram_res->start, ram_res->end)`。
2. **arm 用的是通用版本**：`include/linux/kexec.h:501` 的通用版本是 `static inline void crash_free_reserved_phys_range(unsigned long begin, unsigned long end)`，对每页调用 `free_reserved_page(boot_pfn_to_page(addr >> PAGE_SHIFT))`。
   - arm64、powerpc、s390 都有自己的定义，**arm 没有**；
   - `ram_res->start` 是 `resource_size_t`，在 LPAE 上是 64 位，传进 `unsigned long` 后只剩低 32 位。
3. **arm 的保留区可以在 4GB 以上**：
   - 显式写 `crashkernel=size@offset` 时，`arch/arm/kernel/setup.c` 对位置没有任何限制；
   - 自动放置时，上限是 `min(idmap_to_phys(0xffffffff), 低端内存物理上限)`。这个上限只在 Keystone 这类有启动别名的平台上超过 4GB。
4. **来历**：这个通用版本来自 2011 年的 `c0bb9e45f3a7`（v2.6.39）。

## 动态验证（QEMU，复用 kbuild 镜像）

| | arm（`df…_arm_widearm2`，3eaf48ac…） | x86_64（`df…_x86_64_wide2`，c5c4a003…） |
|---|---|---|
| 内存与参数 | `-m 6G`，`mem=1G@0x40000000 mem=512M@0x140000000 crashkernel=64M@0x150000000` | `-m 6G`，`crashkernel=64M@0x150000000` |
| 保留区 | `150000000-153ffffff : Crash kernel`，属于 HighMem 区间 | `150000000-153ffffff : Crash kernel`，属于 Normal |
| 写 `0` 之后 iomem | 变回 `System RAM` | 变回 `System RAM` |
| **低端内存 zone** 的 managed | **167058 → 183442（+16384 页 = 64MB）** | DMA、DMA32 不变 |
| **保留区所在 zone** 的 managed | **HighMem 180224 → 180224（不变）** | Normal 742130 → 758514（+16384） |
| meminfo | `LowTotal` +65536 kB，`HighTotal` 不变 | `MemTotal` +65536 kB |
| 报错 | 没有（没有 Bad page、oops 或 BUG），正常关机 | 没有 |

arm 上，`/proc/iomem` 显示 4GB 以上那 64MB 已经释放了，但内存管理并没有拿到它们：HighMem 的计数没变。多出来的 64MB 被计进了低端内存，对应截断后的地址 0x5000_0000～0x5400_0000。

**按判据原文**：原文写的是“Normal 增加”和“HighMem 增加”，两条都不成立，因为这个构建的 Normal 是空的，会落到“说不清”。**按修订 1**（低端内存所在的 zone，并用 LowTotal、HighTotal 交叉核对），判“**确认**”。

## 后果和条件

- **后果**：
  - 4GB 以上的 64MB 永远拿不回来，属于内存泄漏；
  - 低端内存里另外 64MB 被强行置为空闲。如果这些页正在使用，就会被重复分配，造成内存损坏。这次没有查那些页原来的状态，运行中也没有出现报错，**实际损坏没有验证**。
- **条件**：
  - 32 位 arm，开了 LPAE，并且 4GB 以上有内存；
  - crashkernel 在 4GB 以上：要么显式写了 `@offset`，要么是 Keystone 这类平台的自动放置；
  - root 写 `kexec_crash_size` 缩小保留区，而且这时没有加载 crash 内核。
- **另一个问题（没测，单独记）**：在有启动别名的平台上（Keystone，`arch_phys_to_idmap_offset` ≠ 0），arm 的 `boot_pfn_to_page()` 期待的是别名下的页帧号，而通用函数传进去的是真实物理地址。所以在这类平台上，即使不截断也会算错页。QEMU 模拟不了 Keystone 的别名。

## 上游（2026-11-28 只读核对）

- 本地主线 `65e4fd942f72`（11-19）：没改。
- linux-next（用内置浏览器只读打开 git.kernel.org 的 plain 文件）：
  - `include/linux/kexec.h` 仍是同一个 `unsigned long` 版本；
  - `arch/arm/include/asm/kexec.h` 没有覆盖这个函数；
  - `kernel/crash_core.c:469` 不变。
- **lore**（11-28 由用户在浏览器窗格里通过 Anubis 检测后，我只读检索）：
  - **没找到有人报过或修过这个截断**：
    - `crash_free_reserved_phys_range` 约 560 条；
    - 加 `phys_addr_t` 94 条；
    - 加 `LPAE` 0 条；
    - `kexec_crash_size AND LPAE` 30 条；
    - `crash_shrink_memory AND highmem` 34 条。
  - 2025-11 的《crash: fix crashkernel resource shrink》是另一个问题，df 已包含。
  - 错位的来历：2016 年 Russell King 的 Keystone2 kexec 系列把 `pfn_to_page` 改成了 `boot_pfn_to_page`。同一系列为 LPAE 修过 `paddr_vmcoreinfo_note()` 的截断，但没有改这个函数的形参。
  - patchwork.kernel.org 也有 Anubis；我打开一次看到检测页后立即离开，没有使用它的内容。

**已登记为 `confirmed_bugs.md` 的 B-2026-11-28-2**（用户 11-28：“登记”）。**没有对外报告**。

## 文件

`criteria.md`、`criteria_amendment1.md`、`criteria_sha256.txt`、`init.c`、`run.sh`、`logs/`（`run_arm.log`、`run_x86.log`、两个镜像的 SHA）、`result.json`。
