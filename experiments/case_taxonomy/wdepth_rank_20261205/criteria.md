# wdepth_rank_20261205 冻结判据（确定性改进：放宽 WS 消费点追踪深度与位域写回 + 修复 T3 排序 WS 沉底）

制定日期：2026-12-05（在修改 `static_analyzer/` 代码或运行任何构建、扫描之前冻结）

## 一、背景与预算约束

承接第十八次规划第 3 轮（`pareval_ws_20261204`）暴露出的两处纯确定性工程断点，本轮实施两项 0 大模型调用的精准改进，并检验全树误报控制与多版本等额排名收益：

1. **改进一（WS 消费点追踪深度与位域写入消费点）**：
   - 在独立模块 `static_analyzer/ws_consumer.py` 中封装增强消费点追踪器（只读导入并包装 `wfix`/`widthscan`/`widthchain`，**绝不修改任何旧实验目录**）；
   - **规则 1（同单元调用追踪深度放宽 + 环保护）**：将 `classify()` 对同单元已知函数定义的实参追踪上限由 `depth == 0`（1 层）放宽至 `depth < 3`（最多 **3 层**，`depth = 0 -> 1 -> 2 -> 3`），并维护每条追踪链的 `(callee_canonical_hash, arg_index)` 访问集合防止递归死循环，同时串接完整 `via` 证据链；
   - **规则 2（位域/命令字写回语义消费点 `"位域写入"`）**：
     - 将 `"位域写入"` 加入 `SEMANTIC` 与 `OBSERVE`（同步更新 `static_analyzer/ws_merge.py` 的 `SEMANTIC`）；
     - 形态 2a：复合按位赋值（`|=`、`&=`、`^=`）写入非自身目标（如 `*raw_cmd |= (val << l) & mask`、`reg->val |= ...`），归为 `"位域写入"`；算术复合赋值（`+=`、`-=` 等）保持 `"累加"` 不变；
     - 形态 2b：普通赋值（`=`）当右值经过按位或移位编码运算（`|`、`&`、`^`、`<<`、`>>`）**且**左值是指针解引用、结构体成员或数组下标（`*p = ...`、`p->f = ...`、`buf[i] = ...`，明确排除普通局部变量赋值 `tmp = x`）时，归为 `"位域写入"`；
     - `_printk` / 日志打印及普通局部变量写入仍保留为 `断点`，防止误报膨胀。
2. **改进二（修复 `static_analyzer/ranker.py` 中 `WS` 实测候选在 `T3` 沉底的排序缺陷）**：
   - **严格保持 `T1`（原 `priority_rows`）、`T2a`、`T2b` 成员 100% 不变**；
   - 在 `T3` 排序键 `(3, unprot, eng_prio, -n_need, no)` 中，默认启用 `ws_t3_mode="v2"`（保留 `ws_t3_mode="legacy"` 以 0 差异兼容旧版）：
     - 实测 `WS` 候选（`engine == "WS"` 且 `各架构的处理.状态 == "有"`，即窄宽两侧实测且 `fit_guard`/`const_source`/跨函数值域均未找到保护）：`unprot = 0`（与非 `WS` `path.outcome == "未找到保护"` 平级，`eng_prio["WS"] = 0`）；
     - 推断/部分 `WS` 候选（`engine == "WS"` 且 `各架构的处理.状态 != "有"`）：`unprot = 1`（与 `path.outcome == "未知"` 平级，不再掉入含 `已证明满足` 的 `unprot = 2`）；
     - 其余非 `WS` 行 `unprot` 规则保持完全不变。
3. **预算与纪律约束**：
   - Kimi / 外部模型调用：**0 次**；
   - 新增内核构建上限：**≤ 3 个**（仅 `cd4a3ced4d1c` 的 `arm widearm2`、`arm64 widemte2`、`x86_64 wide2`，已事先验证 100% 覆盖全部 639 条 `arm` 窄化任务的宽侧编译单元；扫描与验签完成后立即清理构建树与 `pristine`，WSL 剩余空间恢复至约 `42G`）；
   - `df2908090cda` 全树 `arm` + `i386` WS 复测复用磁盘既有构建树（**0 新增构建**）；
   - 所有旧实验目录（`widthchain_20261128`、`widthscan_20261128`、`wfix_20261129`、`condpol_20261204`、`pareval_ws_20261204` 等）**绝对只读、0 改动**；`/root/repos/linux` 保持 `df2908090cda` 干净；
   - **诚实口径声明**：因第 3 轮已读过 `cd4a3ced4d1c`（`irq-gic-v3-its`）的精确断点，本轮在 `cd4a3ced4d1c` 上属于**定向修复验证（dev/targeted verification）**而非盲留出评测，报告中必须明确注明，不能夸大为盲留出泛化。

## 二、硬关口定义

- **G0（纯夹具与旧版零回归）**：
  - 既有 `static_analyzer` 全部 109 条纯夹具（91 旧 + 18 极性）与 `wfix` 全套 39 条自测夹具全部通过；
  - 新增 ≥ 10 条纯夹具（2 层与 3 层 `its_mask_encode` 形态、普通 `=` 位域写内存、反例：局部变量写入 / `_printk` 外部函数 / 超过 3 层 / 互相递归防死循环、`ranker` 实测 WS vs 推断 WS vs 已证明满足顺序、`ranker` `legacy` 模式 0 差异复现 `condpol_20261204/out/ranked_queue.json`）全部通过。
- **G1（`df2908090cda` 全树 `arm` + `i386` 回归与 100% 新增候选逐条源码审计，0 构建）**：
  - 对比冻结基线 `wfix_20261129/out/{arm,i386}/tasks.json.gz`：既有全部候选（`arm` 9 条含 `crash_core`、`i386` 4 条含 `acpi_os_ioremap`/`quirk_amd_mmconfig_area`）**0 丢失**；
  - 对全树新增的**每一条**候选逐条对照 `/root/repos/linux` 源码人工核审；**防膨胀停线门槛**：`df` 全树（`arm` + `i386` 合计）新增明确误报候选须 **≤ 5 条**（超线则停止扩大并收紧规则）。
- **G2（`cd4a3ced4d1c` 全树 `arm` 复测与 `irq-gic-v3-its` 定向验证，≤ 3 构建）**：
  - 全部 3 处真实命令编码截断（`its_build_mapd_cmd:715`、`its_build_vmapp_cmd:904`、`its_build_vmapp_cmd:916`）稳定由 `断点` 转为 `候选`；
  - 日志打印行 `its_setup_baser:2480`（`_printk`）保持 `断点`（不误报）；
  - 既有 31 条 `arm` 候选（含 `crash_core:379`）**0 丢失**；对除 `irq-gic-v3-its` 3 处外的任何其他新增候选 **100% 逐条源码核审**；
  - 验签后清理全部临时构建树并核实 WSL 剩余空间恢复至 ~`42G`。
- **G3（`ranker.py` 跨 5 版本等额排名复测：`df` + `97156a6c355c` + `cd4a3ced4d1c` + `6617da8fb565` + `5c7388bcd59d`）**：
  - 5 个版本全部满足 `t1_matches_orig_priority_rows == True`，`T1`/`T2a`/`T2b` 成员 0 变动；
  - `97156a6c355c`（`W1_Sk`）：`B1 crash_core` 从第 237 名跃升进 **前 99**（前 99 严格真实修复族命中由 `1/2` 提至 **`2/2`**），`B2 rmap` 维持 T1 第 27；
  - `cd4a3ced4d1c`（接入新版 `arm` WS + 既有 `i386` WS）：`8d76a7d89c12`（`irq-gic-v3-its` 3 处）与 `crash_core` 均进入 **前 99**；
  - `df2908090cda`（`condpol_20261204` 301 行）：前 99（T1+T2）0 变动，`T3` 中 `no=300 kexec_crash` 与 `no=271 AMD MMCONFIG` 均前移至 `T3` 最前列（第 100～121 名）；
  - `6617da8fb565`（3/3）与 `5c7388bcd59d`（5/5）：排名 0 变动、0 退化。
- **G4（纪律与零泄漏）**：
  - 冻结旧参考文件 0 变动、`criteria.md` SHA256 未变、Kimi 调用 = 0、新增构建 ≤ 3、`/root/repos/linux` 保持 `df2908090cda` 干净。
