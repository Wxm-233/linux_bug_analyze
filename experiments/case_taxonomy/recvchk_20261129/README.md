# 改进第 2 项第 2 轮：发送方检查——传进来的值满不满足接收方的要求（recvchk_20261129）

2026-11-29，Claude。用户：“进第 2 轮”。

- 判据：`criteria.md`（d6a0679e…，写于实现前）；
- 修订 1：`criteria_amendment1.md`（ad11d2af…）。写于 df 第一次运行之后、父版本运行之前，收紧了种子、来源传递、B1 和 B2；
- 冻结代码：`frozen_sha256.txt`。

- 修订 2：`criteria_amendment2.md`（c0ea114c…），用户：“按建议做”。写于看过第 2 轮全部结果之后：去掉 B1，A 的全局标识符只认数组，函数指针按结构体类型解析，A 和 B2 分别量精度。冻结代码 bcce49ad…，修订前的结果在 `out/run2/`。

统计行（修订 2 之后）：模型调用 0；Codex 调用 1（gpt-6.1-sol max 盲审 3 条，额度 25%）；构建 0；新确认缺陷 0；**已在上游有补丁的真实缺陷 1**（virtio_net，df 尚未合入）；新疑点 2（intel_th、mthca，不是跨架构问题）。

## 修订 3 之后的结论（最新）

修订 3 由用户提出：“只留 A 继续改”，判据见 `criteria_amendment3.md`（4b0a403e…）。修订 3a（c87779eb…）是在 df 上第一次运行之后、冻结代码之前补的。冻结代码是 940ea038…，修订 2 的结果在 `out/run3/`。

**这一轮改了什么**：
- 只留 A；
- 只看调用之前、没被覆盖的赋值；
- 接收方自己在别的分支会释放非线性地址时，不报（`vfree`、`iounmap`、`dma_free_coherent` 等）；
- 架构过滤：要求、来源、驱动三者的架构要有交集。
  - 来源：链接符号和全局变量只在 arm64、riscv 上算，kmap 只在 32 位 HIGHMEM 上算；
  - 驱动：读 Kconfig 的 `depends on`；
- 去掉物理地址谓词；
- 全局变量只认本文件声明或 extern 声明的。

**修订 3a 改了什么**：第一次运行时，virtio_net 那条真缺陷被 2c 压掉了。原因是 2c 把接收方里“用 `is_vmalloc_addr` 判断后拒绝”误当成了“能处理非线性地址”，所以把 `is_vmalloc_addr` 一类从 2c 里去掉。

| 关口 | 结果 |
|---|---|
| G0 小夹具 | **29/29** |
| 召回（开发集） | **主口径 2/4，严格口径 2/4**：T1 zswap、T2 btf。T4 随 B2 去掉而丢失，T3 不在 A 的范围内。修订 3 里写的“上限 3/4”有误，只留 A 时上限就是 2/4 |
| 规模 | **df 20 条**；4 个父版本 18～22 条；每个版本约 4 分钟 |
| 精度（df 全部 20 条逐条判） | 可能 4、不可能 16；Codex 对 4 条“可能”全部同意 |
| G4 冻结 | 开始、结束都通过；剩 50G |

**按修订 3 的条件**：召回 2/4 达到，两人都判“可能”的有 4 条，**差 1 条到门槛 5**。不提议接进正式出口，等用户定。

**4 条“可能”**：

| # | 位置 | 跨架构？ |
|---|---|---|
| 10 | `drivers/net/virtio_net.c:5945` 把静态 `&xsk_hdr` 交给 DMA 映射；arm64 的内核映像在 vmalloc 区，映射被拒，AF_XDP 绑定失败（**上游 11-07 已有补丁**） | **是**（arm64、riscv） |
| 5 | `drivers/hwtracing/intel_th/msu-sink.c:77`：`dma_alloc_coherent` → `sg_set_buf` | 否（VT-d 翻译时） |
| 6 | `drivers/hwtracing/intel_th/msu.c:1019`：写法同上 | 否 |
| 7 | `drivers/infiniband/hw/mthca/mthca_memfree.c:131`：写法同上 | 否（IOMMU 重映射时） |

- **#6 的盲审**：intel_th `msu.c` 这一条这次单独请了 Codex 盲审（`recvchk_blind2`，额度 26%）。另外 3 条用的是修订 2 时的盲审结论（`recvchk_blind`），代码相同。
- **16 条“不可能”**：
  - ceph 6 条：`kvmalloc` 不超过一页时只走 kmalloc；
  - tegra 3 条：仍然不分路径，分配和释放分在 if/else 两支里，修订 3 的覆盖规则管不到；
  - arm64 kvm 2 条：VHE 下 `kvm_share_hyp` 直接返回；修订 3a 的代价；
  - rxe 2 条：有 pmem API 的架构都没有 HIGHMEM；
  - radeon、ibmvscsi、stackdepot 各 1 条。

**和修订 2 比**：

| | 修订 2 | 修订 3 |
|---|---|---|
| A 候选 | 49 条 | 20 条 |
| 可能的比例 | 3/30（10%） | 4/20（20%） |
| 跨架构的那一条（virtio_net） | 在 | 还在 |

**一句话**：A 现在每个版本只出 20 条左右，可以全部人工看。精度约 20%，里面有一个上游已确认的真实 arm64 缺陷。但另外 3 条“可能”都是 IOMMU 相关、不分架构的问题，**跨架构的真阳性只有 1 条**。

## 修订 2 之后的结论

| 关口 | 结果 |
|---|---|
| G0 小夹具 | **18/18** |
| 召回（开发集 T1～T4 的父版本） | **主口径 3/4，严格口径 3/4**：T1、T2、T4 命中。**T1 是改规则后才中的**；T3 因 B1 去掉而消失 |
| 规模 | df 272 条（A 49、B2 223）；父版本 235～264 条；每个版本约 4 分钟 |
| A 精度（df，抽 30/49） | 我判：可能 3、说不清 1、不可能 26；**Codex 对 3 条“可能”全部同意** |
| B2 精度（df，抽 30/223） | 不可能 30 |
| G4 冻结 | 开始、结束都通过；剩 50G |

**按修订 2 的条件**：召回 3/4 达到，但 A 两人都判“可能”的只有 3 条，B2 是 0 条，都不到 5 条。所以**不提议接进正式出口，等用户定**。

### 三个命中（父版本上自动报出，严格口径）

| # | 报出的行 |
|---|---|
| T1 zswap | A：`mm/zswap.c:1089` `zswap_decompress` 调用 `sg_init_one(&input, src, …)`。`src` 来自 `zpool_map_handle`，经 `struct zpool_driver` 的 `.map` 解析到 zsmalloc 的 `zs_zpool_map`，最终来自 `kmap_atomic` |
| T2 btf | A：`kernel/bpf/sysfs_btf.c:24` 调用 `virt_to_phys(__start_BTF)`，参数是链接符号 |
| T4 hugetlb | B2：`hugepagesz_setup`、`default_hugepagesz_setup` 调用 `hugetlb_add_hstate`、`size_to_hstate` 之前没检查 `hugepages_supported()` |

### A 判“可能”的 3 条

| # | 位置 | 说明 | 跨架构？ |
|---|---|---|---|
| A#16 | `drivers/net/virtio_net.c:5945` `virtnet_xsk_pool_enable` 把静态的 `&xsk_hdr` 交给 `virtqueue_map_single_attrs` | arm64 的内核映像在 vmalloc 区，映射被拒，WARN 之后 AF_XDP 绑定以 -ENOMEM 失败。**上游 2026-11-07 已有补丁**（Haishuang Yan，`[PATCH net 1/2] virtio_net: Don't DMA map the kernel image for the AF_XDP TX header`），df 里是旧代码，尚未合入 | **是**（arm64） |
| A#10 | `mthca_alloc_icm_coherent` 把 `dma_alloc_coherent` 的结果交给 `sg_set_buf` | 经 IOMMU 重映射时拿到的是 vmap 地址，开 `DEBUG_SG` 时 BUG；不开时 `virt_to_page` 也会取错页 | 否（任何走 dma-iommu 重映射的平台） |
| A#5 | `intel_th/msu-sink.c` 写法相同 | 在启用 VT-d 翻译的 x86 上同理 | 否 |

- Codex 盲审在空目录里运行，记录在 `模型调用测试/codex/2026-11-29_recvchk_blind/`，结论在 `review/codex_last.txt`。它上网查了上游，并给出了 virtio_net 补丁的链接，我在 lists.openwall.net 上核对过。
- 我的判定在 Codex 盲审之前就冻结了，SHA 是 1d78ebfa…。之后把 Codex 的结论和上游核对补进了 `review/claude_verdicts.json`。

### 错的那些，原因是什么

**A 的 26 条“不可能”**：
- **不分路径（11 条）**：分配和释放成对地出现在不同分支里，例如 `xfrm_hash_free`（7 条）、tegra（2 条）、efi `rsv`（2 条）；
- **只在内核映像本就位于线性映射内的平台上编译的驱动（7 条）**：powerpc 的 swim3、parisc 的 sticore、m68k 的 atafb；
- **把物理地址当成了虚拟地址（3 条）**：`ioremap` 一类；
- **分类器错误（3 条）**：调用之后的赋值也被收进来了（zswap_compress）；全局变量按名字撞上了别处的同名全局数组（snapshot 的 `buffer`）；
- 其余（2 条）：被调函数里先有守卫（arm64 kvm），以及小尺寸的 `kvmalloc` 实际走 kmalloc。

**B2 的 30 条“不可能”**：
- 前提要么已由调用顺序保证，例如 exit 只在 init 成功后调用；
- 要么被调函数自己会检查，例如 amd_pstate、sev；
- 要么根本不是前提，例如申请中断这类操作的结果、自检代码；
- 还有按名字撞上了别的文件里的 static 函数，例如 ataflop、tcrypt。

### 下一步的选项（等用户定）

1. **只留 A，接着改它的三类误报，再量一次**：
   - **按路径**：只看能到达调用处的赋值；释放和分配要在同一路径上；
   - **按驱动可编译的架构过滤**：读 Kconfig 的 `depends on`，例如 swim3 只在 PPC_PMAC 上编译；
   - **分类器的两个错**：调用之后的赋值不算；全局数组和本文件的声明对上。
   
   A 一共只有 49 条，改完可以逐条看全部。
2. **去掉 B2**：抽查 30 条全错，“同子系统里别处先查了前提”这条规律太弱。T4 能中靠的是 hugetlb 这个特例。
3. **把 intel_th、mthca 两条记为疑点**：它们不是跨架构问题，要不要处理由用户定。virtio_net 已经有人报过，不再报。

---

以下是修订 2 之前（第 2 轮原始）的记录，结果在 `out/run2/`。

统计行：模型调用 0；Codex 调用 0（没有判“可能”的，按判据不做盲审）；构建 0；新确认缺陷 0；新疑点 0。

## 结论（修订 2 之前）

| 关口 | 结果 |
|---|---|
| G0 小夹具 | **15/15** |
| G1 召回（开发集 T1～T4 的父版本） | **主口径 2/4，严格口径 2/4**：T2、T4 命中；T1 没中（函数指针没解析）；T3 按评测口径不算（预期之内） |
| G2 规模 | df 2650 条（A 223、B1 2204、B2 223）；4 个父版本各 2716～2825 条；每个版本约 3 分钟（导出源码约 10 秒，不构建） |
| G3 精度（df，随机 30 条） | **可能 0、不可能 30**；样本里 B1 有 27 条 |
| G4 冻结 | 开始、结束都通过；父版本导出目录跑完都删了，剩 50G |

**按判据第四节**：G1 达到 2/4，但 G3 判“可能”的是 0 条，不到 5 条。所以**不提议接进正式出口，等用户定**。

**一句话**：
- **召回**：方法能在修复前的版本上，自动报出 4 个目标里的 2 个，另有 1 个报在了正确的地方但不计分；
- **精度**：df 上的候选几乎都是 B1 的噪声。B1 这种检查方式本身站不住。

## 三种检查各是什么（说人话）

- **A 地址类别**：接收方要求传入线性映射地址，例如 `virt_to_phys`、`sg_init_one`、`free_pages`。发送方传的却可能是：
  - 链接符号，如 `__start_BTF`；
  - 全局变量的地址；
  - `vmalloc`、`kmap`、`ioremap` 一类的结果，或者会返回这类结果的函数。
- **B1 静默前提**：某个架构的接收方在前提不成立时什么都不做，却返回成功（只有部分架构这样，即第 1 轮的标记 c）。发送方调用之前没检查这个前提。
- **B2 前提守护的操作**：函数 F 先检查前提，再做操作 X；同一子系统里另一个函数直接做 X，没检查前提。

## G1：四个目标

| # | 修复（正样本） | 结果 | 报出的行 |
|---|---|---|---|
| T1 | 9c500835f279 zswap（270700dd06ca） | **没中** | 无 |
| T2 | 2e2713ae1a05 btf（a539e2a6d51d） | **中**（严格） | A：`kernel/bpf/sysfs_btf.c:24` `btf_sysfs_vmlinux_mmap` 把链接符号 `__start_BTF` 传给 `virt_to_phys`；arm64、riscv 要求线性映射地址 |
| T3 | 532b53cebe58 secretmem（1507f51255c9） | 不计分 | B1：`secretmem_fault` 调用 `set_direct_map_invalid_noflush` / `_default_noflush` 之前没查 `can_set_direct_map()`，`secretmem_free_folio` 也一样，共 3 条 |
| T4 | b02019169284 hugetlb（c2833a5bf75b） | **中**（严格） | B2：`hugepagesz_setup`、`default_hugepagesz_setup` 调用 `hugetlb_add_hstate`、`size_to_hstate` 之前没查 `hugepages_supported()`，而 `hugetlb_init` 先查了再调，共 4 条 |

- **T1 丢在哪**：
  - zswap 的 `src = zpool_map_handle(...)` 要经 `zpool->driver->map(...)` 这个函数指针，才能接到 zsmalloc 的 `kmap_atomic`；
  - 父版本全树里写成 `.map = 函数` 的初始化目标有 **402 个**，超过判据定的 100 个上限，所以这个字段没被解析；
  - 按字段名解析太粗。要改成按结构体类型解析（只看 `struct zpool_driver` 的 `.map`），这是规则冻结之后才看到的，留给后续。
- **T3**：违反的地方报对了，但修复加在 `secretmem_init` 和 `memfd_secret` 里，评测按修复所在函数算，所以不计分。写判据时就预期到了。

**说明**：T1～T4 属于分析集，也就是开发集。设计时我看过它们的修复说明和父版本代码，所以 2/4 不能当成泛化能力。

## G3：df 上的抽查为什么全是“不可能”

抽样集 `sample.json`（923a713f…），判定 `review/claude_verdicts.json`（9864487b…）。

- **B1 占了 df 候选的 83%**：
  - 光是 powerpc 的 `iounmap`（`!slab_is_available()` 时什么都不做）就有 1904 条；
  - 样本里 B1 有 27 条，全判“不可能”。架构接收方里“静默什么都不做”，**绝大多数是“这个平台上本来就不用做”**，不是 T3 那种“做不到却假装成功”。例如：
    - 一致性 icache 上不用刷 dcache；
    - 没有内存加密时，加密是空操作；
    - 4 级页表下折叠 pgd；
    - 启动早期的 `iounmap`。
  - 这两种从语句形态上分不出来。
- **A 的 3 条也判“不可能”**：
  - swim3 只在 powerpc 上编译，powerpc 内核映像在线性映射内；
  - 另 2 条是分类器的错：把全局**指针**变量（`extern char *__kfence_pool`、`kfence_metadata_init`）当成了全局数组。
- **随机样本几乎没抽到 A 和 B2**，所以它们的精度这次没有量到。

## 下一步的选项（等用户定）

1. **去掉 B1**：它在 df 上贡献 2204 条，抽查 27 条全是不可能。T3 这种“静默成功”的缺陷，需要知道这个操作的目的，文本规则做不到。
2. **修 A 的两处已知问题，再单独量 A 和 B2 的精度**：
   - 全局标识符只认数组，指针不算；
   - 函数指针按结构体类型解析，T1 有望因此命中。改完在 df 上分别抽 A、B2 各 30 条（不到 30 条就全看）。
   - **说明**：这是看到结果之后的改动，要写修订，T1 的召回也要注明是改后的数。
3. **到此为止**：这一项的结论是“提取要求可以做（第 1 轮），发送方检查在开发集上能命中一半，但精度没量出可用的数”。转去做第 3 项（状态失配的路径判断）。

我的建议是 **2**：A 的 223 条和 B2 的 223 条都不多，可以逐条看。T2、T4 两个命中也正好来自 A 和 B2。

## 文件

- `recvchk.py`：`fixtures | df | parent <版本> | recall | sample | g4`，WSL 下运行，只读导入 `recvreq_20261129/recvreq.py`；
- `fixtures.py`、`run_parents.sh`；
- `out/<版本>/`：`cands.json`、`stats.json`；
- `out/df_run1/`：修订 1 之前的 df 结果；
- `out/recall.json`；
- `sample.json`、`review/claude_verdicts.json`、`g0.json`、`g4.json`、`result.json`；
- `logs/`：其中 `run_lookup_bug/` 是第一次父版本运行的日志。那次按正样本提交查 T1～T4，一个都没找到，没有产出结果，修好查找后重跑。
