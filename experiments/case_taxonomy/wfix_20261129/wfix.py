"""wfix_20261129: small fixes for the truncation scan (criteria 6213b844...):
  rule 1  a conversion to _Bool / bool is not a truncation of meaning (only non-zero matters)
  rule 2  cross-function value range: a still-candidate truncation of a parameter p of a static function F is proved
          when every call site of F in the unit passes a value that fits
  rule 3  function pointers: F not static, or F's address taken in the unit -> not proved (conservative)
Wraps widthscan.side_of / wb_summary on top of wscan's wrappers; wscan / w32 code is imported read-only. WSL.

    python3 wfix.py selftest
    python3 wfix.py scan arm|i386|i386am|arm32|mips32|ppc32|rv32
    python3 wfix.py compare
"""
import gzip
import json
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "wscan_20261128"))
import wscan as X  # noqa: E402
sys.path.insert(0, str(CT / "w32_20261129"))
import w32 as W32  # noqa: E402

S, W, K, CI = X.S, X.W, X.K, X.CI
W32.redirect(HERE)           # importing w32 points every module's HERE at w32's directory; old directories stay read-only
X.HERE = HERE
STATS = Counter()
BOOLS = {"_Bool", "bool"}
_side = S.side_of          # wscan's wrapper
_wb = S.wb_summary         # wscan's wrapper
CALLERS = {}


def is_bool(tname):
    t = (tname or "").replace("const", "").replace("volatile", "").strip()
    return t in BOOLS


def callee_ref(call):
    ch = list(call.get_children())
    n = ch[0] if ch else None
    while n is not None and n.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
        cc = list(n.get_children())
        n = cc[0] if cc else None
    return n


def same_fn(a, fn):
    try:
        return a is not None and a.canonical == fn.canonical
    except Exception:
        return False


def callers_in_unit(U, fn):
    key = (U.unit, fn.spelling, fn.location.file.name if fn.location.file else "", fn.location.line)
    if key in CALLERS:
        return CALLERS[key]
    calls, taken = [], False
    for g in U.funcs:
        U.index(g)
        for n in W.walk(g):
            if n.kind == K.CALL_EXPR:
                r = callee_ref(n)
                if r is not None and r.kind == K.DECL_REF_EXPR and same_fn(r.referenced, fn):
                    calls.append((g, n))
            elif n.kind == K.DECL_REF_EXPR and same_fn(n.referenced, fn):
                p = U.up(n)
                while p is not None and p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
                    p = U.up(p)
                if not (p is not None and p.kind == K.CALL_EXPR and callee_ref(p) is not None and callee_ref(p).hash == n.hash):
                    taken = True
    for c in U.tu.cursor.get_children():               # file-scope initialisers (ops tables, function pointers)
        if c.kind == K.VAR_DECL:
            for n in W.walk(c):
                if n.kind == K.DECL_REF_EXPR and same_fn(n.referenced, fn):
                    taken = True
    CALLERS[key] = (calls, taken)
    return calls, taken


def fits_at_call(U, caller, arg, call, dbits, dsigned):
    s = W.strip(arg)
    try:
        b, t, c = S.bits_of(U, s, caller)
        r = S.reach(b, t, c, dbits, dsigned)
        if r["verdict"].startswith("反证"):
            return True, r["verdict"]
    except Exception:
        pass
    p = X.proof(U, caller, arg, call, dbits)
    if p:
        return True, p.get("kind", "证明")
    return False, None


def side_of(U, fn, cv):
    res = _side(U, fn, cv)
    if not res.get("narrow"):
        return res
    if is_bool(res.get("dst_type")):                                     # rule 1
        if not res.get("upper_bound"):
            res["upper_bound"] = {"kind": "反证：转成 bool，只看是否非零", "text": res.get("dst_type")}
            STATS["bool"] += 1
        return res
    v, _ = W.verdict(res, {"located": True, "narrow": False})
    if v != "完整：候选":
        return res
    src = W.strip(cv["src"])
    ref = src.referenced if src.kind == K.DECL_REF_EXPR else None
    if ref is None or ref.kind != K.PARM_DECL:
        return res
    STATS["param_candidates"] += 1
    params = list(fn.get_arguments())
    idx = next((i for i, p in enumerate(params) if p == ref), None)
    if idx is None:
        return res
    if fn.storage_class != CI.StorageClass.STATIC:                     # rule 3: callers may be in other units
        STATS["not_static"] += 1
        return res
    calls, taken = callers_in_unit(U, fn)
    if taken:                                                          # rule 3: address taken
        STATS["address_taken"] += 1
        return res
    if not calls:
        STATS["no_callers"] += 1
        return res
    whys = []
    for caller, call in calls:
        args = list(call.get_arguments())
        if idx >= len(args):
            return res
        ok, why = fits_at_call(U, caller, args[idx], call, res.get("dst_bits"), res.get("dst_signed"))
        if not ok:
            STATS["caller_not_proved"] += 1
            return res
        whys.append(f"{caller.spelling}: {why}")
    res["upper_bound"] = {"kind": "反证：调用方传入的值都放得下（跨函数值域）", "text": f"{len(calls)} 个调用处：" + "；".join(whys[:4])}
    STATS["cross_proved"] += 1
    return res


def wb_summary(U, g):
    out = _wb(U, g)
    for wb in out:
        if is_bool(wb.get("dst_type")) and not wb["reach"]["verdict"].startswith("反证"):     # rule 1 for write-backs
            wb["reach"] = {"verdict": "反证：转成 bool，只看是否非零", "why": wb.get("dst_type"), "orig": wb["reach"]}
            STATS["wb_bool"] += 1
    return out


S.side_of = side_of
S.wb_summary = wb_summary


# ------------------------------------------------------------------ G0
E2E = ("typedef unsigned int u32;\ntypedef unsigned long long u64;\nextern u64 get64(void);\n"
       "extern void *ioremap(unsigned long offset, unsigned long size);\n")
CASES = [
    ("规则 1：返回值转成 bool", "完整：反证", "up", "get64",
     "int f(void)\n{\n\t_Bool b = get64(); /*@*/\n\treturn b;\n}\n"),
    ("规则 2：static 函数，两个调用方都传常量", "完整：反证", "down", "ioremap",
     "static void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\nvoid *c1(void)\n{\n\treturn f(0x1000);\n}\nvoid *c2(void)\n{\n\treturn f(0x2000);\n}\n"),
    ("规则 2：一个调用方传 64 位变量，仍候选", "完整：候选", "down", "ioremap",
     "static void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\nvoid *c1(void)\n{\n\treturn f(0x1000);\n}\nvoid *c2(void)\n{\n\treturn f(get64());\n}\n"),
    ("规则 3：函数被取地址，仍候选", "完整：候选", "down", "ioremap",
     "static void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\nvoid *c1(void)\n{\n\treturn f(0x1000);\n}\nvoid *(*fp)(u64) = f;\n"),
    ("规则 3：非 static，仍候选", "完整：候选", "down", "ioremap",
     "void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\nvoid *c1(void)\n{\n\treturn f(0x1000);\n}\n"),
    ("规则 2：没有调用方，仍候选", "完整：候选", "down", "ioremap",
     "static void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("规则 2：调用方先检查 x != (u32)x 再传，判反证", "完整：反证", "down", "ioremap",
     "static void *f(u64 x)\n{\n\treturn ioremap(x, 4); /*@*/\n}\nvoid *c1(u64 y)\n{\n\tif (y != (u32)y)\n\t\treturn 0;\n\treturn f(y);\n}\n"),
]


def e2e():
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (name, want, mode, iface, body) in enumerate(CASES):
        p = fd / f"e2e{i}.c"
        src = E2E + body
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        U = W.Unit("i386", str(p), ["--target=" + S.TGT["i386"], "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
        fn = U.find_func("f", p.name)
        U.index(fn)
        call = S.find_call(U, fn, line, None, iface)
        cv = S.up_conversion(U, fn, call) if mode == "up" else S.down_conversions(U, fn, call)[0]
        sd = S.side_of(U, fn, cv)
        v, why = W.verdict(sd, {"located": True, "narrow": False})
        res.append({"case": name, "want": want, "got": v, "why": why, "ok": v == want})
    return res


def selftest():
    W32.redirect(HERE)
    X.HERE = HERE
    X.selftest()                                   # wscan's own G0 (fitguard, consttab, e2e) under our wrappers
    g0w = json.load(open(HERE / "result.json", encoding="utf-8"))["G0"]
    ee = e2e()
    r = {"wscan": {"pass": g0w["pass"], "e2e": [(x["case"], x["ok"]) for x in g0w["e2e"]]}, "new": ee,
         "pass": g0w["pass"] and all(x["ok"] for x in ee)}
    W.save("G0", r)
    for x in ee:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["why"])
    print("G0", r["pass"], "wscan", g0w["pass"])


# ------------------------------------------------------------------ scan
WMODES = ("arm", "i386", "i386am")
W32MODES = ("arm32", "mips32", "ppc32", "rv32")


def scan(mode):
    t0 = time.time()
    if mode in WMODES:
        X.HERE = HERE
        X.scan(mode)
    else:
        W32.HERE = HERE
        W32.scan(mode)
    d = HERE / "out" / mode
    json.dump({"mode": mode, "seconds": round(time.time() - t0), "stats_main": dict(STATS)}, open(d / "wfix_stats.json", "w"), indent=1)
    print("wfix", mode, round(time.time() - t0), "s", dict(STATS), flush=True)


# ------------------------------------------------------------------ compare (G1, G3, G4)
REGRESS = json.load(open(CT / "wscan_20261128" / "result.json", encoding="utf-8"))["G3"]["cases"]
NEW_KINDS = ("反证：转成 bool", "反证：调用方传入的值都放得下")


def tkey(t):
    return (t["F"], t["line"], t.get("col"), t["iface"], t["mode"], t.get("arg"))


def compare():
    out, allok = {}, True
    for mode in WMODES + W32MODES:
        oldd = CT / ("wscan_20261128" if mode in WMODES else "w32_20261129") / "out" / mode
        newp = HERE / "out" / mode / "tasks.json.gz"
        if not newp.exists():
            out[mode] = {"missing": True}
            allok = False
            continue
        old = json.load(gzip.open(oldd / "tasks.json.gz", "rt", encoding="utf-8"))
        new = json.load(gzip.open(newp, "rt", encoding="utf-8"))
        if mode == "arm":
            old = [t for t in old if t.get("state") == "窄化"]
            new = [t for t in new if t.get("state") == "窄化"]
        om, nm = {tkey(t): t for t in old}, {tkey(t): t for t in new}
        changes, unexpected = [], []
        for k in om.keys() & nm.keys():
            a, b = om[k].get("verdict"), nm[k].get("verdict")
            if a == b:
                continue
            why = str(nm[k].get("why", "")) + json.dumps(nm[k].get("narrow", {}).get("upper_bound") or "", ensure_ascii=False)
            rule = "规则1" if "转成 bool" in why else ("规则2" if "跨函数值域" in why else None)
            row = {"task": list(k), "old": a, "new": b, "rule": rule, "why": str(nm[k].get("why", ""))[:160]}
            changes.append(row)
            if rule is None or b not in ("反证", "断点"):
                unexpected.append(row)
        oc = json.load(open(oldd / "clusters.json", encoding="utf-8"))
        nc = json.load(open(HERE / "out" / mode / "clusters.json", encoding="utf-8"))
        ocs = {(c["iface"], c["file"], c["func"]) for c in oc if c.get("candidate")}
        ncs = {(c["iface"], c["file"], c["func"]) for c in nc if c.get("candidate")}
        reg = []
        for case in REGRESS:
            if case["mode"] != mode:
                continue
            hit = any(t["F"].endswith(case["F"].split(":")[0] + ":" + case["F"].split(":")[1]) or t["F"] == case["F"]
                      for t in new if t.get("verdict") == "候选" and t["F"].split(":")[-1] == case["F"].split(":")[-1])
            reg.append({"F": case["F"], "candidate": hit})
        r = {"old_tasks": len(om), "new_tasks": len(nm), "only_old": len(om.keys() - nm.keys()), "only_new": len(nm.keys() - om.keys()),
             "changes": len(changes), "by_rule": dict(Counter(c["rule"] for c in changes)), "by_flip": dict(Counter(f"{c['old']}→{c['new']}" for c in changes)),
             "unexpected": unexpected, "clusters_old": len(ocs), "clusters_new": len(ncs), "clusters_dropped": sorted(map(list, ocs - ncs)),
             "clusters_added": sorted(map(list, ncs - ocs)), "regress": reg}
        r["pass"] = r["only_old"] == 0 and r["only_new"] == 0 and not unexpected and all(x["candidate"] for x in reg)
        allok = allok and r["pass"]
        out[mode] = r
        json.dump(changes, open(HERE / "out" / mode / "changes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(mode, {k: v for k, v in r.items() if k not in ("unexpected",)}, "unexpected", len(unexpected), flush=True)
    json.dump(out, open(HERE / "out" / "compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    W.save("G1", {m: {k: v for k, v in r.items() if k != "unexpected"} for m, r in out.items()} | {"pass": allok})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "scan":
        scan(a[1])
    else:
        {"selftest": selftest, "compare": compare}[a[0]]()
