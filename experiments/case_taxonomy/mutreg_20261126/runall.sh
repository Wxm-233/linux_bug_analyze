#!/bin/bash
# mutreg_20261126 full run: 3 parallel workers, then G0b and score. WSL, root.
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/mutreg_20261126 && mkdir -p logs
echo "== $(date +%T) runs"
python3 mutreg.py run base P1-dev-00-keep P1-dev-02-break P1-dev-03-keep P1-acc-05-break P1-acc-06-keep P1-acc-08-break P1-acc-09-keep ORD-dev-00-break N2-norecord > logs/run0.log 2>&1 &
python3 mutreg.py run base2 P1-dev-01-break P1-dev-02-keep P1-dev-04-break P1-acc-05-keep P1-acc-07-break P1-acc-08-keep P1-acc-10-break ORD-dev-00-keep > logs/run1.log 2>&1 &
python3 mutreg.py run P1-dev-00-break P1-dev-01-keep P1-dev-03-break P1-dev-04-keep P1-acc-06-break P1-acc-07-keep P1-acc-09-break P1-acc-10-keep N1-nobuild > logs/run2.log 2>&1 &
wait
grep -hE "^done|Traceback|Error" logs/run*.log | cut -c1-200
echo "== $(date +%T) g0b"; python3 mutreg.py g0b P1-dev-00-break > logs/g0b.log 2>&1; grep -E "G0b|Traceback|Error" logs/g0b.log | cut -c1-400
echo "== $(date +%T) score"; python3 mutreg.py score > logs/score.log 2>&1; cat logs/score.log | cut -c1-600
echo "== $(date +%T) done; $(df -h / | tail -1)"
