# preassign_20261204 判据（实测 `[前赋值]` 重判与升级新正式主表）

- 轮次：`preassign_20261204`
- 日期：2026-12-04
- 模型与预算：**Kimi-K3.1-Pro-HighSpeed，总 API 调用严格 ≤ 30 次**（由程序硬熔断 `budget=30`，密钥从仓库根 `.env.kimi` 读取，绝不打印或写入日志/缓存）；**内核构建 0 次**；不修改任何旧轮次目录（含 `recvmain_20261203`、`sacore1~4_20261204`）与 `/root/repos/linux` 工作树。

## 一、目的与交付

1. **实测 `[前赋值]` 重判**：在 `df2908090cda` 增强提取（`ws_seed=True, filter_nommu=True, include_pre_assign=True, state_mode="v2"`）上，对不含 `[前赋值]` 的锚点 100% 复用已有只读缓存，仅对含 `[前赋值]` 且 `status == "有使用证据"` 的锚点调用 Kimi 重判，实证验证阶段一离线发现的 4 条假前提（`A098` `do_plt_call`、`A101` `stub_for_addr`、`A104` `got_section = i`、`A176` `*hart = of_get_cpu_hwid`）能否被真实剔除，同时核查所有发生结局翻转的锚点，确保不误伤真前提。
2. **升级新正式主表与全套交付物**：通过关口后，基于 `pathall_20261202/out/table.json` 生成新的正式主表与配套交付物：
   - `out/table.json`（301 行，仅在 `properties` 末尾追加“接收方用法”，启用 `state_of_v2` + `ws_seed` + `filter_nommu` + `[前赋值]` 净化后的前提）
   - `out/cards/`（301 份任务单）
   - `out/receiver_premises.json`
   - `out/ranked_queue.json`（非破坏性四层优先队列：`T1` 原 35 行不变、`T2a`、`T2b`、`T3`）
   - `out/new_candidates.json`（C1/C2 旁路定向提示）
   - `out/preassign_diff.json`（`[前赋值]` 开启前后逐条对照表）

## 二、关口（G0–G3）

- **G0（离线预检 + 纯夹具，0 调用）**：
  - 确认不含 `[前赋值]` 的全部待送锚点 100% 命中旧缓存（`non_pre_assign_misses == 0`）；
  - 确认含 `[前赋值]` 且需调用模型的锚点数 ≤ 28（为补查/重试留余量，硬上限 `budget=30`）；
  - 阶段一~四共 91 项纯夹具只读回归全过。
- **G1（`[前赋值]` 实测重判，≤ 30 次调用）**：
  - `calls.json` 实际调用次数 ≤ 30，解析失败/超时后最终未解决数 ≤ 2；
  - 4 条已知假前提（`A098`、`A101`、`A104`、`A176`）至少剔除 ≥ 3 条（不再获准为 `已核对前提`）；
  - 产出 `out/preassign_diff.json`，对所有发生结局变化的锚点逐条人工复核并记入 `README.md`。
- **G2（新正式主表质量与离线重放回归，0 额外调用）**：
  - `g2_check`（只追加检查）通过：相对 `pathall_20261202/out/table.json`，原有 301 行及全部原字段（`path.outcome`、`n_need`、原 `properties`）零改动；
  - `T1` 严格等于原 35 行 `priority_rows`；
  - `ioremap_cache` 全部 6 行（225、226、227、232、233、299）均成功挂载，17 条已知缺陷行前两层覆盖 ≥ 12/17；
  - 以 `mode="cached"`（读旧缓存 + 本轮 `out/cache`）离线重放，与在线结果逐条完全一致（0 新调用）。
- **G3（纪律与环境）**：
  - 冻结旧参考脚本 SHA256 0 变动；
  - 密钥扫描 0 泄露；
  - `/root/repos/linux` 保持 `df2908090cda` 干净；总构建 0；总调用 ≤ 30。

## 三、停止与修订规则

- 本文件冻结后不得修改；若调用出现服务端异常/连续 3 次同类报错，程序自动熔断并停止，报告用户决定。
