# 第十六次规划第 6 轮：父版本评测——新字段能不能把修复位置排到前面（pareval_20261202）

2026-12-02，Claude，写于打分程序之前、5c7388bcd59d 用新入口运行之前。用户：“先拆探针再评测”（anyverec3 修订 3 拆探针在跑，之后评父版本）。不调用大模型。

## 零、事先说明（我已经看到的）

- 样本就是 evalec2_20261130 评过的两个父版本（分析集里能用现有 kbuild 编的 A、B 类只有这两个），封存集不用：
  - `6617da8fb565` → 修复 `eed9a328aa1a`（Xen PV 下 `pmdp_test_and_clear_young` 写非叶子 PMD 出错；修复函数含 `mm/vmscan.c walk_pmd_range_locked`、`walk_pmd_range` 等）；
  - `5c7388bcd59d` → 修复 `2e3468778dbe`（sparc64 上迁移恢复时 `pte_mkdirty` 带出写位；修复函数 `mm/huge_memory.c remove_migration_pmd`、`mm/migrate.c remove_migration_pte`，改动行有 `pte_wrprotect`、`pmd_wrprotect`）。
- **原口径命中**（evalec2 的 `out/<rev>/score.json` 里 official 表的命中行，按函数名；严格 = 文件也同）：6617 有 3 行（P1 第 120 行 `mm/pagewalk.c walk_pmd_range` 只算宽；XV 第 206、207 行 `walk_pmd_range_locked` 严格）；5c7388 有 5 行，都是严格（XV 第 166、167 行 `remove_migration_pmd`，第 179、180、181 行 `remove_migration_pte`）。
- **我已经看到过**：anyverec3 修订 2 那次 6617 的优先清单（27 行）里**没有**第 120、206、207 行。修订 3 只改 x86_64、arm64、powerpc 上 pte 接口的探针，这 3 行是 pmd 接口，所以 6617 在下面 E2 上大概率还是不过；E2 能不能过主要看 5c7388。
- 两个缺陷的真正机理都不在我们的 5 个构建里能直接复现（一个是 Xen PV 的限制，一个在 sparc64），所以“位置命中”不等于“查到同一件事”，人工判断另报。

## 一、输入

- 新表：`anyverec3_20261202/out/<rev12>/table.json`、`summary.json`（任意版本正式入口，修订 3 之后的运行；6617 用修订 3 续跑的结果，5c7388 用新入口从头跑）。
- 原口径命中行：`evalec2_20261130/out/<rev12>/score.json`（只读），按键（`engine`、`file`、`line`、`func`、`sig`）在新表里找。
- 修复提交的改动：`git -C /root/repos/linux show <修复>`（只读，不检出）。

## 二、打分（`pareval.py`）

- **优先清单** = `path.outcome` 为“未找到保护”且 `properties[0].n_need` > 0 的行（与 anyverec3 `final` 的 `summary.json` 定义相同；打分时重算并核对相等）。
- 对每个原口径命中行报告：`check`、四列证据状态、`per_build`（5 个构建的 verdict 和 `bad`）、`n_need`/`n_support`、`path.outcome` 和 `path.check` 的停止原因、是否在优先清单及位置。
- 另报：每个版本优先清单的行数 / 总行数；5c7388 新表里涉及修复接口（`pte_wrprotect`、`pmd_wrprotect`、`pte_mkdirty`、`pmd_mkdirty`）的行和它们的字段。

## 三、关口

- **E0 夹具**：按键匹配（行号不同 → 找不到）；优先清单定义（未找到保护且 n_need>0 → 在；n_need=0 或已证明满足 → 不在）；“压低”判定（命中行 `path.outcome` = 已证明满足 → 记压低）。
- **E1 不丢、不压低**：两个版本的原口径命中行（共 8 行）在新表里都找得到，并且没有一行的 `path.outcome` 是“已证明满足”。
- **E2 排得上**：至少 1 行原口径**严格**命中行（两个版本合计 7 行）在优先清单里。
- **E3 环境**：`/root/repos/linux` HEAD df、干净；剩余空间报告。

## 四、结论怎么说

- E1、E2 都过：新字段在这两个样本上能把修复位置排进优先清单（初步，2 个样本），可以扩到更多父版本。
- E1 过、E2 不过：新字段没有误压修复位置，但也没把它们排到前面——优先清单对这两个缺陷没帮上忙，报告原因（哪一步把它们排出去：n_need = 0、路径结论是未知、还是别的）。
- E1 不过：新字段会把真缺陷位置标成“已证明满足”或弄丢，不能拿来排序，停下报告。

人工判断（同一件事 / 同一类 / 无关）逐行读修复 diff 和该行字段后写，不改计数。不改判据凑数。
