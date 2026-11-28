# 动态验证方案：C113（主表 220 行，`kernel/rcu/tree.c` 的 `long tlimit`）

写于运行之前。任务单 `taskcard/00220.json` 已冻结（`taskcard_sha256.txt`），验证结束前不打开。

## 为什么选它

判据八要“第一条”满足条件的新簇。三条完整待核线索在两榜里的先后：基线 C111(4)、C113(6)、C117(10)；新榜 C111(5)、C117(7)、C113(10)。

- C111（BPF 运行时间统计）：现有 32 位镜像（arm widearm2）没开 `BPF_SYSCALL`，要新增配置档，就得改共享的 `tools/kbuild/profiles.json`，超出本轮允许的改动范围。留给用户定。
- C117（riscv 休眠恢复失败路径）：要让 `swsusp_arch_resume` 在恢复时失败，QEMU 里没有现成的触发办法。
- C113：现有镜像就够（下表），QEMU 能走到。所以是两榜里第一条满足条件的。

## 要验证的说法

32 位上 `tlimit = local_clock() + rrn` 被截成 32 位有符号数，再和 u64 的 `local_clock()` 比较。设批次开始时 `x = (local_clock() + 3 000 000) mod 2^32`：

- **正窗口**（x < 2^31）：tlimit 是个很小的正数，第一次检查（每 32 个回调查一次）就判超时 → 只要就绪回调 ≥ 32，这一批恰好处理 32 个就停；
- **负窗口**（x ≥ 2^31）：tlimit 符号扩展成接近 2^64，永远不超时 → 只受数量上限（blimit）约束，一批可远超 32。

64 位上 long 是 64 位，时间上限正常（3 ms），批次大小和窗口无关。

## 做法

- 镜像（`kbuild.py get` 复用，不新建）：
  - 测试：`df2908090cda arm widearm2`（multi_v7 + LPAE，TREE_RCU、SMP、RCU_TRACE、EVENT_TRACING、TMPFS 都已开）；
  - 对照：`df2908090cda x86_64 wide2`（同样有 TREE_RCU、RCU_TRACE、EVENT_TRACING）。
- QEMU（TCG）：2 个 CPU、1G 内存；启动参数加 `rcutree.blimit=1000`，让每批都走设置 tlimit 的分支（bl > 100），`rcu_resched_ns` 用默认 3 ms。
- /init（无 libc 的静态程序，arm 用 clang 交叉编译；x86_64 用 gcc 静态编译，同一份源码）：挂 proc、sysfs、tracefs、tmpfs；打开 `rcu:rcu_batch_start`、`rcu:rcu_batch_end`（后者过滤 `callbacks_invoked > 0`）；循环 16 轮：在 tmpfs 建 20000 个文件再全部删掉（inode 释放走 `call_rcu`）；最后把 trace 打到串口并关机。
- 分析（`analyze.py`）：同一 CPU 上 batch_start 和随后的 batch_end 配对，用 start 的时间戳（trace 默认时钟就是 local_clock）算 x，去掉离窗口边界 10 ms 以内的批次。

## 判定（预先写定）

- **确认**：arm 上
  1. 正窗口里 CBs-invoked > 32 的批次为 0，且恰为 32 的批次 ≥ 5；
  2. 负窗口里 CBs-invoked > 32 的批次 ≥ 5；

  并且 x86_64 对照上正窗口里 CBs-invoked > 32 的批次 ≥ 5。
- **不支持**：arm 正窗口里出现 > 32 的批次（不在边界附近），或者两窗口分布没有差别。
- **无法判定**：批次太少（任一格不足 5）或运行失败；记录原因，不改判据重跑，最多把轮数加倍再跑一次并如实记下。

结果只写本目录，不登记 `confirmed_bugs.md`、不对外报告，由用户决定。
