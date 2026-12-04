# 修订 1：路径判断记录的保护判断随哈希种子变（anyverec3_20261202）

2026-12-02，Claude，写于 df 回归 G1 不过之后、6617 运行之前。用户：“写修订1再跑6617”。原判据 `criteria.md`（33c32a0a…）不改，本修订补充。

## 为什么要修订

df 回归第一次运行（代码 5319dd64…）：223 行里 222 行除事先声明的 D1 外逐字段相同，任务单四节 223 份全同；**唯一没声明的差异是第 64 行 `path.check.per[0].why`**：本轮记 `pmd_trans_huge(vmf.orig_pmd)`，主表记 `pmd_present(vmf.orig_pmd)`；结论（充分保护（调用方 1 层）→ 已证明满足）、调用链、停止原因都相同。按判据 G1 记为不过。

原因：pathchk 的 `judge_pt` 遍历一个集合 `lits`，返回第一个够格的判断；集合顺序随 Python 进程的字符串哈希种子变。用**原 pathall**（直接读 `/root/repos/linux`、`git grep`，不经过本轮任何替换）对第 64 行换 6 个种子重跑：种子 0、1、3 记 `pmd_present`，2、4、5 记 `pmd_trans_huge`，结论每次都是“充分保护（调用方 1 层）”。所以这处差异是原程序自己的记录不稳定，与版本参数化无关。

## 改什么

1. **G1b 增加第二类事先声明的差异 D2**：`path.check.per[*].why`（同一行有多个够格的保护判断时记哪一个）。只豁免 `why` 这一项；`path` 的其余内容（`outcome`、`check.verdict`、每个 `per` 的 token/need/value/verdict/stop/trail、`rules`）仍要求逐字相同。豁免的行逐行列出。
2. **新入口固定 `PYTHONHASHSEED=0`**（`batch.sh` 里 `export`），同一版本重跑结果可复现。判断规则不改。df 回归也在 `PYTHONHASHSEED=0` 下重跑一遍（第一次运行的输出移到 `out/df_regress_run1/` 保留）。
3. **G0 加第 8 项**：`batch.sh` 在运行任何步骤前导出 `PYTHONHASHSEED=0`。

其余判据（G1a、G1c、G1d、G2 全部）不变。代码改动后重记 `code_sha256.txt`（旧的存为 `code_sha256_run1.txt`），G0 重跑。
