#!/bin/bash
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/recvrole1_20261202
python3 recvrole1.py units > logs/units.log 2>&1 || { echo units failed; tail -8 logs/units.log; exit 1; }
python3 -c "
import json; d=json.load(open('out/units_stats.json'))
for v,s in d.items(): print(v, s['proxy'], s['status:有使用证据'])"
