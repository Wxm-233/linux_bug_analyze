# `ecdomain_rank_20261206` 冻结判据（Plan 20 第 2 轮：A2 EC 合法输入域与契约证据 + A3 证据驱动重排）

> **定位**：Plan 20 第 2 轮（待办 2）。针对第 3 轮盲审 36..99 名剩余 11 个误报中 8 个来自 `EC` 的结构性根因，落地确定性 `EC` 合法输入域与 Linux MM 契约证据模块（`static_analyzer/ec_domain.py`），同步收紧 N2 契约依据，并在证据补齐后推出证据驱动排序（`ranker.py` `rank_mode="v3"`）。
> **约束**：**0 次新增模型调用、0 次内核构建、0 行修改任何旧实验目录**；Python API 默认 `ec_domain_mode="off"` / `rank_mode="v2"` 保持历史 0 差异；对照基线锁定为第 1 轮输出 `W1_v2_Sk + path_v2 + noise_filter=v1 + R_v2`；必须分别冻结并报告 **仅 A2**、**仅 A3** 与 **A2+A3 合用**三臂消融。

---

## 1. A2 确定性规则（`static_analyzer/ec_domain.py`，无函数名白名单）

### 自动抑制规则（可证伪、零伤真缺陷，全量透明写入 `suppressed_noise`）
1. **E1 — `EC_PHYS_DOMAIN_NO_TRUNC`（硬件物理地址合法域无截断）**：
   - 适用于 `EC-TR`（`|截断:pfn|` 或 `|截断:offset|`）。从 EC 存档读取实际编码位数 `idlow:(pfn|offset):<K>` 与 `beh_<build>.json` 的 `PAGE_SHIFT`，对照各架构内核头文件/ISA 硬件物理地址位宽上限（`riscv64`/`riscv64_thp`: 56 位 `arch/riscv/include/asm/sparsemem.h:8`、`ppc44x`: 36 位 Book-E、`arm_lpae`: 40 位、`mips64`: 48 位、`mips32xpa`: 40 位 ISA、`x86_64`/`arm64`: 52 位、`i386_pae`: 36 位、`i386`/`arm`/`ppc8xx`/`ppc32s`/`mips32`: 32 位）。
   - **全称判定**：仅当所有受影响构建均满足 `encoded_bits >= arch_max_physmem_bits - page_shift` 时抑制（如 `riscv64_thp` `44 >= 56-12`、`ppc44x` `24 >= 36-12`）；`arm_lpae`（`24 < 40-12=28`）等合法域内确有截断者**严格保留**。
2. **E2 — `EC_PROTNONE_PRESENT_CONTRACT`（符合 Linux MM `PROT_NONE ⇒ present==true` 契约）**：
   - 适用于 `EC-BM`/`EC-BO` 中 `sig` 含 `|false→true|`、观察函数为 `(pte|pmd|pud)_present`、存档 `example` 为 `|PAGE_NONE|` 且 `example_deviant == "const:1"` 的行（少数架构符合 Linux `PROT_NONE` 仍为 present 的约定）。
   - **方向保护**：`true→false`（`const:0`，如 `riscv64_thp` 1GB `PROT_NONE` PUD 大页 `pud_leaf` 与 `arm_lpae`/`riscv64` `pmd_mkinvalid`）**绝不触发**。
3. **E3 — `EC_CLEARING_POSTCOND_SATISFIED`（清位修饰器后条件已满足 `const:0`）**：
   - 适用于 `EC-CK`（`|改变→保持|`）中自清位修饰器-观察器配对（`*_wrprotect → *_write`、`*_mkclean → *_dirty`、`*_mkold → *_young`）且存档 `example_deviant == "const:0"` 的行（后状态已恒为 0，满足清位契约）。
4. **收紧 N2（`EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM`）**：
   - 在 `noise_filter.py` 中进一步要求观察函数属于大页 PFN 提取器（`pmd_pfn` / `pud_pfn`，其契约规定低对齐位恒为 0），且（有存档时）核验 `repro == {}`（无相反合法输入见证）。

### 非抑制证据分档（留表不删，供 A3 证据驱动排序消费）
- **`evidenced_contract`**：合法域内截断（`EC-TR`）或契约方向违反（`EC-BO`/`EC-BM` `true→false`）且有公共消费者证据（`len(evidence) > 0`）；
- **`evidenced_side_effect`**：有公共消费者证据的 `EC-KC` 且 `example_deviant in ("const:0", "const:1")`；
- **`arch_encoding_diff_only`**：`EC-CK`/`EC-KC` 且 `example_deviant == "const:other"` 且 `repro == {}`（仅架构位编码差异、无明确契约违反，降入低优尾部，不删除）；
- **`no_common_consumer`**：`len(evidence) == 0`（全核无公共层调用点，降入低优尾部，不删除）。

---

## 2. A3 证据驱动排序（`ranker.py` `rank_mode="v3"`）

- 保持 `T1`、`T2a`、`T2b` 分层逻辑（`T1` 严格等于原 `priority_rows`，`已证明满足` 退出 `T2b`）。
- 在 `T3` 中按静态证据强弱细分为 4 级（`unprot = 0..3`）：
  - `0`（高证据）：实测 `WS` → `EC evidenced_contract` → `P1/XV` `未找到保护`；
  - `1`（中证据）：推断 `WS` → `P1/XV` `未知` → `EC evidenced_side_effect`；
  - `2`（低证据/编码差异/无公共消费者/尾部引擎）：`EC arch_encoding_diff_only`、`EC no_common_consumer`、`ORD`、`CTX`、`TLB`、`WK`、`XA`、`WT`；
  - `3`（已证明满足）：`P1/XV` `已证明满足`。

---

## 3. 验收关口（G0–G3，按 Plan 20 第 2 轮冻结）

- **G0（夹具与向后兼容）**：
  - 新增 ≥14 项 `ec_domain` / 收紧 N2 / `rank_mode="v3"` 单元夹具全过（含 `arm_lpae` 保留、`riscv64_thp` 1GB PUD 保留、`ppc64le` `PAGE_NONE` 抑制、`x86` `wrprotect` `const:0` 抑制等正反对照）；
  - 既有全部纯夹具（`condpol` 18 + `sacore4` 91 + `noisefix` + `pathproof`）0 回归；
  - `ec_domain_mode="off"` + `rank_mode="v2"` 与历史产物 0 差异。
- **G1（A2 独立核验与 6 版本三臂消融）**：
  - 至少 **2 个不同 `EC` 审查族**获得独立可核验的域外反例或契约抑制证明；
  - 已知 RISC-V 1GB PUD 缺陷族、arm LPAE `__swp_entry`、`pmd_mkinvalid` 全部保留在 Top 99；
  - 全部已知/真修复命中（`df` 17/17、`07b4` `P3` 第 10 名、`97156` 2/2、`cd4a`）零丢失、零降档，Top 35 不反弹；
  - 分别输出并冻结 **仅 A2**、**仅 A3**、**A2+A3 合用**三臂在 6 版本上的完整对比。
- **G2（开发版 Top 99 进出差集真实核审）**：
  - 逐条核审 `07b4377bdbe7` 在基线 vs `A2+A3` 下进出 Top 99 的全部差集行（证据不足单列），验证 Top 99 已反证族净减 **≥2**、Top 35 不反弹、静态成立族与严格命中族均不减。
- **G3（纪律）**：0 Kimi 调用、0 内核构建、冻结旧参考 0 改动、`/root/repos/linux` 保持 `df2908090cda` 干净。
