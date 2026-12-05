# linux_bug_analyze：给 GPT（Codex）的项目说明

本项目由 Claude Code 和 GPT（用户在 Codex 中直接运行）**轮流**推进。

## 开始工作前必读

1. 外层主文件夹的 **`../交接文档.md`**，全文都要读：研究目的、环境与路径、当前进度、下一步、每轮流程、规则。**先读“四、当前进度”开头的“〇、新对话先看”总览**，它概括了截至最近的整体现状、正式版文件、踩过的坑和推荐的下一步。
2. **`../进度日志.md`** 的最后两三条：上一位停在哪里。

一切以这两份文件为准。本文件只摘要最重要的几条。

## 摘要

- **方向**（2026-11-06 起）：只做跨架构缺陷**发现**。用静态分析识别公共层与架构层之间的边界代码和语义失配点位，之后接定向差分模糊测试（动态/模糊测试是另一个人的工作，我们不做）。不做修复与迁移；除“从接收方用途提取条件”一步可试用大模型（见下面规则一节，目前模型不进主表）外，不用大模型。检查分为**师兄新版文档（主文件夹《跨架构缺陷bug Fuzz_new.docx》，2026-11-28 晚）的两类**。11-28 上午采用的三类（资源格式不匹配 / 资源检查缺失 / 资源更新缺失）合并为两类，更早的“类型一致性 / 实现一致性 / 调用上下文”早已作废：
  - 一、**类型或位宽失配**（= 原资源格式不匹配）：同一资源跨层后，或经过不同架构的实现后，类型或位宽不一致，出现截断或溢出；
  - 二、**资源状态失配**（= 原资源检查缺失 + 资源更新缺失；师兄文档暂名“资源状态缺失”并注明名字不好，用户 11-28 同意由我另起名字，这里用“资源状态失配”，代码里只在 `cls2_20261128/cls2.py` 的常量 `S2` 里）：接收方使用跨层资源时要求它处于某个状态，某个架构下的路径可能把不满足要求的资源交给依赖它的操作，而接收方没有检查。
  
  九个引擎的规则不变：先按“引擎 × 签名”归到原三类（`cls3_20261128/rules.json`），再机械映射成两类（`cls2_20261128/out/rules.json`）；主表里 `check` 是两类，`check3` 保留原三类，`case` 是子情形。出表、整版扫描、评分、任务单、审查簇的接法见 `cls3wire_20261128/` 和 `cls2_20261128/`。
  
  文档里固定用这两个名字。

- **当前在做**：见交接文档“四”开头“〇”里最上面的第十五、十六、十七次规划及 12-04 收敛与实测段落。现在的静态分析器是一条线：5 个构建 → 相对分层 → 全树边界与资源 → 按性质表分派 → 十个检查判定（九个引擎 + 截断扫描 WS）→ 按两类归类 → 进主表前的后处理（补证、四列证据、改正输出、逐架构探针、路径保护、接收方用法）→ 主表、对照表、动态验证任务单、四层优先队列（原 35 行保留为 T1）、接收方前提表和旁路新候选提示。**正式主表 12-04（第十八次规划第 1 轮）起是 `experiments/case_taxonomy/condpol_20261204/out/table.json`**（在 `preassign_20261204` 基础上 0 调用、0 构建修正接收方条件极性反转：全部 200 个获准前提按 `polarity_mode=v2` 分为 144 已定向 + 56 告警期望（可能继续），全部 12 个已挂载锚点 163/163 挂载与 20 个分层抽查锚点 32/32 零方向错误，补齐 `raw_cond`/`trigger_action`/`resource_ref`/`required_cond`/`polarity_status`；配套 `out/cards/` 301 份、`out/receiver_premises.json`、`out/ranked_queue.json`、`out/equal_budget_eval.json`（17 行→9 族等额与去族基线）、`out/new_candidates.json`（203/203 无碰撞 `unique_cluster_key`）；单条 CLI 离线复现命令见 `condpol_20261204/README.md`，5 产物 100% 一致；12-05 新增 `static_analyzer/ws_consumer.py` 3 层 WS 消费点+`位域写入`、`ranker.py` `ws_t3_mode=v2`（修正实测 WS 在 T3 沉底）与 `static_analyzer/go_checker.py` Go 动态检查函数导出层 `--emit-go-checkers`，共 12 模块，详见 `wdepth_rank_20261205/` 与 `gochecker_20261205/`）。此前 12-04 曾为 `experiments/case_taxonomy/preassign_20261204/out/table.json`（基于收敛后的独立 10 模块包 `static_analyzer/` 与统一入口 `static_analyzer/pipeline.py`，实测 29 次 Kimi 调用重判 25 条带 `[前赋值]` 锚点，实证剔除 A098/A101/A176 三条假前提、0 误伤，获准前提净化为 200 个；应用 `state_of_v2` 修正 15 处状态归类；`ws_seed`+`filter_nommu` 零调用补齐 `ioremap_cache` 全部 6 行，主表 301 行不增删、64 行挂上接收方用法共 163 条；配套 `out/cards/` 301 份、`out/receiver_premises.json` 200 个、`out/ranked_queue.json` 四层队列 `T1 35/T2a 54/T2b 10/T3 202`、`out/new_candidates.json` 旁路提示 29 核心簇）。此前 12-03 曾为 `experiments/case_taxonomy/recvmain_20261203/out/table.json`（pathall 之上，第④步“接收方用途”接进主线：第③步下行边界的接收方判断经大模型 Kimi 判角色 + 程序复核，获准的使用前提作为“接收方用法”候选性质追加到 58 行；不增删行；门槛用户定为 85%；另出接收方前提表 `out/receiver_premises.json`；任务单 `recvmain_20261203/out/cards/`；在 pathall 之后 WSL 跑 `python3 recvmain.py units`、`run`、`write`、`g34`，有缓存不重问）。再之前是 `experiments/case_taxonomy/pathall_20261202/out/table.json`（perbuild 之上给 P1/XV 105 行写路径结论 path.outcome：已证明满足 5、未找到保护 52、未知 48；任务单 `pathall_20261202/out/cards/`；在 perbuild 之后跑 `python3 pathall_20261202/pathall.py run`；定义域要求用规则，大模型不进主表）。再之前是 `experiments/case_taxonomy/perbuild_20261201/out/table.json`（outfix 之上给 P1/XV 105 行加逐构建处理 per_build、两条候选性质 n_need/n_support；任务单 `perbuild_20261201/out/cards/`；在 outfix 之后跑 `python3 perbuild_20261201/perbuild.py run`，需 df 5 个主构建树）。再之前是 `experiments/case_taxonomy/outfix_20261201/out/table.json`（301 行，改正 XV 交换格式写反、接口提升调用链、第 212 行，加 sites/properties/path 字段；任务单 `outfix_20261201/out/cards/`；在 wsmain 之后跑 `python3 outfix_20261201/outfix.py run`）。此前是 `experiments/case_taxonomy/wsmain_20261201/out/table.json`（301 行 = 下面说的 223 行 + 第十个检查 WS（截断扫描 wfix 的候选，78 行，优先级二）；任务单 `wsmain_20261201/out/cards/`；重新出表在下面最后一步 mark.py 之后再在 WSL 跑 `python3 wsmain_20261201/wsmain.py run`）。原正式主表 `experiments/case_taxonomy/pathchk_20261129/out/table.json`（11-29 起；223 行，和 evid4 相同，只有 116、117 两行的“路径保护”按逐路径判断标为“有”，两类：类型或位宽失配 12、资源状态失配 211；`check3` 保留三类；带对应程度、预期和实测方向，以及新 Design 要的四列证据“依赖操作、要求的状态、各架构的处理、路径保护”，每列有“有 / 部分 / 缺”状态；逐任务结论在 `cls2_20261128/out/tasks.json.gz`，任务单在 `cls2_20261128/out/cards/`。重新出表：先 cls3wire `bash run.sh table`、`python wire.py tasks`，再 p1xvprove `bash run.sh run`，再 `python official_20261128/build.py`，再 `python cls2_20261128/cls2.py run`，再 `python evid4_20261128/evid4.py run`，最后 `python pathchk_20261129/mark.py`（它读 `pathchk_20261129/out/verdicts.json`；要重算逐路径判断，先在 WSL 跑 `python3 pathchk_20261129/pathchk.py run`））；任意版本的整版扫描用 `cls3wire_20261128/wire.py scan <版本>`（WSL，`bash run.sh scan <版本>`）。**任意版本出正式结果（从编译到正式主表）12-02 起用 `bash experiments/case_taxonomy/anyverec3_20261202/batch.sh <rev12>`**（WSL root；在 anyverec2 的 11 步之后接 cls2、轻量任务单、wchain、evid4、outfix、perbuild、pathall、final，输出 `anyverec3_20261202/out/<rev12>/table.json`、`cards/`，字段与正式主表一致，但不含 WS 和用调用图的任务单各节；固定 `PYTHONHASHSEED=0`；删树前先跑 `g2pre`，失败留树；`FROM=<步骤>` 续跑时缺树自动重编；老版本缺接口时部分探针记“未知”，见该目录 README）；12-01 起曾用 `anyverec2_20261201/batch.sh <rev12>`（影子目录不再跨轮复用，缺 EC 存档自动补做、构建树缺失强制重编、补四份缓存；下面是它沿用的 anyverec 说明）；原 11-30 起用 `anyverec_20261130/anyverec.py`（WSL；它只读导入 anyver3，父版本有 EC 存档就接上，每版本写 `ec_status.json`；步骤见该目录 README；新版本先用 cmtlb/ctxeff3/weakov2/xvatom2 的 `engine <rev>` 补齐 `/root/work/commitmode_cache/{TLB,CTX3,WK,XA2}/<rev>.json` 再跑 task4；失败时不要 clean），取代 anyver3。**截断扫描（类型或位宽失配）11-30 起用 `wfix_20261129/wfix.py scan <模式>`**（WSL，`bash run.sh scan <模式>`，模式 arm|i386|i386am|arm32|mips32|ppc32|rv32；`compare` 和原轮次逐条对照），取代 `wscan_20261128/wscan.py`。
- **内核镜像先用 kbuild 取**：`python3 $REPO/tools/kbuild/kbuild.py get <提交号> <架构> plain|kcov [--mut 文件:变异名]`，已有的直接复用，不要每轮重建。说明见 `tools/kbuild/README.md`。
- **环境**：
  - **大文件不允许放 C 盘**。WSL 的虚拟磁盘在 `D:\WSL\Ubuntu`，上限 200G（11-15 时剩余约 85G）；E 盘是不常连的外接盘，不放常用数据；
  - 仓库在 WSL 中的路径是 `/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze`；
  - 内核源码在 `/root/repos/linux`，只读，构建用 `O=`；
  - WSL 命令写成 `.sh` 文件运行，第一行 `source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh`；
  - 不要用 `nohup … &` 放到后台，长任务前台分批跑。

## 结束工作时必须做

1. 在 **`../进度日志.md` 末尾追加翔实记录**，格式见该文件开头。要能让 Claude 不看对话就接着做：
   - 改了哪些文件；
   - 运行了什么命令、结果数字；
   - 停在哪一步；
   - 下一步的具体命令；
   - 哪些没验证。
   
   长任务每完成一个阶段就先记一条。
2. 更新 `../交接文档.md` 的“四、当前进度”一节。
3. 不再写 `experiments/codex_worklog.md`，该文件已由 `../进度日志.md` 取代。

## 规则（详见交接文档“六”）

- 中文；给老师看的文档用“我”，术语先解释、配真实例子。
- 先写 `criteria.md` 并记 SHA256，再实现；不为结果改判据，要改另写 amendment。
- 如实报告，没取得的数字写 `null`。
- 失败分两种：
  - 自己的命令写错，改正后重跑；
  - 实质性失败，停下记录，交给用户决定。
- 不 commit/push/切分支；不改 `文章写作/*_latest.docx`、`汇报/` 下的实验总结与周报、旧轮次文件；不调用大模型接口（例外：12-01 起分析器“从接收方用途提取条件”一步按师兄文档可用大模型，只在用户批准的轮次里由程序调用；12-02 起模型是 `Kimi-K3.1-Pro-HighSpeed`，密钥从仓库根 git 忽略的 `.env.kimi` 读，原先的 `DeepSeek-V4.1-Flash-1017` 用 `DEEPSEEK_API_KEY`，都不读不打印；网关 `https://llmapi.isrc.ac.cn/v1/chat/completions`，调用代码见 `recvllm_20261202/recvllm.py` 的 `ask()`。recvllm～recvllm5 五轮都没过关，**用户 12-02 定：定义域等要求继续用规则，模型暂不进主表**；规划见 `experiments/case_taxonomy/plan16_20261201/README.md`）；不读不打印密钥；不联网下载、不安装软件；不对外报告内核问题；不结束别人的进程。
- 只改本轮实验目录、`../进度日志.md`、`../交接文档.md` 的“当前进度”一节。改别处要先在日志中说明理由。
