# 自动生成的 Go 动态检查器包（`resourcecheck` v2 契约，版本 `df2908090cda`）

本目录由 `static_analyzer/go_checker.py` 确定性生成，将静态分析器主表中的每一条待观察资源映射为独立、严格的 Go 检查函数与单测。

## 核心契约（v2）

1. **四态正式入口**：优先调用 `EvalByRow(rowNo, obs)` / `EvalByKey(rowKey, obs)` / `EvalRowXXXXX(obs)`，严格区分：
   - `VerdictSatisfied`（`"satisfied"`）：适用、必需输入齐备、所有硬检查通过；
   - `VerdictViolated`（`"violated"`）：适用、必需输入齐备、至少一项硬检查失败（见 `FailedChecks`）；
   - `VerdictMissingInput`（`"missing_input"`）：缺少必需输入或构建配置常量（见 `MissingInputs`）；
   - `VerdictNotApplicable`（`"not_applicable"`）：目标架构/位宽不在该行适用范围。
2. **显式零值与假值保义**：`HasVal: true` / `HasSigned: true`、`Aux[k] = 0`、`Flags[k] = false` 均按显式观测求值；缺键绝不静默返回 `true` 或回退默认常量。
3. **逐槽绑定**：不同实参槽通过 `Slots[slot]`（或具名 `Aux`）独立绑定，绝不与主操作数 `obs.Val` 串槽。
4. **布尔快捷入口**：`CheckByRow(rowNo, obs)` / `CheckRowXXXXX(obs)` 仅在 `Verdict == VerdictSatisfied` 时返回 `true`。

## 规模汇总

- 总检查函数数：**267**
- 按执行模式分布：`pure_value`（纯数值直算）= **60**，`hybrid`（数值 + 探针标志）= **56**，`needs_probe_flag`（探针布尔标志）= **151**
- 含来源二硬前提的行数：**56**（独立硬前提单测数：**152**），含软告警提示的行数：**9**，未定前提数：**0**
- 自动生成校验用例：正例 267 + 主性质反例 267 + 空快照 267 + 逐键删除 683 + 不适用架构 134 + 独立硬前提失败 152

## 验证命令

```bash
gofmt -l .
go vet ./...
go test -v ./...
```
