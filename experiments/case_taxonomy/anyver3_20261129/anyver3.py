"""anyver3_20261129: recall of the official chain on every parent version of the analysis set (criteria 223e8193...).
Imports round 2's anyver2 read-only (its two amendments included); adds a scoring step over five tables (main rule = scan3
evalscore on function names, plus a strict file+function rule) and the summary over all versions. WSL.

    python3 anyver3.py <rev> oldtable | segA | bres | t3 | task4 | wire | prove | official | score | g2 | clean
    python3 anyver3.py - g0 | recall | versions
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyver2_20261129"))
import anyver2 as A2  # noqa: E402

AV = A2.AV
AV.HERE = HERE                                     # outputs of this round: anyver3_20261129/out/<rev12>
GIT = AV.GIT
SET = CT / "heldout2_20261119" / "set_analysis.json"     # analysis set only; the sealed set is never opened
BASE = CT / "cls3wire_20261128" / "eval" / "eval_analysis.json"
ROUND2 = {"6617da8fb565": CT / "anyver2_20261129" / "out" / "6617da8fb565"}


def git(*a):
    return subprocess.run(["git", "-C", str(GIT), *a], capture_output=True, text=True, check=True).stdout.strip()


def positives():
    s = json.load(open(SET, encoding="utf-8"))
    out = []
    for it in s["positives"]:
        out.append({"commit": it["commit"][:12], "fixes": it["fixes"], "fix_funcs": it.get("fix_funcs", []),
                    "parents": [git("rev-parse", f + "^") for f in it["fixes"]], "categories": it.get("categories")})
    return out


def versions():
    """criteria 一: parents, newest first; round 2's version is reused, not rerun"""
    vs = {}
    for p in positives():
        for v in p["parents"]:
            vs[v] = int(git("log", "-1", "--format=%ct", v))
    order = sorted(vs, key=lambda x: -vs[x])
    print(" ".join(x[:12] for x in order if x[:12] not in ROUND2))
    return order


# ------------------------------------------------------------------ criteria 二.5: scoring over five tables
TABLES = [("oldtable", "旧八引擎表", "drive/{r12}/table.json"), ("task4", "task4 主表", "out/table.json"),
          ("compare", "task4 对照表", "out/compare_table.json"), ("wire", "接线主表", "cls3wire/out/table.json"),
          ("official", "official 主表", "official/out/table.json")]


def rows_of(p):
    x = json.load(open(p, encoding="utf-8"))
    if isinstance(x, dict) and "rows" in x:
        return x["rows"]
    return x.get("six_engines", []) + x.get("round3_engines", []) if isinstance(x, dict) else x


def score_dir(full, out):
    r12 = full[:12]
    res = {"version": full, "source_dir": str(out), "tables": {}, "positives": []}
    tabs = {}
    for key, label, rel in TABLES:
        p = out / rel.format(r12=r12)
        if p.exists():
            rows = rows_of(p)
            tabs[key] = rows
            res["tables"][key] = {"label": label, "rows": len(rows), "prio1": sum(1 for r in rows if r.get("prio") == 1)}
        else:
            res["tables"][key] = {"label": label, "missing": True}
    for pos in positives():
        if full not in pos["parents"]:
            continue
        names = {fn for _, fn in pos["fix_funcs"]}
        strict = {(f, fn) for f, fn in pos["fix_funcs"]}
        e = {"commit": pos["commit"], "fixes": pos["fixes"], "fix_funcs": pos["fix_funcs"], "by_table": {}}
        for key, rows in tabs.items():
            h = [r for r in rows if r.get("func") in names]
            hs = [r for r in h if (r.get("file"), r.get("func")) in strict]
            e["by_table"][key] = {"hit": bool(h), "hit_strict": bool(hs), "n": len(h), "n_strict": len(hs),
                                  "prio1": any(r.get("prio") == 1 for r in h),
                                  "rows": [{k: (r.get(k) or "")[:90] if k == "sig" else r.get(k)
                                            for k in ("no", "engine", "file", "line", "func", "prio", "sig")} for r in h[:8]]}
        bt = e["by_table"]
        hit = lambda k: bt.get(k, {}).get("hit")  # noqa: E731
        if "official" not in bt:
            e["lost_at"] = "official 主表缺失（链没跑完）"
        elif hit("official"):
            e["lost_at"] = None
        elif not hit("oldtable") and not hit("task4"):
            e["lost_at"] = "引擎没报（旧表、task4 都没有）"
        elif not hit("task4"):
            e["lost_at"] = "task4 筛选去掉"
        elif not hit("wire"):
            e["lost_at"] = "接线去掉"
        else:
            e["lost_at"] = "补证证掉"
        res["positives"].append(e)
    return res


def score(v):
    out = ROUND2.get(v.r12, v.out)
    res = score_dir(v.full, out)
    json.dump(res, open(v.out / "score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"tables": res["tables"], "hits": [(p["commit"], {k: (x["hit"], x["hit_strict"]) for k, x in p["by_table"].items()},
                                                         p["lost_at"]) for p in res["positives"]]}, ensure_ascii=False))


# ------------------------------------------------------------------ summary (criteria 三 G3/G4/G5)
def recall():
    import statistics
    base = {r["commit"]: r["hit"] for r in json.load(open(BASE, encoding="utf-8"))["rows"]}
    per, sizes, sizes1, fails = [], [], [], []
    seen = set()
    for pos in positives():
        for full in pos["parents"]:
            p = HERE / "out" / full[:12] / "score.json"
            if not p.exists():
                per.append({"commit": pos["commit"], "version": full[:12], "missing": True})
                continue
            s = json.load(open(p, encoding="utf-8"))
            e = next(x for x in s["positives"] if x["commit"] == pos["commit"])
            if full not in seen:
                seen.add(full)
                o = s["tables"].get("official", {})
                if not o.get("missing"):
                    sizes.append(o["rows"])
                    sizes1.append(o["prio1"])
                else:
                    fails.append(full[:12])
            row = {"commit": pos["commit"], "version": full[:12], "lost_at": e["lost_at"], "baseline_hit": base.get(pos["commit"])}
            for k, _, _ in TABLES:
                x = e["by_table"].get(k)
                row[k] = None if x is None else ("严格" if x["hit_strict"] else "仅重名" if x["hit"] else "-")
            row["official_rows"] = e["by_table"].get("official", {}).get("rows", [])[:4]
            per.append(row)

    def cnt(k, strict=False):
        return sum(1 for r in per if r.get(k) in (("严格",) if strict else ("严格", "仅重名")))
    summ = {"positives": len(per), "versions": len(seen), "versions_without_official": fails,
            "recall": {k: {"name": cnt(k), "strict": cnt(k, True)} for k, _, _ in TABLES},
            "baseline_old_eight_engines": sum(1 for v in base.values() if v),
            "G3_oldtable_equals_baseline": all(bool(r.get("oldtable") in ("严格", "仅重名")) == bool(r.get("baseline_hit"))
                                               for r in per if not r.get("missing")),
            "official_size": {"median": statistics.median(sizes) if sizes else None, "max": max(sizes) if sizes else None,
                              "median_prio1": statistics.median(sizes1) if sizes1 else None, "max_prio1": max(sizes1) if sizes1 else None},
            "lost_at": {}}
    for r in per:
        k = "未跑（修订 1：旧表未命中的父版本）" if r.get("missing") else str(r.get("lost_at"))
        summ["lost_at"][k] = summ["lost_at"].get(k, 0) + 1
    json.dump({"summary": summ, "rows": per}, open(HERE / "recall.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    for r in per:
        print(" ", r["commit"], r["version"], {k: r.get(k) for k, _, _ in TABLES}, r.get("lost_at"), "base", r.get("baseline_hit"))


def g0():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = git("rev-parse", "HEAD")
    st = git("status", "--porcelain")
    res = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0}
    res["pass"] = head == AV.DF and res["status_lines"] == 0
    p = HERE / "g0.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(dict(res, at=time.strftime("%F %T")))
    json.dump(d, open(p, "w"), indent=1)
    print(res)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "-":
        {"g0": g0, "recall": recall, "versions": versions}[a[1]]()
        sys.exit(0)
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step == "bres":
        AV.bres(v, 12)
    else:
        {"segA": A2.segA, "oldtable": A2.oldtable, "t3": AV.t3, "task4": AV.task4, "wire": A2.wire, "prove": A2.prove,
         "official": A2.official, "score": score, "g2": A2.g2, "clean": A2.clean}[step](v)
    AV.log_time(v, step, t0)
