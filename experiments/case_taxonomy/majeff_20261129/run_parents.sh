#!/bin/bash
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/majeff_20261129
mkdir -p /root/work/majeff logs
for R in 121f34341d39 46cad6cd9b10; do
  echo "== $(date +%T) $R"; python3 majeff.py parent $R > logs/parent_$R.log 2>&1; echo "   exit $?"; tail -1 logs/parent_$R.log | cut -c1-300
done
python3 majeff.py recall > logs/recall.log 2>&1; head -c 600 logs/recall.log; echo; echo "left: $(ls /root/work/majeff | wc -l)"
