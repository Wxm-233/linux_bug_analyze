# 第十八次规划：静态分析器完成四阶段收敛与来源二实测后，下一步怎么提升效果？

你好，我们在延续之前与你（gpt-6.2-astra）的同一个规划对话（上一次是第十七次规划 `plan17_20261202/astra_plan.md`）。

上次规划之后，我们按你的建议把方案 C（大模型判接收方条件角色 + 程序复核）完整跑通并接进了主线，且在 2026-12-04 完成了四阶段架构收敛、来源二优化、`[前赋值]` 实测重判（新正式主表已升级为 `experiments/case_taxonomy/preassign_20261204/out/table.json`）以及《静态分析器.docx》第八次修订。

用户现在的问题是：

> 那你觉得下一步可以怎样改进我们的静态分析器？你可以和codex中的gpt 6.2 astra xhigh商量一下

请先阅读我的初稿：`experiments/case_taxonomy/plan18_20261204/draft.md`，并按需抽查仓库里最新的关键产出（如 `experiments/case_taxonomy/preassign_20261204/README.md`、`out/ranked_queue.json`、`out/new_candidates.json`、`out/preassign_diff.json`、`static_analyzer/` 下的模块等），然后给出你的独立、尖锐、务实的评估与下一步规划。

## 规则

**只思考和写规划，不要运行实验，不要调用大模型接口，也不要修改已有文件。**
把你的完整规划写入 `D:\homework\software\linux_bug_analyze\linux_bug_analyze\experiments\case_taxonomy\plan18_20261204\astra_plan.md`，用中文。尽量只读必要文件以节省额度。

仍然严格禁止读：
- 任何 `sealed*` 目录，或文件名带 `sealed` 的文件；
- `D:\homework\software\linux_bug_analyze\模型调用测试\codex\` 下的运行记录；
- 仓库根目录的 `DEEPSEEK_API_KEY`、`.env.kimi`、`settings.toml` 等密钥文件。

## 长期约束

1. 只用整版扫描；评测在已知修复的父版本上整版扫描（现已收敛至 `static_analyzer/pipeline.py` + `anyverec3` 基础层）。提交级方式永久禁用。
2. 静态分析器整体保持确定性程序，仅在有明确机械复核机制与配对对照的前提下可审慎使用大模型（当前 Kimi-K3.1-Pro-HighSpeed）。
3. 先写冻结判据再实现；如实报告，不为了结果改判据。
4. 旧实验目录只读，不修改旧轮次文件。
5. 按“轮”排，不按天。
6. 我们只做静态分析器；插桩、模糊测试、运行时执行由另一个人负责，只考虑静态分析器自身质量以及静态侧输出给下游的接口，不规划动态 fuzz 实现。

## 请重点回答

1. 对初稿的事实与逻辑挑刺（尤其检验：12/17 的 `T1∪T2` 排序提升是否存在样本偏差/过拟合？29 个核心 `C1∩C2` 簇的质量究竟如何？）。
2. 对初稿五个候选方向（以及你认为被漏掉的更关键方向）做冷酷排序，明确指出**最值当先做什么**、**哪些应该明确不做或暂缓**。
3. 对大模型（Kimi）的角色定位：是冻结在当前“来源二接收方条件角色判别”职责，还是向 D（EC 消费者）或其他环节扩展？
4. 给出清晰可执行的 **2～4 轮规划**（每轮目标、硬关口、停止条件、模型调用/内核构建预算与预期产出）。
