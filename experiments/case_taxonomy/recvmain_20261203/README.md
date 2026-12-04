# 接收方用途（大模型判角色）接进主线（recvmain_20261203）

2026-12-03，Claude。用户：“按这个结构接进主线”“先把目前做的这个接入我们的主线流程吧，后续改动后续再说”“先接进去”。

- 判据 `criteria.md`（6b021b8b…）；修订 1（e6c53344…，运行前：WS 证据来自 32 位构建、没有主构建边界记录，改按架构目录 + 接口名 + 实参位置匹配）；修订 2（**看过第一次结果后写**：边界记录绑定到头文件声明的架构函数，要解析到同名的定义，否则 x86 `ioremap` 这类接收方全部漏掉）。
- 门槛：用户把这一步的获准精度门槛从 90% 调为 **85%**（两次留出盲测都是 87.5%）。
- 复用（只读导入，未改）：recvrole5 的提示词（67c202bb…）、证据包、路径检查、复核器 `check5`、调用层；recvrole1、recvreq。
- 代码 `recvmain.py`、`fixtures.py`（SHA 见 `code_sha256.txt`；第一次运行的在 `run1/code_sha256.txt`）。

统计行：模型调用 276（含第一次运行的 203 次，第二次只问新增锚点）；Codex 调用 0；构建 0；新确认缺陷 0；新疑点 0。

## 一、接进主线的位置

第④步“推测资源应满足的状态”里的“接收方用途”一格：取第③步的下行边界 → 找接收方的判断（recvreq 规则）→ 结构复核 + 证据包 → **大模型判角色** → 程序复核 → 获准的使用前提 → 合成候选性质。①～③和⑤之后的步骤不改。

## 二、结果

| | 数 |
|---|---|
| 下行实参边界条目（df，5 个构建） | 266,171 |
| 接收方（文件，函数） | 3,697（声明型绑定 24,913 条里 6,159 条解析到定义） |
| 锚点（接收方的判断） | **343** |
| 送模型（有使用语句） | 268 |
| 获准的使用前提 | **203**（状态：谓词为真 96、其他 46、范围内 43、对齐 15、非空 3） |
| 非前提角色 / 待补证 / 没送（没有使用语句） | 61 / 4 / 75 |
| 主表加上“接收方用法”候选性质的行 | **58**：WS 48、EC 5、XV 3、TLB 1、XA 1（共追加 146 条，经边界条目匹配 14 条、按架构 + 接口名 + 实参位置匹配 132 条） |

关口全过：G0 夹具 17/17（含 recvrole5 夹具 21/21）；G1 调用 276 ≤ 320、0 失败、时延中位数 5 秒；G2 主表 301 行，除 `properties` 追加外逐字不变；G3 缓存重放 268/268；G4 无密钥泄漏、df 源码树干净。

**抽查 10 个获准前提**（种子 20261203，`spot_sample.json`）：角色 10/10 我读源码都认同，例如 arm64 `aarch64_insn_patch_text_nosync` 的指令地址 4 字节对齐、powerpc `pmdp_huge_get_and_clear_full` 断言原项是透明大页、arm64 `acpi_os_ioremap` 拒绝映射内核内存。**“状态”的说法有 2 个不准**：arm `arch_get_unmapped_area` 的检查其实是对齐，记成了“范围内”；arm64 `p4d_to_folded_pud` 的断言是下标一致，也记成了“范围内”。状态来自 recvreq 的形状分类，不是模型给的。

## 三、主表里加了什么（例子）

- **WS 的 ioremap 一族（48 行）**：接收方 x86 `ioremap` 经 `__ioremap_caller` 对物理地址有三条获准前提：`!size || last_addr < phys_addr`、`!phys_addr_valid(phys_addr)`、`!is_new_memtype_allowed(...)`。其中 `phys_addr_valid` 正好说明了截断那组疑点的要害：接收方确实要求物理地址有效，但截断发生在交给它之前，它检查的已经是截断后的值。
- **XV 第 162 行**（`walk_pmd_range_locked` → arm64 `pmdp_test_and_clear_young`）：接收方断言“表项级 PMD 只在支持 HAFT 时才能清访问位”。
- 每条追加的性质写明接收方、第几个入参、条件原文、锚点、模型理由、匹配方式；任务单 `out/cards/` 加了“接收方用法”一节。

## 四、限制

- 接收方必须出现在 5 个主构建的下行边界上。例如第 225 行（APEI BERT 的 `ioremap_cache`）：主构建里没有公共代码调用 `ioremap_cache`，就接不上。
- WS 的 132 条按“架构 + 接口名 + 实参位置”匹配，没有逐条核对是否是同一个定义。
- 只做下行；没有显式判断的使用不推状态；不新增主表行，不参与排序；父版本入口没有接。
- 状态说法来自 recvreq 的形状分类，有不准的。
- 第一次运行漏掉了声明型绑定的接收方（修订 2），第一次的产物在 `run1/`。

## 五、新的正式主表

**`recvmain_20261203/out/table.json`**（301 行），任务单 `recvmain_20261203/out/cards/`，接收方前提表 `out/receiver_premises.json`。重新出表在 pathall 之后，WSL 里依次跑：`python3 recvmain.py units`、`run`（有缓存不重问）、`write`、`g34`。

## 六、文件

| 文件 | 内容 |
|---|---|
| `criteria.md`、`criteria_amendment1.md`、`criteria_amendment2.md`、`criteria_sha256.txt` | 判据和修订 |
| `recvmain.py`、`fixtures.py`、`code_sha256.txt`、`run.sh`、`run2.sh`、`run_write.sh` | 代码和脚本 |
| `out/units.json`、`out/answers.json`、`out/calls.json`、`out/cache/` | 锚点和证据包、模型回答、调用账本、缓存 |
| `out/receiver_premises.json` | 接收方前提表（343 个锚点，203 个获准） |
| `out/table.json`、`out/cards/` | 新正式主表、任务单 |
| `result.json`、`spot_sample.json`、`logs/`、`run1/` | 关口、抽查样本、日志、第一次运行 |
