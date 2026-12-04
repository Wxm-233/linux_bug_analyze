# 第十六次规划第 2 轮：P1、XV 105 行的逐构建处理和按架构数排序（perbuild_20261201）

2026-12-01，Claude，写于实现之前、任何新运行之前。用户：“做第 2 轮”（`plan16_20261201/README.md` 第三节第 2 轮）。不调用大模型，不构建内核（只在现有构建树上编小探针）。

## 零、写判据前已核对的事实（只读）

- 正式主表 `outfix_20261201/out/table.json`（301 行）。P1 51 行、XV 54 行，共 105 行；按 `sig` 取最终的叶子接口共 **35 个**：要求 present 的 26 个（读接口如 `pte_pfn`、`pmd_dirty`，改写接口如 `pte_mkold`、`pte_mkwrite_novma`），要求交换格式项的 9 个（`pte_swp_soft_dirty`、`pte_swp_exclusive`、`pmd_swp_mkuffd` 等）。
- `encrank_20261115` 的编码表覆盖其中 17 个接口（`table.json` 的 24 个里），用的是各架构 **defconfig**（arm 是不开 LPAE 的 `multi_v7_defconfig`），而主线 arm 构建开 LPAE，编码不同，不能直接搬。它的探针方法：构造各种非 present 项（交换、三种迁移、两种 device-private、device-exclusive、uffd 标记，及带软脏、exclusive、uffd 位的变体），对接口调用一次，编成 LLVM IR 读常量结果；读接口读出 1（`pfn` 是读不对 P）算“读错”，改写探针看值变没变（变了算“改坏”）；和 p1dyn 实测 10/10 一致。
- df 的 5 个主构建树都在（`/root/work/kbuild/trees/df2908090cda_{riscv_wide2,x86_64_wide2,arm64_widemte2,arm_widearm2,powerpc_wide2}`，各有 `src/`、`out/`），WSL 剩余 43G。

## 一、做什么（新目录，旧目录全部只读）

程序 `perbuild.py`（WSL；只读导入 `encrank_20261115/probe.py` 的输入构造）。

1. **探针**：对 35 个接口、5 个主构建各编一次探针（`make -C <树>/src O=<树>/out M=<本目录工作区> <名>.ll`，探针源码和产物只写在 `/root/work/perbuild/` 下，不动构建树）。输入按接口要求的域取**域外**输入：
   - 要求 present 的：编码表那一套非 present 项和变体（PTE 8 种 × 4 种变体，PMD 迁移和 device-private 5 种 × 3 种变体）；
   - 要求交换格式项的：present 项（PTE `pfn_pte(P, PAGE_KERNEL)`、`pfn_pte(P, PAGE_READONLY)`；PMD `pmd_mkhuge(pfn_pmd(P, PAGE_KERNEL))`）和空项（`__pte(0)`、`__pmd(0)`）。
   - 读接口记 `!!接口(e)`（`*_pfn` 记 `接口(e) == P`）；改写接口（名字里有 `_mk`、`_clear_`、`wrprotect`）记 `值(接口(e)) != 值(e)`。IR 里函数体只有一条 `ret i32 常量` 才算读到值，否则记未知。
   - **处理不当**：读接口对域外输入读出 1（`*_pfn` 读出 P 以外为 0 的情况沿用编码表：值为 0 算读错）；改写接口改变了域外输入的值。
2. **逐构建格子**（105 行 × 5 构建 = 525 格），每格：构建、实际绑定（取 `sites.provider`）、域外输入各类的结果、结论三选一：
   - **不适用**：该构建不在这一行的证据构建里（使用点没编进这个构建），或第 1 轮已确认该构建的实现不调用内层接口（`lift_chains` 的“确认不调用”）；
   - **实证**：探针编得过，至少一类输入读到常量；分别列出处理不当的输入、处理得当的输入、未知的输入；
   - **未知**：探针编不过或全部未知，写原因。
3. **候选性质**：每行 `properties` 变成两条：
   - 第 1 条：原有的接收方硬约束（调用时该项是 present / 交换格式项），标 `hard: true`，另记 `n_need`＝实证格里处理不当的架构数（这些架构上必须靠调用方保证）；
   - 第 2 条：架构效果“<接口>() 对域外输入读出 0、不改变项值”，来源“架构效果”，`n_support`＝实证且没有处理不当的**不同架构数**（5 个主构建一构建一架构，各投一票），另列反对的架构、未知的架构、不适用的架构。没有任何实证格时 `n_support` 为 null。
   - 排序：硬约束在前；其余按 `n_support` 从多到少，null 在后，同分按性质编号。
4. **“各架构的处理”列**：这 105 行的“各架构的处理”改写为逐构建结论的摘要（哪些构建处理得当、哪些处理不当、对哪些输入），`状态` 在有 ≥2 个架构实证时为“有”，否则保持“部分”，`来源` 写“perbuild 探针（主构建配置）”。每行新加 `per_build` 字段（5 格）。任务单同步加“逐构建处理”，更新“候选性质”。
5. 其余 196 行不动。输出 `out/table.json`、`out/cards/`、`out/encoding.json`（5 构建的探针结果）、`out/changes.json`、`out/table.md`。

## 二、G0：夹具（不编译）

1. IR 读值：只有 `ret i32 0/1` 的函数体读成常量；带调用、多条指令、只有调试 intrinsic 加 ret 的情况按编码表规则处理。
2. 处理不当的判定：读接口读出 1 → 不当；`pfn` 读出 0 → 不当；改写接口值变 → 不当。
3. 格子结论：不在证据构建 → 不适用；`lift_chains` 确认不调用 → 不适用；全部未知 → 未知。
4. 计票：同一架构的两个构建（假数据）只投一票；未知、不适用不投票；全部未知时 `n_support` 为 null。
5. 排序：硬约束第 1；两条架构效果按 `n_support` 排，null 在后。

## 三、G1：真实输出

- **G1a 格子齐全**：525 格都有结论（三选一）和理由；报告各结论数，以及有 ≥2 个架构实证的行数。
- **G1b 复现 p1dyn 实测**：编码表 `analyze.validation` 那 10 个值（S1 迁移项 PMD 的 young/dirty 在 arm64、riscv、x86_64；S2 device-exclusive 的 `pte_mkold`、`pte_young`），在主构建上重算。**10/10**；不一致的必须能用两边 `.config` 里相关配置项的差异解释，否则不算过。
- **G1c 和编码表一致**：x86_64、arm64、riscv、powerpc 上和编码表重叠的（接口、变体、输入）逐个比较，报告一致数。不一致的，都要在两边 `.config` 的相关配置项（名字含 PGTABLE、PAGE、SOFT_DIRTY、UFFD、USERFAULTFD、SOFTLEAVES、DEVICE_PRIVATE、MIGRATION、TRANSPARENT、5LEVEL、RADIX、HASH、MTE、SVNAPOT）里找到差异，否则不算过。arm 不比（编码表是不开 LPAE 的配置），单独报告 arm LPAE 和编码表 arm 的差别。
- **G1d 可比对照**：至少 2 个接口、在至少 2 个架构上同一输入有实证结果且结论不同（横向确有差异）；列出来。
- **G1e 只动该动的**：其余 196 行逐字不变；105 行只有 `properties`、`各架构的处理`、新加的 `per_build` 变了（`changes.json` 列出全部）；任务单只多“逐构建处理”、改“候选性质”。
- **G1f 构建树没动**：5 棵树 `out/.config` 和 `out/vmlinux`（或 `out/Module.symvers`）的 SHA 前后相同；`/root/repos/linux` HEAD 仍是 df、干净。

## 四、顺序和停止

写判据并记 SHA → 实现 → 记 `code_sha256.txt` → G0 → G1。G0 不过就停下改代码（改了写修订）；G1 任一不过就停下报告，不改判据凑数。脚本里 G0 不过要真的停（`set -o pipefail`，不用会吞掉退出码的管道）。

## 五、结论怎么说

全过：`perbuild_20261201/out/table.json` 作为 df 的正式主表（取代 `outfix_20261201/out/table.json`），任务单以本目录 `out/cards/` 为准。报告：每个接口在 5 个架构上的处理差异；哪些行的“接收方硬约束”只在少数架构上真正需要（`n_need` 小）、哪些在多数架构上都需要。不过：报告卡在哪里。第 3 轮（模型小试）的标准答案取第 1 条硬约束。
