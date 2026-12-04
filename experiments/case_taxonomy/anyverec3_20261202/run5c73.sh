#!/bin/bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
sha256sum -c code_sha256.txt || exit 1
bash batch.sh 5c7388bcd59d > batch_5c7388bcd59d.txt 2>&1
echo "EXIT=$?" >> batch_5c7388bcd59d.txt
