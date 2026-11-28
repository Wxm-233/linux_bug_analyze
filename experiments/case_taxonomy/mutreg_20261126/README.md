# 第十次规划第 2 轮：分析器回归集（mutreg_20261126）

2026-11-26，Claude。用户：“做第 2 轮”。15:50 用户让保存停点，之后“继续吧”，于是修了实现错误、全部重跑。

- **判据**：`criteria.md`（6888864d…）和三份修订，SHA 都在 `criteria_sha256.txt`：
  - 修订 1：写于生成器之前，守卫只能出现一次，ORD 的 `MAX_PAGECACHE_ORDER` 只能出现一次；
  - 修订 2：写于生成器第一次运行后、任何引擎运行前，修 XV 调用行本身给 V 赋值的情况；
  - 修订 3：写于第一批运行后，修 libclang 替换文件的实现错误，第一批作废重跑。
- **做法**：
  - 在 df 上做保持行号不变的单行变异。P1/XV 破坏版把 `!L_present(V)` 改成 `!1`，保持版改成 `L_present(V) == 0`；ORD 把 `MAX_PAGECACHE_ORDER` 改成 `64` 或 `(MAX_PAGECACHE_ORDER + 0)`。
  - 变异提交放在 `/root/work/mutreg/repo`（`--shared` 克隆，原仓库没动）。
  - 判定全树跑：task3 的 P1、ORD、EC，加 task4 的 `xv_run`。被改单元用 `bres_w.one()` 在 5 个构建上增量重新提取，其他记录照旧。
- **运行**：`runall.sh`（3 路并行，每次约 6.5 分钟，17:48～18:44），然后 `mutreg.py g0b P1-dev-02-break`、`mutreg.py score`。
- **局限（事先写明）**：答案来自对真实内核的变异，不完全独立于内核；EC 族这轮没做。

## 结论

**关口**：
- **G0 过**：
  - 不变异的 df 跑两遍，1273 个任务的判定完全相同，并且和第 1 轮的逐任务结论一致；
  - riscv 全量重新提取后，被改单元以外的 43023 条记录和存档逐条相同，被改单元的 152 条和增量提取的一致，说明增量做法和完整重跑等价。
- **G2 过**：两个负控都没有引起任何判定变化。N1 改的是 5 个构建都没编入的 `mm/alloc_tag.c`；N2 改的是没有边界记录的 `numa_init`。
- **G1**：只有 P1 出得了基线（开发批 5 对、验收批 6 对）。XV 是 0 个样本，ORD 只有 1 对，都记为“样本不足”。

**P1 的结果**：

| 批 | 破坏版命中 | 保持版误翻 | 任务流失 |
|---|---|---|---|
| 开发 | 4/5 | **4/5** | 0 |
| 验收（只跑一次） | 5/6 | **5/6** | 0 |

1. **P1 对删掉守卫很敏感**：真正只靠这一个守卫的 9 处，删掉后全部变成候选。没命中的 2 处（P1-dev-01 `userfaultfd_must_wait`、P1-acc-10 `page_vma_mapped_walk`），调用都在 `if (pmd_trans_huge(...))` 分支里，而 P1 把 `pmd_trans_huge` 也算作守卫。按 P1 的定义这两处仍有保护，是生成器没考虑别的守卫，不算 P1 漏判。
2. **P1 认守卫靠字面形式**：同样这 9 处，改成语义完全不变的 `L_present(V) == 0` 以后，也都误报成候选。保持版判对的 2 处，正是上面另有 `pmd_trans_huge` 守卫的两处。也就是说，P1 只认 `!x_present(v)` 和 `x_present(v)` 这两种写法。
   - 在 df 的 mm/、fs/、include/linux、kernel/ 里，`x_present(...) == 0` 或 `!= 0` 这种写法一处都没有（`!x_present(` 有 112 处），所以这个弱点**眼下不会造成真实误报**。但以后有人这样写，P1 就会误报。
   - 第 1 轮里那 165 个“有证据满足”的 F1，也都是这两种字面写法。
3. **连带变化是合理的**：被改函数里其他依赖同一守卫的调用也跟着变成候选，例如 `page_vma_mkclean_one` 的 `pte_write`、`pte_pfn` 和 XV 的 `pte_wrprotect`。XV 提升还会跨函数传递：改掉 `madvise_cold_or_pageout_pte_range` 的守卫后，`clear_young_dirty_ptes` 不再“所有调用者都查过 present”，于是另一个调用者 `madvise_free_pte_range` 也多出了一个任务（判为满足）。保持版重新提取的记录和存档逐条相同，所以这些变化来自引擎本身，不是记录有问题。

**ORD**（1 对，只作诊断）：
- 破坏版 `shmem_huge_global_enabled` 把 `HPAGE_PMD_ORDER > MAX_PAGECACHE_ORDER ? 0 : BIT(...)` 改成 `> 64` 以后，ORD 仍判为满足。
- 原因是 ORD 按整个函数判断“有没有用到上限”，这个函数后面还用了 `THP_ORDERS_ALL_FILE_DEFAULT`，而它在 ORD 的上限集合 `L0` 里。可被改的变量 `maybe_pmd_order` 已经不受限了，这是**ORD 粒度太粗造成的真漏判**。

**XV**：0 个样本。mm/ 里修改类接口前几乎总会先重新读一遍值（例如 `entry = ptep_clear_flush(...)`），按定义取不到守卫点，没有放宽。

## 回归集（`suite.json`，SHA 3e9a3e07…）

- **必过集 12 个**：9 个 P1 破坏版、2 个 P1 保持版（另有 trans_huge 守卫的两处）、1 个 ORD 保持版。以后改 P1、XV、ORD 都要全过。
- **已知失败 12 个**，附原因：
  - 9 个 P1 保持版误翻：P1 认不出 `== 0` 写法；
  - 2 个 P1 破坏版未命中：生成器的问题，另有 trans_huge 守卫；
  - 1 个 ORD 破坏版未命中：函数粒度。
- 以后如果修了 P1 的守卫识别，那 9 个误翻应该转为通过，届时移进必过集。
- 怎么用：对新的引擎代码重跑 `mutreg.py run <id>`，再跑 `score`，比较目标任务的判定。验收批已经用过，以后再改 P1，这 6 对就算开发回归，要另取新的验收批。

## 交给交接文档

- 第 2 轮完成。增量提取和完整重跑等价；P1 删守卫敏感，但认不出等价写法（9/9）；ORD 按函数判断太粗；XV 取不到样本。
- 下一步候选：
  - 给 P1 的守卫识别加上 `== 0` / `!= 0` 这类等价形式；
  - ORD 改成按变量或按行判断“是否受上限约束”；
  - 补 XV 和 EC 族的样本：XV 要允许“重新读取后再次守卫”的形态，EC 要在变异源码上重生成头文件变体。

## 文件

- `criteria*.md`、`criteria_sha256.txt`
- `mutreg.py`、`step.sh`、`runall.sh`、`clean.sh`
- `mutants.json`（生成的变异样本和提交号）
- `result.json`（逐样本结果和各批计分）
- `suite.json`、`suite_sha256.txt`
- `g0b.json`
- `logs/`：`run1_invalid/` 是作废的第一批日志
- WSL：`/root/work/mutreg/{repo,out,t3,invalid_run1}`
