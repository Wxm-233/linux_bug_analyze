# llm_b1_triage_20261206 评测判据（Plan 21 方向 C：Kimi-K3.1-Pro 驱动的 B1 位宽旁表精筛与证据不足核查）

- 轮次：`llm_b1_triage_20261206`（Plan 21 第 2 轮 / 方向 C）
- 日期：2026-12-06
- 模型：`Kimi-K3.1-Pro`（网关 `https://llmapi.isrc.ac.cn/v1/chat/completions`，按内容哈希缓存、可离线 0 调用复现）
- 目标：
  1. **Part C1（B1 跨构建位宽旁表精筛，提召回）**：针对 Plan 20 第 3 轮止损留在旁表的 `df2908090cda` 全量 58 行 / 52 唯一 B1 家族（`arm` 64→32 窄化 vs `arm64` 64→64 非窄化），使用“**源码+被调原型上下文 + `Kimi-K3.1-Pro` 结构化证据 + B-W1~W4 机械核验**”自动剥离明确有界/32 位虚拟地址空间映射大小等良性窄化，在 **2/2 已知 B1 缺陷零误杀**的前提下将留存家族数压至 Plan 20 第 3 轮原定准入线（**≤ 20 族**）以内，并对全部留存族逐一源码实审；
  2. **Part C2（Top 99 `证据不足` 族语义核查）**：对 `07b4377bdbe7` `B4_full_A` Top 99 中全部 11 个`证据不足`家族（含 Top 35 的 5 个 `WS`/硬件域家族）提供完整函数与调用上下文由 `Kimi-K3.1-Pro` 产出源码逐行证据化分诊，并逐一源码复核其准确率。

## 零硬编码红线
- 提示词 `prompt_b1_triage.txt` 与机械核验器 `verify_b1_witness()` 仅可使用通用 Linux C 位宽/范围/32位虚拟地址空间与数值上界规则，禁止出现任何目标函数名（如 `crash_shrink_memory`、`srcu_should_expedite`）或文件名的硬编码特判。

## B1 机械核验硬关（B-W1～B-W4，仅当全部通过才允许标记为 `llm_benign_bounded` 降级）
1. **B-W1（结构与结论关）**：严格 JSON，`verdict == "benign_bounded"`、`truncation_risk == "none"`、`benign_kind ∈ {"explicit_range_clamp", "small_domain_invariant", "api_32bit_va_size"}` 且 `len(witness) >= 1`。
2. **B-W2（逐行源码落盘关）**：每条 `witness` 的 `(file, line, quote)` 必须来自上下文包实际展示的源码行（±1 行或双行拼接容差），禁止任何幻觉引文。
3. **B-W3（前置顺序关）**：当 `benign_kind == "explicit_range_clamp"` 时，目标函数内至少有一条核验通过的 `witness` 满足 `witness.line <= row.line`。
4. **B-W4（防空泛借口关）**：当 `benign_kind == "api_32bit_va_size"` 时，目标位置必须是 `call_arg#*` 且至少有一条核验通过的 `witness` 指向目标调用行或被调函数签名（证实窄化发生在 32 位虚拟地址映射/分配长度实参，而非物理地址/文件偏移/大计数赋值）。

## 验收关口（G0–G3）
- **G0（纯夹具，0 调用）**：≥ 8 项纯夹具 100% 通过（覆盖 B-W1～B-W4 全部通过与拒收路径、离线缓存回放 0 调用一致）。
- **G1（B1 已知真缺陷零误杀红线）**：
  - `kernel/crash_core.c:488 crash_shrink_memory`（`B-2026-11-28-2`）与 `kernel/rcu/srcutree.c:1257 srcu_should_expedite`（`B-2026-11-28-1`）**2/2 全部保留**（0 误杀为 `llm_benign_bounded`）。
- **G2（B1 噪声压缩与实审精度）**：
  - 52 个 B1 唯一族经核验精筛后留存族数 **≤ 20 族**（或压缩率 ≥ 50%），且对**全部留存族 100% 源码实审**统计真疑点率与误报率；
  - 对被判定为 `llm_benign_bounded` 的族抽审（或全审）验证无明显真截断漏杀。
- **G3（Top 99 `证据不足` 核查与可复现）**：
  - 11 个 `证据不足` 族全量产出带逐行源码证据的结构化核查结果并逐一源码复核；
  - 离线二次回放 0 调用一致；`/root/repos/linux` 保持干净；0 旧实验文件被改写。
