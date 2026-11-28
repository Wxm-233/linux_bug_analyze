#!/bin/bash
# mutreg_20261126: WSL, root.  bash step.sh <mutreg.py args...>
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
cd $REPO/experiments/case_taxonomy/mutreg_20261126 && mkdir -p logs
python3 mutreg.py "$@"
