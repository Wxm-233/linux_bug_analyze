#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole5_20261203
python3 recvrole5.py g6 clean 2>&1 | tail -1
git -C /root/repos/linux rev-parse --short=12 HEAD; git -C /root/repos/linux status --porcelain | wc -l; df -h / | tail -1
