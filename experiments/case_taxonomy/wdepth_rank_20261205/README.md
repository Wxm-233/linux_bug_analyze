# 确定性改进：放宽 WS 消费点追踪深度与位域写回 + 修复 T3 排序 WS 沉底（`wdepth_rank_20261205`）

- **日期**：2026-12-05
- **冻结判据**：`criteria.md`（SHA256 `95cc696aba6877decfd224ca91eb232266dccff647aed7e3f8edc8a321b6e2fa`，无修订）
- **关口结果**：**G0 / G1 / G2 / G3 / G4 全部 PASS**
- **资源消耗**：Kimi / 外部模型调用 **`0` 次**；新增内核构建 **`3` 个**（仅 `cd4a3ced4d1c` 的 `arm`/`arm64`/`x86_64`，扫描验签后已全部清理，WSL 剩余空间保持 **`42G`**）；11 份冻结旧参考 0 变动，`/root/repos/linux` 保持 `df2908090cda` 干净。
- **诚实口径声明**：因 `pareval_ws_20261204` 已查看过 `cd4a3ced4d1c`（`irq-gic-v3-its`）的具体断点，本轮在 `cd4a3ced4d1c` 上的结果属于**定向修复验证**而非盲留出泛化评测；全树零误报控制由 `df2908090cda`（`arm` + `i386`）与 `cd4a3ced4d1c`（`arm`）合计 **126,065 次边界调用**的逐条 diff 实证。
- **正式主表**：维持 `experiments/case_taxonomy/condpol_20261204/out/table.json` 不变（`ranker.py` 升级为默认 `ws_t3_mode="v2"` 并保留 `legacy` 0 差异兼容）。

---

## 一、两项确定性代码改动

1. **新增独立模块 `static_analyzer/ws_consumer.py`（并更新 `static_analyzer/ws_merge.py`）**：
   - 只读包装运行时 `widthchain`（不动任何旧实验目录）；
   - 将同单元已知函数定义的实参追踪上限由 `depth == 0`（1 层）放宽至 `depth < 3`（最多 **3 层**），加入 `(callee_canonical_hash, arg_index)` 递归环保护与完整 `via` 证据链串接；
   - 新增语义消费点 `"位域写入"`（同步加入 `W.SEMANTIC`、`W.OBSERVE` 与 `ws_merge.SEMANTIC`）：识别复合按位赋值（`|=`/`&=`/`^=`，如 `*raw_cmd |= (val << l) & mask`）及“经按位/移位编码后写入指针解引用/成员/数组下标的普通赋值”，同时保持算术 `+=` 为 `"累加"`、保持局部变量赋值与 `_printk` 为 `"断点"`。
2. **修复 `static_analyzer/ranker.py`（并透传至 `static_analyzer/pipeline.py` `--ws-t3-mode`）**：
   - 严格保持 `T1`（原 `priority_rows`）、`T2a`、`T2b` 成员 **100% 不变**；
   - 在 `T3` 中将**实测 `WS` 候选**（`engine == "WS"` 且 `各架构的处理.状态 == "有"`，窄宽双侧实测且未找到任何保护）置于 `unprot = 0`（与非 `WS` `未找到保护` 平级，`eng_prio["WS"] = 0`）；将**推断 `WS` 候选**（`状态 == "部分"`）置于 `unprot = 1`（与 `未知` 平级，不再掉入含 `已证明满足` 的 `unprot = 2`）；保留 `ws_t3_mode="legacy"` 0 差异兼容。

---

## 二、关口验证明细

### G0：160 项纯夹具与旧版零回归（PASS）
- 既有 `static_analyzer` 全部 109 条纯夹具（91 旧 + 18 极性）：**109/109 PASS**；
- 既有 `wfix`/`wscan`/`widthscan`/`widthchain` 全部 39 条自测夹具在新 `ws_consumer` 下：**39/39 PASS**；
- 12 条新增纯夹具（2 层 `its_mask_encode` `|=`、3 层 `|=`、普通 `=` 内存位域写入、算术 `+=` 保持累加、反例局部变量写入 / `_printk` / 4 层超限 / 互相递归环保护、`T-down` 2 层位域写、`ranker` 合成序、`ranker legacy` 与 `condpol_20261204/out/ranked_queue.json` 0 差异、`ranker v2` 保持 `condpol` `T1/T2a/T2b` 0 变动）：**12/12 PASS**。

### G1 & G2：全树 126,065 次边界调用 WS 复测与零误报审计（PASS）

| 扫描对象 | 边界记录 / 调用数 | 旧候选数 | 新候选数 | 新增候选 | 丢失旧候选 | 新增候选逐条源码审计结论 |
|---|---|---|---|---|---|---|
| `df2908090cda` `arm`（0 构建） | 39,447 | 9 | 9 | **0** | **0** | 0 新增（仅 1 条 `断点→诊断`）；既有 9 条含 `crash_core` 全保 |
| `df2908090cda` `i386`（0 构建） | 47,272 | 4 | 4 | **0** | **0** | 0 新增（仅 1 条 `断点→诊断`）；既有 4 条含 `AMD`/`acpi_os_ioremap` 全保 |
| `cd4a3ced4d1c` `arm`（3 构建，已清理恢复 `42G`） | 39,346 | 31 | **34** | **3** | **0** | **3/3 全为 `8d76a7d89c12` 真命令编码截断**（`its_build_mapd_cmd:715`、`its_build_vmapp_cmd:904/916`，消费点 `位域写入`）；`its_setup_baser:2480`（`_printk`）保持 `断点`；**全树 0 新增误报** |
| **合计** | **126,065** | **44** | **47** | **3** | **0** | **精准率 3/3 (100%)，新增误报 0** |

### G3：5 版本 `ranker.py` 等额排名复测（PASS）

| 版本 | 总行数 | 分层（`T1/T2a/T2b/T3`，`T1/T2` 均 0 变动） | 关键目标 | 屏蔽来源二基线排名 | 旧 `ranker`（`legacy`） | **新 `ranker`（`v2`）** | 变化解读 |
|---|---|---|---|---|---|---|---|
| `cd4a3ced4d1c`（定向验证） | 261 | 26 / 3 / 7 / 225 | `H1 irq-gic-v3-its`（3 处） | 221 | 230 | **44** | **首次打通并进前 50** |
| `cd4a3ced4d1c` | 261 | 26 / 3 / 7 / 225 | `OBS crash_core` | 247 | 255 | **69** | 沉底→前 99 |
| `cd4a3ced4d1c` | 261 | 26 / 3 / 7 / 225 | `OBS mm/rmap` | 10 | 10 | **10** | T1 不变 |
| `97156a6c355c`（校准双目标） | 245 | 38 / 3 / 9 / 195 | `B1 crash_core` | 232 | 237 | **58** | **沉底→前 60（前 99 真修复族 `1/2→2/2`）** |
| `97156a6c355c` | 245 | 38 / 3 / 9 / 195 | `B2 mm/rmap` | 27 | 27 | **27** | T1 不变 |
| `97156a6c355c` | 245 | 38 / 3 / 9 / 195 | `OBS AMD MMCONFIG` | 229 | 235 | **56** | 沉底→前 60 |
| `df2908090cda`（`condpol` 301 行） | 301 | 35 / 54 / 10 / 202 | `no=300 kexec_crash` | 288 | 135 | **111** | T3 最前列（前 99 不变） |
| `df2908090cda` | 301 | 35 / 54 / 10 / 202 | `no=271 AMD MMCONFIG` | 259 | 123 | **107** | T3 最前列（前 99 不变） |
| `6617da8fb565`（对照，3/3） | 289 | 36 / 0 / 0 / 253 | 行 120 / 206 / 207 | 101 / 166 / 167 | 173 / 89 / 90 | **173 / 89 / 90** | **与旧版逐行全同** |
| `5c7388bcd59d`（对照，5/5） | 265 | 35 / 0 / 0 / 230 | 行 166 / 167 / 179–181 | 132–145 | 154 / 155 / 72–74 | **154 / 155 / 72–74** | **与旧版逐行全同** |

### G4：纪律与零泄漏（PASS）
- 11 份冻结旧参考 SHA256 0 变动；`criteria.md` SHA256 未变；
- Kimi 调用 = **0**；新增构建 = **3 ≤ 3**（全部已清理，WSL 剩余 **`42G`**）；
- `/root/repos/linux` 保持 `df2908090cda` 干净工作树；代码校验和已落盘 `code_sha256.txt`。

---

## 三、复现命令

```bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
export PYTHONHASHSEED=0
python3 "$REPO/experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py" g0
python3 "$REPO/experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py" g1_df
python3 "$REPO/experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py" g2_cd4a
python3 "$REPO/experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py" g3_rank
python3 "$REPO/experiments/case_taxonomy/wdepth_rank_20261205/run_eval.py" g4
```
