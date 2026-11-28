"""evid_20261126 (plan10 round 1): replay task3 + task4 read-only into ./replay, record per-task reasons, then
G1 replay == original, G2 per-task conclusion classes with evidence, G3 three columns from outfmt.annotate, G4 coverage of the
12 recallprobe samples on the full-tree records. WSL.

    python3 evid.py run
"""
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
RP = HERE / "replay"
OUT = HERE / "out"
for d in ("task3_20261125", "task4_20261125", "outfmt_20261124"):
    sys.path.insert(0, str(CT / d))
import task4 as T4  # noqa: E402   (imports task3 as T4.T3 and points it at /root/work/task4)
import outfmt  # noqa: E402

T3 = T4.T3
G, O = T3.G, T3.O
EVID_CODES = {"F1", "F1s", "F1n"}                    # criteria 二 + amendment 1
CAP = {"sites": {}, "ord_rows": None, "ord_blobs": None, "dispatch": None, "ec": None, "xv": None, "wt": None, "lk": None,
       "lift_reasons": {}, "recs": None}


def fact_str(x):
    return [str(t) for t in x] if isinstance(x, (tuple, list)) else [str(x)]


def index_sites(fns):
    for f in fns:
        for s in f.sites:
            CAP["sites"][(f.fname, f.func, s["line"], s["name"])] = (s.get("canons") or [None], s.get("facts") or ())


# ------------------------------------------------------------------ wrappers (read-only: call through, record results)
def wrap_analyze(mod):
    orig = mod.analyze_all
    if getattr(orig, "_evid", False):
        return

    def w(*a, **k):
        fns = orig(*a, **k)
        index_sites(fns)
        return fns
    w._evid = True
    mod.analyze_all = w


_load = T3.load_records


def load_records_cached():
    if CAP["recs"] is None:
        CAP["recs"] = _load()
    return CAP["recs"]


T3.load_records = load_records_cached
_dispatch = T3.dispatch


def dispatch_w(recs, *a):
    r = _dispatch(recs, *a)
    if CAP["dispatch"] is None and any(recs.values()):
        CAP["dispatch"] = r
    return r


T3.dispatch = dispatch_w
_analyze_ord = O.analyze


def ord_w(blobs, *a, **k):
    r = _analyze_ord(blobs, *a, **k)
    CAP["ord_rows"], CAP["ord_blobs"] = r[0], set(blobs)
    return r


O.analyze = ord_w
_ec = T3.ec_tables


def ec_w():
    r = _ec()
    CAP["ec"] = r
    return r


T3.ec_tables = ec_w
wrap_analyze(G.S)
_xv_load = T4.xv_load


def xv_load_w():
    L, X = _xv_load()
    wrap_analyze(L.S)
    orig_c = L.candidates

    def cand_w(fns, lifted, consumed, dead):
        rows = orig_c(fns, lifted, consumed, dead)
        lift_reasons(L, fns, lifted, consumed, dead)
        return rows
    L.candidates = cand_w
    return L, X


T4.xv_load = xv_load_w


def lift_reasons(L, fns, lifted, consumed, dead):
    """mirror of xvlift.candidates with the reason of every skipped (site, lifted helper) pair"""
    out = CAP["lift_reasons"]
    for f in fns:
        for s in f.sites:
            for (n, i), e in lifted.items():
                if s["name"] != n or i >= len(s["canons"]) or not s["canons"][i]:
                    continue
                key = (f.fname, f.func, s["line"], n)
                obj = L.obj_of(s["canons"][i], e["kind"])
                pj = L.param_of(f, obj)
                if (f.fname, s["line"], s["name"]) in consumed:
                    out.setdefault(key, []).append({"kind": "转交上层", "why": "这一处的实参已被提升，由上层调用点负责",
                                                    "to": f"{f.func}() 第 {pj[0] + 1} 个参数" if pj else None})
                    continue
                res = [(a, L.check(f, s, obj, L.BASE[a], dead)[1]) for a in sorted(e["via"])]
                if not [a for a, fl in res if fl is None]:
                    out.setdefault(key, []).append({"kind": "过滤", "codes": sorted({str(fl) for _, fl in res}), "obj": obj,
                                                    "facts": [fact_str(x) for x in s.get("facts", ()) if obj in str(x)][:6]})
                    continue
                if pj and L.helper(f.fname):
                    out.setdefault(key, []).append({"kind": "转交上层", "why": "这一处提升了它自己的函数",
                                                    "to": f"{f.func}() 第 {pj[0] + 1} 个参数"})
                    continue
                out.setdefault(key, []).append({"kind": "候选"})


_xv_run, _wt_run, _lk_run = T4.xv_run, T4.wt_run, T4.lookup_run


def xv_w(*a):
    r = _xv_run(*a)
    CAP["xv"] = r
    return r


def wt_w(*a):
    r = _wt_run(*a)
    CAP["wt"] = r
    return r


def lk_w(I):
    r = _lk_run(I)
    if CAP["lk"] is None and I.site:
        CAP["lk"] = r
    return r


T4.xv_run, T4.wt_run, T4.lookup_run = xv_w, wt_w, lk_w


# ------------------------------------------------------------------ per-task conclusions (criteria 二)
def facts_at(key, canon=None):
    c, facts = CAP["sites"].get(key, ([None], ()))
    canon = canon or (c[0] if c else None)
    return [fact_str(x) for x in facts if canon and canon in str(x)][:6]


def classify_tasks():
    tasks = []
    add = tasks.append
    # P1
    for x in json.load(gzip.open(RP / "t3" / "out" / "p1_verdicts.json.gz", "rt")):
        f, fn, ln, a = x["key"]
        v, why = x["verdict"], x["why"]
        code = why.split("：")[-1] if why.startswith("P1 过滤") else None
        if v == "候选":
            c, ev = "候选", None
        elif v == "满足" and code in EVID_CODES:
            c, ev = "有证据满足", {"code": code, "facts": facts_at((f, fn, ln, a))}
        elif v == "满足":
            c, ev = "启发式过滤", {"code": code}
        else:
            c, ev = "未知", None                         # incl. 实参没有规范形式 (was 不适用)
        add({"engine": "P1", "key": [f, fn, ln, a], "old": v, "old_why": why, "class": c, "evidence": ev})
    # ORD
    p1t, ordt, T, Tsrc, fnames, Tref = CAP["dispatch"]
    byf = {}
    for r in CAP["ord_rows"]:
        byf.setdefault((r["file"], r["func"]), r)
    for key, rr in ordt.items():
        row = byf.get(key)
        if row is None:
            v, c, why = (("不适用", "不适用", "不在页缓存上下文") if key[0] in CAP["ord_blobs"] else ("未知", "未知", "文件没被分析"))
            ev = None
        elif row["guarded"]:
            v, c, why, ev = "满足", "有证据满足", "用了页缓存上限（guarded）", {"guard": "guarded", "line": row.get("line")}
        elif not row["horizontal"]:
            v, c, why, ev = "不适用", "不适用", "各架构取值相同", None
        else:
            v, c, why, ev = "候选", "候选", "未受页缓存上限约束", None
        add({"engine": "ORD", "key": list(key), "old": v, "old_why": why, "class": c, "evidence": ev})
    # EC
    cands_ec, laws, devs, names_of, ec_universe = CAP["ec"]
    pub = T | fnames
    devkeys = defaultdict(list)
    for dv in devs:
        devkeys[dv["key"]].append(dv)
    for k in sorted(laws):
        if not names_of(k) & pub:
            continue
        if devkeys.get(k):
            add({"engine": "EC", "key": [k], "old": "候选", "class": "候选", "evidence": None})
        else:
            lv = laws[k]
            nb = len(lv) if isinstance(lv, (dict, list)) else None
            add({"engine": "EC", "key": [k], "old": "满足", "class": "有证据满足",
                 "evidence": {"law": k, "observations": nb, "deviations": 0}})
    for t in sorted(t for t in T if t not in ec_universe):
        add({"engine": "EC", "key": [t], "old": "不适用（接口不在任何规律里）", "class": "无规则/仅阳性", "evidence": None})
    # XV
    out_xv, v_xv, per_xv, info_xv, xvd = CAP["xv"]
    for key, (v, why) in per_xv.items():
        part = key[0]
        if part == "dom":
            code = why.split("：")[-1] if why.startswith("XV 过滤") else None
            if v == "候选":
                c, ev = "候选", None
            elif v == "满足" and code in EVID_CODES:
                c, ev = "有证据满足", {"code": code, "facts": facts_at(key[1:5])}
            elif v == "满足":
                c, ev = "启发式过滤", {"code": code}
            elif v == "不适用":
                c, ev = "不适用", {"why": why}
            else:
                c, ev = "未知", None
        else:
            rs = CAP["lift_reasons"].get(key[1:5], [])
            kinds = [r["kind"] for r in rs]
            if v == "候选":
                c, ev = "候选", None
            elif not rs or "候选" in kinds:
                c, ev = "未知", {"why": "还原不出原因" if not rs else "复算有候选但原判没有输出"}
            elif any(r["kind"] == "过滤" and not set(r["codes"]) <= EVID_CODES for r in rs):
                c, ev = "启发式过滤", {"reasons": rs}
            elif any(r["kind"] == "过滤" for r in rs):
                c, ev = "有证据满足", {"reasons": rs}
            elif all(r["kind"] == "转交上层" and r.get("to") for r in rs):
                c, ev = "转交上层", {"reasons": rs}
            else:
                c, ev = "未知", {"reasons": rs, "why": "转交但写不出目标"}
        add({"engine": "XV", "key": list(key), "old": v, "old_why": why, "class": c, "evidence": ev})
    # WT
    out_wt, v_wt, per_wt, info_wt, wt_rows = CAP["wt"]
    rowby = {(r["file"], r["func"], r["line"], r["form"]): r for r in wt_rows}
    for key, (v, link) in per_wt.items():
        if v == "候选":
            c, ev = "候选", None
        else:
            r = rowby.get(key, {})
            c, ev = "启发式过滤", {"why": "only64（只在 64 位构建出现）" if r.get("only64") else "WT 规则排除（widthtrunc 第一版过滤）"}
        add({"engine": "WT", "key": list(key), "old": v, "class": c, "evidence": ev, "link": link})
    # lookups
    out_lk, v_lk, per_lk = CAP["lk"]
    for key, ok in per_lk.items():
        add({"engine": key[0], "key": [str(x) for x in key[1:]], "old": "候选" if ok else "未报或无任务",
             "class": "候选" if ok else "无规则/仅阳性", "evidence": None})
    return tasks


# ------------------------------------------------------------------ G4 coverage
def coverage(tasks, table):
    est = json.load(open(CT / "recallprobe_20261125" / "estimate.json", encoding="utf-8"))
    E = json.load(gzip.open(T4.W / "funcs.json.gz", "rt"))
    fun = defaultdict(list)
    for e in E:
        fun[(e["file"], e["name"])].append(e)
    recs = CAP["recs"]
    rin = defaultdict(list)
    for b, R in recs.items():
        for r in R:
            rin[(r["F"]["file"], r["F"]["name"])].append(r)
    tk = defaultdict(list)
    for t in tasks:
        k = t["key"]
        if t["engine"] in ("P1", "ORD", "WT"):
            tk[(k[0], k[1])].append(t)
        elif t["engine"] == "XV":
            tk[(k[1], k[2])].append(t)
    ec_names = set()
    for t in tasks:
        if t["engine"] == "EC" and t["class"] in ("候选", "有证据满足"):
            ec_names |= set(T3.IDENT.findall(t["key"][0]))
    main = defaultdict(list)
    for r in table:
        main[(r["file"], r["func"])].append(r)
        for x in r.get("evidence", []):
            F = x.get("F", "")
            m = re.match(r"([^:]+):\d+ (\S+)", F)
            if m:
                main[(m.group(1), m.group(2))].append(r)
    LV = ["df 里没有这个函数", "5 个构建都没编入", "不是公共代码", "函数里没有边界记录", "边界记录上没有资源", "九个引擎都没有任务",
          "有任务，但主表里没有候选", "主表里有候选"]
    res = []
    for s in est:
        per = []
        for p in s["per_func"]:
            key = (p["file"], p["func"])
            ents = fun.get(key, [])
            builds = sorted({b for e in ents for b in (e.get("builds") or [])})
            labels = sorted({e.get("label") for e in ents if e.get("builds")})
            rr = rin.get(key, [])
            kinds = dict(Counter(r["kind"] for r in rr))
            nres = sum(len(r.get("resources") or []) for r in rr)
            tt = tk.get(key, [])
            ecr = sorted({r["iface"] for r in rr if r["iface"] in ec_names})
            mrows = main.get(key, [])
            if not ents:
                lv = 0
            elif not builds:
                lv = 1
            elif labels and set(labels) <= {"架构层A0", "架构层A1"}:
                lv = 2
            elif not rr:
                lv = 3
            elif nres == 0 and not any(r["kind"] in ("常量", "布局") for r in rr):
                lv = 4
            elif not tt and not ecr:
                lv = 5
            elif not mrows:
                lv = 6
            else:
                lv = 7
            per.append({"file": p["file"], "func": p["func"], "level": lv, "status": LV[lv], "builds": builds, "labels": labels,
                        "record_kinds": kinds, "resources": nres, "ifaces": sorted({r["iface"] for r in rr})[:15],
                        "tasks": dict(Counter(f"{t['engine']}:{t['class']}" for t in tt)), "ec_law_ifaces": ecr,
                        "main_rows": len(mrows), "old_level": next((q["level"] for q in s["per_func"] if q["func"] == p["func"]), None)})
        best = max(per, key=lambda x: x["level"]) if per else None
        res.append({"commit": s["commit"], "categories": s["categories"], "old_best": s["best_why"], "best": best["status"] if best else None,
                    "best_level": best["level"] if best else None, "best_func": f"{best['file']} {best['func']}" if best else None,
                    "per_func": per})
    return res, LV


def run():
    sys.setrecursionlimit(20000)
    RP.mkdir(exist_ok=True)
    (RP / "t3").mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    T3.HERE = RP / "t3"
    T4.HERE = RP
    print("== replay task3", flush=True)
    T3.run()
    print("== replay task4", flush=True)
    T4.run()
    # ---- G1
    o_tab = json.load(open(CT / "task4_20261125/out/table.json", encoding="utf-8"))["rows"]
    n_tab = json.load(open(RP / "out/table.json", encoding="utf-8"))["rows"]
    o_res = json.load(open(CT / "task4_20261125/result.json", encoding="utf-8"))
    n_res = json.load(open(RP / "result.json", encoding="utf-8"))
    o3 = json.load(open(CT / "task4_20261125/t3/result.json", encoding="utf-8"))
    n3 = json.load(open(RP / "t3/result.json", encoding="utf-8"))
    g1 = {"table_identical": o_tab == n_tab, "rows": [len(o_tab), len(n_tab)],
          **{f"result_{k}": o_res.get(k) == n_res.get(k) for k in ("verdicts", "G1", "G2_empty_records", "table")},
          **{f"t3_{k}": o3.get(k) == n3.get(k) for k in ("verdicts", "G1")},
          "G1_bugs_ok": all(x["ok"] for x in n_res["G1"])}
    g1["pass"] = all(v for k, v in g1.items() if k != "rows")
    print("G1", g1, flush=True)
    if not g1["pass"]:
        json.dump({"G1": g1}, open(HERE / "result.json", "w"), ensure_ascii=False, indent=1)
        print("G1 failed: stop")
        return
    # ---- G2
    tasks = classify_tasks()
    by = defaultdict(Counter)
    for t in tasks:
        by[t["engine"]][(t["old"], t["class"])] += 1
    old_cnt = {e: Counter(t["old"] for t in tasks if t["engine"] == e) for e in by}
    want = {"P1": n3["verdicts"]["P1"], "ORD": n3["verdicts"]["ORD"], "EC": n3["verdicts"]["EC"], **{e: n_res["verdicts"][e] for e in ("WT", "TLB", "CTX", "WK", "XA")}}
    xvw = Counter()
    for t in tasks:
        if t["engine"] == "XV":
            xvw[f"{t['key'][0]}:{t['old']}"] += 1
    counts_ok = {e: dict(old_cnt[e]) == want[e] for e in want}
    counts_ok["XV"] = dict(xvw) == n_res["verdicts"]["XV"]
    bad_sat = [t for t in tasks if t["class"] == "有证据满足" and not t["evidence"]]
    leak = [t for t in tasks if t["class"] in ("转交上层", "无规则/仅阳性") and t["old"] == "满足" and t["engine"] != "XV"]
    g2 = {"counts_match_original": counts_ok, "evidence_missing": len(bad_sat), "satisfied_from_cache_or_transfer": len(leak),
          "by_engine": {e: {f"{a}→{b}": n for (a, b), n in sorted(c.items())} for e, c in by.items()},
          "class_totals": dict(Counter(t["class"] for t in tasks))}
    g2["pass"] = all(counts_ok.values()) and not bad_sat and not leak
    print("G2", json.dumps(g2, ensure_ascii=False)[:3000], flush=True)
    with gzip.open(OUT / "tasks.json.gz", "wt") as fh:
        json.dump(tasks, fh, ensure_ascii=False)
    # ---- G3
    old_by = {T4.k(r): r for r in o_tab}
    new_tab, same, filled, undef = [], 0, 0, 0
    for r in n_tab:
        res_, prop, okif = outfmt.annotate(r)
        o = old_by[T4.k(r)]
        if o["prop"]:
            same += (o["resource"], o["prop"], o["ok_if"]) == (res_, prop, okif)
        else:
            filled += bool(prop)
        undef += any(outfmt.UNDEF in x for x in (res_, prop, okif))
        new_tab.append(dict(r, resource=res_, prop=prop, ok_if=okif, cols_from="outfmt.annotate(当次任务)"))
    nonempty = sum(1 for r in new_tab if r["resource"] and r["prop"] and r["ok_if"])
    had = sum(1 for r in o_tab if r["prop"])
    g3 = {"rows": len(new_tab), "nonempty": nonempty, "undefined": undef, "had_cols": had, "same_as_old": same,
          "was_empty": len(o_tab) - had, "filled": filled}
    g3["pass"] = nonempty == len(new_tab) == 224 and undef == 0 and same == had and filled == len(o_tab) - had
    print("G3", g3, flush=True)
    json.dump({"rev": T4.REV, "rows": new_tab}, open(OUT / "table.json", "w"), ensure_ascii=False, indent=1)
    # ---- G4
    cov, LV = coverage(tasks, new_tab)
    json.dump({"levels": LV, "samples": cov}, open(OUT / "coverage.json", "w"), ensure_ascii=False, indent=1)
    g4 = {"samples": len(cov), "with_status": sum(1 for c in cov if c["best"] is not None),
          "by_status": dict(Counter(c["best"] for c in cov))}
    g4["pass"] = g4["with_status"] == 12
    for c in cov:
        print("G4", c["commit"], c["categories"], "old:", c["old_best"], "| new:", c["best"], c["best_func"], flush=True)
    json.dump({"G1": g1, "G2": g2, "G3": g3, "G4": g4}, open(HERE / "result.json", "w"), ensure_ascii=False, indent=1)
    print("done", {k: v["pass"] for k, v in (("G1", g1), ("G2", g2), ("G3", g3), ("G4", g4))})


if __name__ == "__main__":
    {"run": run}[sys.argv[1]]()
