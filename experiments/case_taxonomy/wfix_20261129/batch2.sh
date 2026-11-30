#!/bin/bash
# 11-30 续做：补跑 11-29 停下时缺的 5 种（arm、i386 已完成，不重跑）
R=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/wfix_20261129
bash $R/run.sh scan i386am > $R/logs/batch_i386am.txt 2>&1 &
for m in arm32 mips32 ppc32 rv32; do bash $R/run.sh scan $m; done
wait
cat $R/logs/batch_i386am.txt
bash $R/run.sh compare
