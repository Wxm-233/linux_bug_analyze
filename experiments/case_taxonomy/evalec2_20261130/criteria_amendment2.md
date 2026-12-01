# evalec2 判据修订 2

2026-11-30，Claude。写于第 1 个父版本 `6617da8fb565` 第二次批跑（修订 1 之后）在 wire 停下之后、看任何计分结果之前（这次批跑没走到 score）。**只修批跑脚本，不改关口、计分和选样。**

## 发生了什么

第二次批跑（`batch_6617da8fb565_run2.txt`）：5 个构建都有了（arm64、arm 这次真的重编）；caches、oldtable、segA、bres、t3、task4 退出码 0；**wire 退出码 1**。wire 里 evid 的重放关口 G1 要求“重放 task3/task4 的结果 == 本版本 task4 步骤的输出”，结果 `rows [250, 294]`、`table_identical False`、`t3_verdicts False`，停下，后面要读的 `cls3wire/evid/out/table.json` 没生成。

原因：链路通过“影子 CT”（`anyver.py` 的 `shadow(v)`，目录 `/root/work/anyver/<rev12>/ct`）让老轮次代码读本版本的参考文件。`shadow()` 见到目录已存在就直接返回。`6617da8fb565` 的这个目录是 11-29 anyver2/anyver3 跑这个版本时建的（时间 2026-11-29 13:56），里面的链接指向 `anyver2_20261129/out/6617da8fb565/` 的输出（当时没有 EC 存档，表 250 行），而本轮的输出在 `evalec2_20261130/out/6617da8fb565/`（294 行，多出的 44 行正是 EC）。第 6 轮的 `4eb5bbde3ccb` 以前没被 anyver 跑过，目录是新建的，所以没遇到。第 2 个父版本 `5c7388bcd59d` 也有同样的旧目录。

**影响范围**：用影子 CT 的只有 t3、task4、wire、prove（`anyver.py` 第 211、231、271、275、294 行）。caches、oldtable、segA、bres 不读它；它们在工作目录里的产物（`cc_*`、`config_symbols`、`lines_*`、`funcs`、`edges`、`rec_*`）时间都是 11-30 20:31–21:28，是这次批跑新写的。工作目录里另外两样旧东西：`avail_*`（同一版本的 allyesconfig 配置树，只依赖版本和架构，谁建都一样，保留）；`ec_stub`（只在没有 EC 存档时用，这次 t3 日志显示用的是真存档：规律 2140、候选 44，没用到）。所以这次的 t3、task4 是在旧参考上算的，要重跑；之前的步骤不用。

## 改什么

`batch.sh`：

1. 开跑前检查 `/root/work/anyver/<rev12>/ct`：存在且其中 `task4_20261125/result.json` 的链接不指向本轮 `out/<rev12>/result.json` 时，改名为 `ct.stale_<时间>`（不删），让 `shadow()` 按本轮输出重建。
2. 加环境变量 `FROM=<步骤>`：只允许 t3 及之后的步骤，跳过 EC 存档、构建和此前的步骤，从该步骤接着跑完全链、计分和清理。

`6617da8fb565` 用 `FROM=t3` 接着跑：第二次批跑的 caches、oldtable、segA、bres 产物直接用。第二次的输出改名保留：`batch_6617da8fb565_run2.txt`，t3、task4、wire 三步的日志改为 `logs/6617da8fb565_{t3,task4,wire}_run2.log`。第二次的代码 SHA 存为 `code_sha256_run2.txt`。第 2 个父版本照常整批跑（开头的检查会挪开它的旧 `ct`）。
