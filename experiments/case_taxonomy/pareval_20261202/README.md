# 父版本评测：新字段能不能把修复位置排进优先清单（pareval_20261202）

2026-12-02，Claude，第十六次规划第 6 轮。用户：“先拆探针再评测”。不调用大模型。判据 `criteria.md`（26e1cf62…），程序 `pareval.py`（5873c9a5…，`code_sha256.txt`）。

## 一句话结论

**E1 过、E2 不过（E0、E3 过）**：两个父版本的 8 行原口径命中行在新表里都找得到，没有一行被标成“已证明满足”（新字段没有误压修复位置）；但 7 行严格命中行**一行都不在优先清单里**——全部是 `n_need` = 0。优先清单对这两个缺陷没帮上忙。人工看，8 行里只有 1 行（6617 第 206 行）是缺陷发生的那条语句，而且它要的前提（硬件支持非叶子 PMD 的访问位）不是我们表示的那种前提（在位）；5c7388 的修复语句在新表里根本没有行。

## 输入

- 新表：`anyverec3_20261202/out/<rev12>/table.json`、`summary.json`（任意版本正式入口，修订 3 拆探针之后）。6617 用修订 3 续跑的结果；5c7388 用新入口从头跑，停在 g2pre（关口程序写死 anyverec2 的参照表，anyverec2 没跑过 5c7388），按修订 4（`anyverec3_20261202/criteria_amendment4.md`，参照表改用 evalec2 同版本的 official 表）从 g2pre 续跑，G2 全过。
- 原口径命中行：`evalec2_20261130/out/<rev12>/score.json`（只读）。

**判据里的一处笔误（不影响计分）**：判据零节写“`6617da8fb565` → 修复 `eed9a328aa1a`”“`5c7388bcd59d` → 修复 `2e3468778dbe`”，这两个是分析集里记的**引入**缺陷的提交（修复提交的 `Fixes:` 指向它们），真正的修复是 `4aaf269c768d`（父 6617da8fb565，`mm: introduce arch_has_hw_nonleaf_pmd_young()`）和 `96a9c287e25d`（父 5c7388bcd59d，`mm/migrate: fix wrongly apply write bit after mkdirty on sparc64`）。`pareval.py` 只拿前者当 `score.json` 里 `positives` 的查找键，命中行、严格与否都来自 `score.json`，所以计分不变；人工判断用的是真正的修复 diff。

## 关口（`result.json`）

| 关口 | 结果 |
|---|---|
| E0 夹具 | 过（3 项） |
| **E1 不丢、不压低** | **过**：8 行都找到，压低 0 |
| **E2 排得上** | **不过**：7 行严格命中，在优先清单里 0 行 |
| E3 环境 | 过：HEAD df2908090cda、干净；剩余 43G |

| 版本 | 总行数 | 优先清单 | 与 summary.json 一致 | 每个构建的实证格（riscv / x86_64 / arm64 / arm / powerpc） |
|---|---|---|---|---|
| 6617da8fb565 | 289 | 36 | 是 | 44 / 102 / 60 / 43 / 98 |
| 5c7388bcd59d | 265 | 35 | 是 | 43 / 101 / 60 / 42 / 98 |

## 命中行为什么排不上（E2 的原因）

| 版本 | 行 | 位置 | 签名 | 路径结论 | `n_need` | 排出去的原因 |
|---|---|---|---|---|---|---|
| 6617 | 120（宽） | mm/pagewalk.c:139 walk_pmd_range | `pmd_leaf\|*pmd` | 未知 | 0 | 3 个构建探针不是常量、2 个没编入 |
| 6617 | 206 | mm/vmscan.c:3992 walk_pmd_range_locked | `lift\|pmdp_test_and_clear_young@2\|pmd_mkold\|*pmd+i` | 未找到保护 | 0 | 4 个构建的实现不调用 `pmd_mkold`（不适用），arm 未知 |
| 6617 | 207 | mm/vmscan.c:4000 同上 | 同上 | 未找到保护 | 0 | 同上 |
| 5c7388 | 166 | mm/huge_memory.c:3270 remove_migration_pmd | `lift\|pmd_to_swp_entry@0\|pmd_swp_clear_soft_dirty\|*pvmw->pmd` | 未知（回调被取地址） | 0 | x86_64、powerpc 实证“域外输入都读出 0”，其余没编入 |
| 5c7388 | 167 | mm/huge_memory.c:3273 同上 | `dom\|pmd_swp_soft_dirty\|*pvmw->pmd` | 未知 | 0 | 同上 |
| 5c7388 | 179 | mm/migrate.c:212 remove_migration_pte | `dom\|pte_swp_soft_dirty\|*pvmw.pte` | 未找到保护 | 0 | 同上 |
| 5c7388 | 180 | mm/migrate.c:218 同上 | `lift\|pte_to_swp_entry@0\|pte_swp_clear_exclusive\|*pvmw.pte` | 未找到保护 | 0 | 同上 |
| 5c7388 | 181 | mm/migrate.c:239 同上 | `dom\|pte_swp_soft_dirty\|*pvmw.pte` | 未找到保护 | 0 | 同上 |

两种情形：6617 是“依赖操作在实际实现里不存在”（签名假设 `pmdp_test_and_clear_young` 里调 `pmd_mkold`，各架构实现直接清位，于是不适用）；5c7388 是“探针实证了：域外输入在我们 5 个构建上都处理得对”，所以没有需要前提的构建。按优先清单的定义（路径没保护 **且** 至少一个构建真需要前提），两种都排不上，规则本身没有错用。

## 人工判断（读修复 diff 和字段，不改计数）

**6617 → 修复 4aaf269c768d**：Xen PV 不允许给非叶子 PMD 设访问位，`walk_pmd_range_locked` 在 `!pmd_trans_huge(pmd[i])`（非叶子）分支里只看编译选项 `CONFIG_ARCH_HAS_NONLEAF_PMD_YOUNG` 就调 `pmdp_test_and_clear_young`；修复把条件换成运行时的 `arch_has_hw_nonleaf_pmd_young()`（x86 上 Xen PV 返回假）。

| 行 | 判断 | 理由 |
|---|---|---|
| 206（3992） | **同一位置、同一类，不是同一件事** | 正是出错的那条调用（非叶子分支）。缺陷是“资源状态 × 架构能力”的前提没满足，属于资源状态失配这一类；但我们这行表示的前提是 `present`，缺陷要的是“该平台硬件支持非叶子 PMD 访问位”，探针和路径检查都不看这个。出错平台（Xen PV）也不在 5 个构建里。 |
| 207（4000） | 同一函数，无关 | 叶子（大页）分支的同名调用，修复没动它。 |
| 120 | 无关 | `mm/pagewalk.c` 里的同名函数 `walk_pmd_range`，修复改的是 `mm/vmscan.c` 的 `walk_pmd_range`（原口径只按函数名算宽命中）。 |

**5c7388 → 修复 96a9c287e25d**：sparc64 上 `pte_mkdirty`/`pmd_mkdirty` 会带出写位，迁移恢复时只读项被恢复成可写。修复在 `remove_migration_pte` 里补 `else pte = pte_wrprotect(pte)`，在 `remove_migration_pmd` 里把 `maybe_pmd_mkwrite` 移到 `pmd_mkdirty` 之后并补 `pmd_wrprotect`。

| 行 | 判断 | 理由 |
|---|---|---|
| 166、167、179、180、181 | **同一函数，无关** | 都是读交换格式项（soft-dirty、exclusive 位）的接口，缺陷在“构造新 pte 时 mkdirty 顺带置写位”，涉及的是 `pte_mkdirty`/`maybe_mkwrite`（第 222～224 行），新表在这两个函数里**没有**这几个接口的行。 |

修复接口相关的行（`pte_wrprotect`、`pmd_wrprotect`、`pte_mkdirty`、`pmd_mkdirty`，`result.json` 的 `fix_iface_rows`）：5c7388 有 6 行，都不在修复函数里；其中第 196 行 `mm/rmap.c:971 page_vma_mkclean_one dom|pte_wrprotect` 在优先清单第 33 位（arm、arm64、powerpc 实证处理不当），与本缺陷无关。EC 行覆盖的构建里没有 sparc，所以 `pte_mkdirty` 在 sparc64 上带写位这种架构差异，现有引擎都看不到。

## 这说明什么

- **没误压**：新字段的“已证明满足”没有落在这两个缺陷的任何命中行上（E1）。
- **排序没帮上忙**：这两个真缺陷，一个要的前提是平台能力（运行时开关），一个是构造函数在没建的架构（sparc64）上的语义差异；都不是“域外输入（交换项、迁移项）喂给只认在位项的接口”这种我们会实证的前提。样本只有 2 个，不能说优先清单整体无效，只能说对这两类缺陷无效。
- 如果要覆盖这两类：前者要把“架构能力开关”当成前提（`arch_has_*`、`IS_ENABLED(CONFIG_ARCH_HAS_*)` 守卫的调用）；后者要把 sparc64 加进 EC 的构建，或让 EC 比较构造函数（`pte_mkdirty`）在各架构是否改写写位。这些是新方向，不在本轮判据内。

## 文件

| 文件 | 内容 |
|---|---|
| `criteria.md`、`criteria_sha256.txt` | 判据（26e1cf62…） |
| `pareval.py`、`code_sha256.txt` | 打分程序（5873c9a5…） |
| `result.json` | E0～E3、每个版本的命中行明细、修复接口行 |
| `logs_score.txt` | 打分输出 |
