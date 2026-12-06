# 第十九次规划：静态分析器完成第十八次规划、WS 确定性修复与 Go Checker 后，下一步怎么改进？

你好，我们在延续之前与你（gpt-6.2-astra）的同一个学术静态分析研究规划对话（上一次是第十八次规划 `plan18_20261204/astra_plan.md`）。

上次规划后，我们严格按你的三轮建议执行完了第十八次规划全部三轮（`condpol_20261204`、`sidecar_audit_20261204`、`pareval_ws_20261204`），并针对第 3 轮暴露的两处确定性断点落地了 `wdepth_rank_20261205`（3 层 WS 消费点+位域写入、`ranker v2`），又应下游动态测试同学的需求补齐了末端 Go 检查函数导出层 `gochecker_20261205`（已用 `go1.22.2` 实测 807 函数/1,614 单测全过），文档与代码已整理推送（`8dcd1208`）。

用户现在的问题是：

> 你觉得我们下一步该怎么改进？你可以和gpt6.2astra商量一下

请先阅读我的初稿：`experiments/case_taxonomy/plan19_20261205/draft.md`，并按需只读抽查仓库里最关键的最新产物（例如 `experiments/case_taxonomy/pareval_ws_20261204/README.md`、`wdepth_rank_20261205/README.md`、`sidecar_audit_20261204/README.md`、`gochecker_20261205/README.md`、`static_analyzer/` 下的最新模块等），然后给出你的独立、尖锐、务实的评估与下一步 2～4 轮规划。

## 规则

**只思考和写规划，不要运行实验，不要调用大模型接口，也不要修改已有文件。**
把你的完整规划写入 `D:\homework\software\linux_bug_analyze\linux_bug_analyze\experiments\case_taxonomy\plan19_20261205\astra_plan.md`，用中文。尽量只读必要文件以节省额度。

仍然严格禁止读：
- 任何 `sealed*` 目录，或文件名带 `sealed` 的文件；
- `D:\homework\software\linux_bug_analyze\模型调用测试\codex\` 下的运行记录；
- 仓库根目录的 `DEEPSEEK_API_KEY`、`.env.kimi`、`settings.toml` 等密钥文件。

## 长期约束

1. 只用整版扫描；评测在已知修复的父版本上整版扫描（`anyverec3` + `ws` + `static_analyzer/pipeline.py`）。提交级方式永久禁用。
2. 静态分析器整体保持确定性程序，仅在有明确机械复核机制与配对对照的前提下审慎使用大模型。
3. 先写冻结判据再实现；如实报告，不为了结果改判据。
4. 旧实验目录只读，不修改旧轮次文件。
5. 按“轮”排，不按天。
6. 我们只做静态分析器（Linux 内核跨架构语义一致性静态分析）；动态插桩、运行时执行由另一位同学负责，我们只考虑静态分析器自身质量与静态→动态的输出接口。

## 请重点回答

1. 对初稿的挑刺与盲区诊断：结合最近 5 轮真实数据，指出当前最致命的短板与最容易踩的坑。
2. 对初稿 5 个候选方向（A 盲留出评测 / B 深化 WS / C 新增检查族 / D 上游缺陷核查 / E 深化 Go Checker）以及你认为被漏掉的方向做冷酷排序，明确**最值当先做什么**、**哪些该冻结或暂缓**。
3. 对来源二（Kimi）的最终定位建议。
4. 给出清晰可执行的 **2～4 轮规划**（每轮目标、硬关口、停止条件、构建/调用预算与预期产出）。
