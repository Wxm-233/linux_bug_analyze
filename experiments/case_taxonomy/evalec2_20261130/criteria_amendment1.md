# evalec2 判据修订 1

2026-11-30，Claude。写于第 1 个父版本 `6617da8fb565` 第一次批跑失败之后。**只修批跑脚本，不改关口、计分和选样。**

## 发生了什么

第一次批跑（`batch_6617da8fb565_run1.txt`）：EC 存档成功（18 种变体、规律 2140、偏离 318、候选 44、1769 秒）；riscv、x86_64、powerpc 编译后用 `make -k` 续编；但 **arm64、arm 0 秒就返回成功、没有构建树**，链路在 segA 读 `trees/6617da8fb565_arm64_widemte2/out/.config` 时报文件不存在而停下（G2 不过）。

原因：kbuild 的登记表里已经有 `6617da8fb565|arm64|widemte2|-` 和 `6617da8fb565|arm|widearm2|-` 两个镜像（11-29 anyver3 编过这个版本，这两个架构当时一次编过才会登记），`kbuild.py get` 看到已登记就直接返回镜像路径，不重编；而当时的构建树早被 anyver3 的清理删掉了。分析链要的是构建树里的 `.config` 和 `.o.cmd`，不是镜像。第 6 轮的两个父版本以前没用 kbuild 编过，所以没遇到。第 2 个父版本 `5c7388bcd59d` 也被 anyver3 编过，会遇到同样的问题。

## 改什么

`batch.sh` 的构建循环：构建树的 `out/.config` 不存在时，给 `kbuild.py get` 加 `--force`（重编并重新登记镜像；kbuild 遇到已有构建树会增量编译）。其余不变。

第一次的输出改名保留：`batch_6617da8fb565_run1.txt`、`out_run1/6617da8fb565/`、`logs_run1/`；第一次的代码 SHA 存为 `code_sha256_run1.txt`。然后对 `6617da8fb565` 整批重跑（EC 存档已有，会直接用）。
