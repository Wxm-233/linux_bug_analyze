"""收尾：G2（人工核对结论）、G4（簇变化）、G5（冻结）写进 result.json。WSL：python3 finish.py
G2 的逐条判断在 review/claude_review.json（人工写，先于本脚本）。"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
GIT = "/root/repos/linux"
DF = "df2908090cda"
MODES = ["arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32"]


def main():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", GIT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", GIT, "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    fz = {l.split()[1].lstrip("*"): l.split()[0] for l in (HERE / "frozen_sha256.txt").read_text().splitlines() if l[:1].isalnum() and " *" in l}
    same = all(hashlib.sha256((HERE / f).read_bytes()).hexdigest() == h for f, h in fz.items())
    g5 = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "wfix_code_unchanged": same,
          "start": "11-30 08:05 补跑前：HEAD df、工作区干净、wfix.py/run.sh 哈希与 frozen_sha256.txt 一致", "at": time.strftime("%F %T")}
    g5["pass"] = head.startswith(DF) and not st and same

    rv = json.load(open(HERE / "review" / "claude_review.json", encoding="utf-8"))
    rows = rv["rule2"] + rv["rule1"]
    g2 = {"rule2_total": rv["n_rule2"], "rule2_checked": len(rv["rule2"]), "rule2_correct": sum(r["correct"] for r in rv["rule2"]),
          "rule1_total": rv["n_rule1"], "rule1_checked": len(rv["rule1"]), "rule1_correct": sum(r["correct"] for r in rv["rule1"])}
    g2["rule2_rate"] = g2["rule2_correct"] / max(1, g2["rule2_checked"])
    g2["pass"] = g2["rule2_rate"] >= 0.9 and g2["rule1_correct"] == g2["rule1_checked"] and len(rows) > 0

    cmp = json.load(open(HERE / "out" / "compare.json", encoding="utf-8"))
    g4 = {m: {"clusters_old": cmp[m]["clusters_old"], "clusters_new": cmp[m]["clusters_new"], "dropped": cmp[m]["clusters_dropped"]} for m in MODES}
    w32_new9 = rv["w32_new9"]
    g4["w32_new9"] = {"before": 9, "after": sum(1 for x in w32_new9 if x["remains"]), "rows": w32_new9}
    g3 = {m: cmp[m]["regress"] for m in MODES if cmp[m]["regress"]}
    g3_ok = sum(len(v) for v in g3.values()) == 8 and all(x["candidate"] for v in g3.values() for x in v)

    r = json.load(open(HERE / "result.json", encoding="utf-8"))
    r["G2"] = g2
    r["G3"] = {"cases": g3, "n": sum(len(v) for v in g3.values()), "pass": g3_ok}
    r["G4"] = g4
    r["G5"] = g5
    r["rule3"] = json.load(open(HERE / "out" / "rule3_stats.json", encoding="utf-8"))["by_class"]
    r["pass_all"] = all(r[k]["pass"] for k in ("G0", "G1", "G2", "G3", "G5"))
    json.dump(r, open(HERE / "result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v.get("pass") if isinstance(v, dict) else v) for k, v in r.items()}, ensure_ascii=False))
    print(json.dumps(g2, ensure_ascii=False), json.dumps(g4["w32_new9"]["after"]))


if __name__ == "__main__":
    main()
