# b1_qemu_verify_20261206（QEMU ARM32 LPAE 动态实锤两处 B1 + Kimi-K3.1-Pro 强疑点）

- **日期**：2026-12-06
- **判据哈希**：`a65c0e4e5387e957dfd2a3c0c8664df337981888d71eebc58e715aad20273f09`（`criteria.md`，无修订）
- **平台**：`qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -smp 1 -m 6G`（`mem=1G@0x40000000 mem=512M@0x140000000`）+ `qemu-system-x86_64` 64 位对照；`kbuild.py --mut b1qemu.json:P|F`
- **结论**：**G0～G2 全部 PASS**，两处由 B1 + `Kimi-K3.1-Pro` 自动发现的全新跨架构截断缺陷均在真实 QEMU ARM32 LPAE 上 **2/2 稳定复现、修复版 2/2 彻底消除**（仅本地记录，绝不对外报告）。

## 实测对照表（原始日志见 `logs/`）

| 目标 | 架构/版本 | 关键串口实测输出 | 判定 |
|---|---|---|---|
| **目标 1：`drivers/tee/tee_heap.c`**<br>（与 `optee/protmem.c` 同根） | ARM32 LPAE `plain`（×2） | `target_pa=0x0000000140000000 (pfn_valid=1)` → **`got_pa=0x0000000040000000, match=0`** | **复现高 32 位截断（错指 1GiB 低端页）** |
| | ARM32 LPAE `fixed`（×2） | `target_pa=0x0000000140000000` → **`got_pa=0x0000000140000000, match=1, offs=0x0, avail=1048576`** | **修复消除（0 泄漏）** |
| **目标 2：`mm/page-writeback.c:1380`**<br>`wb_update_dirty_ratelimit` | ARM32 LPAE `plain`（×2） | Case A (`write_bw=131072`): **`bal=0`**；Case B (`write_bw=200000`): **`bal=32704`** | **复现 32 位钳制前截断回绕** |
| | ARM32 LPAE `fixed`（×2） | Case A: **`bal=131072`**；Case B: **`bal=200000`** | **修复消除** |
| | `x86_64` 64 位对照（×1） | Case A: **`bal=131072`**；Case B: **`bal=200000`** | **与 ARM32 `fixed` 完全一致** |
