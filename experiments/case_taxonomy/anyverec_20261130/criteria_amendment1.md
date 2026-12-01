# anyverec 判据修订 1

2026-11-30，Claude。写于续跑在 task4 失败之后（看到了 segA、bres、t3 的结果，还没有看到任何主表）。

## 发生了什么

续跑（`resume.sh`）的 segA、bres、t3 都退出 0，t3 的 EC 存档接上了：状态“已跑有候选”，29 个候选全保留，EC 接口 2035。task4 退出 1：

```
FileNotFoundError: /root/work/commitmode_cache/TLB/4dd7724f02abe48ff3bbbe873568754e011cfe4c.json
```

task4 的查找类引擎（TLB、CTX3、WK、XA2）读的是单版本缓存 `/root/work/commitmode_cache/<引擎>/<rev>.json`。anyver、anyver3 跑过的 5 个版本（df、6617da8fb565、5c7388bcd59d、c67ddf59ac44、f0b5b3d6b56f）恰好四份都在，v6.11 一份都没有。所以这是“任意版本”链路原有的缺口：它默认这四份缓存已经有了，不是本轮 EC 适配引起的。

另外 `resume.sh` 在失败后照常执行了 clean，5 棵构建树已经删掉。kbuild 的原始源码 `/root/work/kbuild/pristine/4dd7724f02ab/`（1.6G，git archive，从不修改）还在。

## 改什么

1. **补四份缓存**：用各引擎自己的单版本入口，不改它们的代码：
   `cmtlb.py engine <rev>`、`ctxeff3.py engine <rev>`、`weakov2.py engine <rev>`、`xvatom2.py engine <rev>`。
   这四个入口只读这一个版本的源码（从 git 读，不编译），和前几个版本当初生成缓存的方式一样；不涉及前后两个提交的比较，不是提交级方法。每份写完检查 `ok` 为真，有一份 `ok` 为假就停下报告，不往下跑（避免 task4 把失败当成“没有候选”）。
2. **恢复源码树**：task4、wire、prove 只用 `v.src`（riscv 树的 `src/`），不用编译产物（编译清单和行号表在 segA 已生成，保存在 `/root/work/anyver/4dd7724f02ab/`）。按 kbuild 自己的做法 `cp -al pristine/4dd7724f02ab trees/4dd7724f02ab_riscv_wide2/src` 重建这一处源码，不重编。
3. **从 task4 续跑**：task4 → wire → prove → official → ecscore → g2；之后 clean（删掉重建的源码树），再做一次冻结检查。
4. **判据不变**：G0、G1、G2、G3 的条件都不改。“链路每一步退出码为 0”按续跑后的结果判，task4 第一次的失败和原因如实写进结果。

## 教训

续跑脚本不该在失败时无条件 clean。这次因为原始源码还在没有损失；以后失败时只记录，不删树。
