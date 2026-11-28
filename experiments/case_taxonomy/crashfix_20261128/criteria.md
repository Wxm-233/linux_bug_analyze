# B-2026-11-28-2 的补丁与验证（crashfix_20261128）

2026-11-28，Claude，写于改代码和运行之前。用户：“先提交，然后写 crash 补丁”。缺陷见 `confirmed_bugs.md` 的 B-2026-11-28-2，复现在 `crashshrink_20261128`。

## 零、补丁

**最小改动**：把 `include/linux/kexec.h` 里通用的 `crash_free_reserved_phys_range()` 的形参和循环变量从 `unsigned long` 改成 `phys_addr_t`，页帧号改用 `PHYS_PFN(addr)` 计算。

具体是这样：

```c
static inline void crash_free_reserved_phys_range(phys_addr_t begin, phys_addr_t end)
{
	phys_addr_t addr;

	for (addr = begin; addr < end; addr += PAGE_SIZE)
		free_reserved_page(boot_pfn_to_page(PHYS_PFN(addr)));
}
```

**不在这个补丁里做的**：
- `boot_pfn_to_page` 不改。Keystone 的别名错位单独记，QEMU 上验证不了，不混进来。
- arm64、powerpc、s390 自己的覆盖版本不改。它们是 64 位架构，`unsigned long` 和 `phys_addr_t` 一样宽，而且这个通用版本只在架构没有覆盖时才生效。

**补丁文件**：`0001-*.patch`，用 `diff -u` 对 df 生成。提交说明用英文，带 `Fixes:` 标签；不替用户写 `Signed-off-by`。

## 一、验证（复用 kbuild，只做增量编译）

1. **变异**：`tools/kbuild/mutations/crashfix.json`，包含 arm 和 x86_64 两个架构。
   - 锚点是原来那几行，只替换这个函数；
   - 预检：`kernel/crash_core.o` 预处理后的结果里，必须能找到 `crash_free_reserved_phys_range(phys_addr_t begin, phys_addr_t end)`。
2. **QEMU**：完全沿用 `crashshrink_20261128` 的 `init.c` 和命令行，只把内核换成打了补丁的镜像：
   - **arm**：`-m 6G mem=1G@0x40000000 mem=512M@0x140000000 crashkernel=64M@0x150000000`；
   - **x86_64**：`-m 6G crashkernel=64M@0x150000000`；
   - **arm 低端回归**：保留区放在 4GB 以下，`crashkernel=64M@0x60000000`。改前、改后的内核各跑一次。

## 二、关口（运行前定死）

- **F0**：两个架构的变异都打上、预检通过、构建成功。
- **F1 arm 修好**：缩小保留区之后，
  - HighMem 的 managed 增加约 16384 页（±64）；
  - 低端内存 zone（这个构建是 DMA）的 managed 不变（±64）；
  - `HighTotal` 增加约 64MB，`LowTotal` 不变；
  - 没有 Bad page、oops 或 BUG。
- **F2 x86_64 不受影响**：Normal 增加约 16384 页，其他 zone 不变，没有报错。结果应和改前相同。
- **F3 arm 低端回归**：保留区在 4GB 以下时，改前、改后的内核都是低端内存 zone 增加约 16384 页、HighMem 不变，没有报错。
- **F4 补丁格式**：`scripts/checkpatch.pl --no-tree` 没有 ERROR。没有 `Signed-off-by` 引起的报告不算。

全部通过，就交付补丁和验证数据。要不要发、什么时候发，由用户决定；**我不对外发送**。

## 三、产出

本目录下：
- 补丁：`0001-*.patch`；
- 运行：`run.sh`、`logs/`；
- 结果：`result.json`、`README.md`。

另外，变异文件放在 `tools/kbuild/mutations/crashfix.json`。
