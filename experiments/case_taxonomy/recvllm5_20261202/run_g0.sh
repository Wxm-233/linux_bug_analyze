#!/bin/bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/recvllm5_20261202
sha256sum recvllm5.py > code_sha256.txt; cat code_sha256.txt
python3 recvllm5.py g0 2>&1 | tee logs_g0.txt | tail -9
