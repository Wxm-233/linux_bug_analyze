# 正式入口修补：影子目录不再跨轮复用（anyverec2_20261201）

2026-12-01，Claude。用户：“先修影子目录”。

判据 `criteria.md`（d1dfc636…，见 `criteria_sha256.txt`），没有修订。冻结代码见 `code_sha256.txt`（anyverec2.py fc1566a7…、batch.sh 2b768959…；G1 开跑前 `sha256sum -c` 核对一致）。

## 一句话结论

- **G0（6 个夹具）、G1（6617da8fb565 端到端回归）全过。** 用户 12-01 定：以后任意版本的正式结果用本目录的入口（`bash batch.sh <rev12>`），替代 anyverec 和各评测轮里的批跑副本。
- **以前的结果只有 evalec2 第二次批跑受过影响**（读到了 anyver2 的输出，已作废重跑），其余都用的是本轮自己的输出（判据第零节的核对表）。

## 一、问题

任意版本链路通过“影子 CT”（`/root/work/anyver/<rev12>/ct`）让老轮次代码读本版本的 7 个参考文件。原来的 `anyver.shadow()` 见到目录已存在就直接用，不看链接指向谁；而且影子目录是建立那一刻 `case_taxonomy` 顶层目录的快照，之后新建的轮次目录不会出现在里面。

## 二、改了什么

- `anyverec2.py`：替换 `anyver` 模块里的 `shadow`（anyver 内部和 `anyver2.prove` 都通过模块名调用，替换后都走新函数）。已有 `ct` 时检查 7 个链接都指向本轮输出、`case_taxonomy` 的顶层条目都在；不满足就改名为 `ct.stale_<时间>`（不删）再重建，记进 `out/<rev12>/shadow.json`。输出到本目录 `out/<rev12>/`。
- `batch.sh`：合进已在 evalec/evalec2 用过的修补：缺 EC 存档时用 `evalec_20261130/ecany.py` 现做；构建树没有 `.config` 时 `kbuild get --force`；失败用 `make -k` 续编；补四份查找引擎缓存（`caches` 步）；`FROM=<t3 及以后>` 接续；全部成功才清理构建树。不含 hugeread 和计分。

注意：因为每个新轮次目录都会是“缺的顶层条目”，**换一轮入口跑同一个版本时，旧 `ct` 一定会被挪开重建**，这是有意的。

## 三、G0：夹具（`result.json` 的 `G0`）

| 夹具 | 结果 |
|---|---|
| 没有 ct → 新建、指向本轮，不产生 stale | 过 |
| 本轮自己的 ct → 原样复用（同一 inode） | 过 |
| 别的轮次的 ct → 挪开、重建，stale 里仍指向别的轮次 | 过 |
| 缺 7 个链接之一 → 挪开、重建 | 过 |
| 缺顶层条目（`2026-09-27_mechanism_transfer_review.md`）→ 挪开、重建 | 过 |
| 替换生效（anyver、anyver2、anyver3 看到的都是新 shadow） | 过 |

和判据的小出入：判据顺序是“记 code_sha256 → G0”，实际先跑了 G0 再记 SHA；两者之间代码没改，记下的 SHA 就是 G0 用的代码。

## 四、G1：6617da8fb565 端到端（`batch_6617da8fb565.txt`）

10:18 开始，11:43 结束（约 1 小时 25 分；bres 45 分钟）。

- **G1a 过**：11 步退出码都是 0。5 个构建都触发了 `--force`（树已删）；riscv、x86_64、powerpc 的 kbuild rc=4、`make -k` 续编 rc=2，和 evalec2 一样，`.o.cmd` 数也完全相同（2983/2817/3978/4023/3097）。t3 开始时旧 `ct` 被挪到 `ct.stale_20261201113135`，查到 8 个问题：7 个链接都指向 evalec2 的输出，外加缺顶层条目 `anyverec2_20261201`（`out/6617da8fb565/shadow.json`）。official 主表 289 行、EC 44 行。
- **G1b 过**：和 evalec2 同版本的 official 主表比，行数 289 = 289，各引擎行数相同（WT 25、ORD 33、P1 101、XV 66、EC 44、TLB 5、WK 5、XA 1、CTX 9），键集合（引擎、文件、行号、函数、sig）完全相同。其他字段只有 5 行的 `evidence`/`dir_evidence` 不同，都是 EC 行（mips `pte_write`、`pte_mkdirty` ×2，ppc32 `pte_write`，x86 `pte_write`），是证据样本选了不同的调用点（如 `mm/migrate.c` 与 `mm/gup.c`），和 df 回归时已知的“证据样本与记录顺序有关”一致，按判据只报告。
- **G1c 过**：anyverec 的 g2 通过（20 条抽样都在本版本源码里，输出里没有 df 树的路径）；开始和结束 `/root/repos/linux` HEAD 都是 df2908090cda、工作区干净；5 棵构建树清理后剩余空间 42.9G（WSL 根分区显示 43G）。

## 五、文件

| 文件 | 内容 |
|---|---|
| `criteria.md`、`criteria_sha256.txt` | 判据 |
| `anyverec2.py`、`batch.sh`、`code_sha256.txt` | 新入口和冻结 SHA |
| `result.json` | G0、G1a、G1b、G1c |
| `batch_6617da8fb565.txt`、`logs/` | G1 批跑输出和各步日志 |
| `out/6617da8fb565/` | 6617 的全部输出（official 主表在 `official/out/table.json`，影子目录记录在 `shadow.json`） |
