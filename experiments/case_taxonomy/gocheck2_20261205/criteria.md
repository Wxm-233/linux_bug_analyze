# 第十九次规划第 1 轮冻结判据：修复 Go 动态检查函数契约与实参槽绑定（`gocheck2_20261205`）

日期：2026-12-05  
基准内核与三版输入表（只读，不修改任何旧实验目录）：
- `df2908090cda`（301 行）：`experiments/case_taxonomy/condpol_20261204/out/table.json`
- `97156a6c355c`（245 行）：`experiments/case_taxonomy/pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json`
- `cd4a3ced4d1c`（261 行）：`experiments/case_taxonomy/wdepth_rank_20261205/out/cd4a3ced4d1c/pipeline_W1_Sk/table.json`

旧参考对照包（只读，用于生成新旧差异清单并校验 0 改动）：
- `experiments/case_taxonomy/gochecker_20261205/out/{df2908090cda,97156a6c355c,cd4a3ced4d1c}/go_checkers/`

预算上限：**0 次大模型调用、0 次内核构建**；只修改 `static_analyzer/go_checker.py`（及必要的 `pipeline.py` 透传），不修改任何上游静态分析引擎或正式主表。

---

## 一、修复目标与契约定义

1. **四态显式判定（正式分发入口 `EvalByRow` / `EvalRowXXXXX`）**：
   - `VerdictSatisfied`（`"satisfied"`）：适用、必需输入齐备、全部硬检查通过；
   - `VerdictViolated`（`"violated"`）：适用、必需输入齐备、至少一项硬检查失败（记录具体 `FailedChecks`）；
   - `VerdictMissingInput`（`"missing_input"`）：适用但缺少至少一项必需输入/配置常量/操作数槽（记录精确 `MissingInputs`）；
   - `VerdictNotApplicable`（`"not_applicable"`）：观测架构或配置不在该行适用范围内（如 64 位架构传入仅限 32 位目标的 `WS`/`WT` 行，或非目标架构传入架构特定 `EC`/`WK`/`CTX`/`XA` 行）。
   - 保留 `CheckRowXXXXX(obs ResourceObs) bool` 与 `CheckByRow(rowNo, obs) (bool, bool)`，语义收紧为仅当 `Verdict == VerdictSatisfied` 时返回 `true`（缺输入绝不再静默返回 `true`）。
2. **显式零值 / 假值与“从未提供”严格区分**：
   - `ResourceObs` 增设 `HasVal bool`、`HasSigned bool` 与 `Slots map[int]uint64`、`BuildConfig string`；
   - `Flags` 与 `Aux` 必须按 Go map 键存在性（`v, ok := m[k]`）判定是否提供；删除所有静默默认值回退（如 `ORD` `max_pagecache_order` 默认 `11`、对齐掩码默认 `0xfff`/`0x1fffff`、`FlagFalse` 缺键返回 `true`）；
   - 显式赋值 `Val: 0, HasVal: true`、`Signed: 0, HasSigned: true`、`Aux[k] = 0`、`Flags[k] = false` 必须保留原义并参与求值。
3. **逐版本、逐行键、逐实参槽与取值时刻绑定**：
   - 每行 `CheckerSpec` 必须携带 `Rev`、`RowKey`（`rev|engine|file:line|func|sig`）、`Applicability`（适用架构/位宽/配置说明）与逐操作数 `InputField`（含 `Field`/`Key`/`Slot`/`ParamName`/`Moment`/`Type`/`Required`）；
   - 严禁不同实参槽共用 `obs.Val`：
     - `WS` 槽 0（`ioremap#0` 等）：主操作数 `obs.Val` = 槽 0 `phys_addr`，`size` 绑定槽 1（`Slots[1]`/`Aux["size"]`），`last_addr` 绑定 `Aux["last_addr"]`；
     - `WS` 槽 1（`ioremap#1` 全部 11 行：229/231/233/235/237/244/246/249/255/258/276 及 `97156`/`cd4a` 同类行）：主操作数 `obs.Val` = 槽 1 `size`，`phys_addr` 必须独立绑定槽 0（`Slots[0]`/`Aux["phys_addr"]`），`last_addr` 绑定 `Aux["last_addr"]`；
     - `XV`/`XA` 对齐附加前提（如 `df` 第 153、212 行）：对齐地址必须绑定槽 1（`Slots[1]`/`Aux["address"]`/`Aux["addr"]`），掩码绑定 `Aux["align_mask"]`，严禁复用 `obs.Val`；
     - 无法明确绑定操作数的未知跨槽值表达式不得强行绑定 `obs.Val`，必须标明 `undetermined` 并保留行与原因。
4. **软提示（`告警期望`）严格非侵入**：
   - 软提示仅记录在 `SoftAdvisories`，单独违反或缺键绝不改变主判定 `Verdict`。

---

## 二、硬关口（全部通过才可发布新版 Go Checker 包）

- **G0（全量输入与适用性完备）**：三版全部 **807 行**（`df` 301 + `97156` 245 + `cd4a` 261）均有完整的 `Rev`/`RowKey`/`Applicability`/`RequiredInputs` 清单；全部 807 行在空快照 `ResourceObs{}` 下均返回 `VerdictMissingInput`（0 行静默通过或静默违反）。
- **G1（逐键删除与显式零/假保义）**：对全部 807 行的每一项必需输入逐个删去，100% 返回 `VerdictMissingInput` 且 `MissingInputs` 命中该键；对显式 `false` 与显式 `0` 均保留原义；适用架构受限的行在传入不适用架构时 100% 返回 `VerdictNotApplicable`。
- **G2（附加硬前提独立单测 + 独立手写契约核对）**：
  - 全部 807 行中**每一条**可执行附加硬前提均有至少 1 个独立测试例（主性质满足、其余前提满足、仅该附加前提失败 → `VerdictViolated` 且 `FailedChecks` 命中该前提 ID）；
  - 独立手写期望单测（不从生成器反推）100% 通过：
    1. `df` 第 **112** 行（`swap_entry`）：空快照/单缺 `present`/单缺 `none` 均 `MissingInput`，双 `false` `Satisfied`，任一 `true` `Violated`；
    2. `df` 第 **23** 行（`ORD`）：缺 `max_pagecache_order` 或缺 `HasVal` 均 `MissingInput`；显式 `max_pagecache_order=0, Val=0` `Satisfied`；`max_pagecache_order=0, Val=1` `Violated`（证明未回退 11）；
    3. `df` 第 **229** 行及全部 **11 行**槽 1 `WS` 范围行（229/231/233/235/237/244/246/249/255/258/276）：用反例 `Val=0x1000`、`Slots[0]=0x2000`、`last_addr=0x1fff` 数学证明 `Val` 与 `phys_addr` 未串槽；显式 `Val=0` 判 `Violated` 而非 `MissingInput`；缺槽 0 `phys_addr` 判 `MissingInput`；传 `x86_64` 判 `NotApplicable`；
    4. `df` 第 **153** 行（`XV` 对齐+软提示）、第 **165** 行（`EC` 软提示不翻判）、第 **212** 行（`XA` 对齐+`pud_present`）、第 **239** 行（`WS` `!mtrr_check` 缺键 `MissingInput`/显式 `false` `Satisfied`/`true` `Violated`）。
- **G3（真实 Go 1.22.2 工具链与无回归）**：三版新包全部通过 `gofmt -l`（0 差异）、`go vet ./...`（0 告警）、`go test -v ./...`（全部 PASS）；独立输出新旧差异清单 `out/diff_vs_gochecker_v1.json` 列出有意纠正的旧行为；既有 160 项纯静态分析夹具 0 回归；`frozen_refs_sha256.json` 校验 0 改动；0 次大模型调用、0 次内核构建。

## 三、停止条件

- 若任一行在缺必需输入时仍返回 `VerdictSatisfied` 或 `VerdictViolated`，或任一已知错槽行仍复用 `obs.Val`，或任一 `go vet`/`go test` 失败，则**停止发布新版检查包**，如实记录失败原因。
