# condpol_20261204 冻结判据（第十八次规划第 1 轮：修正接收方条件极性、同额基线与复现对齐）

制定日期：2026-12-04（在修改任何代码与运行任何生成之前冻结）

## 一、本轮目标与预算约束

对照 `plan18_20261204/astra_plan.md` 第 1 轮要求，完成三项确定性改造：
1. **修正接收方条件极性反转**：在 `static_analyzer/recv_premise.py` 中新增确定性极性解析与正向条件构造（`polarity_mode="v2"` 为新默认，保留 `"legacy"` 以兼容复现旧版），对每条接收方前提和每条挂载性质补齐四项结构化字段（`raw_cond`、`trigger_action`、`resource_ref`、`required_cond`）及 `polarity_status`（`已定向` / `告警期望（可能继续）` / `未知`），同步更新 `table.json`、`receiver_premises.json` 与 `cards/*.json`；
2. **建立同等审查名额基线与分族统计**：在同一 301 行主表上，用同一排序器构造屏蔽来源二的确定性基线队列（保住 `T1` 35 行不变，T1 之外的次序按预先固定规则 `(prio_rank, eng_order, no)` 决定，绝不读取已知缺陷标签），输出 17 个已登记缺陷行到独立登记族与证据等级的完整映射、前 20/35/50/89/99 等额审查曲线（行数 + 独立族数），以及分别剔除 `B-2026-11-28-3` 与同时剔除 `B-2026-11-28-3` + `B-2026-11-22-2` 后的留出结果；
3. **对齐离线复现入口与防重名**：在 `static_analyzer/pipeline.py` 支持清晰统一的 CLI 参数与 `polarity_mode` 传递，确保单条命令可直接 0 调用离线复现本轮全套 5 份产物；在 `static_analyzer/recv_candidates.py` 为每条簇补充无碰撞唯一键 `unique_cluster_key`（保留原 `cluster_id` 兼容）。

**硬预算约束**：
- Kimi / 外部大模型调用：**0 次**（仅复用 `preassign_20261204/out/cache` 与历史共享缓存）；
- 内核构建：**0 次**；
- 旧实验目录（含 `preassign_20261204/`、`sacore1~4_20261204/`、`recvmain_20261203/`、`pathall_20261202/` 等）：**绝对只读，0 改动**；
- `/root/repos/linux`：保持 `df2908090cda` 干净工作树。

## 二、极性解析与化简规范（写死于实现之前）

1. **退出型守卫与硬断言中止**（`form == "条件退出"` 且 `exit ∈ {"报错退出", "跳转退出", "断言"}`；或 `form == "断言"` 且 `exit ∈ {"BUG_ON", "VM_BUG_ON", "VIRTUAL_BUG_ON", "VM_BUG_ON_PAGE", "VM_BUG_ON_FOLIO", "VM_BUG_ON_VMA", "BUILD_BUG_ON"}`）：
   - 原始条件 `raw_cond` 为触发退出/中止的“不合法条件”；继续执行路径必须满足其逻辑否定 `!(raw_cond)`；
   - `polarity_status = "已定向"`；
   - 布尔安全化简规则（仅对顶层无歧义结构化简，复合式绝不丢括号与操作数）：
     - 去掉外层冗余括号；
     - `!expr` → `expr`（若 `expr` 为原子/调用/成员访问/带括号子式）；
     - 顶层 `A || B` → 逐项安全取反并以 `&&` 连接（德摩根，子项含低优先级运算符时加括号）；
     - 顶层 `A && B` → 若每项均为简单取反形式或两项表达式，保留 `!(A && B)`（比拆成 `||` 更贴近内核开发者阅读习惯，且不丢原结构）；
     - 顶层单目比较反转：`a == b` → `a != b`、`a != b` → `a == b`、`a < b` → `a >= b`、`a <= b` → `a > b`、`a > b` → `a <= b`、`a >= b` → `a < b`；
     - 顶层位掩码非零测试 `expr & mask`（无外层比较符且右侧含 `MASK`/`ALIGN`/`0x`/`- 1`）→ `(expr & mask) == 0`；
     - 顶层单标识符或简单成员访问 `var`（如 `if (!size)` 取反后为 `size`，而 `if (err_flag)` 取反为 `!err_flag`）；
     - 任何无法安全解析或含赋值/三元/逗号副作用的表达式：不强行化简，保守使用 `!(<raw_cond>)`；若源码形态本身无法确认是退出还是正向分支，标 `polarity_status = "未知"` 并原样展示 `raw_cond`。
2. **仅告警断言**（`form == "断言"` 且 `exit ∈ {"WARN_ON", "WARN_ON_ONCE", "VM_WARN_ON", "VM_WARN_ON_ONCE", "WARN", "WARN_ONCE"}`）：
   - 原始条件 `raw_cond` 为触发内核告警的“异常条件”，继续执行时内核仅打印告警而不保证中止；
   - 期望状态同样按上述规则对 `raw_cond` 求逻辑否定 `required_cond`，但 `polarity_status` 必须明确标为 **`告警期望（可能继续）`**；
   - 展示文本必须明确写出“期望满足（仅告警，可能继续）”，不得将其混同为“已保护”或强制拦截。
3. **不改变模型提示词文本**：`package_text(u)` 必须与旧版逐字节一致，保证 100% 命中 `preassign_20261204/out/cache` 与历史共享缓存（0 次新调用）。

## 三、屏蔽来源二的等额基线规则（写死于计算之前）

在同一张 301 行主表上构造 `baseline_no_recv`：
- `T1`：与原 `priority_rows`（35 行）完全一致，层内排序 `(0, -n_need, no)`；
- `T1` 以外的全部 266 行：屏蔽一切来源二接收方属性，统一按 `(1, prio_num, eng_order, -n_need, no)` 确定性排序，其中 `prio_num` 为行字段 `prio`（默认 9），`eng_order` 为 `{"P1": 0, "XV": 1, "EC": 2, "WS": 3, "ORD": 4, "WT": 5, "CTX": 6, "TLB": 7, "WK": 8, "XA": 9}`。严禁读取已知缺陷列表决定次序。

17 个已登记缺陷行映射至 9 个独立登记族（严格依据 `experiments/confirmed_bugs.md`）：
- `B-2026-11-16-3`（QEMU 确认）：行 `23`（ORD shmem force）
- `B-2026-11-15-1`（QEMU 确认）：行 `59`（P1 smaps_pmd_dirty）
- `B-2026-11-16-1`（QEMU 确认，已合入维护者树）：行 `94`（P1 insert_page_pte_pfn）、行 `140`（XV insert_page_mkwrite）
- `B-2026-11-15-2`（QEMU 确认）：行 `152`（XV folio_referenced_mkold）
- `B-2026-11-16-2`（QEMU 确认）：行 `164`（XV lru_gen_mkold）
- `B-2026-11-22-2`（QEMU 确认约定违反，低危）：行 `165`、`166`（EC arm LPAE `pmd_mkinvalid`）
- `B-2026-11-28-3`（仅静态证据，一组）：行 `225`、`226`、`227`、`232`、`233`、`279`、`299`（i386 非 PAE 64 位地址传 `ioremap*`）
- `B-2026-11-20-2`（仅静态证据）：行 `271`（WS AMD MMCONFIG）
- `B-2026-11-28-2`（QEMU 确认，已合入 kexec-7.5）：行 `300`（WS kexec_crash）

## 四、四道验收硬关口

- **G0（确定性夹具与向后兼容）**：
  1. 新增极性解析与化简夹具 ≥ 15 条全部通过；
  2. 既有阶段 1～4 全部 91 条纯离线回归全部通过；
  3. `polarity_mode="legacy"` 在 `df` 上复现 `preassign_20261204` 的 `table.json`、`cards/`、`receiver_premises.json` 逐项 0 差异。
- **G1（极性审计）**：
  1. 追溯全部 12 个已挂载锚点（覆盖全部 163/163 次挂载）：至少 10/12 给出经源码核对的有向条件（`已定向` 或 `告警期望（可能继续）`），**确定项方向错误数 = 0**；第 225、165、153 行必须正确修正；
  2. 从其余 188 个获准前提中按“提前退出 / 仅告警 / 复合条件”三层用固定种子 `20261204` 分层抽查 20 个不同来源锚点，逐条核对源码上下文与生成结果，**确定项方向错误数 = 0**；
  3. 200 个获准前提中标 `未知` 的数量 ≤ 20（防止靠全标未知过关）。
- **G2（全产物输出、同额基线与 5 产物全量离线复现）**：
  1. 301 行键与原 `T1` 35 成员 0 变动，WS 无重复追加，对 `pathall_20261202` 基准表满足 `g2_append_only_pass = true`；
  2. 输出 `equal_budget_eval.json`（17 行→9 族→证据等级表、前 20/35/50/89/99 等额曲线及去族曲线）与 `diff_vs_preassign.json`；
  3. `new_candidates.json` 所有簇均具唯一 `unique_cluster_key`（0 碰撞）；
  4. 通过 `python3 -m static_analyzer.pipeline` 单条 CLI 命令在独立临时目录完成 0 调用离线复现，**逐项比对全部 5 份产物**（`table.json`、`cards/` 301 份、`receiver_premises.json`、`ranked_queue.json`、`new_candidates.json`）100% 一致。
- **G3（纪律、零调用与零泄漏）**：
  1. `frozen_refs_sha256.json` 登记的旧轮次关键文件 0 变动；
  2. 0 次模型调用、0 次内核构建、0 密钥泄露；
  3. `/root/repos/linux` 保持 `df2908090cda` 干净工作树。

## 五、停线条件

若出现以下任一情况，立即停线并如实记录，不强行发布新主表：
1. 12 个已挂载锚点或 20 个分层抽查锚点中，任一确定项出现方向反转错误；
2. 独立目录 CLI 复现时，5 份产物中任一份出现不一致或 WS 重复追加；
3. 触发任何实时 LLM 请求或旧目录文件校验和漂移。
