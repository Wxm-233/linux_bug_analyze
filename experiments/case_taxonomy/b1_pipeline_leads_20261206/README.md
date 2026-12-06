# b1_pipeline_leads_20261206（B1 高危层正式接入 pipeline.py + 5 处新疑点深度核查）

- **日期**：2026-12-06
- **判据哈希**：`e0ff1b364ca9bb5326827fc9283db9f98c0e106796bc17b154891eb8f0c45999`（`criteria.md`，无修订）
- **核心改动**：`static_analyzer/pipeline.py`（新增 Step 7 `--b1-triage off|cached|live`，默认 `off` 保持历史 0 差异）

## Part 1：pipeline.py 工程接入与端到端验收（G0 全过）
- `b1_triage="off"`：不生成 B1 旁表文件、`pipeline_manifest.json` 键集与旧版 100% 一致；
- 缺少 B1 输入时优雅降级，在 `pipeline_manifest.json` 记 `b1_triage_summary.skipped = true`；
- CLI `python3 -m static_analyzer.pipeline ... --b1-triage cached --b1-scan-json ... --b1-cache-dir ...`：
  - **0 次在线调用**（57/58 缓存命中），对主表与 `ranked_queue.json` **零侵入（逐字节一致）**；
  - 透明写出 `b1_triage_full.json`（58 行）与 `b1_high_risk_queue.json`（**17 行 / 17 族，`le20_ceiling_pass: true`**，包含 `crash_shrink_memory`、`srcu_should_expedite` 2/2 已知真缺陷及全部 5 处新疑点）；
- 全量回归（`llm_witness` 15/15 + `sacore4` 92/92 + `llm_b1_triage` 9/9）全过，`/root/repos/linux` 保持干净停在 `df2908090cda`。

## Part 2：5 处高价值 B1 新疑点深度源码/Kconfig/演进核查（仅本地记录，绝不对外报告）

| 编号 | 位置 | 架构影响与 Kconfig | 核心根因 | `07b4`（2026）仍在？ | 诚实定性 |
|---|---|---|---|---|---|
| **L1** | `drivers/tee/optee/protmem.c:66,145,175` | ARM32 LPAE（`OPTEE`+`TEE_DMABUF_HEAPS`，无 `64BIT` 依赖） | 2025 新增代码用 `gen_pool_add`（32 位 `unsigned long`）存 64 位 `phys_addr_t`，`>=4GB` 全链路截断：`phys_to_page` 映错页、`*offs` 下溢、低 32 位为 0 误返 `-ENOMEM` | **是** | **强真缺陷疑点**（与 L2 同根） |
| **L2** | `drivers/tee/tee_heap.c:405,429,485` | ARM32 LPAE（`OPTEE_STATIC_PROTMEM_POOL default y`，`smc_abi.c:1677` 显式设 `pa_width` DMA mask） | 与 L1 同根：`tee_protmem_static_pool_alloc(phys_addr_t paddr, ...)` 直接传入 `gen_pool_add(unsigned long)`，分配/释放全链路截断高 32 位 | **是** | **强真缺陷疑点**（与 L1 同根） |
| **L3** | `drivers/firmware/efi/efi-init.c:115` → `efi.c:862,879` | ARM32 LPAE + `CONFIG_EFI`（`arch/arm/Kconfig:1620`） | `efi_to_phys()` 经 64 位 `md->phys_addr` 返回 `phys_addr_t`（L118 正确传 64 位），但 L115 经 `efi_systab_report_header(..., unsigned long fw_vendor)` 截断高 32 位后再 `early_memremap_ro` | **是** | **强真缺陷疑点** |
| **L4** | `mm/page-writeback.c:1380` | 全部 32 位 Linux 架构（ARM32 / i386 / RV32 等） | `balanced_dirty_ratelimit = div_u64((u64)task_ratelimit * write_bw, dirty_rate | 1)` 先截断进 32 位 `unsigned long`，再在 L1385 做 `> write_bw` 钳制；带宽 >~260MB/s 且 `dirty_rate` 极小时可按 2^32 回绕绕过钳制致限速骤降 | **是** | **强真缺陷疑点** |
| **L5** | `block/bfq-iosched.c:3478` | 全部 32 位 Linux 架构（`CONFIG_IOSCHED_BFQ`） | 32 位下 `div64_ul` 退化为 32 位除数 `div_u64`；当在途 I/O 挂起超 71.6 分钟（`>2^32 us`）时除数回绕，恰为 `2^32 us` 倍数时触发内核除零 | **是** | **条件真缺陷疑点** |
