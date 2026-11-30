# 修订 3：第 1 轮再补做（1c），修标记 (b) 的“架构定义的谓词”

2026-11-29，Claude，写于改代码之前。

用户：“先修 b 再抽”。

## 起因

1b（修订 2）的 G2 有两个数：
- **按判据原文**：27/30；
- **按两轮一致的口径**（进集合的标记也要成立）：23/30。

标记 b 不成立的有 4 条，原因是两处判断太宽：

1. **字符串函数被当成架构谓词**：`strcmp`、`strlen`、`strchr` 在 arch/ 下有优化版本，但各架构的语义由 C 库约定，完全相同。集合里只带 b 的 3975 条中，有 550 条只靠这类函数进来。
2. **“可被架构覆盖”的判断太宽**：
   - 原来的判断是：定义外层任何 `#if` 里出现 ARCH，就算可覆盖；
   - `ptrace_get_syscall_info_op` 只在 `kernel/ptrace.c` 定义，外层是 `CONFIG_HAVE_ARCH_TRACEHOOK` 一类的开关。这个开关决定的是“这段公共代码编不编”，不是“由架构替换”，却被当成了可覆盖。

## 改动（只改“哪些名字算架构定义的谓词”，其余不变）

### 1. 语义由约定固定的函数族，不算架构谓词

这几族函数在各架构上的实现不同，但语义是约定好的，要求的内容不随架构变：
- **字符串和内存**：`strlen`、`strnlen`、`strcmp`、`strncmp`、`strcasecmp`、`strncasecmp`、`strchr`、`strrchr`、`strnchr`、`strstr`、`strnstr`、`strcpy`、`strncpy`、`strscpy`、`strlcpy`、`strcat`、`strncat`、`strlcat`、`strspn`、`strcspn`、`strpbrk`、`strsep`、`strim`、`strchrnul`、`memcmp`、`memcpy`、`memmove`、`memset`、`memchr`、`memchr_inv`、`memscan`、`bcmp`、`kstrto*`、`sscanf`、`sprintf`、`snprintf`、`scnprintf`；
- **位操作**：`test_bit`、`set_bit`、`clear_bit`、`change_bit`，它们的 `test_and_*`、双下划线和 `_lock` 变体，`find_*_bit`、`ffs`、`fls`、`__ffs`、`__fls`、`fls64`、`hweight*`；
- **原子操作**：`atomic*`、`arch_atomic*`、`cmpxchg*`、`xchg*`。

### 2. “可被架构覆盖”只认“架构没提供时才用这份”的写法

定义必须处在否定分支里，以下三种都算：
- `#ifndef X`；
- `#if !defined(X)`；
- `#ifdef X` 或 `#if defined(X)` 的 `#else` 分支。

并且 X 必须是下面两种之一：
- 函数名本身；
- 架构选择用的开关：以 `__HAVE_ARCH_`、`CONFIG_ARCH_HAS_`、`CONFIG_HAVE_ARCH_`、`ARCH_HAS_` 开头。

不在这种分支里的公共定义，不算可覆盖。比如定义在 `#ifdef CONFIG_HAVE_ARCH_TRACEHOOK` 里，就不算。

### 3. 有不可覆盖的公共定义的名字，不算架构定义的

一个名字只要在公共层有一份不可覆盖的定义，即使在 arch/ 下也有同名定义，也不算架构定义的谓词。例如 `min`，第 1b 轮 b 的谓词里它排第 20。

### 4. 标记 (c) 的通用默认

“有通用默认实现”同样按第 2 条判断，不再看 `#if` 里有没有 ARCH。

### 5. 小夹具

新加三个反例，原有的全部仍要通过（其中 F7 用的是 `#ifndef CONFIG_ARCH_HAS_...`，按第 2 条仍算可覆盖）：
- 字符串函数的条件，不带 b；
- 只在 `#ifdef CONFIG_HAVE_ARCH_...` 里的公共定义，不算架构谓词；
- 有不可覆盖的公共定义、arch/ 下也有同名定义的宏，不算架构谓词。

### 6. 重新抽样

- **种子换成 20261201**；
- 先冻结抽样集，再判定；
- **判定口径定为一致口径**：要求对、传递链成立，并且进集合的标记成立。门槛仍是 ≥ 27/30；
- G3 和往下走的条件不变。

### 7. 保留 1b 的结果

1b 的结果移到 `out/run3/`。
