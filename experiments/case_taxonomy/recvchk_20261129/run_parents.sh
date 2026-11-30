#!/bin/bash
# recvchk criteria 二: four parents one after another; export (git archive) -> scan -> delete the export. WSL.
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/recvchk_20261129
mkdir -p /root/work/recvchk logs
for R in c52eb6db7b7d af90e8530724 71e32fe63cb6 b9efe36b5e3e; do
  echo "== $(date +%T) $R start; free $(df -h / | tail -1 | awk '{print $4}')"
  python3 recvchk.py parent $R > logs/parent_$R.log 2>&1; echo "   $(date +%T) exit $?"
  grep -a '"cands"\|"by_check"' logs/parent_$R.log | head -2
done
python3 recvchk.py recall > logs/recall.log 2>&1; head -c 400 logs/recall.log
echo "== $(date +%T) done; free $(df -h / | tail -1 | awk '{print $4}'); left: $(ls /root/work/recvchk | wc -l)"
