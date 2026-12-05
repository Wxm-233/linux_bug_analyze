# sacore2_20261204 判据（阶段二：来源二并入任意版本入口、WS/接收方覆盖修补与上行供给盘点）

- 轮次：`sacore2_20261204`
- 日期：2026-12-04
- 预算与资源约束：**0 次大模型调用、0 次内核构建**；不修改任何旧轮次目录（含 `anyverec3_20261202`、`recvreq_20261129`、`recvmain_20261203`、`recvrole1~5`、`sacore1_20261204`）；不动 `/root/repos/linux` 工作树。

## 一、交付范围

1. **提取器收敛（`static_analyzer/req_extract.py`）**：将 `recvreq_20261129/recvreq.py` 的源码函数表与显式条件要求提取逻辑无硬编码地收敛进 `static_analyzer/`，使独立包能够对任意内核版本源码树直接提取 `funcs` 和 `reqs`，不再依赖跨轮导入旧脚本。
2. **任意版本来源二接入（`static_analyzer/anyver_recv.py` 与 `sacore2_20261204/anyver_entry.sh`）**：
   - 在 `static_analyzer/recv_premise.py` 上增加显式参数开关：`ws_seed`（是否用主表 WS 证据补充接收方集合）、`filter_nommu`（排除 MMU 构建中未编入的 `nommu.c` 接收方）、`mode`（`off` / `cached` / `live`）与跨版本共享缓存目录；
   - 提供独立可调用入口 `anyver_recv.py`，在 `anyverec3` 的 `fields/final/` 之后执行来源二挂载（不修改旧 `anyverec3_20261202/`），并严格执行 G2 只追加检查（绝不改动原主表任何字段，仅在 `properties` 末尾追加“接收方用法”）。
3. **WS 接收方匹配审计与修补**：
   - 全量审计 `recvmain_20261203` 中 132 条按架构+接口名+实参位置的 `Q_WS` 回退匹配及 30 行未挂载 WS 行；
   - 解决因 5 个主构建未编入调用方而漏掉的同架构已缓存接收方（重点验证 `ioremap_cache` 行 225、226、227、232、233、299），以及排除 `nommu.c` 等非 MMU 假接收方。
4. **上行方向（架构返回 / 出参 → 公共层接收方）零调用供给盘点**：
   - 基于 `df2908090cda` 的全树边界记录（`dir == "上行"` 与 `dir == "下行+上行（出参）"`）与源码，统计公共层调用方对架构返回值/出参的显式检查规模；
   - 区分“硬断言/不变量检查（`BUG_ON`/`WARN_ON`/`VM_BUG_ON`）”与“常规错误返回处理（`if (ret < 0) return` 等）”，排除高频基础原语后评估接口族分布、与现主表重叠度，并给出是否值得纳入来源二的数据依据。

## 二、关口（G0–G4）

- **G0（纯静态夹具，0 调用，0 构建）**：
  - `req_extract`、`ws_seed`、`filter_nommu`、`anyver_recv`（`off`/`cached` 模式与未命中记账）新增夹具全部通过；
  - `sacore1_20261204` 的 G0 66 项回归保持 66/66 通过。
- **G1（`req_extract` 回归，0 调用，0 构建）**：
  - `static_analyzer.req_extract.extract_funcs_and_reqs(/root/repos/linux)` 在 `df2908090cda` 上提取出的 `funcs` 与 `reqs`，与 `recvrole1_20261202/out/df2908090cda/{funcs,reqs}.json.gz` 逐条一致（0 差异）。
- **G2（三版本任意版本入口接入与共享缓存，0 调用，0 构建）**：
  - `df2908090cda`：
    - 兼容模式（`mode="cached", state_mode="v1", ws_seed=False, filter_nommu=False`）与 `recvmain_20261203/out/table.json` 301/301 行 0 差异；
    - 增强模式（`mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True`）G2 只追加通过，且 WS `ioremap_cache` 6 行（225、226、227、232、233、299）均成功挂上接收方前提（0 新增模型调用）。
  - 历史父版本 `6617da8fb565`、`5c7388bcd59d`（基于 `anyverec3_20261202/out/<rev>/fields/final/` 与共享只读缓存池）：
    - 以 `mode="cached", state_mode="v2"` 跑通全流程，产出 `table.json`、`cards/`、`receiver_premises.json`、`recv_stats.json`；
    - 两版本 G2 只追加检查全过；准确报告锚点数、共享缓存命中数、未命中数（估算若开 `live` 需补调次数）以及已挂载接收方前提的行数。
- **G3（WS 匹配审计与上行供给盘点，0 调用，0 构建）**：
  - 产出 `out/ws_match_audit.json`：核清全部 132 条 `Q_WS` 回退匹配（架构、目标文件、槽位一致性与异常项）及 30 行未挂载 WS 行的逐因分类；
  - 产出 `out/upstream_supply.json`：覆盖 `df2908090cda` 全部上行与出参边界记录，给出公共层显式检查规模、硬断言 vs 失败处理分层统计、代表样例与可行性结论。
- **G4（纪律与环境）**：
  - 冻结旧参考脚本（含 `sacore1_20261204/verify.py`、`anyverec3_20261202/anyverec3.py`、`recvreq_20261129/recvreq.py` 等）SHA256 0 变动；
  - 无密钥泄露；`/root/repos/linux` 保持 `df2908090cda` 干净；模型调用 0；内核构建 0。

## 三、停止与修订规则

- 本文件冻结后不得修改；若运行中发现判据口径缺陷或设计问题，须停止并记录 `criteria_amendment1.md` 交用户确认。
- 本轮不得发起任何真实大模型 API 请求；`6617da8fb565` / `5c7388bcd59d` 上未命中共享缓存的锚点仅作数量与清单统计，是否追加实测调用由用户在阶段二汇报后决定。
