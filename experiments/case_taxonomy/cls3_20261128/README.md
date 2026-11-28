# 第十一次规划第 1 轮：只重分类，换成师兄新文档的三类（cls3_20261128）

2026-11-28，Claude。用户：“开始第一轮吧，那几件需要确认的事按照你认为对的方法来处理就行”。规划见 `../plan11_20261128/README.md`。

- **判据**：`criteria.md`（ceb4247d…，写于实现前，本轮没有修订）。
- **做法**：`cls3.py` 只读 evid 主表和 task4 对照表，按规则表给每行加分类列。没有运行任何引擎，也没有构建；判断规则、排序、证据和三列性质都没动。
- **运行**：Windows Python，`python cls3.py run`（日志 `run.log`），`python cls3.py packet`，Codex 盲分，`python cls3.py score`。

统计行：模型调用 0；Codex 调用 1（盲分 30 行，gpt-6.1-sol max，新会话，额度 41%→42%）；构建 0；新确认缺陷 0；新疑点 0。

## 结论：五道关口全过

| 关口 | 结果 | 要求 |
|---|---|---|
| G0 自测 | 34/34（25 条规则各有合成签名，另有 9 个不认识的签名都得到“未映射”） | 全对 |
| G1 不变 | 224 行去掉新列、换回旧类名后，和 evid 主表逐行逐字段相同；224 个行键互不相同 | 完全相同 |
| G2 全覆盖 | 格式不匹配 12、检查缺失 169、更新缺失 43；未映射 0；各引擎行数不变 | 与规划推算一致 |
| G3 已确认缺陷 | 9 项都定位到了，类别都符合预期（见下表） | 全对 |
| G4 Codex 盲分 | **主类 30/30 一致**；对应程度 22/30、方向 25/30（只报告） | 主类 ≥ 27/30 |
| G5 对照表（只报告） | 769 行全部有类，未映射 0：格式不匹配 738（WT 的 ABI 宽度行）、检查缺失 25、更新缺失 6 | — |

## 三个待确认问题的处理（用户授权我定）

1. 扩展形态留在三类里，标“扩展形态”。CTX、TLB T2、riscv `pud_leaf`、EC“保持→改变”都是这样处理的。
2. “检查缺失·上行情形二”理解为：存在合法产生的不安全状态，公共层却不检查。目前没有引擎对应它，只写进了 `rules.json` 的说明。
3. riscv `pud_leaf` 归检查缺失，子情形是“架构判别不完整”，对应程度标扩展形态。

## 新主表

`out/table.json`（另有 `table.csv`，以及按三类分节的 `table.md`）。每行新增的字段：

| 字段 | 含义 |
|---|---|
| `check` | 新类名 |
| `check_old` | 原来的类名，留作对照 |
| `case` | 子情形 |
| `corr` | 与文档的对应程度：原文形态 / 代理证据 / 扩展形态 |
| `dir_expected` | 规则预期的方向 |
| `dir_measured` | 实际方向，本轮一律 null，第 2 轮补 |
| `rule_id` | 用到的规则条目 |
| `row_key` | 稳定行键 |

旧行号到稳定键的对照在 `out/idmap.json`，规则表在 `rules.json`。

| 新类 | 行数 | 对应程度 | 由哪些规则来 |
|---|---|---|---|
| 资源格式不匹配 | 12 | 原文 12 | WT A 8、EC 截断 4 |
| 资源检查缺失 | 169 | 原文 58、代理 107、扩展 4 | ORD 58、P1 52、XV dom 31、XV lift 23、CTX 3、XA B 1、EC 判别不完整 1 |
| 资源更新缺失 | 43 | 代理 31、扩展 12 | EC 改变→保持 12、EC 真假 15、EC 保持→改变 8、WK 4、TLB T2 4 |

已确认缺陷（G3）：

| 缺陷 | 主表行 | 新类 | 对应程度 |
|---|---|---|---|
| smaps（P1） | 59、60 | 检查缺失 | 代理 |
| DAX＋uffd-wp（P1、XV） | 93、94、140 | 检查缺失 | 代理 |
| 回收 device-exclusive（XV） | 152、153 | 检查缺失 | 代理 |
| MGLRU（XV） | 164 | 检查缺失 | 代理 |
| shmem 页缓存上限（ORD） | 19～23 | 检查缺失 | 原文 |
| riscv `pud_leaf`（EC） | 186 | 检查缺失 | 扩展 |
| arm LPAE `pmd_mkinvalid`（EC） | 165、166 | 更新缺失 | 代理 |
| arm LPAE 迁移项截断 `__swp_entry`（EC） | 167 | 格式不匹配 | 原文 |

AMD MMCONFIG（格式不匹配）和 arm32 DMA 池不清零（更新缺失，E-ZERO）本来就不在这 224 行里。

## 盲分（G4）

- **抽样**：主表里行数不超过 4 的形态全取（CTX、TLB T2、WK、XA B、EC 截断、EC 判别不完整，共 17 行）；其余按种子 20261128 分层随机抽 13 行。
- **给 Codex 的材料**：只有师兄文档的定义摘录，以及每行的事实（位置、引擎做了什么、签名、三列性质、两条边界证据），都在 `blind/`。答案键 `blind_key.json` 放在 `blind/` 外面。
- **主类 30/30 一致。**
- **对应程度 8 处不同**：
  - 4 处 Codex 答“证据不足”：2 行 ORD 的 `SWAPFILE_CLUSTER`（它认为页数和阶数上限之间的关系没建立），2 行 XV（调用前其实有 present 分支）。这是在评这条候选是不是真问题，不是评归类。这 4 行在 reviewq 里都已审过排除（簇 C011、C012、C052、C078，判“不可能”），和 Codex 的判断一致。
  - 2 行 EC“真假”规律（`pud_mkclean`、`pmd_mkinvalid` 之后的判断），Codex 判扩展，我判代理。它的理由是“性质没保持”超出了“缺少写”的字面意思。
  - XA B 那 1 行，Codex 判原文形态，我判代理。它认为架构里的 `VM_BUG_ON` 是直接可见的要求。
  - WK `vma_mmu_pagesize` 那 1 行，Codex 判扩展。
- **方向 5 处不同**：4 行 EC 修改规律，Codex 记“下行+上行”（页表项传下去、改完再传回来）；`pud_leaf` 那行 Codex 记下行。我按文档第 119～121 行“要求由谁定、由谁保证”记上行：修改后的页表项和判断结果都是架构层产生、公共层使用。方向本来就要在第 2 轮用两端证据核实，所以这次不写修订。
- 逐条对照在 `blind/agreement.json`。

## 局限

- 对应程度和预期方向都是按规则给的，不是逐行看代码定的；Codex 在这两项上有分歧，见上。
- 这一轮只改了分类，主表行的真假没有重审。Codex 指出 ORD 的 `SWAPFILE_CLUSTER` 两行和两行 XV 可能不成立，与 reviewq 的“已审排除”一致。
- task4、scan3、scan4、drive、任务单、reviewq、评分器都还在用旧类，要到第 2 轮才接上新分类。

## 交给下一轮（第 2 轮：接通正式出口）

- 让 task4 的出表、`drive.py scan`、`scan3.evalscore`、`taskcard3`、`reviewq` 都改为调用 `cls3.classify()`。用运行时替换实现，这些旧目录不改。
- 按（类，引擎）从实际行计小计。
- 从边界记录给方向补两端证据，补不出来就写明原因。
- 通过后再改交接文档第二节、AGENTS.md 和对外文档里的类名。

## 文件

- `criteria.md`、`criteria_sha256.txt`
- `cls3.py`、`rules.json`、`run.log`、`result.json`
- `out/table.json`、`out/table.csv`、`out/table.md`、`out/compare_table.json`、`out/idmap.json`
- `blind/`（`codex_prompt.md`、`definitions.md`、`items.json`、`codex_answers.json`、`agreement.json`、`call.log`）、`blind_key.json`
