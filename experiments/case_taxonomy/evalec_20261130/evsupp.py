"""evalec amendment 2: evidence call-site cross-check for EC rows (a report, not a hit).

usage: python evsupp.py <rev12>
reads  out/<rev12>/official/out/table.json, out/<rev12>/score.json
writes out/<rev12>/evsupp.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def site(ev):
    f = ev.get("F", "")
    path, _, fn = f.partition(" ")
    return path.split(":")[0], fn.strip()


def main(r12):
    d = HERE / "out" / r12
    rows = json.loads((d / "official/out/table.json").read_text(encoding="utf-8"))["rows"]
    score = json.loads((d / "score.json").read_text(encoding="utf-8"))
    out = {"version": r12, "note": "EC 行的证据调用点落在修复函数上；只是补充报告，不算命中", "positives": []}
    for p in score["positives"]:
        fixes = {tuple(x) for x in p["fix_funcs"]}
        names = {fn for _, fn in fixes}
        hits = []
        for r in rows:
            if r["engine"] != "EC":
                continue
            for ev in r.get("evidence", []):
                path, fn = site(ev)
                if fn in names:
                    hits.append({"no": r.get("no"), "row_file": r["file"], "row_func": r["func"], "arch": r["arch"],
                                 "sig": r["sig"], "site": ev.get("F"), "build": ev.get("build"),
                                 "strict": (path, fn) in fixes})
        out["positives"].append({"commit": p["commit"], "fix_funcs": p["fix_funcs"], "ec_evidence_sites": hits,
                                 "n": len(hits), "n_strict": sum(h["strict"] for h in hits)})
    (d / "evsupp.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({p["commit"]: [p["n"], p["n_strict"]] for p in out["positives"]}))


if __name__ == "__main__":
    main(sys.argv[1])
