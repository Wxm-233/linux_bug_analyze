# 核实 crash 收缩疑点（crashshrink_20261128）

2026-11-28，Claude，写于任何动态运行之前。用户：“核实 crash 疑点”。疑点来自 `widthscan_20261128` 第 5 条（我判“可能”，Codex 判“说不清”）。

## 零、疑点

在 32 位 arm LPAE 内核上，crashkernel 保留区可能位于 4GB 以上：
- 写 `/sys/kernel/kexec_crash_size` 缩小保留区时，会走到 `kernel/crash_core.c:469 __crash_shrink_memory`；
- 它调用 `include/linux/kexec.h:501` 里通用的 `crash_free_reserved_phys_range(unsigned long begin, unsigned long end)`，arm 没有覆盖这个函数；
- 64 位的 `resource_size_t` 物理地址因此被截成 32 位；
- 结果是对**错误的页**调用 `free_reserved_page`，而 4GB 以上真正该释放的页一直留着。

## 一、静态核对（已做，结论写进 README）

1. **调用链**：`kexec_crash_size` 的写入（`kernel/kexec_core.c:1292`）→ `crash_shrink_memory` → `__crash_shrink_memory` → `crash_free_reserved_phys_range`。
2. **arm 没有覆盖**：arm64、powerpc、s390 都自己定义了这个函数，arm 没有；arm 的 `asm/kexec.h` 只定义了 `boot_pfn_to_page` 等。
3. **arm 的保留区可以在 4GB 以上**：
   - 显式写 `crashkernel=size@offset` 时（`arch/arm/kernel/setup.c:1024～1033`），对位置没有任何限制；
   - 自动放置时，上限取 `min(idmap_to_phys(0xffffffff), 低端内存物理上限)`。这个上限只有在有启动别名的平台（Keystone）上才会超过 4GB。
4. **构建配置**：我们的 arm 构建（widearm2）打开了 `CRASH_DUMP`、`CRASH_RESERVE`、`KEXEC`、`ARM_LPAE`、`HIGHMEM`、`ARCH_KEYSTONE`。
5. **另一个问题，单独记，不算进本疑点**：在有启动别名的平台上，arm 的 `boot_pfn_to_page()` 期待的是别名下的页帧号，而通用函数传进去的是真实物理地址，所以即使不截断也会算错页。

## 二、动态验证（QEMU，复用已有镜像）

- **镜像**：`kbuild.py get df2908090cda arm widearm2` 和 `kbuild.py get df2908090cda x86_64 wide2`，不新构建。
- **初始程序**：`init.c`，不依赖 libc，依次做这些事：
  1. 挂载 proc 和 sysfs；
  2. 打印 `/proc/iomem` 里含 `Crash` 的行、`/sys/kernel/kexec_crash_size`，以及 `/proc/zoneinfo` 里每个 zone 的名字和 `managed` 行；
  3. 往 `kexec_crash_size` 写 `0`；
  4. 再打印一遍同样的内容；
  5. 关机。
- **arm（测试）**：`qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -m 6G`，内核命令行加：
  - `mem=1G@0x40000000 mem=512M@0x140000000`：低端 1G，加一块在 4GB 以上的内存；
  - `crashkernel=64M@0x150000000`。

  按疑点推算：真实地址 0x1_5000_0000 在 HighMem；截成 32 位后是 0x5000_0000，落在低端内存（Normal）。
- **x86_64（对照）**：`qemu-system-x86_64 -m 6G`，加 `crashkernel=64M@0x150000000`。4GB 以上的内存在 x86_64 上属于 Normal zone。

## 三、判定（运行前定死）

- **arm 确认疑点**，满足下面任一条：
  - 缩小后 HighMem 的 managed 没有增加，而 Normal 的 managed 增加约 16384 页（64MB，允许 ±64 页）；
  - 内核报 `Bad page state`、oops 或 BUG，涉及的页帧号在 [0x50000, 0x54000) 之内。
- **arm 否定疑点**：HighMem 的 managed 增加约 16384 页，Normal 不变，没有上面那些报错。
- **x86_64 对照成立**：Normal 增加约 16384 页，没有报错。
- **其他结果**：照实记录，判“说不清”。包括没启动、保留失败、写入报错。
- 如果 arm 上显式 offset 的保留失败了，不做别的尝试，交回用户定。

## 四、不做的事

- 不对外报告，不登记，除非用户同意。
- 不新构建内核。
- 不改任何旧目录。

## 五、产出

本目录下：
- `init.c`、`run.sh`、`logs/`（两个架构的串口日志、镜像 SHA）；
- `result.json`、`README.md`。
