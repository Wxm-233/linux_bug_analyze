#!/bin/bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/recvllm5_20261202
sha256sum -c code_sha256.txt || exit 1
python3 recvllm5.py sample > logs_sample.txt 2>&1 || { tail logs_sample.txt; exit 1; }
cat logs_sample.txt samples_sha256.txt
python3 recvllm5.py eval > logs_eval.txt 2>&1; echo "eval rc=$?"
tail -c 3000 logs_eval.txt
