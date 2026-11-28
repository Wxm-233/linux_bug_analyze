# 修订 1（写于看到运行结果之后）

**改动**：判据第三节里的“Normal 的 managed”，在 arm 上改为“**低端内存所在的 zone** 的 managed”，并且用 `/proc/meminfo` 的 `LowTotal` 和 `HighTotal` 交叉核对。x86_64 的条文不变。

**理由**：写判据时，我默认 arm 的低端内存在 Normal zone。实际运行时，这个 arm 构建（widearm2）把低端内存全部放在了 DMA zone：
- 启动日志里有 `Normal empty`，`HighMem [mem 0x70000000-0x15fffffff]`；
- `/proc/zoneinfo` 里 Normal 的 managed 一直是 0。

判据的本意是区分“释放的页落在低端内存，还是落在 4GB 以上的 HighMem”，zone 的名字只是我当时的假设，本意不变。`LowTotal` 和 `HighTotal` 直接表示低端内存和高端内存，不依赖 zone 的名字。

**照原文执行会得到什么**：“Normal 增加约 16384 页”不成立，因为 Normal 是空的；“HighMem 增加约 16384 页”也不成立，因为 HighMem 不变。所以会落到“其他结果：说不清”。按修订后的条文，判“确认”。两种读法都写进 README。
