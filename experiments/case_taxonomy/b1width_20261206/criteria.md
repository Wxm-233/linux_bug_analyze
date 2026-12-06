# `b1width_20261206` 冻结判据（Plan 20 第 3 轮：B1 公共层跨构建位宽差分小试）

> **定位**：Plan 20 第 3 轮（待办 3）。检验 B1（公共层之间、由跨架构构建位宽差异导致的窄化截断）的真实供给规模与静态成立率，**主线默认关闭**，严格执行数量与精度止损线。
> **预算与约束**：**0 次新增模型调用、0 次新增内核构建**（预算上限 0～2 次；经运行前 Kconfig 与存档核查，`121f9fd1c308` 上 `P2_W_dmacma` 目标函数被 `#ifdef CONFIG_DMA_NUMA_CMA` 包裹，而 Linux `arch/arm` 无 `config NUMA` 且全核无 32 位架构可同时开启 `DMA_NUMA_CMA` 与 `PHYS_ADDR_T_64BIT`，故不浪费 2 次构建重编 `121f9fd1c308`，直接复用盘上已有的 `df2908090cda` `arm` `widearm2` + `arm64` `widemte2` 完整编译树共 2,548 个共享公共层单元开展整版实测）；0 行修改任何旧实验目录。

---

## 1. B1 形式化规格（`static_analyzer/b1_width.py`，主线默认关闭）

1. **成对构建与共享范围**：
   - 窄侧构建：`df2908090cda_arm_widearm2`（`32-bit unsigned long`、`CONFIG_ARM_LPAE=y`、`CONFIG_PHYS_ADDR_T_64BIT=y`）；
   - 宽侧构建：`df2908090cda_arm64_widemte2`（`64-bit unsigned long`、`CONFIG_64BIT=y`、`CONFIG_PHYS_ADDR_T_64BIT=y`）；
   - 仅分析**同时在两侧编译且排除 `arch/`/`scripts/`/`tools/`/`usr/`/`samples/`** 的公共层 `.c` 编译单元中、同源位置 `(file, func, line)` 均参与编译的函数。
2. **跨构建位宽分化窄化判定（严格排除 B2 通用等宽截断）**：
   - 入口限于公共层调用点 `callee(...)`（排除已有架构边界 `WS` 覆盖的 `arch/` 定义接口）的返回值流向更窄目标（变量初始化、赋值、函数实参或返回值）：
   - **窄侧（`arm`）**：`src_bits == 64` 且 `dst_bits < src_bits`（典型如 `64 → 32`，例如 `u64`/`unsigned long long`/`phys_addr_t`/`resource_size_t`/`dma_addr_t`/`loff_t`/`sector_t` 落入 `unsigned long`/`long`/`size_t`/`ssize_t`）；
   - **宽侧（`arm64`）**：同一源码位置的解析类型满足 `src_bits <= dst_bits`（即 `64 → 64`，**不发生位宽窄化**）；
   - **B2 严格拒收**：两侧均发生等宽截断（如 `u64 → u32`、`phys_addr_t → int`、`u64 → unsigned int`）**严格 0 误收**。
3. **值域、位掩码与下游高位依赖消费过滤（复用 `ws_consumer` 3 层思想）**：
   - 排除 `_Bool`/`bool` 目标；
   - 排除显式低位掩码/高位移位截断后必然放得下目标位宽的表达式（如 `& 0xffffffff`/`& 0xfff`、`>> k` 且 `src_bits - k <= dst_bits`、`% C` 且 `C <= 2^dst_bits`）；
   - 排除窄化前已有显式上限检查/夹紧（`> ULONG_MAX`、`>> 32`、`overflows_type`、`min_t`/`clamp_t` 目标为 `unsigned long`/`size_t`）；
   - 排除纯日志/调试/打印输出（`printk`/`pr_*`/`dev_*`/`seq_printf`/`WARN*`/`BUG*`/`trace_*`）；
   - **必须存在同单元（深度 ≤ 3、带环保护）的高位依赖消费点**：语义消费（`比较`、`下标`、`累加`、`位域写入`）或 **回写/传入 64 位更宽目标**（`回写宽类型`：窄化后的 32 位值又被写入/传回 64 位 `u64`/`phys_addr_t`/`resource_size_t`/`loff_t`/`dma_addr_t` 变量、结构体成员、数组元素或函数实参）。

---

## 2. 验收关口与止损线（G0–G3，严格对齐 Plan 20 第 3 轮）

- **G0（`P2_W_dmacma` 配对前提核验 + 独立单元夹具）**：
  - 机读归档 `121f9fd1c308` 上 `P2_W_dmacma` 的 Kconfig 依赖与存档 `.config` 核查证据；
  - 新增 **≥12 项**纯 C/libclang 单元夹具全过：含合成 `P2` 形态阳性对照（`memparse → unsigned long → phys_addr_t` 在 `arm` 截断、`arm64` 保持，验证命中转换与回写宽类型消费点）、**通用等宽截断阴性对照（`u64→u32`、`phys_addr_t→int`、`P1_W_trace` `u64→unsigned int`）0 误收**、位掩码/右移/bool/纯打印/上限守卫阴性对照 0 误收、以及主线既有模块 0 回归。
- **G1（`df2908090cda` 整版 B1 漏斗统计与数量止损）**：
  - 在 `df2908090cda` 全部 2,548 个共享公共层编译单元上完成扫描，输出逐层漏斗计数与完整合格族清单；
  - **数量止损线**：全树新增合格族 **≤ 20**（**超过 20 立即止损，不截取前 20 假装达标**）。
- **G2（全量源码核审与主线准入裁定）**：
  - 若合格族 ≤ 20，逐族核查 `/root/repos/linux` 源码（`双审关：未验（单审）`，证据不足单列），要求：至少 **1 个独立族静态成立**、**成立率 ≥ 50%**、**证据不足 ≤ 25%**，且接入后 Top 35/Top 99 反证负担均不高于第 2 轮、原命中零丢失；
  - **止损裁定**：只要出现以下任一情形——(a) `P2` 无成对构建证据；(b) 全树合格族 > 20；(c) 成立率 < 50%；(d) 证据不足 > 25%——即按冻结判据如实记录对应止损原因，**B1 仅保留为默认关闭的实验/旁表模块，不合入主线活跃表**。
- **G3（纪律）**：0 次新增模型调用、0 次新增内核构建、全部冻结旧参考 0 改动、`/root/repos/linux` 保持 `df2908090cda` 干净。
