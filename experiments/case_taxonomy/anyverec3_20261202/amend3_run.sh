#!/bin/bash
# amendment 3: keep amendment-2 outputs, re-freeze, G0, df regression (G1), then 6617 from perbuild (G2)
set -o pipefail
cd /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/experiments/case_taxonomy/anyverec3_20261202
export PYTHONHASHSEED=0
R=6617da8fb565
cp code_sha256.txt code_sha256_run3.txt
sha256sum anyverec3.py batch.sh > code_sha256.txt; cat code_sha256.txt
python3 anyverec3.py - g0 2>&1 | tee logs_g0_amend3.txt | tail -5 || { echo "G0 failed"; exit 1; }
# keep amendment-2 runs
[ -d out/df_regress_run3 ] || mv out/df_regress out/df_regress_run3
K=out/${R}_run2; mkdir -p $K/fields logs/run2_$R
cp -r out/$R/fields/perbuild out/$R/fields/pathall $K/fields/ && cp -r out/$R/cards $K/ && cp out/$R/{table.json,table.md,summary.json,build.txt,times.json,clean.json} $K/
cp logs/{img,kbuild}_${R}_*.* logs/cont_${R}_*.log logs/${R}_{perbuild,pathall,final,clean,g2check,g2pre}.log logs/g3_${R}_*.log logs/run2_$R/ 2>/dev/null
python3 - <<'PY'
import json
p="result.json"; r=json.load(open(p,encoding="utf-8"))
for k in ("G1a","G1b","G1c","G1d","G1_pass"): r[k+"_run3"]=r[k]
for k in [k for k in r if k.endswith("_6617da8fb565") and "_run" not in k]: r[k+"_run2"]=r[k]
json.dump(r,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
PY
echo "== df regression $(date +%T)"
python3 anyverec3.py df g1run > logs/df_g1run_amend3.log 2>&1 || { echo g1run failed; tail -20 logs/df_g1run_amend3.log; exit 1; }
grep -a "^== df\|failed_kinds\|unavailable\|^perbuild" logs/df_g1run_amend3.log
python3 anyverec3.py df g1 > logs/df_g1_amend3.log 2>&1
python3 - <<'PY' || exit 1
import json,sys
r=json.load(open("result.json",encoding="utf-8"))
print("G1a",r["G1a"]["pass"],"G1b",r["G1b"]["pass"],r["G1b"]["undeclared"],r["G1b"]["by_field"],"G1c",r["G1c"]["pass"],r["G1c"]["section_diffs"],"G1d",r["G1d"]["pass"],"G1",r["G1_pass"])
sys.exit(0 if r["G1_pass"] else 1)
PY
[ $? -ne 0 ] && { echo "G1 failed, stop"; exit 1; }
echo "== 6617 from perbuild $(date +%T)"
FROM=perbuild bash batch.sh $R > batch_${R}_amend3.txt 2>&1; echo "batch EXIT=$?"
tail -12 batch_${R}_amend3.txt
grep -a "unavailable\|failed_kinds\|^perbuild" logs/${R}_perbuild.log
