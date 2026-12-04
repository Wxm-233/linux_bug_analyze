#!/bin/bash
# amendment 1: re-freeze, G0, df regression under PYTHONHASHSEED=0 (run 1 kept in out/df_regress_run1)
set -o pipefail
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
export PYTHONHASHSEED=0
sha256sum anyverec3.py batch.sh > code_sha256.txt; cat code_sha256.txt
python3 anyverec3.py - g0 2>&1 | tee logs_g0_amend1.txt | tail -9 || exit 1
[ -d out/df_regress_run1 ] || mv out/df_regress out/df_regress_run1
python3 anyverec3.py df g1run > logs/df_g1run_amend1.log 2>&1 || { echo g1run failed; tail -20 logs/df_g1run_amend1.log; exit 1; }
grep -a "^== df" logs/df_g1run_amend1.log
python3 anyverec3.py df g1 > logs/df_g1_amend1.log 2>&1
python3 - <<'PY'
import json
r=json.load(open("result.json",encoding="utf-8"))
print("G1a",r["G1a"]["pass"],"G1b",r["G1b"]["pass"],r["G1b"]["undeclared"],r["G1b"]["by_field"],"G1c",r["G1c"]["pass"],r["G1c"]["section_diffs"],"G1d",r["G1d"]["pass"],"G1",r["G1_pass"])
for d in r["G1b"]["declared_D1"]: print("  declared",d)
PY
