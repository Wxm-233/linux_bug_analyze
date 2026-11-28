# 截断候选的双构建使用链（widthchain_20261128）

窄构建：arm（32 位）；宽构建：第一个编入该行的 64 位构建。

## 第 214 行 `fs/jbd2/journal.c:1719 journal_reset`

- 签名：`A|assign:journal->j_first|first`
- **结论：完整：反证**（反证：放得下）
- 窄构建 arm（单元 `fs/jbd2/journal.c`）：`first` unsigned long long（64 位）→ unsigned long（32 位）：窄化
  - 可达性：反证：放得下（值最多 32 位，目标能放 32 位（类型上界））
  - 消费点：断点 `fs/jbd2/journal.c:825` 写入 journal -> j_head，未继续追（读字段 j_first（jbd2_journal_next_log_block））
  - 消费点：累加 `fs/jbd2/journal.c:1075` freed += journal -> j_last - journal -> j_first（读字段 j_first（__jbd2_update_log_tail））
  - 消费点：断点 `fs/jbd2/journal.c:1731` 写入 journal -> j_head，未继续追（读字段 j_first（journal_reset））
- 宽构建 x86_64（单元 `fs/jbd2/journal.c`）：`first` unsigned long long（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：断点 `fs/jbd2/journal.c:825` 写入 journal -> j_head，未继续追（读字段 j_first（jbd2_journal_next_log_block））
  - 消费点：累加 `fs/jbd2/journal.c:1075` freed += journal -> j_last - journal -> j_first（读字段 j_first（__jbd2_update_log_tail））
  - 消费点：断点 `fs/jbd2/journal.c:1731` 写入 journal -> j_head，未继续追（读字段 j_first（journal_reset））

## 第 215 行 `fs/jbd2/journal.c:1720 journal_reset`

- 签名：`A|assign:journal->j_last|last`
- **结论：完整：反证**（反证：放得下）
- 窄构建 arm（单元 `fs/jbd2/journal.c`）：`last` unsigned long long（64 位）→ unsigned long（32 位）：窄化
  - 可达性：反证：放得下（值最多 32 位，目标能放 32 位（类型上界））
  - 消费点：比较 `fs/jbd2/journal.c:824` journal -> j_head == journal -> j_last（读字段 j_last（jbd2_journal_next_log_block））
  - 消费点：累加 `fs/jbd2/journal.c:1075` freed += journal -> j_last - journal -> j_first（读字段 j_last（__jbd2_update_log_tail））
  - 消费点：断点 `fs/jbd2/journal.c:1501` 写入 journal -> j_fc_first，未继续追（读字段 j_last（journal_load_superblock））
- 宽构建 x86_64（单元 `fs/jbd2/journal.c`）：`last` unsigned long long（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：比较 `fs/jbd2/journal.c:824` journal -> j_head == journal -> j_last（读字段 j_last（jbd2_journal_next_log_block））
  - 消费点：累加 `fs/jbd2/journal.c:1075` freed += journal -> j_last - journal -> j_first（读字段 j_last（__jbd2_update_log_tail））
  - 消费点：断点 `fs/jbd2/journal.c:1501` 写入 journal -> j_fc_first，未继续追（读字段 j_last（journal_load_superblock））

## 第 216 行 `fs/proc/vmcore.c:616 mmap_vmcore`

- 签名：`A|arg:remap_pfn_range#2|pfn`
- **结论：完整：候选**（可达性待证；首个有意义的消费点：传出）
- 窄构建 arm（单元 `fs/proc/vmcore.c`）：`pfn` u64（64 位）→ unsigned long（32 位）：窄化
  - 可达性：可达性待证（只有类型上界（64 位 > 32 位））
  - 消费点：传出 `fs/proc/vmcore.c:616` 作为 pfn 传给 remap_pfn_range()
- 宽构建 x86_64（单元 `fs/proc/vmcore.c`）：`pfn` u64（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：传出 `fs/proc/vmcore.c:616` 作为 pfn 传给 remap_pfn_range()
- 观察：传给被调函数的页帧号、地址或长度不同

## 第 217 行 `include/linux/filter.h:775 __bpf_prog_run`

- 签名：`A|arg:u64_stats_add#1|duration`
- **结论：完整：候选**（可达性待证；首个有意义的消费点：累加）
- 窄构建 arm（单元 `drivers/net/ethernet/freescale/fec_main.c`）：`duration` u64（64 位）→ unsigned long（32 位）：窄化
  - 可达性：可达性待证（时长：超过 4.3 秒 才丢位）
  - 消费点：累加 `include/linux/u64_stats_sync.h:150` p -> v += val（传给 u64_stats_add() 的形参 val）
- 宽构建 x86_64（单元 `arch/x86/kernel/cpu/bugs.c`）：`duration` u64（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：断点 `include/linux/u64_stats_sync.h:97` 传给 local_add()（超出深度）的第 0 个实参（传给 u64_stats_add() 的形参 val）
- 观察：累加出的统计值在窄构建上少计

## 第 218 行 `include/linux/of.h:248 of_read_ulong`

- 签名：`A|return:return|of_read_number(cell,size)`
- **结论：断点**（没有有意义的消费点：这个单元里没有调用方）
- 窄构建 arm（单元 `arch/arm/kernel/arch_timer.c`）：`of_read_number ( cell , size )` u64（64 位）→ unsigned long（32 位）：窄化
  - 可达性：可达性待证（只有类型上界（64 位 > 32 位））
  - 消费点：断点 `include/linux/of.h:248` 这个单元里没有调用方
- 宽构建 arm64（单元 `arch/arm64/kernel/acpi.c`）：`of_read_number ( cell , size )` u64（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：断点 `include/linux/of.h:248` 这个单元里没有调用方

## 第 219 行 `kernel/bpf/trampoline.c:1321 __update_prog_stats`

- 签名：`A|arg:u64_stats_add#1|duration`
- **结论：断点**（窄构建（arm）未编入这一行（缺配置））
- 窄构建：未定位（窄构建（arm）未编入这一行（缺配置））
- 宽构建 arm64（单元 `kernel/bpf/trampoline.c`）：`duration` u64（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：断点 `include/linux/u64_stats_sync.h:97` 传给 atomic_long_add()（超出深度）的第 0 个实参（传给 u64_stats_add() 的形参 val）

## 第 220 行 `kernel/rcu/tree.c:2621 rcu_do_batch`

- 签名：`A|assign:tlimit|local_clock()+rrn`
- **结论：完整：候选**（可达；首个有意义的消费点：真值判断）
- 窄构建 arm（单元 `kernel/rcu/tree.c`）：`local_clock ( ) + rrn` u64（64 位）→ long（32 位）：窄化
  - 可达性：可达（绝对纳秒时钟，开机约 2.1 秒 后超过 31 位）
  - 消费点：真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）
  - 消费点：比较 `kernel/rcu/tree.c:2566` local_clock ( ) >= tlimit（传给 rcu_do_batch_check_time() 的形参 tlimit）
  - 消费点：真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）
- 宽构建 x86_64（单元 `kernel/rcu/tree.c`）：`local_clock ( ) + rrn` u64（64 位）→ long（64 位）：不窄化
  - 消费点：真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）
  - 消费点：比较 `kernel/rcu/tree.c:2566` local_clock ( ) >= tlimit（传给 rcu_do_batch_check_time() 的形参 tlimit）
  - 消费点：真值判断 `kernel/rcu/tree.c:2562` （传给 rcu_do_batch_check_time() 的形参 tlimit）
- 观察：截断后为 0 时条件翻转

## 第 221 行 `kernel/watchdog.c:664 get_timestamp`

- 签名：`A|return:return|running_clock()>>30LL`
- **结论：断点**（窄构建（arm）未编入这一行（缺配置））
- 窄构建：未定位（窄构建（arm）未编入这一行（缺配置））
- 宽构建 powerpc（单元 `kernel/watchdog.c`）：`running_clock ( ) >> 30LL` u64（64 位）→ unsigned long（64 位）：不窄化
  - 消费点：断点 `kernel/watchdog.c:682` 写入 ，未继续追（update_report_ts() 调用它）
  - 消费点：断点 `kernel/watchdog.c:682` 写入 ，未继续追（update_report_ts() 调用它）
  - 消费点：断点 `kernel/watchdog.c:682` 写入 ，未继续追（update_report_ts() 调用它）

## EC-TR 行（原样保留）

- 第 167 行 `arch/arm/include/asm/pgtable.h:289 __swp_entry`，证据构建 ['arm64', 'riscv']
- 第 173 行 `arch/mips/include/asm/pgtable-32.h:158 pfn_pte`，证据构建 ['riscv']
- 第 174 行 `arch/mips/include/asm/pgtable-32.h:241 __swp_entry`，证据构建 ['arm64', 'riscv']
- 第 184 行 `arch/powerpc/include/asm/nohash/32/pgtable.h:193 __swp_entry`，证据构建 ['arm64', 'riscv']
