#!/bin/bash
R=$1
D=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyver_20261129
bash $D/run.sh $R cc
bash $D/run.sh $R avail
for b in riscv x86_64 arm64 arm powerpc; do bash $D/run.sh $R pp $b -j 12; done
bash $D/run.sh $R layer
