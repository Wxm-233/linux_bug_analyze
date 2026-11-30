"""wscan_20261128: one entry for the truncation scans (type/width mismatch), with fit_guard (fitguard_20261128) and
const_source (consttab_20261128) wired into the judgement. WSL.

    python3 wscan.py selftest
    python3 wscan.py scan arm|i386|i386am     -> out/<mode>/
    python3 wscan.py compare                  -> out/compare.json
"""
import gzip
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "consttab_20261128"))
import consttab as C  # noqa: E402   (imports fitguard -> w386 -> widthscan -> widthchain)

G, S, W, V = C.G, C.S, C.W, C.V
CI, K, TK = W.CI, W.K, W.TK
ORIG_BOUNDARY = V.is_boundary                           # w386's own boundary rule (w386am replaces it on import)
sys.path.insert(0, str(CT / "w386am_20261128"))
import w386am as A  # noqa: E402
AM_BOUNDARY = V.is_boundary
V.is_boundary = ORIG_BOUNDARY

MODES = {"arm": ("widthscan_20261128", "widthscan"), "i386": ("w386_20261128", "w386"), "i386am": ("w386am_20261128", "w386am")}


def redirect(d):
    d.mkdir(parents=True, exist_ok=True)
    for m in (W, S, V, A, G, C):
        m.HERE = d
    for m in (S, V, A):
        m.OUT = d


redirect(HERE)


# ------------------------------------------------------------------ the two checks, wired in (criteria 二)
_side_of = S.side_of
_wb_summary = S.wb_summary
STATS = Counter()


def proof(U, fn, src, site, dbits):
    p = G.fit_guard(U, fn, src, site, dbits or 0)
    if p:
        return p
    p, _ = C.const_bound(U, fn, src, dbits or 0)
    return p


def side_of(U, fn, cv):
    res = _side_of(U, fn, cv)
    if not res.get("narrow") or cv.get("arg") is None or res.get("upper_bound"):
        return res
    v, _ = W.verdict(res, {"located": True, "narrow": False})
    if v != "完整：候选":
        return res
    STATS["down_checked"] += 1
    p = proof(U, fn, cv["src"], cv["at"], res.get("dst_bits"))
    if p:
        STATS["down_proved"] += 1
        res["upper_bound"] = p
    return res


def wb_summary(U, g):
    out = _wb_summary(U, g)
    for wb in out:
        if wb["reach"]["verdict"].startswith("反证"):
            continue
        asg = next((n for n in W.walk(g) if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "="
                    and n.extent.start.line == wb["line"] and n.extent.start.file is not None
                    and U.rel(n.extent.start.file) == wb["file"]), None)
        if asg is None:
            continue
        STATS["wb_checked"] += 1
        p = proof(U, g, list(asg.get_children())[1], asg, wb["dst_bits"])
        if p:
            STATS["wb_proved"] += 1
            wb["reach"] = {"verdict": p["kind"], "why": p["text"], "orig": wb["reach"]}
    return out


S.side_of = side_of
S.wb_summary = wb_summary


# ------------------------------------------------------------------ G0
E2E = ("typedef unsigned int u32;\ntypedef unsigned long long u64;\nextern u64 get64(void);\n"
       "extern void *ioremap(unsigned long offset, unsigned long size);\n")
DOWN = [("T-down 有 x != (u32)x 检查", "完整：反证",
         "void *f(u64 x)\n{\n\tif (x != (u32)x)\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
        ("T-down 无检查（对照）", "完整：候选",
         "void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\n")]
WB = [("T-wb 实现里先检查再写回", "完整：反证",
       "struct r { unsigned long start; };\nstatic int g(struct r *p)\n{\n\tu64 b = get64();\n\tif (b != (unsigned long)b)\n\t\treturn -1;\n"
       "\tp->start = b;\n\treturn 0;\n}\nint f(unsigned long y)\n{\n\tstruct r s;\n\tg(&s); /*@*/\n\treturn s.start > y;\n}\n"),
      ("T-wb 实现里不检查（对照）", "完整：候选",
       "struct r { unsigned long start; };\nstatic int g(struct r *p)\n{\n\tu64 b = get64();\n"
       "\tp->start = b;\n\treturn 0;\n}\nint f(unsigned long y)\n{\n\tstruct r s;\n\tg(&s); /*@*/\n\treturn s.start > y;\n}\n")]


def e2e():
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (name, want, body) in enumerate(DOWN + WB):
        p = fd / f"e2e{i}.c"
        src = E2E + body
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        U = W.Unit("i386", str(p), ["--target=" + S.TGT["i386"], "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
        fn = U.find_func("f", p.name)
        U.index(fn)
        if (name, want, body) in DOWN:
            call = S.find_call(U, fn, line, None, "ioremap")
            sd = S.side_of(U, fn, S.down_conversions(U, fn, call)[0])
        else:
            call = S.find_call(U, fn, line, None, "g")
            gdef = call.referenced.get_definition()
            wb = S.wb_summary(U, gdef)[0]
            sd = {"located": True, "narrow": True, "src_type": "", "src_bits": wb["src_bits"], "dst_type": wb["dst_type"],
                  "dst_bits": wb["dst_bits"], "reach": wb["reach"], "upper_bound": None, "consumers": S.wb_consumers(U, fn, call, wb)}
        v, why = W.verdict(sd, {"located": True, "narrow": False})
        res.append({"case": name, "want": want, "got": v, "why": why, "ok": v == want})
    return res


def selftest():
    G.selftest()
    g0f = json.load(open(HERE / "result.json", encoding="utf-8"))["G0"]
    C.selftest()
    g0c = json.load(open(HERE / "result.json", encoding="utf-8"))["G0"]
    ee = e2e()
    r = {"fitguard": {"n": len(g0f["cases"]), "pass": g0f["pass"]}, "consttab": {"n": len(g0c["cases"]), "pass": g0c["pass"]},
         "e2e": ee, "pass": g0f["pass"] and g0c["pass"] and all(x["ok"] for x in ee)}
    W.save("G0", r)
    for x in ee:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["why"])
    print("G0", r["fitguard"], r["consttab"], r["pass"])


# ------------------------------------------------------------------ scan
def scan(mode):
    d = HERE / "out" / mode
    redirect(d)
    t0 = time.time()
    if mode == "arm":
        S.scan()
    elif mode == "i386":
        V.I386 = Path("/root/work/wtrange/i386")
        V.is_boundary = ORIG_BOUNDARY
        V.B = None
        V.scan()
    elif mode == "i386am":
        V.I386 = Path("/root/work/wtrange2/i386_allmod")
        V.is_boundary = AM_BOUNDARY
        V.B = None
        A.scan()
    W.save("time", {"mode": mode, "seconds": round(time.time() - t0)})
    print("time", mode, round(time.time() - t0), "s; main-process stats", dict(STATS), flush=True)


# ------------------------------------------------------------------ compare (G1..G3)
def tkey(t):
    return (t["F"], t["line"], t.get("col"), t["iface"], t["mode"], t.get("arg"))


def compare():
    redirect(HERE)
    rj = json.load(open(CT / "consttab_20261128" / "out" / "rejudge.json", encoding="utf-8"))
    out = {}
    allok = True
    for mode, (d, rnd) in MODES.items():
        newp = HERE / "out" / mode / "tasks.json.gz"
        if not newp.exists():
            out[mode] = {"missing": True}
            allok = False
            continue
        old = json.load(gzip.open(CT / d / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
        new = json.load(gzip.open(newp, "rt", encoding="utf-8"))
        if mode == "arm":                                      # widthscan keeps located/failed rows too; compare narrowed ones
            old = [t for t in old if t.get("state") == "窄化"]
            new = [t for t in new if t.get("state") == "窄化"]
        om = {tkey(t): t for t in old}
        nm = {tkey(t): t for t in new}
        okey = {t["key"]: tkey(t) for t in old if "key" in t}
        expect = {okey[r["key"]]: r["new"] for r in rj if r["round"] == rnd and r.get("by") and r["key"] in okey}
        changed = {k: (om[k]["verdict"], nm[k]["verdict"]) for k in om.keys() & nm.keys() if om[k].get("verdict") != nm[k].get("verdict")}
        unexpected = {k: v for k, v in changed.items() if k not in expect or expect[k] != v[1]}
        missing_expected = [k for k in expect if k not in changed]
        oc = json.load(open(CT / d / "out" / "clusters.json", encoding="utf-8"))
        nc = json.load(open(HERE / "out" / mode / "clusters.json", encoding="utf-8"))
        ocs = {(c["iface"], c["file"], c["func"]) for c in oc if c.get("candidate")}
        ncs = {(c["iface"], c["file"], c["func"]) for c in nc if c.get("candidate")}
        r = {"old_tasks": len(om), "new_tasks": len(nm), "only_old": len(om.keys() - nm.keys()), "only_new": len(nm.keys() - om.keys()),
             "verdict_changes": len(changed), "expected_flips": len(expect),
             "changes": [{"task": list(k), "old": v[0], "new": v[1], "expected": k in expect} for k, v in sorted(changed.items())],
             "unexpected": [list(k) + list(v) for k, v in unexpected.items()], "missing_expected": [list(k) for k in missing_expected],
             "candidate_clusters_old": len(ocs), "candidate_clusters_new": len(ncs),
             "clusters_dropped": sorted(map(list, ocs - ncs)), "clusters_added": sorted(map(list, ncs - ocs)),
             "only_old_sample": [list(k) for k in sorted(om.keys() - nm.keys())[:10]],
             "only_new_sample": [list(k) for k in sorted(nm.keys() - om.keys())[:10]]}
        r["pass"] = r["only_old"] == 0 and r["only_new"] == 0 and not unexpected and not missing_expected
        allok = allok and r["pass"]
        out[mode] = r
        print(mode, {k: v for k, v in r.items() if k not in ("changes", "only_old_sample", "only_new_sample")}, flush=True)
    json.dump(out, open(HERE / "out" / "compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    W.save("G1", {m: {k: v for k, v in r.items() if k not in ("changes",)} for m, r in out.items()} | {"pass": allok})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "scan":
        scan(a[1])
    else:
        {"selftest": selftest, "compare": compare}[a[0]]()
