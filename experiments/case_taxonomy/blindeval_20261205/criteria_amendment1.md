# 第十九次规划第 3 轮判据修订 1（纯崩溃修补，不改任何规则/权重/口径）

日期：2026-12-05

## 触发原因
首个预注册父版本 `1a087033a6ba` 顺利完成 EC 存档、5 个主构建（`rc=0`）及 `anyverec3` 前 6 步（`caches`→`task4`）后，在 `base_wire` 阶段运行旧只读模块 `cls3wire_20261128/wire.py:306` 时触发纯 Python 排序崩溃：
```
TypeError: '<' not supported between instances of 'NoneType' and 'str'
```
根因：2026 年内核版本上 `EC` 对 `riscv64_thp` 产出 19 条 `id:pfn→transform` 观察记录，旧 `cls3_20261128/rules.json` 未收录该规律而将其标为 `check="未映射"`、`rule_id=None`；`wire.py:306` 在统计 `by_rule_measured` 时直接对 `(r["rule_id"], str(r["dir_measured"]))` 调用 `sorted()` 导致 `None < str` 崩溃。

## 最小修补范围（不触碰任何旧目录与冻结参考文件）
1. 在本轮目录新增薄包装 `run_ver_safe.py` / `run_blind_ver_safe.sh` / `run_batch_safe.sh`：
   - 仅在调用 `wire` 时于运行时包装 `cls3wire_20261128/wire.py` 的 `classify()`：当且仅当返回的 `rule_id is None` 时将其字符串化为 `"UNMAPPED"`（`check` 仍严格保持 `"未映射"`，0 规则/权重/分类口径改动）；
   - 支持断点续跑（跳过同一版本已通过的 5 个主构建与前序 `base` 步骤，复用已完成的 `1a087033a6ba` 5 棵构建树与 `caches..task4` 产物）。
2. 同理，在 `ws_scan` 运行 `v2` 档时，于 `run_ver_safe.py` 运行时过滤 `ws_consumer.install_ws_consumer()` 返回字典中的不可序列化函数句柄（仅写日志统计 `wfix_stats.json`，不影响任何扫描或候选判定）。
3. `cls3wire_20261128/wire.py`、`blindprep_20261205/*` 与全部 11 份 `frozen_refs_sha256.json` 保持 0 改动；全部主指标、预算上限、双分母口径与停线规则保持 100% 不变。
