#!/bin/bash
# recvrole1: export -> extract x3 -> units -> freeze -> g4 (WSL root). Logs in logs/.
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole1_20261202
mkdir -p logs
python3 recvrole1.py g4 > logs/g4_start.log 2>&1; tail -1 logs/g4_start.log
python3 recvrole1.py export > logs/export.log 2>&1 || { tail -5 logs/export.log; exit 1; }
cat logs/export.log
for v in df2908090cda 6617da8fb565 5c7388bcd59d; do
  python3 recvrole1.py extract $v > logs/extract_$v.log 2>&1 || { echo "extract $v failed"; tail -5 logs/extract_$v.log; exit 1; }
  tail -1 logs/extract_$v.log | cut -c1-600
done
python3 recvrole1.py units > logs/units.log 2>&1 || { echo units failed; tail -8 logs/units.log; exit 1; }
cut -c1-900 logs/units.log
df -h / | tail -1
