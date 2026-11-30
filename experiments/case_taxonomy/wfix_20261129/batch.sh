#!/bin/bash
R=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/wfix_20261129
bash $R/run.sh scan i386am > $R/logs/batch_i386am.txt 2>&1 &
for m in arm i386 arm32 mips32 ppc32 rv32; do bash $R/run.sh scan $m; done
wait
cat $R/logs/batch_i386am.txt
bash $R/run.sh compare
