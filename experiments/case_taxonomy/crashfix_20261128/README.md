# B-2026-11-28-2 的补丁与验证（crashfix_20261128）

2026-11-28，Claude。用户：“先提交，然后写 crash 补丁”。判据 `criteria.md`（1ae14864…，写于改代码和运行之前，没有修订）。

统计行：模型调用 0；Codex 调用 0；构建 2 次（kbuild 变异，只做增量编译：arm 重编 25 个目标、x86_64 重编 45 个）；QEMU 运行 4 次。

## 补丁

文件：`0001-kexec-use-phys_addr_t-in-generic-crash_free_reserved_phys_range.patch`

```diff
 #ifndef crash_free_reserved_phys_range
-static inline void crash_free_reserved_phys_range(unsigned long begin, unsigned long end)
+static inline void crash_free_reserved_phys_range(phys_addr_t begin, phys_addr_t end)
 {
-	unsigned long addr;
+	phys_addr_t addr;
 
 	for (addr = begin; addr < end; addr += PAGE_SIZE)
-		free_reserved_page(boot_pfn_to_page(addr >> PAGE_SHIFT));
+		free_reserved_page(boot_pfn_to_page(PHYS_PFN(addr)));
 }
```

- **提交说明**：英文，写了原因、QEMU 复现方法和数据，带 `Fixes: c0bb9e45f3a7 ("kdump: Allow shrinking of kdump region to be overridden")`。
- **发送者和签名**：`From:` 和 `Signed-off-by:` 是占位符 `<your name> <your email>`，**发之前要换成你自己的**。
- **没有放进这个补丁的**：
  - `boot_pfn_to_page` 的别名错位（Keystone）：QEMU 上验证不了，留作单独的问题；
  - arm64、powerpc、s390 自己的覆盖版本：64 位上 `unsigned long` 和 `phys_addr_t` 一样宽，不受影响。
- 补丁对 df 生成。主线和 linux-next 里这个函数一字不差，只是行号不同（主线在 486 行），应该能直接打上，但没有实际在主线上打过。

## 验证结果（五道关口全过）

| 关口 | 结果 |
|---|---|
| F0 构建 | arm、x86_64 的变异都打上了，预检在 `kernel/crash_core.i` 里找到新的函数签名，构建成功，构建后已自动还原 `include/linux/kexec.h` |
| **F1 arm 修好** | 保留区在 4GB 以上时缩小：**HighMem 180224 → 196608（+16384 页）**，低端内存 zone（DMA）167058 → 167058（不变）；`HighTotal` +64MB，`LowTotal` 不变；没有报错 |
| F2 x86_64 不受影响 | Normal 742130 → 758514（+16384），DMA、DMA32 不变，和改前完全一样；没有报错 |
| F3 arm 低端回归 | 保留区在 0x6000_0000 时，改前、改后的内核都是 DMA 150674 → 167058（+16384）、HighMem 不变；没有报错 |
| F4 checkpatch | 只有 1 个 ERROR，是签名里的占位邮箱。按判据不算 |

和改前（`crashshrink_20261128`）对比：改前同样的测试里，HighMem 不变、低端内存 +16384；改后反过来了，HighMem +16384、低端内存不变。

镜像：
- arm 是 `df2908090cda_arm_widearm2_crashfix-F.img`（e148e9f6…）；
- x86_64 是 `df2908090cda_x86_64_wide2_crashfix-F.img`（9e230db6…）。

变异文件是 `tools/kbuild/mutations/crashfix.json`。

## 没有做的、要注意的

- **11-28 16:19 用户已发出**。用户在 `/root/work/sendpatch`（主线 7cd8495c0f16）里重新提交为 `11cc72722283`，用自己的签名，然后 `git send-email` 发送：
  - Message-ID：`<20261128081908.391-1-1045704958@qq.com>`；
  - 收件人：To 12 人、Cc 4 个；
  - 发出前先发给自己，用 .eml 核对补丁一致。

  详见 `confirmed_bugs.md` 的 B-2026-11-28-2。下面是发送前的收件人分析，留作记录。
- 本地 `scripts/get_maintainer.pl --no-git` 对 df 给出的收件人：
  - 维护者（KEXEC）：Andrew Morton、Baoquan He、Mike Rapoport、Pasha Tatashin、Pratyush Yadav；
  - 列表：kexec@lists.infradead.org、linux-kernel@vger.kernel.org；
  - 另外，Fixes 指向的提交的作者 Anton Blanchard、Benjamin Herrenschmidt 会被列为 blamed_fixes。

  发之前请在最新的树上再跑一次。
- 只在 QEMU 上验证过，没上真机，也没测 Keystone。
- `run.sh` 里打印的 `rc` 是 `tail` 的退出码，不是 kbuild 的；构建是否成功以 kbuild 日志里的 `BUILD OK` 和镜像 SHA 为准。

## 文件

- 判据：`criteria.md`、`criteria_sha256.txt`；
- 补丁：`0001-*.patch`；
- 运行：`run.sh`、`logs/`（构建日志，`fixed_arm_high`、`fixed_arm_low`、`base_arm_low`、`fixed_x86` 四次运行的串口日志，镜像 SHA）；
- 结果：`result.json`。
