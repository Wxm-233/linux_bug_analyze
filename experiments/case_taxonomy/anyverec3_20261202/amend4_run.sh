#!/bin/bash
# amendment 4: re-freeze check, G0, keep the stopped run's logs, then 5c7388 from g2pre (g2pre -> clean -> g2check)
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
export PYTHONHASHSEED=0
R=5c7388bcd59d
sha256sum -c code_sha256.txt || exit 1
python3 anyverec3.py - g0 > logs_g0_amend4.txt 2>&1; rc=$?; tail -4 logs_g0_amend4.txt
[ $rc -ne 0 ] && { echo "G0 failed, stop"; exit 1; }
[ -f batch_${R}_run1.txt ] || cp batch_${R}.txt batch_${R}_run1.txt
cp logs/${R}_g2pre.log logs/${R}_g2pre_run1.log
cp logs/g3_${R}_stop.log logs/g3_${R}_stop_run1.log
FROM=g2pre bash batch.sh $R > batch_${R}.txt 2>&1; echo "EXIT=$?" >> batch_${R}.txt
cat batch_${R}.txt
