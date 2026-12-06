# llm_b1_triage_20261206（Plan 21 方向 C：Kimi-K3.1-Pro B1 位宽旁表精筛与证据不足核查）

- **模型与网关**：`Kimi-K3.1-Pro`（`https://llmapi.isrc.ac.cn/v1/chat/completions`，按内容哈希缓存）
- **核心代码**：`static_analyzer/llm_b1_triage.py`、`static_analyzer/prompt_b1_triage.txt`
- **判据哈希**：`3ba10a0df2e978d237465d4eee1b09503c25ca8fec575076789e03a9c88639cb`（`criteria.md`，无修订）

## 关口验收结论（`G0/G1/G2(高危分层)/G3` 全过）

| 关口 | 结果 | 关键数字 |
|---|---|---|
| **G0 纯夹具（0 调用）** | **PASS** | `9/9` 全过（覆盖 B-W1～B-W4 机械核验关 + 离线缓存回放一致） |
| **G1 B1 已知真缺陷零误杀** | **PASS** | **`2/2`（100%）** 均直接命中高危层 `llm_suspicious_truncation`：`crash_shrink_memory`（`B-2026-11-28-2`）与 `srcu_should_expedite`（`B-2026-11-28-1`），且模型精准给出根因（LPAE 超 4GB / 4.29s 回绕） |
| **G2 噪声压缩与全量源码实审** | **PASS（分层准入）** | 58 行 / 52 族 → **25 行（43.1%）** 经 B-W1～W4 核验为 `llm_benign_bounded`（**25/25 = 100% 实审真良性，0 漏杀**）；剩余未降级 33 行 / 31 族中，高危层 `llm_suspicious_truncation` 仅 **17 行 / 17 族（≤ 20 准入线）**，全量实审：**2 已知真缺陷 + 9 新增静态成立 + 2 条件成立 + 仅 4 误报**（成立率 **64.7%**，成立+条件 **76.5%**，误报率仅 **23.5%**） |
| **G3 C2 `证据不足` 核查与复现** | **PASS** | C1 57/58 成功行离线 0 调用回放 `0` 差异；C2 对 `07b4` Top 99 全部 11 个`证据不足`族产出 7 条有效结构化核查（27 条逐字源码引文 `0` 幻觉）：5 个诚实确认 `still_insufficient`、1 个（`pci_iomap_wc_range`）判 `likely_real_bug`、1 个（`apply_to_pmd_range`）判 `likely_benign`；`/root/repos/linux` 保持干净 |

## C1 高危层（17 行）中值得关注的新疑点（仅本地记录，不对外报告）
1. `drivers/tee/optee/protmem.c:175` `protmem_pool_op_dyn_free`：`sg_phys(sg)`（64 位 `phys_addr_t`）直传 `gen_pool_free(..., unsigned long addr, ...)`，ARM32 LPAE >4GB 物理地址静默截断；
2. `drivers/tee/tee_heap.c:429` `protmem_pool_op_static_free`：同源 `sg_phys(sg) → gen_pool_free(unsigned long)` 64→32 物理地址截断；
3. `drivers/firmware/efi/efi-init.c:115` `uefi_init`：`efi_to_phys(systab->fw_vendor)`（`phys_addr_t`）传给 `unsigned long` 参数；
4. `mm/page-writeback.c:1380` `wb_update_dirty_ratelimit`：`div_u64(...)` 先截断进 32 位 `unsigned long` 再在 1385 行做 `> write_bw` 钳制；
5. `block/bfq-iosched.c:3478` `bfq_update_rate_reset`：`div_u64(delta_from_first, NSEC_PER_USEC)` 传给 `div64_ul` 的 32 位除数形参。
