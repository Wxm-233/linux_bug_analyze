# 阶段一判据：核心包收敛 + 来源二质量修复（sacore1_20261204）

2026-12-04。对应优化规划阶段一（用户 12-04 批准：“可以，按照你规划的来吧，逐阶段推进”）。

本轮回答两个问题：
1. 能否在不修改任何旧 `experiments/case_taxonomy/` 目录的前提下，把静态分析器目前 7 层只读导入链（`recvmain → recvrole5 → ... → recvreq`）与后处理链（`cls2`、`evid4`、`outfix`、`perbuild`、`pathall`）收敛成无全局状态、显式传参的独立包 `static_analyzer/`，并在 `df2908090cda` 上做到与现行正式输出逐行一致（0 次新模型调用、0 次内核构建）？
2. 针对《静态分析器》文档第六节“来源二：接收方用途”记录的两处明确质量缺陷——`state_of()` 粗分类把对齐/移位误判为“范围内”、证据包缺少“判断前最近赋值语句”（M08 错因）——新实现能否在夹具与 `df` / `recvrole5` 离线数据上准确修复，同时保持兼容旧缓存重放？

约束：
- 所有旧 `experiments/case_taxonomy/` 目录文件**只读不改**；
- 本轮模型调用 **0 次**（全部重放 `recvmain_20261203/out/cache`）、内核构建 **0 次**；
- 不 `git commit`、不 `git push`、不切分支、不读/不打印密钥。

---

## 一、交付物设计

### 1. 独立包 `linux_bug_analyze/static_analyzer/`

| 模块 | 职责 |
|---|---|
| `__init__.py` | 导出核心类型与入口 |
| `textutil.py` | C 源码注释/字符串抹空、括号匹配、语句切分、多类型词别名提取（含 `recvrole5` 规则）、注释清除、无 `git` 依赖的目录搜索 `grep_like_git`（排序与 `git grep` 一致） |
| `recv_premise.py` | 完整收敛接收方用途步骤：下行边界接收方与形参槽提取（含声明→同架构定义解析）、S1 链绑定检查、锚点合并、证据包构建（支持 `include_pre_assign=False/True` 开关）、控制流继续路径检查 `on_path`、Kimi 调用层（带 SHA 缓存、预算、连续失败熔断、离线 `_no_net` 重放）、机械复核 `check5`、状态分类（`state_mode="v1"` 兼容原版 / `state_mode="v2"` 精确版）、主表追加与任务单写出 |
| `postproc.py` | 参数化收敛进主表前的后处理链：`cls2` 两类归并、`evid4` 四列证据、`outfix` C1/C2/C3 与结构化字段（逐层追调用链 ≤10 层，用 `grep_like_git` 取代 `git grep`）、`perbuild` 单输入拆分探针生成/IR 读值/按架构计票与排序、`pathall` P1/XV 逐路径守卫判定（沿调用方 ≤3 层）、`final` 优先清单汇总 |
| `prompt_role.txt` | 与冻结的 `recvrole5_20261203/prompt.txt` 逐字节一致（SHA256 `67c202bb...`） |

### 2. 两项来源二质量修复规格

- **修复 A：`state_of_v2(cond, preds, shape, param, aliases)`**
  - 按优先级判定状态：
    1. **错误指针**：匹配 `IS_ERR` / `IS_ERR_OR_NULL`；
    2. **对齐**：匹配 `IS_ALIGNED` / `PAGE_ALIGNED` / `offset_in_page`、位掩码对齐 `&\s*\([^()&|]+?\s*-\s*1\)`、命名对齐掩码（`ALIGN`/`PAGE_MASK`/`OFFSET_MASK`/`SHMLBA`）或低位 2 的幂减一常量掩码（`0x1`/`0x3`/`0x03`/`0x7`/`0x07`/`0xf`/`0x0f`/`0x1f`/`0x3f`/`0x7f`/`0xff`/`0xfff`）；
    3. **非空**：对形参/别名本身的直接判空（`!v`、`v == NULL`、`NULL == v`、`v != NULL`）；
    4. **谓词为真**：`preds` 非空（取首个谓词名）；
    5. **范围内**：先去掉 `->`、`<<`、`>>` 后仍存在关系比较符（`<=`/`>=`/`<`/`>`），或为纯高位溢出移位检查（如 `pfn >> (64 - PAGE_SHIFT)`）；不再把普通移位表达式（如 `<< PAGE_SHIFT`、`>> P4D_SHIFT`）误判为“范围内”；
    6. **其他**：以上都不满足时保留条件原文。
- **修复 B：证据包可选补 `[前赋值]`（`include_pre_assign=True`）**
  - 从条件表达式中提取以形参或别名为根的被检左值表达式（如 `mdesc->vmpck`、`p->field`、`p`）；
  - 在函数体开头到条件位置 `st0` 之间，找到最后一条对该目标执行直接赋值（`=`，排除 `==`/`!=`/`<=`/`>=`）的语句；
  - 若找到且不含 `return`/`if`/`for`/`while`，在证据包 `[条件]` 之前插入一条 `role="前赋值"` 语句（并相应顺延后续编号，`package_text` 仍正确标明 `判断语句是 #<条件编号>`）；
  - 当 `include_pre_assign=False` 时，生成的证据包与 `recvmain_20261203` 逐字节完全相同，保证旧缓存 100% 命中。

---

## 二、验收关口

| 关口 | 内容 | 通过条件 |
|---|---|---|
| **G0（纯夹具自测）** | 运行 `sacore1_20261204/verify.py g0`（无需内核源码、无网络） | 全过：① 原有 `recvrole5` 21 条 + `recvmain` 16 条夹具全过；② `state_of_v2` ≥12 条夹具全过（含 `A020` 对齐、`A038` 下标不误判范围、`A051`/`A065`/`A095`/`A115`/`A205` 对齐、`A090` 移位范围等）；③ `[前赋值]` ≥5 条夹具全过（含 M08 形态捕获、无关变量不捕获、关闭开关时逐字兼容）；④ `postproc` 夹具全过（`cls2`、`outfix` C1/C2/C3、`perbuild` IR/拆文件/计票、`pathall` 任务提取与结论映射、`grep_like_git` 顺序一致） |
| **G1（`recv_premise` 离线回归与改进分析）** | 运行 `verify.py g1`（WSL，离线 `_no_net`，读 `/root/work/anyver/df2908090cda` 与 `/root/repos/linux`） | ① `state_mode="v1"` + `include_pre_assign=False` 下：343 锚点、268 送模型、缓存重放 268/268、203 获准前提、主表 301 行（58 行追加 146 条）与 `recvmain_20261203/out/{table.json,receiver_premises.json}` 及 301 份 `cards/` **逐行完全一致**；② 输出 `state_mode="v2"` 对比报告 `out/state_v2_diff.json`（确认 `A020` 改为“对齐”、`A038` 改为“其他”）；③ 输出 `out/pre_assign_scan.json`（确认 `recvrole5` 的 M08 准确捕获第 1561 行 `mdesc->vmpck = get_vmpck(...)`） |
| **G2（`postproc` `df` 端到端回归）** | 运行 `verify.py g2`（WSL，不新建构建、复用 `perbuild_20261201/out/encoding.json`） | 用 `static_analyzer.postproc` 复算 `outfix` → `perbuild` → `pathall` 后，主表 301 行和 35 行优先清单与 `pathall_20261202/out/table.json` 逐行完全一致（仅允许声明的 `note` 字段不同，或逐字段一致） |
| **G3（纪律与环境核对）** | 运行 `verify.py g3` | ① 旧轮次参照脚本（`recvreq.py`、`recvrole1..5.py`、`recvmain.py`、`outfix.py`、`perbuild.py`、`pathall.py`、`anyverec3.py`）SHA256 与开工前完全一致；② `static_analyzer/` 与 `sacore1_20261204/` 中无密钥泄漏；③ `/root/repos/linux` HEAD 为 `df2908090cda` 且工作树干净；④ 模型调用 0、构建 0 |

---

## 三、只报告项（不作通过/失败门槛）

- `state_mode="v2"` 在 203 个获准前提上各类别前后的数量变化及变化明细；
- `include_pre_assign=True` 在 df 343 个锚点和 `recvrole5` 30 个留出单元上触发 `[前赋值]` 的条数与样例。

统计行格式：`模型调用 0；构建 0；新确认缺陷 0；新疑点 0`。
