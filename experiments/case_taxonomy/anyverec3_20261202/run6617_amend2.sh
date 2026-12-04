#!/bin/bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
FROM=perbuild bash batch.sh 6617da8fb565 > batch_6617da8fb565_amend2.txt 2>&1
echo "EXIT=$?" >> batch_6617da8fb565_amend2.txt
