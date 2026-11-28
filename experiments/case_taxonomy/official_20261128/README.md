# 正式出口：主表与逐任务结论接入 P1/XV 补证（official_20261128）

2026-11-28，Claude。用户：“接进正式出口”。判据 `criteria.md`（bdd0c53c…，写于实现前，没有修订）。

统计行：模型调用 0；Codex 调用 0；构建 0；新确认缺陷 0；新疑点 0。

## 做了什么

`build.py`（Windows Python）只读三份已有输出，合成新的正式出口，不跑引擎：
- cls3wire 的主表和任务层类别（`cls3wire_20261128/out/`）；
- p1xvprove 的补证结果（`p1xvprove_20261128/out/`）。

| 产出 | 内容 |
|---|---|
| `out/table.json`（另有 `table.csv`、按三类分节的 `table.md`） | **正式主表** 223 行：cls3wire 主表去掉补证证出的第 63 行，其余逐字不变，原行号 `no` 和 `row_key` 保留 |
| `out/tasks.json.gz` | 6524 个任务：62 个从“候选”（1 个）、“未知”（61 个）改为“有证据满足（补证）”，并记下原结论和证明；其余与 cls3wire 相同 |
| `out/removed.json` | 被去掉的第 63 行（`include/linux/userfaultfd_k.h:253 userfaultfd_pte_rwp`）和它的证明：外层调用点 `handle_pte_fault` 在 `!pte_present(vmf->orig_pte)` 时提前返回。它的任务单 `cls3wire_20261128/cards/00063.json` 从此不再对应主表 |

## 关口：三道全过

| 关口 | 结果 |
|---|---|
| G1 主表 | 224→223，只去掉第 63 行，它带证明；其余行逐字段相同、顺序不变 |
| G2 任务 | 6524 个任务一一对上；`class` 变了的恰好是补证证出的 62 个；其余任务的 `class`、`check` 和 cls3wire 完全相同 |
| G3 已确认缺陷 | 第 59、60、93、94、140、152、153、164 行（P1/XV）和 19～23、165～167、186 行（ORD、EC）都还在 |

新正式主表按三类分：资源格式不匹配 12、资源检查缺失 168、资源更新缺失 43。

## 以后怎么重新出表

1. cls3wire：WSL `bash run.sh table`，Windows `python wire.py tasks`；
2. p1xvprove：WSL `bash run.sh run`；
3. 本目录：`python build.py`。

整版扫描（`cls3wire_20261128/run.sh scan <版本>`）出的是另一张表（旧八引擎加 EC，df 上 978 行），没有接补证层：补证要用 task4 的边界记录，而边界记录目前只有 df 一个版本。

## 文件

`criteria.md`、`criteria_sha256.txt`、`build.py`、`result.json`、`out/`。
