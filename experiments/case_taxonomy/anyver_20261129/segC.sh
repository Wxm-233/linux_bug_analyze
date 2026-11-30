#!/bin/bash
R=$1
D=/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyver_20261129
W=/root/work/anyver/$R
[ -d $W/ct ] && find $W/ct -maxdepth 4 -type l -delete && find $W/ct -depth -type d -empty -delete
for s in wire prove official cls2 evid4 cmpC; do bash $D/run.sh $R $s; done
