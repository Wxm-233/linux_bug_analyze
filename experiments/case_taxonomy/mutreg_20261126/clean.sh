#!/bin/bash
# amendment 3: drop the invalid first-batch mutant outputs (keep base, base2, N1-nobuild)
cd /root/work/mutreg
mkdir -p invalid_run1
for f in out/*.json.gz; do
  n=$(basename "$f" .json.gz)
  case "$n" in base|base2|N1-nobuild) ;; *) mv "$f" invalid_run1/; rm -rf "t3/$n";; esac
done
ls out
