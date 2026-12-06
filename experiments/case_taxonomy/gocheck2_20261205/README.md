# 第十九次规划第 1 轮：修复 Go 动态检查函数契约与逐槽绑定（`gocheck2_20261205`）

日期：2026-12-05  
冻结判据：`criteria.md`（SHA256 `331efa5dde930417560b093ae9b1c73a58f8a96fde045b9a152f42d5c5b3b546`，无修订）  
资源消耗：**0 次大模型调用、0 次内核构建、旧实验目录 0 改动（7 份 `frozen_refs_sha256.json` 校验 0 差异）**  
结论：**G0～G3 四道硬关口全部 PASS，v2 版 Go Checker 包可正式发布交付。**

---

## 一、修复内容（`static_analyzer/go_checker.py` v2 契约）

1. **四态正式判定（`EvalByRow` / `EvalByKey` / `EvalRowXXXXX`）**：
   - 严格区分 `VerdictSatisfied`（满足）、`VerdictViolated`（违反，附精确 `FailedChecks`）、`VerdictMissingInput`（缺输入，附精确 `MissingInputs`）与 `VerdictNotApplicable`（架构/位宽不适用）；
   - 保留向后兼容的布尔入口 `CheckRowXXXXX(obs)` / `CheckByRow(rowNo, obs)`，语义收紧为**仅当 `Verdict == VerdictSatisfied` 时返回 `true`**，缺输入绝不再静默返回 `true`。
   - 解决 Go 包级初始化循环：将 `Registry` 与 `RegistryByKey` 放入 `func init()` 初始化。
2. **显式零值/假值保义，彻底移除静默默认值**：
   - `ResourceObs` 增设 `HasVal bool`、`HasSigned bool`、`Slots map[int]uint64` 与 `BuildConfig string`；
   - `ReadFlag` / `ReadAux` / `ReadSlot` / `ReadVal` / `ReadSigned` 均按显式存在性返回 `(val, ok)`；
   - 删除 v1 中 `FlagFalse` 缺键返回 `true` 与 `AuxOrDefault`（`max_pagecache_order=11`、`align_mask=0xfff/0x1fffff`）静默回退。
3. **逐版本、逐行键、逐实参槽与取值时刻绑定**：
   - 每行 `CheckerSpec` 携带 `Rev`、`RowKey`（`rev|engine|file:line|func|sig`）、`Applicability`（适用架构/位宽/构建说明）与逐操作数 `InputField`（含 `Slot`/`ParamName`/`Moment`）；
   - 修复全部槽位串用问题：
     - `WS` 槽 1（`df` 全部 11 行 `ioremap#1`：229/231/233/235/237/244/246/249/255/258/276 及 `97156`/`cd4a` 同类行）：主操作数 `obs.Val` = 槽 1 `size`，`phys_addr` 独立绑定 `Slots[0]`/`Aux["phys_addr"]`，`last_addr` 绑定 `Aux["last_addr"]`；
     - `WS` 槽 0（`ioremap#0` 42 行）：`phys_addr` = `obs.Val`，`size` 独立绑定 `Slots[1]`/`Aux["size"]`；
     - `XV` 第 153 行与 `XA` 第 212 行：对齐地址独立绑定槽 1（`Slots[1]`/`Aux["address"]`/`Aux["addr"]`），显式要求 `Aux["align_mask"]`，不碰主资源 `obs.Val`；
     - 对缺少明确槽绑定的未知值前提提供安全兜底：标记入 `UndeterminedChecks` 并保留行与原因，不强行复用 `obs.Val`。
4. **软提示（`告警期望`）严格非侵入**：仅记录于 `CheckResult.SoftAdvisories`，不改变主判定 `Verdict`。

---

## 二、四道硬关口验收结果（`result.json`）

| 关口 | 状态 | 关键核验指标 |
|---|---|---|
| **G0（全量完备与空快照拦截）** | **PASS** | 三版共 **807 行**（`df` 301 + `97156` 245 + `cd4a` 261）全量具备 `Rev`/`RowKey`/`Applicability`/`RequiredInputs`；807/807 在空快照 `ResourceObs{}` 下均返回 `VerdictMissingInput` |
| **G1（逐键删除、显式零/假与适用性）** | **PASS** | **1,661** 个逐键删除测试 100% 返回 `VerdictMissingInput` 并精准报告缺键；**299** 个不适用架构测试 100% 返回 `VerdictNotApplicable`；显式 `0`/`false` 保留原义 |
| **G2（附加硬前提独立单测 + 独立手写契约）** | **PASS** | **173** 条可执行附加硬前提 100% 通过独立单测（主性质通过、仅该前提失败）；未定槽位夹具验证通过（`undetermined=1, hard=0`）；独立手写 `contract_manual_test.go` 对 `df` 第 112、23、全部 11 行槽 1 `WS`（含槽分离数学反证）、153、165、212、239 行 100% 通过 |
| **G3（Go 1.22.2 实编、无回归与零篡改）** | **PASS** | 三版新包全部通过 `gofmt -l`（0 差异）、`go vet ./...`（0 告警）、`go test -v ./...`（PASS）；既有 **160/160** 纯静态分析夹具 0 回归；`pipeline.py` 兼容入口 `generate_go_package` 验证通过；7 份旧参考与 `criteria.md` SHA 0 改动 |

---

## 三、相对 v1（`gochecker_20261205`）的有意行为纠正统计（`out/diff_vs_gochecker_v1.json`）

| 版本 | 总行数 | 缺键 `FlagFalse` 静默通过已修 | 静默默认常量回退已删 | 实参槽独立绑定 | 架构/位宽适用性强制校验 | 显式 0 值 `HasVal`/`HasSigned` 守卫 |
|---|---:|---:|---:|---:|---:|---:|
| `df2908090cda` | 301 | 30 | 60 | 55（含全部 11 行槽 1 `ioremap#1` + 42 槽 0 + 153/212） | 134 | 148 |
| `97156a6c355c` | 245 | 29 | 63 | 5 | 71 | 86 |
| `cd4a3ced4d1c` | 261 | 25 | 52 | 4 | 94 | 101 |

---

## 四、复现命令

```bash
python3 experiments/case_taxonomy/gocheck2_20261205/run_round1.py
```

输出产物位于 `experiments/case_taxonomy/gocheck2_20261205/out/{df2908090cda,97156a6c355c,cd4a3ced4d1c}/go_checkers/` 与 `out/diff_vs_gochecker_v1.json`。
