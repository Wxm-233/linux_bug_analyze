#!/bin/bash
# amendment 2: re-freeze, G0 (9 items), df regression rerun (amendment-1 run kept in out/df_regress_run2, its G1 keys as *_run2)
set -o pipefail
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
export PYTHONHASHSEED=0
sha256sum anyverec3.py batch.sh > code_sha256.txt; cat code_sha256.txt
python3 anyverec3.py - g0 2>&1 | tee logs_g0_amend2.txt | tail -12 || exit 1
[ -d out/df_regress_run2 ] || mv out/df_regress out/df_regress_run2
python3 - <<'PY'
import json
r=json.load(open("result.json",encoding="utf-8"))
for k in ("G1a","G1b","G1c","G1d","G1_pass"):
    r.setdefault(k+"_run2", r[k])
json.dump(r,open("result.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
PY
python3 anyverec3.py df g1run > logs/df_g1run_amend2.log 2>&1 || { echo g1run failed; tail -20 logs/df_g1run_amend2.log; exit 1; }
grep -a "^== df" logs/df_g1run_amend2.log
python3 anyverec3.py df g1 > logs/df_g1_amend2.log 2>&1
python3 - <<'PY'
import json
r=json.load(open("result.json",encoding="utf-8"))
print("G1a",r["G1a"]["pass"],"G1b",r["G1b"]["pass"],r["G1b"]["undeclared"],r["G1b"]["by_field"],"G1c",r["G1c"]["pass"],r["G1c"]["section_diffs"],"G1d",r["G1d"]["pass"],"G1",r["G1_pass"])
for d in r["G1b"]["declared_D1"]: print("  declared",d)
print("  D2", r["G1b"].get("declared_D2") or [x for x in r["G1b"].get("declared",[]) if "D2" in str(x)])
PY
grep -a "perbuild" logs/df_g1run_amend2.log | tail -3
