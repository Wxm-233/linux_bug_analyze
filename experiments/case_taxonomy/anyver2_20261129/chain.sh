#!/bin/bash
R=$1
D=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyver2_20261129
for s in oldtable segA bres t3 task4 wire prove official score g2; do bash $D/run.sh $R $s; done
