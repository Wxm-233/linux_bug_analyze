# 修订 1：在 df 上跑通后、冻结前，收紧种子、来源传递、B1 和 B2

2026-11-29，Claude。

写于第一次在 df 上运行之后，**还没在任何父版本上运行**。按判据第二节，规则要在看父版本结果之前冻结；这次修订属于冻结前的调整。但它改了判据里写明的规则，所以单独记下来。

**另要说明**：这些调整是看了 df 上的候选分布做的。G3 的 df 抽查因此会偏乐观，README 里要写明。

## 起因（df 第一次运行，结果在 `out/df_run1/`）

候选共 4688 条：A 210、B1 2380、B2 2098。

1. **种子写得太宽**：
   - `vmalloc\w*`、`ioremap\w*` 匹配到了 `vmalloc_to_page`（返回 `struct page *`），也匹配到了 `ioremap_change_attr`（返回 int）一类；
   - “返回非线性地址的函数”又按返回表达式里**任何一处**调用传递，结果扩散到 20366 个函数。
2. **B1 的 2380 条里，1904 条是 powerpc `iounmap` 的 `!slab_is_available()`**：
   - 这是启动早期的前提。调用方靠的是自己所处的阶段，不是检查；
   - 判据写 B1 时用的例子 T3，是“只有部分架构静默不做”的情形（第 1 轮的标记 c），B1 却对全部静默前提都查了。
3. **B2 的大头是测试和自检代码**，例如 `debug_vm_pgtable` 的 `pmd_basic_tests`：
   - 它们守护的是 `pmd_mkdirty` 一类的通用页表操作，不是本模块自己的操作；
   - 判据的例子 T4 里，`hugetlb_add_hstate` 和 `hugetlb_init` 在同一个文件。

## 改动

1. **种子改成精确的名单**（地址分配和映射函数，以及它们的 `_noprof` 变体）：
   - `kmap`、`kmap_atomic`、`kmap_local_page`、`kmap_local_folio`、`kmap_local_page_try_from_panic`；
   - `vmap`、`vm_map_ram`；
   - `vmalloc`、`vzalloc` 及其 `_node`、`_user`、`_32`、`_32_user`、`_huge`、`_array` 变体，`vcalloc`、`__vmalloc`、`__vmalloc_node`、`__vmalloc_node_range`；
   - `kvmalloc`、`kvzalloc` 及其 `_node`、`_array` 变体，`kvcalloc`、`kvrealloc`；
   - `ioremap` 及其 `_wc`、`_uc`、`_cache`、`_prot`、`_np`、`_wt`、`_encrypted` 变体，以及对应的 `devm_` 版本；
   - `memremap`、`devm_memremap`、`execmem_alloc`、`module_alloc`。
2. **来源只看表达式的“头”**，赋值右侧、`return` 表达式和发送方的实参都按这条判断：
   - 去掉类型转换和括号后，按顶层的 `?:` 拆成几支，每支只看：
     - 最外层是调用 `f(…)` 时，看 f；
     - 最外层是 `->字段(…)` 时，看字段；
     - 是左值或“左值 ± 偏移”时，看这个左值的来源。
   - 表达式里面嵌套的调用不再算。
3. **B1 只查带标记 c 的静默前提**，即同名函数只有部分架构有这个静默分支。
4. **B2 只看前提函数 F 所在文件里定义的操作 X**。X 被调用不超过 20 处的条件保留。
5. **夹具**：
   - 加反例：`vmalloc_to_page` 不是种子；只有嵌套调用含种子的表达式不算；不带 c 的静默前提不报；X 不在 F 的文件里的不报；
   - 原有的 11 个仍全部通过。
6. **重跑 df 后冻结**：重跑 df，记下 `recvchk.py` 的 SHA256，然后才跑父版本。
