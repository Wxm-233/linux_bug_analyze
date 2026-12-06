# `b1width_20261206` — Plan 20 第 3 轮（待办 3）：B1 公共层跨构建位宽差分小试

> **结论**：**触发冻结止损线（`B1_SIDECAR_ONLY_HONEST_STOP`）——B1 仅保留为默认关闭的实验旁表模块（[`static_analyzer/b1_width.py`](../../../static_analyzer/b1_width.py)），不合入主线活跃表**；**0 次新增模型调用、0 次新增内核构建（原预算 0～2 次，提前证伪省下 2 次构建）、旧参考 0 改动**。
> **冻结判据**：[`criteria.md`](criteria.md)（SHA256 `076415f5f110515d2a59c6c10f0ffa574a025e1ae761c900b87c10e152073eee`，无修订）。
> **代码哈希**：[`code_sha256.txt`](code_sha256.txt)；**机读结果**：[`result.json`](result.json)；**全量扫描清单**：[`out/b1_df_scan.json`](out/b1_df_scan.json)。

---

## 1. 两个硬事实与止损依据（G0 & G1）

### 事实一（G0 预检，`121f9fd1c308`）：`P2_W_dmacma` 不存在 `arm` vs `arm64` 成对构建依据（省下 2 次构建）
在启动任何构建前，对 `121f9fd1c308` 源码与归档 `.config` 做的机读核验确认：
1. `P2_W_dmacma`（`kernel/dma/contiguous.c`）的两个目标函数 `early_numa_cma()`（L140–169）与 `dma_numa_cma_reserve()`（L200–232）均被 `#ifdef CONFIG_DMA_NUMA_CMA` 包裹，而 `kernel/dma/Kconfig:195` 写明 `config DMA_NUMA_CMA depends on NUMA`；
2. Linux `arch/arm` **根本没有定义 `config NUMA`**，且归档的 `121f9fd1c308_arm_widearm2_-.config` 与 `121f9fd1c308_arm64_widemte2_-.config` 均未开启 `CONFIG_DMA_NUMA_CMA`（`# CONFIG_DMA_NUMA_CMA is not set`）；
3. 核查全核所有架构：`x86`（`depends on X86_64`）、`powerpc`（`depends on PPC64`）、`loongarch`（`depends on 64BIT`）、`sparc`（`depends on SPARC64`）、`mips`（`SYS_SUPPORTS_NUMA` 仅限 64 位 `LOONGSON64`/`SGI_IP27`）、`arm64`/`s390`（纯 64 位）、`rv32`/`sh`（无 `PHYS_ADDR_T_64BIT`）——**全核不存在任何一个 32 位架构可同时开启 `CONFIG_DMA_NUMA_CMA` 与 `CONFIG_PHYS_ADDR_T_64BIT`**；
4. 因此，`P2_W_dmacma` 的真正主缺陷（`dma_numa_cma_reserve`：`phys_addr_t (64) → int (32)`）在所有可编译它的 64 位 NUMA 架构上位宽完全相同，属于 **B2 通用等宽截断** 而非 B1 跨构建位宽分化；`early_numa_cma`（`memparse → unsigned long`）在所有 64 位 NUMA 构建上为 `64→64` 无截断，而在 `arm` 上根本未编入。

### 事实二（G0 夹具 14/14 PASS）：原型实现本身验证过关，B2 等宽截断 0 误收
- 在 [`static_analyzer/b1_width.py`](../../../static_analyzer/b1_width.py) 实现完整的 libclang 跨构建配对分析器（`arm` 64→32 且 `arm64` 64→64，复用 `ws_consumer` 3 层消费点追踪 + `回写宽类型` 消费点）。
- **14/14 配对单元夹具全部通过**：合成 `P2` 形态阳性用例（`memparse → unsigned long → phys_addr_t`）准确命中并标出 `回写宽类型`；**通用等宽截断阴性对照**（`P1_W_trace` 的 `u64→unsigned int`、`P2` 的 `phys_addr_t→int`）**0 误收**；位掩码、右移、bool、纯打印与上限守卫阴性对照全部 0 误收；第 2 轮主线套件 0 回归。

### 事实三（G1 整版实测，0 新增构建）：全树 2,501 个共享公共层单元产出 52 个唯一 B1 族，超过 `≤ 20` 冻结止损线
直接复用盘上已有的 `df2908090cda` 完整编译树（`df2908090cda_arm_widearm2` vs `df2908090cda_arm64_widemte2`，耗时 211.6 秒，0 新增构建），完整漏斗如下：

| 漏斗阶段 | 数量 | 说明 |
|---|---:|---|
| 共享公共层 `.c` 编译单元 | **2,501** | `arm` 解析 2,500（出错 1） |
| `arm` 侧公共调用返回 64→32 原始窄化 | **255** | 排除 `arch/` 定义，与 `WS` 正交 |
| 过滤：`bool` / 显式强转 / 表达式放得下 / 上限守卫 / 无下游消费 | **-139** | `-1 / -19 / -1 / -6 / -112` |
| 送入 `arm64` 配对核验的 `arm` 存留候选 | **116** | 涉及 70 个 `.c` 单元，70/70 解析成功 |
| 剔除：`arm64` 未匹配 / **B2 等宽截断拒收** | **-6 / -52** | 跨构建差分精准拦下 52 条 B2 等宽截断 |
| **最终 B1 位宽分化合格行 / 唯一族** | **58 行 / 52 族** | **超过冻结上限 `≤ 20` 族 → 触发诚实止损** |

---

## 2. 止损后诊断剖析（诚实注明：仅供后续研究参考，不用于改写 G1 关口）

1. **为什么超出 20 族上限？**
   - 58 行中 **`call_arg` 占 31 行**（其中 19 行是 `resource_size(res) → size_t` 直接传给 `ioremap`/`devm_memremap`，常规 MMIO BAR 远小于 4GB；另有 `u64_stats_read → u64_stats_add` 3 行、`inode_query_iversion → vfat_d_version_set` 3 行、`i_size_read → ext4_xattr_inode_free_quota` 2 行），**`return` 占 8 行**（`simple_strtoul`/`simple_strtol` 调 `simple_strtoull` 等接口约定窄化）。
2. **B1 机制本身的信号价值（旁表记录）**：
   - 在 **19 行 `assign`/`var_init`（18 个唯一族）** 中，B1 在完全不依赖 `arch/` 边界的前提下，**自动复现了我们此前独立确认/登记的两处真实 32 位截断缺陷**：
     - `kernel/crash_core.c:488 crash_shrink_memory`（`low_size = crash_resource_size(&crashk_low_res)`，即已合入上游 `1d33d7e3c786` 的 **`B-2026-11-28-2`**）；
     - `kernel/rcu/srcutree.c:1257 srcu_should_expedite`（`t = ktime_get_mono_fast_ns()`，即已登记的 **`B-2026-11-28-1`**）。
   - 同时在 `call_arg` 旁表中发现 3 处值得日后单独核查的 `arm` LPAE 物理地址窄化线索（未验证、不登记 `B-*`）：`drivers/tee/optee/protmem.c:175` 与 `drivers/tee/tee_heap.c:429`（`gen_pool_free(..., sg_phys(sg), ...)`）、`drivers/firmware/efi/efi-init.c:115`（`efi_to_phys(...)`）。

---

## 3. G2 准入裁定与 G3 纪律核验

- **G2 准入裁定**：严格执行冻结止损线，**不截断前 20 假装达标，B1 不合入主线活跃表**，仅保留为默认关闭的实验旁表模块 `static_analyzer/b1_width.py`；第 2 轮主线活跃队列（Top 35 / Top 99 与全部已知/未见命中）**零影响、零反弹**。
- **G3 纪律**：0 次新增模型调用、0 次新增内核构建；`criteria.md` 与 7 份冻结旧参考 0 改动；临时生成的 `cc_arm.json`/`cc_arm64.json` 已清理；`/root/repos/linux` 保持 `df2908090cda` 工作树完全干净。
