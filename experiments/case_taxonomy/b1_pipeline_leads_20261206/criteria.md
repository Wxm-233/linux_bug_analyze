# b1_pipeline_leads_20261206 评测判据（B1 高危层正式接入 pipeline.py + 5 处新疑点深度核查）

- 轮次：`b1_pipeline_leads_20261206`
- 日期：2026-12-06
- 目标：
  1. **工程接入（Part 1）**：将 `static_analyzer/llm_b1_triage.py` 正式接入统一入口 `static_analyzer/pipeline.py` 与 `run_pipeline.sh`（新增 `--b1-triage off|cached|live`、`--b1-scan-json`、`--b1-arm-db`、`--b1-arm64-db`、`--b1-cache-dir`、`--b1-budget`），默认 `off` 严格保持既有主表/排序/Go Checker/manifest 0 差异；开启后透明产出 `b1_triage_full.json`、`b1_high_risk_queue.json`（仅高危 `llm_suspicious_truncation` 分层）并在 `pipeline_manifest.json` 中记录准入指标（含 `≤ 20` 族上限校验）。
  2. **深度核查（Part 2，仅本地记录、不对外报告）**：对 C1 高危层新筛出的 5 处高价值跨架构截断疑点（`drivers/tee/optee/protmem.c:175`、`drivers/tee/tee_heap.c:429`、`drivers/firmware/efi/efi-init.c:115`、`mm/page-writeback.c:1380`、`block/bfq-iosched.c:3478`）逐一执行**完整上下文读码（含分配/释放配对、被调实现、上游输入值域）+ 32 位 ARM LPAE Kconfig 可达性核验 + 2026 新提交（`07b4377bdbe7`）演进核对**，按四档诚实定性：`强真缺陷疑点` / `条件真缺陷疑点` / `理论截断（极难触发）` / `已反证误报`。

## 验收关口（G0–G3）
- **G0（工程接入纯夹具 + 历史 0 差异）**：
  - `pipeline.py` 在 `b1_triage="off"` 时输出文件集合与 `pipeline_manifest.json` 键集与旧版 100% 一致；
  - `pipeline.py` 在 `b1_triage="cached"` + `--b1-scan-json` 下 0 调用跑通 `df2908090cda` 端到端链路，精确产出 17 行 / 17 族 `b1_high_risk_queue.json`（含 `crash_shrink_memory` 与 `srcu_should_expedite` 2/2）；
  - `sacore4`（92 项）+ `llm_witness`（15 项）+ `llm_b1_triage`（9 项）回归 0 退化。
- **G1（5 处疑点全量深度核查，禁止臆测）**：
  - 每处疑点均给出：完整源码行号证据、被调/配对函数真实实现、ARM32 LPAE Kconfig 依赖链、能否实际触发 >32 位值及触发后果、`07b4377bdbe7` 是否仍然存在或已被上游修复、诚实定性结论与可选修复建议（本地记录）。
- **G2（纪律）**：
  - `/root/repos/linux` 保持干净停在 `df2908090cda`；0 旧实验目录文件被改写；不对外报告任何内核问题；无密钥泄露。
