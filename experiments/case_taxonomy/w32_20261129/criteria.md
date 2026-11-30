# 类型或位宽失配：加四个 32 位构建（w32_20261129）

2026-11-29，Claude，写于扫描之前（三个新构建在后台进行时写）。用户：“加 32 位构建”。依据：
- 现在的截断扫描只有三个窄构建：arm LPAE（物理地址 64 位）、i386 defconfig、i386 allmodconfig；
- i386 那两轮的新线索几乎都是“64 位物理地址交给 ioremap”，而 arm LPAE 上 `phys_addr_t` 是 64 位，看不到这一类；
- `wscan_20261128` 已经把 `fit_guard`、`const_source` 接进了扫描。

## 零、要回答的问题

在另外四种 32 位架构上，用同一套截断规则，能不能找出以前各轮都没有的、跨架构的新截断线索？至少 2 个不同接口族各有可信的新簇，才算有收获。

## 一、四个窄构建

| 名字 | 架构、配置 | 来源 | 为什么选 |
|---|---|---|---|
| `arm32` | arm `multi_v7_defconfig`（**不开 LPAE**） | 新构建 `/root/work/w32/arm32` | 装机量最大的 32 位平台；`phys_addr_t` 是 32 位，和现有的 arm LPAE 构建互补 |
| `mips32` | mips `malta_defconfig` | 新构建 `/root/work/w32/mips32` | 32 位 MIPS 的常用参考平台 |
| `ppc32` | powerpc `pmac32_defconfig` | 新构建 `/root/work/w32/ppc32` | 32 位 PowerPC 的常用平台 |
| `rv32` | riscv 32 位、带 MMU | 复用 `/root/work/boundary_build/closure_20261108_rv32_abi`（已核对源码是 df：`7.3.0-rc2-gdf2908090cda`） | 已有 |

**构建**：用和 `wtrange_20261121/build_i386.sh` 相同的命令（`make O=… ARCH=… LLVM=1`，加 `-k`），脚本在 `build32.sh`。三个构建的实际配置（是否开了 LPAE、`PHYS_ADDR_T_64BIT` 等）在运行前核对，写进 README。某个构建失败或编译清单太少（< 1000 条），就去掉它，并写明原因。

## 二、规则（同 w386am 和 wscan，只把 x86 换成参数）

- **公共单元、头文件指派、边界调用**：同 w386am。
  - 被调函数声明或定义在 `arch/<本架构>/` 下；
  - 或者在 `arch/<本架构>/*.c` 里有外部链接的定义，并且本单元里没有它的定义。
- **T-up、T-down、T-wb、返回形参别名**：同 w386。**`fit_guard` 和 `const_source` 照 wscan 接在判定里。**
- **物理地址位数**：本构建 `phys_addr_t` 的位数（32）。
- **宽侧**：
  - 先在 task4 的四个 64 位构建（x86_64、arm64、riscv、powerpc）里，依次找编入了这一行的第一个，实测；
  - 都没编入的，按 w386am 的类型推断。
- **结论、聚簇、新簇**：同 w386am。旧集合是 widthscan 的旧集合（正式主表加对照表），加上 widthscan、w386、w386am、wscan 三种模式的全部候选簇。
- 四个构建各自聚簇；**跨构建按（接口, F 文件, F 函数）合并**，记下哪些构建上有。

## 三、关口

- **G0 自测**：wscan 的自测仍全过（fitguard 15、consttab 13、端到端 4）。每个新构建随机抽 30 个公共单元，按种子 20261129 解析，失败率不超过 10%；超过就查原因，查不出就去掉这个构建。
- **G1 空边界**：没有公共单元时，任务数为 0。
- **G2 供给**：每个构建分别报告各级分母，同 w386am 的 G3；再报告合并后的新簇，按接口族、可达性档、构建数分类。新簇为 0 就停。
- **G3 审查**：
  - 合并后的新簇先每个接口族取一个，档内用种子 20261129 打乱，最多 12 个；冻结并记 SHA；
  - 我先判并冻结，再请 Codex（gpt-6.1-sol max，新会话，**在仓库外的空目录运行**，附源码片段）盲审；
  - **至少 2 个不同接口族各有 1 个两人都判“可能”的新簇**，才申请扩大，例如对那个架构做 allmodconfig；否则按供给报告交付。
- **G4 冻结**：`check_frozen` 通过，HEAD 是 df。

## 四、产出

本目录下：
- 构建：`build32.sh`、`build32.log`；
- 代码：`w32.py`（WSL），`python3 w32.py selftest | scan <构建> | merge | packet`；`run.sh`、`logs/`；
- 结果：
  - `out/<构建>/`（tasks.json.gz、clusters.json、archdefs.json）；
  - `out/merged.json`、`out/review_set.json`（冻结）；
- 审查：`review/`；
- `result.json`、`README.md`。

构建产物保留在 `/root/work/w32/`，报告剩余空间。
