# RCU `tlimit` 登记与上游只读核对（rcutl_20261128）

2026-11-28，Claude。用户：“RCU登记进 confirmed_bugs.md，再只读地查一下上游”。

已登记为 **B-2026-11-28-1**（`experiments/confirmed_bugs.md`）。缺陷细节和动态证据见 `reviewq_20261126/README.md` 与 `reviewq_20261126/dyn/`。

## 引入版本（本地仓库 `/root/repos/linux`，`hist.sh`、`hist2.sh`，输出 `hist.log`、`hist2.log`）

- `cfcdef5e3046`（Eric Dumazet，2019-08-13，`v5.4-rc1` 起）《rcu: Allow rcu_do_batch() to dynamically adjust batch sizes》第一次加入 `long pending, tlimit = 0;` 和 `tlimit = local_clock() + rcu_resched_ns;`。
- `fea1c1f01017`、`f51164a808b5`（Paul E. McKenney，2023-05，`v6.5-rc1` 起）把检查挪进 `rcu_do_batch_check_time(long count, long tlimit, …)`，类型沿用 `long`。
- df2908090cda（v7.3-rc2）和 65e4fd942f72（11-19 主线）都是 `long tlimit`，行号 2558/2562/2566/2585/2621/2664/2677。

## 上游现状（2026-11-28，内置浏览器只读打开 git.kernel.org 的 plain 文件，只取含 `tlimit` 的行）

| 树 / 分支 | 结果 |
|---|---|
| 主线 torvalds/linux.git（master） | `long tlimit = 0;`（2585 行）、`rcu_do_batch_check_time(long count, long tlimit,`（2558 行），未改 |
| linux-next（master） | 同上（行号 +1），未改 |
| rcu/linux.git `next`（最新提交 6 天前） | 同上，未改 |
| rcu/linux.git `7.4-rcu-fixes`（最新提交 12 天前） | 同上，未改 |
| 主线 `kernel/rcu/tree.c` 最近 12 个提交（到 2026-10-12） | 没有一个涉及 `tlimit`、时间上限或 `local_clock` |

**没查成的**：lore.kernel.org 的检索页弹出 Anubis 机器人检测，我没有去完成它，所以邮件列表上有没有人报过、有没有在审的补丁，还不知道。需要用户自己在浏览器里查，例如检索 `rcu_do_batch tlimit`、`"long tlimit"`。

另外：用 web-fetch 子代理查询时两次都报 `model_not_found`（配置里的默认子代理模型 `Claude-Sonnet-5.5` 不可用，指定 sonnet 也被覆盖），改用了内置浏览器。

统计行：模型调用 0；Codex 调用 0；构建 0；新确认缺陷 1（登记，动态确认在 11-26）；新疑点 0。
