# G3 抽查（种子 20261128，满足 / 候选 / 未知 各 5 条）

## 满足：`kernel/stacktrace.c:175` stack_trace_save_regs 调用 `arch_stack_walk`（arm64，实现 `arch/arm64/kernel/stacktrace.c:381`）
- 出参：实参 1 → `c`，位置 `len`；调用前初始化：声明时带初值
- 依赖操作：第 176 行 断点 返回给调用方
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '无值', 391]]；标记：[]
- 判定：满足（调用方已初始化（声明时带初值））
- 核对：

## 满足：`mm/mm_init.c:1768` free_area_init 调用 `arch_zone_limits_init`（powerpc，实现 `arch/powerpc/mm/mem.c:221`）
- 出参：实参 0 → `max_zone_pfn`，位置 `*`；调用前初始化：声明时带初值
- 依赖操作：第 1782 行 断点 写入 __UNIQUE_ID_x__655，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '无值', 230]]；标记：[]
- 判定：满足（调用方已初始化（声明时带初值））
- 核对：

## 满足：`lib/syscall.c:31` collect_syscall 调用 `syscall_get_arguments`（arm64，实现 `arch/arm64/include/asm/syscall.h:80`）
- 出参：实参 2 → `args`，位置 `*`；调用前初始化：声明时带初值
- 依赖操作：第 33 行 断点 写入 info -> data . args [ 0 ]，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '无值', 90]]；标记：[]
- 判定：满足（调用方已初始化（声明时带初值））
- 核对：

## 满足：`mm/mm_init.c:1768` free_area_init 调用 `arch_zone_limits_init`（x86_64，实现 `arch/x86/mm/init.c:999`）
- 出参：实参 0 → `max_zone_pfn`，位置 `*`；调用前初始化：声明时带初值
- 依赖操作：第 1782 行 断点 写入 __UNIQUE_ID_x__1103，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '无值', 1011]]；标记：[]
- 判定：满足（调用方已初始化（声明时带初值））
- 核对：

## 满足：`drivers/cpufreq/intel_pstate.c:1228` intel_pstate_hwp_set 调用 `rdmsrq_on_cpu`（x86_64，实现 `arch/x86/lib/msr-smp.c:34`）
- 出参：实参 2 → `value`，位置 `*`；调用前初始化：None
- 依赖操作：第 1230 行 累加 value &= ~ HWP_MIN_PERF ( ~ 0L )
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '其他', 45]]；标记：[]
- 判定：满足（所有返回路径都写了）
- 核对：

## 候选：`init/calibrate.c:78` calibrate_delay_direct 调用 `delay_read_timer`（arm，实现 `arch/arm/lib/delay.c:29`）
- 出参：实参 0 → `start`，位置 `*`；调用前初始化：None
- 依赖操作：第 100 行 比较 start >= post_end
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '零', 32], [['*'], '正常量', 34]]；标记：[]
- 判定：候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）
- 核对：

## 候选：`init/calibrate.c:78` calibrate_delay_direct 调用 `delay_read_timer`（x86_64，实现 `arch/x86/lib/delay.c:190`）
- 出参：实参 0 → `start`，位置 `*`；调用前初始化：None
- 依赖操作：第 100 行 比较 start >= post_end
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '正常量', 194], [[], '零', 196]]；标记：[]
- 判定：候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）
- 核对：

## 候选：`init/calibrate.c:89` calibrate_delay_direct 调用 `delay_read_timer`（arm，实现 `arch/arm/lib/delay.c:29`）
- 出参：实参 0 → `post_end`，位置 `*`；调用前初始化：None
- 依赖操作：第 91 行 断点 写入 timer_rate_max，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '零', 32], [['*'], '正常量', 34]]；标记：[]
- 判定：候选（第 32 行返回（零）时没写，这条路径能到达依赖操作）
- 核对：

## 候选：`init/calibrate.c:80` calibrate_delay_direct 调用 `delay_read_timer`（x86_64，实现 `arch/x86/lib/delay.c:190`）
- 出参：实参 0 → `post_start`，位置 `*`；调用前初始化：None
- 依赖操作：第 83 行 断点 写入 end，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '正常量', 194], [[], '零', 196]]；标记：[]
- 判定：候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）
- 核对：

## 候选：`init/calibrate.c:74` calibrate_delay_direct 调用 `delay_read_timer`（x86_64，实现 `arch/x86/lib/delay.c:190`）
- 出参：实参 0 → `start`，位置 `*`；调用前初始化：None
- 依赖操作：第 77 行 断点 写入 pre_start，未继续追
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[['*'], '正常量', 194], [[], '零', 196]]；标记：[]
- 判定：候选（第 196 行返回（零）时没写，这条路径能到达依赖操作）
- 核对：

## 未知：`drivers/tty/hvc/hvc_rtas.c:53` hvc_rtas_read_console 调用 `rtas_call`（powerpc，实现 `arch/powerpc/kernel/rtas.c:1178`）
- 出参：实参 3 → `c`，位置 `*`；调用前初始化：None
- 依赖操作：第 56 行 断点 写入 buf [ i ]，未继续追
- 返回值检查：['前面 `if (rtas_call ( rtascons_get_char_token , 0 , 2 , & c ))` 时退出']；要求 [['truth', False]]
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '负错误码', 1189], [[], '负错误码', 1198], [[], '负错误码', 1203], [[], '其他', 1234]]；标记：['委托：__builtin_va_start()', '汇编']
- 判定：未知（有路径没写，且委托：__builtin_va_start()、汇编）
- 核对：

## 未知：`drivers/hwmon/ibmpowernv.c:108` show_sensor 调用 `opal_get_sensor_data_u64`（powerpc，实现 `arch/powerpc/platforms/powernv/opal-sensor.c:64`）
- 出参：实参 1 → `x`，位置 `*`；调用前初始化：None
- 依赖操作：第 115 行 累加 x *= 1000
- 返回值检查：['前面 `if (ret)` 时退出']；要求 [['truth', False]]
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '其他', 76], [[], '其他', 81], [[], '其他', 113]]；标记：[]
- 判定：未知（第 76 行返回（其他）时没写，返回值的检查挡不挡得住无法判断）
- 核对：

## 未知：`kernel/dma/swiotlb.c:1782` swiotlb_map 调用 `__WARN_validate_printf`（x86_64，实现 `arch/x86/include/asm/bug.h:156`）
- 出参：实参 3 → `dma_addr`，位置 `*`；调用前初始化：调用前赋值
- 依赖操作：第 1792 行 断点 返回给调用方
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：None；标记：None
- 判定：未知（形参不是指针）
- 核对：

## 未知：`kernel/futex/waitwake.c:251` futex_atomic_op_inuser 调用 `arch_futex_atomic_op_inuser`（riscv，实现 `arch/riscv/include/asm/futex.h:37`）
- 出参：实参 2 → `oldval`，位置 `*`；调用前初始化：None
- 依赖操作：第 258 行 比较 oldval == cmparg
- 返回值检查：['前面 `if (ret)` 时退出']；要求 [['truth', False]]
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '负错误码', 42], [[], '其他', 72]]；标记：['汇编']
- 判定：未知（有路径没写，且汇编）
- 核对：

## 未知：`drivers/cpufreq/intel_pstate.c:1900` notify_hwp_interrupt 调用 `rdmsrq_safe`（x86_64，实现 `arch/x86/include/asm/msr.h:218`）
- 出参：实参 1 → `value`，位置 `*`；调用前初始化：None
- 依赖操作：第 1901 行 真值判断 if ( ! ( value & status_mask ) ) return
- 返回值检查：无；要求 []
- 实现的返回路径（已写位置, 返回类别, 行）：[[[], '其他', 220]]；标记：['委托：native_read_msr_safe()']
- 判定：未知（有路径没写，且委托：native_read_msr_safe()）
- 核对：
