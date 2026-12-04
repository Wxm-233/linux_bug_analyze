# 修订 4：G2b 参照表在 anyverec2 没跑过的版本上改用 evalec2（anyverec3_20261202）

2026-12-02，Claude，写于 5c7388bcd59d 停在 g2pre 之后、任何改动和续跑之前。用户：“写修订4续跑”。原判据 `criteria.md`（33c32a0a…）、修订 1（deef2a70…）、修订 2（67aed15f…）、修订 3（9f9f814d…）不改，本修订补充。

## 为什么

5c7388bcd59d 用新入口从头跑（代码 880b6016…，`batch_5c7388bcd59d.txt`）：19 步都退出 0，停在 g2pre，报错 `FileNotFoundError`：`anyverec2_20261201/out/5c7388bcd59d/official/out/table.json` 不存在（`logs/5c7388bcd59d_g2pre.log`）。原判据第四节 G2b 只为 6617da8fb565 写了参照表（anyverec2 只跑过 6617），程序把这个路径按版本号套用到所有版本，新版本没有参照表就崩。这是关口程序的缺陷，不是结果不过。

停下后我只读诊断过一次（脚本在临时目录，只打印、没写 `result.json`）：参照表换成 `evalec2_20261130/out/5c7388bcd59d/official/out/table.json` 时 G2b（265 = 265 行，按引擎、键集合相同）、G2c（0 行缺字段）、G2d（实证 riscv 43 / x86_64 101 / arm64 60 / arm 42 / powerpc 98，找不到函数 0，有证据没接收方 0）都过。所以下面的续跑结果我事先已经知道 G2b/c/d 的值。

## 改什么

1. **G2b 参照表**：`anyverec2_20261201/out/<rev12>/official/out/table.json` 存在就用它（6617 不变）；不存在就用 `evalec2_20261130/out/<rev12>/official/out/table.json`（anyverec2 的 official 部分就是 evalec2 那条链，比较定义相同）；两个都没有时 G2b 记“无参照”并算不过（不再崩）。`G2b` 里另记所用参照表的路径。G2 其他定义不变。
2. **续跑入口**：`batch.sh` 的 `FROM` 允许 `g2pre`（不重跑任何一步，只做 g2pre → 删树 → g2check）。
3. **G0 加第 11 项**：参照表选择——6617 选 anyverec2，5c7388 选 evalec2，不存在的版本号返回“无参照”。

## 怎么验

代码改动后重记 `code_sha256.txt`（修订 3 的存为 `code_sha256_run4.txt`），G0 重跑。然后 `FROM=g2pre bash batch.sh 5c7388bcd59d`：g2pre（G2b/c/d）、删树、g2check（G2a～G2e）。任一不过就停下报告，不改判据凑数。df 和 6617 的结果不受影响（6617 的参照表不变，不重跑）。
