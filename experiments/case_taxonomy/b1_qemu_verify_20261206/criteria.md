# b1_qemu_verify_20261206 评测判据（QEMU ARM32 LPAE 动态实锤两处 B1 强疑点）

- 轮次：`b1_qemu_verify_20261206`
- 日期：2026-12-06
- 平台：QEMU `qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -smp 1 -m 6G`（`mem=1G@0x40000000 mem=512M@0x140000000`，真实存在 >4GB 高端物理内存）
- 目标内核基线：`df2908090cda`（复用 `widearm2` 同款 ARM32 LPAE 配置，在独立临时工作区 `/root/work/b1_qemu_verify/` 编译 `plain` 未修版与 `fixed` 修复版，不污染 `/root/repos/linux` 与既有 kbuild 树）
- 验证对象（两处均由 B1 + `Kimi-K3.1-Pro` 自动筛出，仅本地验证、绝不对外报告）：
  1. **目标 1（`drivers/tee/tee_heap.c` `tee_protmem_static_pool_alloc` / `protmem_pool_op_static_*`）**：
     - 同一探针在真实 >4GB 物理内存（`paddr = 0x140000000ULL`，`size = 1 MiB`，且 `pfn_valid(PHYS_PFN(paddr)) == true`）上调用 `tee_protmem_static_pool_alloc(paddr, size)` → `pool->ops->alloc(pool, &sgt, PAGE_SIZE, &offs)` → 记录 `sg_phys(sgt.sgl)` 与 `offs` → `pool->ops->free(pool, &sgt)` → 销毁池。
     - **预期对比**：
       - `plain`（未修）：`sg_phys(sgt.sgl)` 发生 64→32 截断，等于 **`0x40000000`**（错指 1GiB 低端物理页，`!= 0x140000000`）；
       - `fixed`（`gen_pool` 改存相对偏移 / `gen_pool_add_virt` + `gen_pool_virt_to_phys`）：`sg_phys(sgt.sgl) == 0x140000000`、`offs == 0`，释放后可用字节恢复 `1 MiB`。
  2. **目标 2（`mm/page-writeback.c:1380` `wb_update_dirty_ratelimit`）**：
     - 同一探针构造合理 32 位高速存储场景：`write_bw = 131072` 页/秒（512 MB/s）、初始 `dirty_ratelimit = 32767`、`pos_ratio = 1 << RATELIMIT_CALC_SHIFT`（故 `task_ratelimit = 32768`，`task_ratelimit * write_bw = 2^32 = 4294967296`）、`dirty_rate = 0`（安静周期 `dirty_rate | 1 == 1`），调用真实 `wb_update_dirty_ratelimit()` 并同时观测 `write_bw = 200000`、`dirty_ratelimit = 21474`（`task_ratelimit * write_bw = 2^32 + 32704`）两组用例。
     - **预期对比**：
       - `plain`（未修）：32 位 `balanced_dirty_ratelimit` 在 L1385 钳制前截断回绕（用例 A 回绕为 **`0`**、用例 B 回绕为 **`32704`**），导致 `wb->dirty_ratelimit` 反向**骤降**（用例 A `32767 → < 32767`）；
       - `fixed`（L1380 改为 `min_t(u64, div_u64(...), write_bw)`）：无截断回绕，`balanced_dirty_ratelimit == write_bw`，`wb->dirty_ratelimit` 正常**抬升**（用例 A `32767 → > 32767`）。

## 验收关口（G0–G2）
- **G0（构建与启动）**：`plain` 与 `fixed` 两份 ARM32 LPAE `zImage` 编译成功、SHA256 不同且均在 QEMU 中干净启动执行完探针并退出（无非预期崩溃）。
- **G1（双目标对照实锤，各跑 2 次复现）**：
  - 目标 1（`tee_heap.c`）：`plain` 2/2 稳定复现 `sg_phys == 0x40000000 != 0x140000000`；`fixed` 2/2 稳定恢复 `sg_phys == 0x140000000`、`offs == 0`、`avail == 1 MiB`；
  - 目标 2（`mm/page-writeback.c:1380`）：`plain` 2/2 稳定复现用例 A 限速反向下降（回绕为 0）；`fixed` 2/2 稳定恢复正常上升（`> 32767`）。
- **G2（清理与纪律）**：
  - 原始 QEMU 串口日志与 `result.json` 归档至实验目录；
  - 清理临时构建目录 `/root/work/b1_qemu_verify/` 释放磁盘；
  - `/root/repos/linux` 保持干净停在 `df2908090cda`；绝不对外报告内核问题。
