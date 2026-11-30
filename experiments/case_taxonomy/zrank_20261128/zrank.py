"""zrank_20261128 (plan13 round 1): zero-build feasibility.
A: rebuild the per-build votes of the early EC archive (ecscan_20261122), score each candidate row by independent votes
   (z on the support rate), compare the top 12 of three lists.
B: supply table of the upret archive: failure kinds, implementations, consumer uses, per-build agreement of the uses.
WSL.   python3 zrank.py a | b
"""
import gzip
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
EC = CT / "ecscan_20261122"
sys.path.insert(0, str(EC))
import ec as E  # noqa: E402   (read-only: ARCH, NOVOTE, dev_rec, blame, dclass are pure)

W = Path("/root/work/ec_cache/df2908090cda")
P0 = 0.9
BUDGET = 12


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def norm(s):                                       # as ec.vote's inner norm (amendment 2.1)
    if s.startswith("idlow:"):
        return ":".join(s.split(":")[:2])
    if s in ("const:1", "const:other", "truthy"):
        return "true"
    if s == "const:0":
        return "false"
    return s


def votes_all():
    """ec.vote re-implemented without writing the cache -> laws, devs, and per-law build votes"""
    beh = {b: json.loads((W / f"beh_{b}.json").read_text(encoding="utf-8")) for b in E.BUILDS if (W / f"beh_{b}.json").exists()}
    per = defaultdict(dict)
    for b, x in beh.items():
        for k, v in x["laws"].items():
            per[k][b] = v
    laws, devs, lawvotes = {}, [], {}
    for k, bv in per.items():
        if not k.startswith("SW|"):
            continue
        votes = {b: norm(v["beh"]) for b, v in bv.items() if v["beh"] not in E.NOVOTE}
        if len(votes) < 3:
            continue
        top, n = Counter(votes.values()).most_common(1)[0]
        if n * 2 <= len(votes):
            continue
        laws[k] = {"majority": top, "n_major": n, "n_comparable": len(votes)}
        lawvotes[k] = votes
        for b, c in votes.items():
            if c != top:
                devs.append(E.dev_rec(k, b, top, bv[b]))
    groups = defaultdict(lambda: defaultdict(dict))
    for k, bv in per.items():
        p = k.split("|")
        if p[0] != "PT" or len(p) != 5:
            continue
        _, cons, prot, mod, obs = p
        for b, v in bv.items():
            groups[(cons, mod, obs)][b][prot] = v
    for (cons, mod, obs), bp in groups.items():
        indep, anyb = {}, 0
        for b, pv in bp.items():
            defs = {prot: norm(v["beh"]) for prot, v in pv.items() if v["beh"] not in E.NOVOTE}
            if not defs:
                continue
            anyb += 1
            if len(set(defs.values())) == 1 and len(defs) >= 3 and len(defs) * 2 > len(pv):
                indep[b] = next(iter(defs.values()))
        if len(indep) < 3 or len(indep) * 2 <= anyb:
            continue
        top, n = Counter(indep.values()).most_common(1)[0]
        if n * 2 <= len(indep):
            continue
        lk = f"PTX|{cons}|{mod}|{obs}"
        laws[lk] = {"majority": top, "n_major": n, "n_comparable": len(indep), "n_builds_any": anyb}
        lawvotes[lk] = indep
        for b, pv in bp.items():
            for prot, v in pv.items():
                if v["beh"] in E.NOVOTE or norm(v["beh"]) == top:
                    continue
                trunc = v["beh"].startswith("idlow:") and top.startswith("id:") and top.split(":")[1] == v["beh"].split(":")[1]
                if b not in indep and not trunc:
                    continue
                devs.append(E.dev_rec(f"PT|{cons}|{prot}|{mod}|{obs}", b, top, dict(v, beh_norm=norm(v["beh"]))))
    return laws, devs, lawvotes


def law_of(dv):
    p = dv["key"].split("|")
    return dv["key"] if p[0] == "SW" else f"PTX|{p[1]}|{p[3]}|{p[4]}"


def indep_votes(votes, top, dev_build):
    """criteria 一.3: drop the deviant's architecture; one vote per (architecture, value)"""
    own = E.ARCH[dev_build]
    units = {(E.ARCH[b], v) for b, v in votes.items() if E.ARCH[b] != own}
    s = sum(1 for _, v in units if v == top)
    return s, len(units) - s


def zscore(s, n):
    return None if n == 0 else (s / n - P0) / math.sqrt(P0 * (1 - P0) / n)


DEVKEYS = ("key", "build", "majority", "deviant", "deviant_norm", "prio", "truncation", "classification", "dom", "nbits")


def a():
    laws, devs, lawvotes = votes_all()
    arch_laws = json.load(open(EC / "ec_laws.json", encoding="utf-8"))
    arch_devs = json.load(open(EC / "ec_deviations.json", encoding="utf-8"))
    proj = lambda ds: sorted(json.dumps({k: d.get(k) for k in DEVKEYS}, sort_keys=True, ensure_ascii=False) for d in ds)
    a0 = {"laws_same": laws == arch_laws, "laws": len(laws), "archive_laws": len(arch_laws),
          "devs_same": proj(devs) == proj(arch_devs), "devs": len(devs), "archive_devs": len(arch_devs)}
    cands = json.load(open(EC / "ec_df2908090cda.json", encoding="utf-8"))["cands"]
    names = json.loads((W / "names.json").read_text(encoding="utf-8"))["names"]
    rows = defaultdict(list)
    for dv in arch_devs:
        rows[(E.ARCH[dv["build"]], E.blame(dv, names), E.dclass(dv))].append(dv)
    nmatch = []
    for i, c in enumerate(cands):
        got = rows.get((c["arch"], c["func"], c["class"]), [])
        nmatch.append(len(got) == c["n"])
    a0["rows"] = len(cands)
    a0["row_n_match"] = sum(nmatch)
    a0["pass"] = a0["laws_same"] and a0["devs_same"] and all(nmatch)
    save("A0", a0)
    print("A0", json.dumps(a0, ensure_ascii=False))
    if not a0["pass"]:
        raise SystemExit("A0 failed: votes not reproduced")
    adj = json.load(open(EC / "review" / "adjudication.json", encoding="utf-8"))["rows"]
    scored = []
    for i, c in enumerate(cands):
        best = None
        for dv in rows[(c["arch"], c["func"], c["class"])]:
            lk = law_of(dv)
            vts = lawvotes.get(lk, {})
            s, v = indep_votes(vts, dv["majority"], dv["build"])
            n = s + v
            z = zscore(s, n)
            rec = {"law": lk, "build": dv["build"], "s": s, "v": v, "n": n, "z": z, "ratio": None if n == 0 else s / n,
                   "n_major_builds": arch_laws.get(lk, {}).get("n_major"), "n_comparable_builds": arch_laws.get(lk, {}).get("n_comparable")}
            if best is None or (z is not None and (best["z"] is None or z > best["z"])):
                best = rec
        aid = adj[i]["id"] if i < len(adj) else f"#{i}"
        scored.append({"orig": i + 1, "id": aid, "arch": c["arch"], "func": c["func"], "class": c["class"], "n_devs": c["n"],
                       "final": adj[i]["final"] if i < len(adj) else None, **{k: best[k] for k in ("law", "build", "s", "v", "n", "z", "ratio",
                                                                                                   "n_major_builds", "n_comparable_builds")}})

    def ranked(key):
        has = [r for r in scored if r[key] is not None]
        none = [r for r in scored if r[key] is None]
        return sorted(has, key=lambda r: (-r[key], r["orig"])) + sorted(none, key=lambda r: r["orig"])
    L = {"orig": scored, "ratio": ranked("ratio"), "z": ranked("z")}
    top = {k: [r["orig"] for r in v[:BUDGET]] for k, v in L.items()}
    uniq = {"z_vs_orig": len(set(top["z"]) - set(top["orig"])), "ratio_vs_orig": len(set(top["ratio"]) - set(top["orig"])),
            "z_vs_ratio": len(set(top["z"]) - set(top["ratio"])), "z_list_equals_ratio_list": [r["orig"] for r in L["z"]] == [r["orig"] for r in L["ratio"]]}
    e02 = {k: next((j + 1 for j, r in enumerate(v) if r["id"] == "E02"), None) for k, v in L.items()}
    a1 = {"pool": len(scored), "top12": top, "unique": uniq, "null_scores": sum(r["z"] is None for r in scored),
          "distinct_z": len({round(r["z"], 6) for r in scored if r["z"] is not None}),
          "diag_E02_rank": e02,
          "pass_z": uniq["z_vs_orig"] >= 4, "pass_ratio": uniq["ratio_vs_orig"] >= 4}
    a1["decision"] = "继续做排序比较" if (a1["pass_z"] or a1["pass_ratio"]) else "停掉排序优劣比较"
    OUT.mkdir(exist_ok=True)
    json.dump({"lists": {k: [{x: r[x] for x in ("orig", "id", "arch", "func", "class", "s", "v", "n", "z", "ratio", "final")} for r in v]
                         for k, v in L.items()}, "scored": scored}, open(OUT / "lists.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(a0, open(OUT / "votes_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    save("A1", a1)
    print("A1", json.dumps(a1, ensure_ascii=False))
    for r in L["z"]:
        print("   ", r["orig"], r["id"], r["arch"], r["func"], r["class"][:30], "s/v/n", r["s"], r["v"], r["n"],
              None if r["z"] is None else round(r["z"], 2), r["final"][0] if r["final"] else "")


# ------------------------------------------------------------------ B
def b():
    U = CT / "upret_20261128" / "out"
    ifs = json.load(open(U / "ifaces.json", encoding="utf-8"))
    sites = json.load(gzip.open(U / "sites.json.gz", "rt", encoding="utf-8"))
    t1 = []
    for name, v in sorted(ifs.items()):
        exprs = [e for im in v["impls"].values() for rs in im.values() for _, e in rs]
        kind = sorted({"ERR_PTR/ERR_CAST" if ("ERR_PTR" in e or "ERR_CAST" in e) else ("NULL" if e.strip() == "NULL" else "负错误码")
                       for e in exprs})
        defs = {k.split("|", 1)[1] for k in v["impls"]}
        t1.append({"iface": name, "differing": v["differing"], "fail_exprs": kind, "impl_defs": len(defs),
                   "builds": sorted({k.split("|", 1)[0] for k in v["impls"]})})
    # per-build uses
    recs = defaultdict(dict)
    want = {(s["F"].split(" ")[0].rsplit(":", 1)[0], s["F"].split(" ")[1], int(s["site"].rsplit(":", 1)[1]), s["iface"]) for s in sites}
    for bld in ("riscv", "arm64", "x86_64", "arm", "powerpc"):
        for r in json.load(gzip.open(f"/root/work/task4/rec_{bld}.json.gz", "rt")):
            if r["kind"] != "调用":
                continue
            k = (r["F"]["file"], r["F"]["name"], r["line"], r["iface"])
            if k not in want:
                continue
            ret = next((x for x in r.get("resources", []) if x.get("role") == "返回"), None)
            if ret is None:
                continue
            lu = (ret.get("later_uses") or [None])[0]
            recs[k][bld] = (ret.get("use"), json.dumps(lu, ensure_ascii=False) if lu is not None else None)
    t2 = Counter()
    t3 = []
    for s in sites:
        k = (s["F"].split(" ")[0].rsplit(":", 1)[0], s["F"].split(" ")[1], int(s["site"].rsplit(":", 1)[1]), s["iface"])
        use = s["use"]
        if use.startswith("赋给变量") and s.get("later_uses"):
            lu = s["later_uses"][0]
            lu = lu if isinstance(lu, str) else json.dumps(lu, ensure_ascii=False)
            lu = re.sub(r"^第 \d+ 行：", "", lu)
            lu = re.sub(r"(赋给变量|作为实参传给) \S+", r" X", lu) if "__ret_warn_on" not in lu and "__builtin_expect" not in lu else lu
            use = use.split(" ")[0] + " → " + lu[:40]
        for kd in s["kinds"]:
            t2[(kd, use)] += 1
        per = recs.get(k, {})
        st = "单构建" if len(per) <= 1 else ("各构建一致" if len(set(per.values())) == 1 else "要按构建重取")
        t3.append({"site": s["site"], "F": s["F"], "iface": s["iface"], "kinds": s["kinds"], "verdict": s["verdict"],
                   "builds_with_record": sorted(per), "per_build_use": st})
    res = {"ifaces": t1, "ifaces_summary": {"total": len(t1), "with_ERR_PTR": sum("ERR_PTR/ERR_CAST" in x["fail_exprs"] for x in t1),
                                            "NULL_only": sum(x["fail_exprs"] == ["NULL"] for x in t1),
                                            "neg_errno_only": sum(x["fail_exprs"] == ["负错误码"] for x in t1),
                                            "impl_defs_ge4": sum(x["impl_defs"] >= 4 for x in t1)},
           "kind_x_use": [{"kind": a_, "use": b_, "sites": n} for (a_, b_), n in sorted(t2.items(), key=lambda x: -x[1])],
           "sites": t3, "per_build_use": dict(Counter(x["per_build_use"] for x in t3))}
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "supply.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bres = {"ifaces_summary": res["ifaces_summary"], "per_build_use": res["per_build_use"], "kind_x_use_rows": len(res["kind_x_use"]),
            "sites": len(t3), "pass": len(t3) == len(sites) == 62}
    save("B", bres)
    print("B", json.dumps(bres, ensure_ascii=False))
    for x in res["kind_x_use"]:
        print("   ", x["sites"], x["kind"], x["use"])


if __name__ == "__main__":
    {"a": a, "b": b}[sys.argv[1]]()
