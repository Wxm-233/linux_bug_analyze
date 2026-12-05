# 自动生成的 Go 动态检查器包（`resourcecheck`，版本 `cd4a3ced4d1c`）

本目录由静态分析器末端导出模块 `static_analyzer/go_checker.py` 自动生成（0 模型调用、纯确定性翻译）。
每个候选行对应一个独立的 Go 判定函数 `CheckRowXXXXX(obs ResourceObs) bool`：
- 返回 `true`：该跨层资源在本次动态观测中**满足所需状态**（正常）；
- 返回 `false`：该跨层资源**违背所需状态**（触发疑似语义失配）。

## 一、生成汇总

- 覆盖主表总行数：**261**（注册表 `Registry` 完整 1:1 映射）
- 按执行模式分布：
  - `pure_value`（纯数值，Go 直接算）：**98** 行
  - `hybrid`（数值 + 内核探针标志混合）：**4** 行
  - `needs_probe_flag`（需动态插桩上报状态标志）：**159** 行
- 按引擎分布：{'CTX': 3, 'EC': 38, 'ORD': 51, 'P1': 65, 'TLB': 4, 'WK': 5, 'WS': 38, 'WT': 8, 'XA': 2, 'XV': 47}
- 配套自动化单测：`checkers_gen_test.go`（共 **522** 个正/反例校验）

## 二、快速对接方式（Go / Syzkaller）

```go
obs := resourcecheck.ResourceObs{
    Arch: "arm",
    Val:  0x100001000, // 例如在 kernel/crash_core.c:469 抓到的 ram_res->end
}
if ok, found := resourcecheck.CheckByRow(300, obs); found && !ok {
    // 触发语义失配告警！
}
```

在带 Go 1.22+ 的机器上直接验证编译与全部 522 个成对正反例：

```bash
go test -v ./...
```

## 三、文件清单

- `go.mod`：独立 Go 模块声明
- `types.go`：`ResourceObs`、`CheckerSpec` 及位宽/对齐/指针/标志位辅助函数
- `checkers_gen.go`：全部 261 个 `CheckRowXXXXX` 函数与 `Registry`
- `checkers_gen_test.go`：全部 261 行的成对正/反例单元测试
- `manifest.json`：机器可读总清单（含每行 `required_inputs` 与独立函数源码字符串）
