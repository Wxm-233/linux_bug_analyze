# 第二十次规划：如何在提升召回率的同时降低误报率？

你好，我们在延续之前与你（gpt-6.2-astra）的同一个学术静态分析研究规划对话（上一次是第十九次规划 `plan19_20261205/astra_plan.md`）。

上次规划后，我们严格按你的建议完整执行了第十九次规划全部三轮并诚实收官（均 0 新增 Kimi 调用）：
- 第 1 轮 `gocheck2_20261205`：按你揪出的两处硬错把 `static_analyzer/go_checker.py` 升级为 v2 四态契约 + 逐槽绑定，三版 807 行全过 `go1.22.2` `gofmt`/`go vet`/`go test`（含 1,661 逐键删除、299 不适用架构、173 独立硬前提失败 + 手写 `contract_manual_test.go`）；
- 第 2 轮 `blindprep_20261205`：封装目标盲化整版入口 + 彻底解耦消融（消除 `S0` 排序器混杂），确定性冻结 3 主测 + 1 预留未见父版本名单；
- 第 3 轮 `blindeval_20261205`：完成 18/18 完整构建、144 份输出冻结后一次性解盲——双分母 3/3 可评分，严格命中 1/3（`P3_S_migrate_device` `mm/migrate_device.c` 稳定排 Top 35 第 15 名；两处位宽截断 `P1_W_trace` 与 `P2_W_dmacma` 因无 `arch/` 边界调用全臂 0/2），增强档相对基线前 99 净增 0 族，按冻结判据诚实止步（不触发第 4 轮）；同时完成 54 个分层盲审包（单审）：Top 35 误报 44.4% / 成立 44.4%，36..99 误报 66.7% / 成立 5.6%，100+ 误报 88.9% / 成立 0.0%（`WS` 0/6 误报）。
- 随后我们按用户要求做了 0 构建轻量确定性降噪 `noisefix_20261206`：新增 `static_analyzer/noise_filter.py` 清理纯 `ORD SWAPFILE_CLUSTER`（N1）与未映射 `EC id:pfn→transform`（N2，RISC-V `pmd_pfn`/`pud_pfn` `& PMD_MASK` 对齐掩码），8 版本复测 0 退化，3 个 2026 新版本从 246 行压至 195 行（-20.7%），清出 Top 99 中 7 条未映射垃圾行后自然将 5 条 QEMU 实锤的 RISC-V 1GB PUD 缺陷补入第 94～99 名，第 3 轮盲审包命中 9/9=100% 已被反证，全表事后估算误报率从 78.5% 降至 70.1%、Top 99 从 60.1% 降至 58.8%。

用户现在直接问：
> 你可以和gpt商量一下怎样提升召回同时降低误报率

请先阅读我的初稿：`experiments/case_taxonomy/plan20_20261206/draft.md`，并按需只读抽查仓库最新关键产物（例如 `experiments/case_taxonomy/blindeval_20261205/README.md`、`blindeval_20261205/out/fp_reviewer_a.json`、`noisefix_20261206/README.md`、`static_analyzer/ranker.py`、`static_analyzer/noise_filter.py`、`static_analyzer/postproc.py` 等），然后给出你独立、尖锐、务实的诊断与下一步 **2～4 轮可执行规划**。

## 规则

**只思考和写规划，不要运行实验，不要调用大模型接口，也不要修改已有文件。**
把你的完整规划写入 `D:\homework\software\linux_bug_analyze\linux_bug_analyze\experiments\case_taxonomy\plan20_20261206\astra_plan.md`，用中文。尽量只读必要文件以节省额度。

仍然严格禁止读：
- 任何 `sealed*` 目录，或文件名带 `sealed` 的文件；
- `D:\homework\software\linux_bug_analyze\模型调用测试\codex\` 下的运行记录；
- 仓库根目录的 `DEEPSEEK_API_KEY`、`.env.kimi`、`settings.toml` 等密钥文件。

## 长期约束

1. 只用整版扫描；提交级方式永久禁用。
2. 静态分析器整体保持确定性程序，仅在有明确机械复核机制与配对对照的前提下审慎使用大模型。
3. 先写冻结判据再实现；如实报告，不为了结果改判据。
4. 旧实验目录只读，不修改旧轮次文件。
5. 按“轮”排，不按天。
6. 我们只做静态分析器（Linux 内核跨架构语义一致性静态分析）；动态插桩、运行时执行由另一位同学负责。

## 请重点回答

1. **对初稿与当前瓶颈的尖锐拆解**：围绕“**同时提升召回率与降低误报率**”这一目标，结合 `blindeval_20261205`（特别是 `fp_reviewer_a.json` 里剩余 27 条误报的真实模式）和 `noisefix_20261206` 数据，指出哪些降误报和提召回动作是**真杠杆**、哪些是**伪杠杆/会炸误报的陷阱**。
2. **降误报侧（A1 `P1`/`XV` 守卫与结构噪声、A2 `EC` 公共调用方/硬件域耦合、A3 排序器重整）**：给出最具体、最低风险、能实打实压低 Top 35 与 Top 99 误报率的设计顺序。
3. **提召回侧（B1 `WS` 扩到架构分化类型如 `u64→unsigned long`/`phys_addr_t→int`、B2 排除通用截断、B3 构建/契约扩展、B4 大模型反证）**：冷酷评估每项的收益与误报风险，明确该做什么、不该做什么。
4. **给出清晰可执行的 2～4 轮规划（Plan 20）**：每轮目标、硬关口（含召回与分层误报双指标）、构建与模型调用预算、以及明确的止损停线条件。
