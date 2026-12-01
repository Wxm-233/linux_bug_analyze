# 正式入口修补：影子目录不再跨轮复用（anyverec2_20261201）

2026-12-01，Claude，写于实现之前、任何新运行之前。用户：“先修影子目录”（我推荐先修 anyverec 入口的影子目录复用，并核对以前的结果有没有受影响）。

## 零、问题和已经做的核对

任意版本链路通过“影子 CT”（`anyver_20261129/anyver.py` 的 `shadow(v)`，目录 `/root/work/anyver/<rev12>/ct`）让老轮次代码读本版本的参考文件（旧八引擎表、task4 主表和结果、t3 结果、evid 任务、接线表，共 7 个链接）。`shadow()` 见到目录已存在就直接用，不看链接指向谁。evalec2 第二次批跑因此读到了 anyver2 的旧输出，wire 的重放关口才把它拦下（evalec2 修订 2，只在那一轮的 batch.sh 里挪开）。另外，影子目录是建立那一刻 `case_taxonomy` 顶层目录的快照，之后新建的轮次目录不会出现在里面。

**写判据前已做的只读核对**（看 `/root/work/anyver/*/ct`、`ct.stale_*` 的 `task4_20261125/result.json` 链接，和各轮 `out/<rev12>/t3/result.json` 是否存在）：`shadow()` 从不改已有的 `ct`，挪开只发生在 evalec2，所以现存的 `ct`/`ct.stale_*` 就是当时各次运行用的那一份。

| 版本 | 跑过 t3 及以后的轮次 | 当时的 `ct` 指向 |
|---|---|---|
| df2908090cda | anyver | anyver（自己） |
| 6617da8fb565 | anyver2；evalec2 第二次；evalec2 第三次 | anyver2（自己）；**anyver2（错）**；evalec2（自己，修订 2 后） |
| 5c7388bcd59d | anyver3；evalec2 | anyver3（自己）；evalec2（自己，修订 2 挪开后） |
| c67ddf59ac44 | anyver3 | anyver3（自己） |
| 4dd7724f02ab | anyverec | anyverec（自己） |
| 4eb5bbde3ccb、560dabbdf68b | evalec | evalec（自己） |

anyver3 的 6617、f0b5 没有跑 t3（沿用了别的输出）。所以**以前的结论里只有 evalec2 第二次批跑受了影响，那次已经作废重跑**，其余不受影响。这个核对写进结果，不再另跑。

## 一、改什么（新目录，旧目录全部只读）

新入口 `anyverec2.py`（只读导入 `anyverec_20261130/anyverec.py`，输出到本目录 `out/<rev12>/`）和 `batch.sh`：

1. **安全的影子目录**：替换 `anyver` 模块里的 `shadow`（`anyver` 内部和 `anyver2.prove` 都通过模块名调用它，替换后都走新函数）。已有 `ct` 时检查两件事：(a) 7 个链接都指向本版本本轮的对应文件（和 `anyver.SHADOW` 给的路径逐个比）；(b) `case_taxonomy` 现在的每个顶层条目在 `ct` 里都有。任一不满足，把 `ct` 改名为 `ct.stale_<年月日时分秒>`（不删），再交给原来的 `shadow()` 重建；查到什么、挪到哪里写进 `out/<rev12>/shadow.json`。
2. **批跑把已验证过的三处修补合进来**（都来自 evalec/evalec2，已在 3 个父版本上用过）：没有 EC 存档时用 `evalec_20261130/ecany.py` 现做；构建树里没有 `.config` 时给 `kbuild.py get` 加 `--force`；失败用 `make -k` 续编；补四份查找引擎缓存（`caches` 步，同 `evalec/ev6.py`）。
3. 链路：`caches oldtable segA bres t3 task4 wire prove official ecscore g2`；全部成功才清理构建树；`FROM=<t3 及以后的步骤>` 可接续。不含 hugeread 和计分（那是评测用的）。

## 二、G0：夹具（不构建）

在临时目录里用假的版本对象（`wv`、`out`、`full`、`r12`）测新 `shadow`，全部符合才算过：

1. 没有 `ct` → 新建，7 个链接都指向本版本输出，不产生 stale。
2. `ct` 是本轮自己建的 → 原样复用（同一个 inode），不产生 stale。
3. `ct` 的链接指向别的轮次 → 挪成 `ct.stale_*`，新 `ct` 指向本轮。
4. `ct` 缺 7 个链接之一 → 挪开、重建。
5. `ct` 缺 `case_taxonomy` 的某个顶层条目 → 挪开、重建。
6. 替换生效：`anyver.shadow`、`anyver2` 里看到的 `AV.shadow` 都是新函数。

## 三、G1：端到端回归（6617da8fb565）

用新入口整批跑 `6617da8fb565`：EC 存档已有（直接用）；构建树已删（应触发 `--force` 重编）；它现在的 `ct` 指向 evalec2 的输出（应被挪开，记在 `shadow.json`）。

- **G1a**：每一步退出码 0；`shadow.json` 记录了挪开；official 主表存在。
- **G1b**：official 主表和 evalec2 `out/6617da8fb565/official/out/table.json` 比：行数、各引擎行数相同，行的键集合（引擎、文件、行号、函数、`sig`）相同。证据样本等字段的差异只报告、不算不过（df 回归时已知证据样本和记录顺序有关）。
- **G1c**：anyverec 的 g2 通过；开始、结束 `/root/repos/linux` HEAD 是 df、工作区干净；报剩余空间。

## 四、顺序和停止

记 `code_sha256.txt` → G0 → G1。G0 不过就停下改代码（改了要写修订）；G1 任一不过就停下报告，构建树保留，不硬跑。

## 五、结论怎么说

G0、G1 都过：提议以后任意版本的正式结果用 `anyverec2_20261201` 的入口（替代 anyverec 和各评测轮里的批跑副本），**等用户定**。不过：报告卡在哪里、原因是什么。
