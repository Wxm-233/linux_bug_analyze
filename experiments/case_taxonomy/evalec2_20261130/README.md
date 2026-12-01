# 第十五次规划第 6 轮续：给 EC 定一个对得上的计分口径，再评父版本（evalec2_20261130）

2026-11-30，Claude。用户：“同意，先从第 1 步写判据开始吧”（我建议先改 EC 的评测口径，暂不修 kbuild）。

判据 `criteria.md`（e1921516…）；修订 1 `criteria_amendment1.md`（a33cb745…，构建树不在时 kbuild 强制重编）；修订 2 `criteria_amendment2.md`（e68a0cf1…，挪开旧轮次留下的影子 CT，加 `FROM=` 接续）。两份修订都只改批跑脚本，关口、计分、选样没动。冻结代码见 `code_sha256.txt`（ecscore2.py、select2.py、ev6.py、batch.sh；第 2 个父版本开跑前 `sha256sum -c` 核对一致），前两次的 SHA 见 `code_sha256_run1.txt`、`code_sha256_run2.txt`。

## 一句话结论

- **两个父版本都端到端跑通**（G1、G2、G4 全过），**EC 按新口径两个都没有有效命中**（严、宽都是 0）。
- 两个正样本在原口径下 official 都命中，但命中的是 **XV 引擎**，行和 11-29 anyver3 在同一版本上的完全一样，不是 EC 带来的。
- 证据调用点（S2）对上了 3 行，人工看都**不是同一件事**；其中 mips `pte_mkdirty` 那一行和第 2 个缺陷是“同一类”（`pte_mkdirty` 的架构语义），但报的性质和架构都不同。
- 结论按判据第六节：**在分析集现有样本上，EC 没有命中。** 原因见第四节，主要是：这两个缺陷真正出问题的接口要么修复时才新加（父版本里没有），要么出在 EC 没有构建的架构（sparc64）。
- 样本只有 2 个，不能当整体召回。

## 一、新计分口径和 G0（`ecscore2.py`）

对 official 主表里 `engine == "EC"` 的行：S1 定义命中（行的 `func` 是修复函数；严 = 文件也相同）；S2 调用点命中（某条 `evidence` 的调用点函数是修复函数；严 = 文件也相同）；S3 机械相关（修复提交的改动行，去掉上下文行、文件头、注释和字符串，只看修复文件，按词边界出现该行 `sig` 第 3 段接口或第 5 段观察函数）。**有效命中 = S1 严，或 S2 严且 S3。**

G0（`g0.json`）全过：

| 项 | 结果 |
|---|---|
| 夹具 10 个 | 全部符合预期（改动行有接口名→相关；只在上下文、注释、文件头、字符串→不相关；更长标识符的一部分→不相关；调用点文件不同→只算宽；观察函数也算；别的文件的改动不算；定义命中；非 EC 行不算） |
| 第 6 轮 `4eb5bbde3ccb` | S1 0；S2 严 2（第 212、227 行，和第 6 轮 `evsupp.py` 一致）；S3 0；有效 0，符合预期（规则没有太松） |
| 第 4 轮 v6.11 `4dd7724f02ab` | S1 严命中第 280 行（x86 `pud_leaf`），符合预期 |

和判据的小出入：判据写夹具放在 `fixtures/` 目录，实际写在 `ecscore2.py` 的 `fixtures` 命令里（构造的 diff 和 EC 行都在代码中），内容符合判据要求的 6 种情形，另加 4 种。

## 二、选样（`select2.py` → `select2.json`，只用标注和 df EC 接口名单）

`U` = df EC 接口名单 286 个，`U_law` = 其中在 df 规律键里出现的 136 个。分析集 21 个正样本中：

- **A 类（修复函数是体系结构头文件里的 EC 接口）**：`eed9a328aa1a`（修复 4aaf269c768d，父版本 `6617da8fb565`，2022-11-30），匹配 `pte_user_accessible_page`。
- **B 类（修复改动行调用了 U_law 里的接口）**：`2e3468778dbe`（修复 96a9c287e25d，父版本 `5c7388bcd59d`，2023-02-16），匹配 `pmd_wrprotect`、`pte_wrprotect`。
- 需修 kbuild 不跑：`560dabbdf68b`（2020 年，两个 B 类正样本）。
- 取前 2 个：`6617da8fb565`、`5c7388bcd59d`。两者都在 11-29 被 anyver3 跑过（但当时没有 EC 存档），所以可以和当时的结果逐行对照。

**事后发现 A 类这一个是标注带来的假 A 类**：4aaf269c768d 在 x86 `pgtable.h` 里是在 `pte_user_accessible_page` **上方**新加了 `arch_has_hw_nonleaf_pmd_young()`，`pte_user_accessible_page` 本身一行没改，它出现在标注的修复函数里是因为改动块挨着它。真正改的接口 `arch_has_hw_nonleaf_pmd_young` 是这次修复新加的，父版本里没有，EC 不可能报。所以这一轮实际上没有“修复改在辅助函数本身”的样本。

## 三、两个父版本

| 项 | `6617da8fb565` | `5c7388bcd59d` |
|---|---|---|
| G1 EC 存档 | 18/21 变体（loongarch、ppc44x、ppc64e 失败）；规律 2140、偏离 318、候选 44；1769 秒；“已跑有候选” | 18/21（同样 3 个失败）；规律 1746、偏离 123、候选 18；1849 秒；“已跑有候选” |
| 构建 | 第一次 arm64、arm 没建树（修订 1）；重跑时 arm64、arm 重编一次过，riscv、x86_64、powerpc rc=4 后 `make -k` 续编（cmd 2983、2817、3978、4023、3097） | 5 个一次过（cmd 1812、2863、4021、4034、2011，和 anyver3 在同一版本上完全一样；riscv、powerpc 少是因为 2023 年初有些配置项还没有） |
| G2 链路 | 第二次在 wire 停（修订 2，旧影子 CT）；从 t3 接着跑后 t3 → … → score、ecscore2 全部退出码 0 | 整批一次跑通，全部退出码 0（bres 45 分钟，全程约 2 小时） |
| 正式主表 | 289 行：P1 101、XV 66、**EC 44**、ORD 33、WT 25、CTX 9、TLB 5、WK 5、XA 1 | 265 行：P1 100、XV 67、ORD 33、WT 28、**EC 18**、CTX 8、TLB 5、WK 5、XA 1 |
| hugeread | 4 行，有效实现上的候选 0 | 4 行，有效实现上的候选 0 |
| G4 | anyverec g2 过（记录全来自本版本，抽样 20 条源码都在，输出里没有 df 树路径）；另查输出里没有指向 anyver2/3 旧输出的路径；HEAD 仍 df、工作区干净；树已删，剩 44G | anyverec g2 过；HEAD 仍 df、工作区干净；树已删，剩 43G |

## 四、G3 计分

| 正样本 | S1 严/宽 | S2 严/宽 | S3 | 有效（严/宽） | 原口径 official |
|---|---|---|---|---|---|
| `eed9a328aa1a`（Xen PV 下 `pmdp_test_and_clear_young` 写非叶子 PMD 出错） | 0/0 | 1/1 | 0 | 否/否 | 命中（XV 第 206、207 行，`mm/vmscan.c walk_pmd_range_locked` 3992、4000；P1 第 120 行只是同名的 `mm/pagewalk.c walk_pmd_range`，只算宽） |
| `2e3468778dbe`（sparc64 上迁移恢复时 mkdirty 带出写位） | 0/0 | 2/2 | 0 | 否/否 | 命中（XV 5 行，`remove_migration_pmd` 3270、3273，`remove_migration_pte` 212、218、239） |

原口径的命中在旧八引擎表、task4、接线、official 里都有，行和 anyver3 11-29 在同一版本上的**完全相同**（当时没有 EC 存档也命中），所以这次加进 EC 44 行、18 行没有带来新命中，也没有挤掉原有命中。

### 人工判断（S2 行逐条）

| 正样本 | EC 行 | 报的偏离 | 调用点 | 判断 |
|---|---|---|---|---|
| `eed9a328aa1a` | 212 arm64 `pmd_dirty` | `pmd_dirty` 的结果 false→true，和多数架构不同 | `mm/vmscan.c walk_pmd_range_locked`（riscv 构建） | **无关**。缺陷是 Xen hypervisor 不允许直接写非叶子 PMD，`pmdp_test_and_clear_young()` 在 Xen PV 客户机里出页保护错；修复用新加的 `arch_has_hw_nonleaf_pmd_young()` 代替编译期开关。和 arm64 上 `pmd_dirty` 的语义无关。 |
| `2e3468778dbe` | 217 mips `pfn_pte` | `pfn_pte` 截断 pfn（mips32xpa、mips64） | `mm/migrate.c remove_migration_pte` | **无关**。缺陷是位语义顺序问题，不是 pfn 宽度。 |
| `2e3468778dbe` | 219 mips `pte_mkdirty` | `pte_mkdirty` 对 `pte_dirty` 的影响是“保持”而多数是“改变”（mips32、mips32xpa、mips64） | `mm/migrate.c remove_migration_pte` | **同一类、不是同一件事**。缺陷的根子是 sparc64 的 `pte_mkdirty` 同时置 `_PAGE_W`（脏即可写），迁移恢复时先写保护再 mkdirty，页就变成可写；修复把写位处理挪到 mkdirty 之后并显式 `pte_wrprotect`。EC 这一行也是“`pte_mkdirty` 的架构语义和多数不同”，调用点也正是出问题的函数，但报的是 mips 上 `pte_mkdirty` 之后 `pte_dirty` 的结果不变（具体原因没再往下查），不涉及写位（mips 的 `pte_mkdirty` 只在已可写时加 `_PAGE_SILENT_WRITE`，不会带出写位），不是“mkdirty 带出写位”；sparc64 不在 EC 的 21 种变体里。 |

机械判断（S3）三行都是“不相关”：修复的改动行是 `maybe_pmd_mkwrite`、`pmd_wrprotect`、`pte_wrprotect`、`is_writable_migration_entry` 等，没有 `pte_mkdirty`、`pte_dirty`、`pfn_pte`、`pmd_dirty`。**人工和机械不一致的地方**：第 219 行机械判“不相关”，人工判“同一类但不是同一件事”；按判据人工判断不改计数，两者结论（不算命中）一致。

## 五、对后续的意义

1. **EC 在这两个缺陷上没命中，原因都在 EC 的范围之外**：一个是修复新加的接口（父版本没有，任何静态检查都报不出“缺一个接口”这件事，除非检查“编译期开关 vs 运行期能力”的不一致）；一个出在 sparc64，EC 的 21 种变体没有 sparc。后者提示：给 EC 加 sparc64 变体，`pte_mkdirty` 对 `pte_write` 的影响（false→true）应该会被投票成偏离，这是一个具体、可检验的扩展方向。
2. **选样标注有噪声**：`fix_funcs` 会把挨着改动块的函数也算进去，A 类判断要看函数体本身有没有改。以后按“修复改了辅助函数本身”选样，要先核对改动行落在函数体内。
3. **链路的工作目录复用**是个隐患：`/root/work/anyver/<rev12>/ct` 会被跨轮复用；修订 2 只在本轮批跑里挪开，anyverec 正式入口本身没改。其他版本目录（`4dd7724f02ab`、`c67ddf59ac44`、`f0b5b3d6b56f` 等）以后再跑时也会遇到，建议在正式入口里同样处理。
4. 现在分析集里能用现有 kbuild 编的 A、B 类样本都评完了；要更多 EC 样本，要么修 kbuild 的交叉前缀（560 等老版本），要么从分析集以外按“修复改了 arch 辅助函数本身”找样本（要先写判据，且不能用封存集）。

## 文件

- 判据和修订：`criteria.md`、`criteria_sha256.txt`、`criteria_amendment1.md`、`criteria_amendment2.md`
- 代码：`ecscore2.py`、`select2.py`、`ev6.py`（evalec 版只加一行注释）、`batch.sh`；`code_sha256*.txt`
- G0：`g0.json`；选样：`select2.json`
- `6617da8fb565`：`batch_6617da8fb565_run1.txt`（segA 停）、`batch_6617da8fb565_run2.txt`（wire 停）、`batch_6617da8fb565.txt`（从 t3 接续，完成）；`out_run1/`、`logs_run1/`；`out/6617da8fb565/`（score.json、ecscore2.json、g2.json、ec_status.json、official/out/table.json、hugeread/ 等）
- `5c7388bcd59d`：`batch_5c7388bcd59d.txt`、`out/5c7388bcd59d/`
- `result.json`、`logs/`
- WSL：新 EC 存档 `/root/work/ec_cache/r10/p_6617da8fb565`、`p_5c7388bcd59d`；挪开的旧影子目录 `/root/work/anyver/{6617da8fb565,5c7388bcd59d}/ct.stale_*`（只读保留）
