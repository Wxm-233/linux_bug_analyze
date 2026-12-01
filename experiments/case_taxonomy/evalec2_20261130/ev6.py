"""evalec2 copy of evalec_20261130/ev6.py (byte-identical body below this note); HERE is file-relative, so outputs go to evalec2_20261130/out/<rev12>."""
"""evalec criteria 三: one parent through anyverec (EC from the fresh archive) + hugeread + anyver3's scoring. Imports
anyverec_20261130/anyverec.py read-only; output goes to evalec_20261130/out/<rev12>. WSL.

    python3 ev6.py - g3
    python3 ev6.py <rev> oldtable|segA|bres|t3|task4|wire|prove|official|ecscore|g2|caches|hugeread|score|clean
"""
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyverec_20261130"))
sys.path.insert(0, str(CT / "hugeread_20261130"))
import anyverec as AE  # noqa: E402

A3, A2, AV = AE.A3, AE.A2, AE.AV
AE.HERE = AV.HERE = A3.HERE = HERE
CACHE_ENGINES = [("TLB", "commitmode_tlb_20261117/cmtlb.py"), ("CTX3", "ctxeff3_20261118/ctxeff3.py"),
                 ("WK", "weakov2_20261118/weakov2.py"), ("XA2", "xvatom2_20261119/xvatom2.py")]


def caches(v):
    """anyverec amendment 1: the four single-version lookup caches task4 reads, from each engine's own entry"""
    res = {}
    for name, rel in CACHE_ENGINES:
        p = Path("/root/work/commitmode_cache") / name / f"{v.full}.json"
        if not p.exists():
            subprocess.run(["python3", Path(rel).name, "engine", v.full], cwd=CT / Path(rel).parent, capture_output=True, text=True)
        d = json.load(open(p)) if p.exists() else {}
        res[name] = {"ok": d.get("ok"), "n": d.get("n", len(d.get("cands", []))), "secs": d.get("secs")}
        print("cache", name, res[name], flush=True)
    json.dump(res, open(v.out / "caches.json", "w"), indent=1)
    if not all(x["ok"] for x in res.values()):
        raise SystemExit("cache not ok")


def hugeread(v):
    import hugeread as H
    H.HERE = v.out / "hugeread"
    H.HERE.mkdir(exist_ok=True)
    tab, reads, rows, ctl = H.run(v.full)
    json.dump({"rows": len(rows), "cands_effective": ctl["cand_funcs_effective"], "reads": ctl["reads"]},
              open(v.out / "hugeread_summary.json", "w"), indent=1, ensure_ascii=False, default=dict)


def score(v):
    res = A3.score_dir(v.full, v.out)
    off = A3.rows_of(v.out / "official" / "out" / "table.json") if (v.out / "official" / "out" / "table.json").exists() else []
    res["official_by_engine"] = dict(Counter(r.get("engine") for r in off))
    for p in res["positives"]:
        for key in ("official", "oldtable"):
            t = p["by_table"].get(key, {})
            t["engines"] = sorted({r.get("engine") for r in t.get("rows", []) if isinstance(r, dict)}) if t.get("rows") else None
    hs = v.out / "hugeread_summary.json"
    res["hugeread"] = json.load(open(hs)) if hs.exists() else None
    st = v.out / "ec_status.json"
    res["ec_status"] = json.load(open(st, encoding="utf-8")) if st.exists() else None
    json.dump(res, open(v.out / "score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({"tables": res["tables"], "official_by_engine": res["official_by_engine"],
                      "hits": [(p["commit"], {k: (x.get("hit"), x.get("hit_strict")) for k, x in p["by_table"].items()}, p.get("lost_at"))
                               for p in res["positives"]]}, ensure_ascii=False, default=str))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "-":
        AE.g3()
        sys.exit(0)
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step == "bres":
        AV.bres(v, 12)
    else:
        {"segA": A2.segA, "oldtable": A2.oldtable, "t3": AV.t3, "task4": AV.task4, "wire": A2.wire, "prove": A2.prove,
         "official": A2.official, "ecscore": AE.ecscore, "g2": A2.g2, "clean": A2.clean, "caches": caches, "hugeread": hugeread,
         "score": score}[step](v)
    AV.log_time(v, step, t0)
