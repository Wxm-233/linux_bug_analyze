#!/bin/bash
R=$1
D=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyver_20261129
bash $D/run.sh $R bres -j 12
bash $D/run.sh $R t3
bash $D/run.sh $R task4
bash $D/run.sh $R cmpB
