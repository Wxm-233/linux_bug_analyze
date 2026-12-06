# llm_witness_20261206 评测判据（Plan 21 方向 A：Kimi-K3.1-Pro 证据驱动跨函数路径/不变量验证器）

- 轮次：`llm_witness_20261206`（Plan 21 第 1 轮 / 方向 A）
- 日期：2026-12-06
- 模型：`Kimi-K3.1-Pro`（网关 `https://llmapi.isrc.ac.cn/v1/chat/completions`，按内容哈希缓存、可离线 0 调用复现）
- 目标：针对 Plan 20 完整 A 线（`B4_full_A`：`path_v2 + nf=v1 + ed=v1 + rank_v3`）之后 Top 99 剩余误报中占比 86.5%（32/37 族）的 `P1/XV` 跨函数/语义不变量保护误报，构建“**大模型提证据（Witness）+ 程序机械核验（W1–W5 五道硬关）**”验证模块 `static_analyzer/llm_witness.py`，在保证真缺陷零误杀的前提下进一步大幅降低 Top 35 / Top 99 误报率。

## 严格防泄漏与分工
- **开发校准集**：`df2908090cda`（含 5 条已知 `P1/XV` 缺陷：`no=59 smaps_pmd_entry`、`no=94`/`no=140 insert_page_into_pte_locked`、`no=152 folio_referenced_one`、`no=164 lru_gen_look_around`）+ 合成纯夹具。
- **留出评测集**：
  1. `07b4377bdbe7`（2026 未见父版本，含未见真修复 `P3_S_migrate_device` 及 `B4_full_A` Top 99 全部 69 个已实审唯一族）；
  2. `97156a6c355c`（含已确认真修复 `f3c493d2f42b` `mm/rmap.c`）。
- **零硬编码红线**：`prompt_witness.txt` 与机械核验器 `verify_witness()` 只允许使用通用 Linux `mm` 页表三态语义（`none` / `present` / `swap-or-nonpresent`）与通用 C 控制流/调用覆盖规则，禁止写入任何特定函数名或文件名的特判规则。

## 五道机械核验硬关（W1–W5，任一不过一律拒收降级）
1. **W1（结构与结论关）**：严格 JSON 解析通过，`verdict == "proven_protected"`、`bypass_risk == "none"`、`protection_kind != "none"` 且 `len(witness) >= 1`。
2. **W2（逐行源码落盘关）**：`witness` 中每一条 `(file, line, quote)` 必须来自本轮上下文包实际提供过的文件与行号范围，且去除多余空白后 `quote` 必须是该行（±1 行容差内）实际源码的真实子串；任一条幻觉立即拒收。
3. **W3（前置支配顺序关）**：当 `protection_kind` 为 `in_func_guard` 或 `in_func_constructor` 时，目标文件内至少有一条已核验 `witness` 满足 `witness.line <= row.line`（保护/构造必须在目标调用之前或同行条件内）。
4. **W4（全调用方完整覆盖关）**：当 `protection_kind == "all_callers_guard"` 时，必须同时满足：(a) 上下文包已穷举全内核树全部调用点（`callers_complete == True` 且 `total_callers >= 1`）；(b) 目标函数未被取地址作回调（`address_taken == False`）；(c) 每个独立调用点均提供了通过 W2 的源码行证据。否则拒收。
5. **W5（反弱谓词陷阱关）**：对于 `req_state == "present"` 的 `in_func_guard`，若所有核验通过的 `quote` 仅包含 `*_none(` 判非空而无任何 `present`/`trans_huge`/`leaf`/`devmap`/构造器/他分支排除证据，一律拒收（防 `!pte_none` 误认 `pte_present`）。

## 验收关口（G0–G3）
- **G0（纯夹具与历史 0 回归，0 模型调用）**：
  - `llm_witness.py` 机械核验器与集成逻辑 ≥ 12 项纯夹具 100% 通过（覆盖 W1–W5 各拒收分支与合法通过分支）；
  - `ranker.py` / `pipeline.py` 默认 `llm_witness_mode="off"` 保持历史 0 差异；`sacore4` 既有离线回归 0 退化。
- **G1（真缺陷零误杀安全红线）**：
  - `df2908090cda` 全部 5 条已知 `P1/XV` 缺陷（59/94/140/152/164）**0/5** 被判 `llm_proven_protected`，全部 17/17 已知缺陷无降档；
  - `97156a6c355c` 真修复 `f3c493d2f42b`（`mm/rmap.c`）**0** 误杀；
  - `07b4377bdbe7` 未见真修复 `P3_S_migrate_device`（`mm/migrate_device.c`）**0** 误杀，且 `B4_full_A` Top 99 中既有`静态证据成立`的 `P1/XV` 族误杀数 **≤ 1 族（误杀率 ≤ 5%，目标 0）**。
- **G2（留出版本 `07b4377bdbe7` 端到端降误报实效，对比 `B4_full_A`）**：
  - 对 `B4_full_A + llm_witness(v1)` 的 Top 35 与 Top 99（含所有新递补入榜家族）做 **100% 源码实审**（0 估算缺口）：
    - Top 35 误报率较 `B4_full_A`（`37.5%`）再降 **≥ 10 pp**（即 `≤ 27.5%`），**或** Top 99 误报率较 `B4_full_A`（`53.6%`）再降 **≥ 8 pp**（即 `≤ 45.6%`）；
    - 且 Top 35 / Top 99 成立族数不降反升（或持平）。
- **G3（可复现与纪律）**：
  - 全部降级行均有可机器重放的 `llm_witness.json` 证据包且二次离线回放 0 模型调用、逐字节一致；
  - `/root/repos/linux` 保持干净停在 `df2908090cda`；0 旧实验目录文件被改写；无密钥泄露。
