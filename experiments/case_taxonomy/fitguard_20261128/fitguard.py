"""fitguard_20261128: recognise "does the value fit" checks (x != (T)x, x > ULONG_MAX, upper_32_bits(x), x >> k,
overflows_type(x, y)) before a narrowing, and re-judge the candidates / diagnostics of widthscan, w386 and w386am. WSL.

    python3 fitguard.py selftest   G0
    python3 fitguard.py rejudge    G1..G5 -> out/
"""
import gzip
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "w386_20261128"))
import w386 as V  # noqa: E402   (imports widthscan as S, widthchain as W)

S, W = V.S, V.W
W.HERE = S.HERE = V.HERE = HERE                         # nothing is written into the old rounds
CI, K, TK = W.CI, W.K, W.TK
SRC = W.SRC

WRAP = {"unlikely", "likely", "WARN_ON", "WARN_ON_ONCE", "WARN", "WARN_ONCE"}
EXIT = (K.RETURN_STMT, K.GOTO_STMT, K.BREAK_STMT, K.CONTINUE_STMT)
NAMED = {"U8_MAX": 2**8 - 1, "U16_MAX": 2**16 - 1, "U32_MAX": 2**32 - 1, "UINT_MAX": 2**32 - 1, "UINT32_MAX": 2**32 - 1,
         "S32_MAX": 2**31 - 1, "INT_MAX": 2**31 - 1, "U64_MAX": 2**64 - 1}


def long_bits(U):
    return 32 if U.build in ("i386", "arm") else 64


# ------------------------------------------------------------------ token helpers
def toks(c):
    return [t.spelling for t in c.get_tokens()]


def match_close(ts, i):
    d = 0
    for j in range(i, len(ts)):
        if ts[j] == "(":
            d += 1
        elif ts[j] == ")":
            d -= 1
            if d == 0:
                return j
    return None


def strip_parens(ts):
    while len(ts) >= 2 and ts[0] == "(" and match_close(ts, 0) == len(ts) - 1:
        ts = ts[1:-1]
    return ts


def split_top(ts, ops):
    out, cur, d = [], [], 0
    for t in ts:
        if t in ("(", "[", "{"):
            d += 1
        elif t in (")", "]", "}"):
            d -= 1
        if d == 0 and t in ops:
            out.append(cur)
            cur = []
        else:
            cur.append(t)
    out.append(cur)
    return out


def unwrap(ts):
    ts = strip_parens(ts)
    while len(ts) >= 3 and ts[0] in WRAP and ts[1] == "(" and match_close(ts, 1) == len(ts) - 1:
        inner = ts[2:-1]
        if ts[0] in ("WARN", "WARN_ONCE"):
            inner = split_top(inner, {","})[0]
        ts = strip_parens(inner)
    return ts


def norm(ts):
    """X as compared: outer parens off"""
    return strip_parens(list(ts))


def lit_value(ts, lb):
    if len(ts) == 1:
        t = ts[0]
        if t == "ULONG_MAX":
            return 2**lb - 1
        if t == "LONG_MAX":
            return 2**(lb - 1) - 1
        if t in NAMED:
            return NAMED[t]
        m = re.fullmatch(r"(0[xX][0-9a-fA-F]+|\d+)[uUlL]*", t)
        if m:
            return int(m.group(1), 0)
    return None


# ------------------------------------------------------------------ AST lookups inside a condition
def cond_nodes(cond):
    m = {}
    for n in W.walk(cond):
        k = " ".join(toks(n))
        if k and k not in m:
            m[k] = n
        elif k and n.kind == K.CSTYLE_CAST_EXPR:
            m[k] = n
    return m


def const_of(ts, nodes, lb):
    v = lit_value(strip_parens(ts), lb)
    if v is not None:
        return v
    n = nodes.get(" ".join(strip_parens(ts)))
    if n is None:
        return None
    v = S.eval_int(n)
    if v is None:
        return None
    if v < 0:
        b, _ = W.tinfo(n.type)
        if b and n.type.get_canonical().spelling.startswith("unsigned"):
            v += 2**b
        else:
            return None
    return v


def cast_bits(ts, x, nodes):
    """ts is '( T ) X' -> bits of T"""
    ts = strip_parens(ts)
    if not ts or ts[0] != "(":
        return None
    j = match_close(ts, 0)
    if j is None or norm(ts[j + 1:]) != x:
        return None
    n = nodes.get(" ".join(ts))
    if n is not None and n.kind == K.CSTYLE_CAST_EXPR:
        return W.tinfo(n.type)[0]
    for k, nn in nodes.items():
        if nn.kind == K.CSTYLE_CAST_EXPR and k.endswith(" ".join(ts[j + 1:])) and k.startswith(" ".join(ts[:j + 1])):
            return W.tinfo(nn.type)[0]
    return None


def width_of_name(ts, nodes):
    n = nodes.get(" ".join(strip_parens(ts)))
    if n is None:
        return None
    return W.tinfo(n.type)[0]


CMP_FLIP = {">": "<", ">=": "<=", "<": ">", "<=": ">="}


def term_bits(ts, x, mode, nodes, lb):
    """bits that X is proven to fit in, when the term holds (mode 'exit': term means 'does not fit'; 'incl': 'fits')"""
    ts = unwrap(ts)
    neg = False
    if ts and ts[0] == "!":
        neg, ts = True, unwrap(ts[1:])
    # (a) X != (T)X / X == (T)X
    for op in ("!=", "=="):
        parts = split_top(ts, {op})
        if len(parts) == 2 and not neg:
            want = "!=" if mode == "exit" else "=="
            if op != want:
                continue
            l, r = parts
            if norm(l) == x:
                b = cast_bits(r, x, nodes)
            elif norm(r) == x:
                b = cast_bits(l, x, nodes)
            else:
                b = None
            if b:
                return b, f"{' '.join(ts)}"
    # (b) comparisons with a constant
    for op in (">=", "<=", ">", "<"):
        parts = split_top(ts, {op})
        if len(parts) != 2 or neg:
            continue
        l, r = parts
        if norm(l) == x:
            o, c = op, r
        elif norm(r) == x:
            o, c = CMP_FLIP[op], l
        else:
            continue
        v = const_of(c, nodes, lb)
        if v is None:
            return None
        if mode == "exit" and o in (">", ">="):
            mx = v if o == ">" else v - 1
        elif mode == "incl" and o in ("<", "<="):
            mx = v if o == "<=" else v - 1
        else:
            return None
        return max(mx, 0).bit_length(), " ".join(ts)
    # (c) upper_32_bits(X)
    if len(ts) >= 4 and ts[0] == "upper_32_bits" and ts[1] == "(" and match_close(ts, 1) == len(ts) - 1 and norm(ts[2:-1]) == x:
        if (mode == "exit") != neg:
            return 32, ("!" if neg else "") + " ".join(ts)
        return None
    # (d) X >> k
    parts = split_top(ts, {">>"})
    if len(parts) == 2 and norm(parts[0]) == x:
        k = lit_value(strip_parens(parts[1]), lb)
        if k is not None and (mode == "exit") != neg:
            return k, ("!" if neg else "") + " ".join(ts)
        return None
    # (e) overflows_type(X, Y)
    if len(ts) >= 6 and ts[0] == "overflows_type" and ts[1] == "(" and match_close(ts, 1) == len(ts) - 1:
        a = split_top(ts[2:-1], {","})
        if len(a) == 2 and norm(a[0]) == x and (mode == "exit") != neg:
            b = width_of_name(a[1], nodes)
            return (b, " ".join(ts)) if b else None
    return None


def if_cond_tokens(n):
    """source tokens between `if (` and its `)` (macro-safe, unlike the condition cursor's own extent)"""
    ts = toks(n)
    if len(ts) < 3 or ts[0] != "if" or ts[1] != "(":
        return None
    j = match_close(ts, 1)
    return ts[2:j] if j else None


def reassigned(fn, x, a, b):
    for n in W.walk(fn):
        o = n.extent.start.offset
        if not (a < o < b):
            continue
        if n.kind in (K.BINARY_OPERATOR, K.COMPOUND_ASSIGNMENT_OPERATOR):
            op = W.op_of(n)
            if op == "=" or (n.kind == K.COMPOUND_ASSIGNMENT_OPERATOR):
                ch = list(n.get_children())
                if ch and norm(toks(W.strip(ch[0]))) == x:
                    return True
        elif n.kind == K.UNARY_OPERATOR:
            t = toks(n)
            if ("++" in t or "--" in t) and norm([z for z in t if z not in ("++", "--")]) == x:
                return True
    return False


def fit_guard(U, fn, src, site, dst_bits):
    """-> dict(kind='反证：已有可表示性检查', text, line, how) or None"""
    x = norm(toks(W.strip(src)))
    if not x:
        return None
    lb = long_bits(U)
    s0 = site.extent.start.offset
    for n in W.walk(fn):
        if n.kind != K.IF_STMT:
            continue
        ch = list(n.get_children())
        if len(ch) < 2:
            continue
        cond, then = ch[0], ch[1]
        inside = then.extent.start.offset <= s0 <= then.extent.end.offset and then.extent.start.file is not None
        nodes = None
        if inside:
            mode, ops = "incl", {"&&"}
        elif n.extent.start.offset < s0:
            last = then
            if then.kind == K.COMPOUND_STMT:
                cc = list(then.get_children())
                last = cc[-1] if cc else then
            if last.kind not in EXIT:
                continue
            mode, ops = "exit", {"||"}
        else:
            continue
        ct = unwrap(if_cond_tokens(n) or toks(cond))
        for term in split_top(ct, ops):
            if nodes is None:
                nodes = cond_nodes(cond)
            r = term_bits(term, x, mode, nodes, lb)
            if r is None:
                continue
            b, how = r
            if b is None or b > dst_bits:
                continue
            a = n.extent.end.offset if mode == "exit" else cond.extent.end.offset
            if reassigned(fn, x, a, s0):
                continue
            return {"kind": "反证：已有可表示性检查", "text": " ".join(if_cond_tokens(n) or toks(cond))[:160], "line": n.extent.start.line,
                    "file": U.rel(n.extent.start.file), "how": ("退出型" if mode == "exit" else "包含型") + f"，证明 ≤ {b} 位"}
    return None


# ------------------------------------------------------------------ G0
PRE = ("typedef unsigned int u32;\ntypedef unsigned long long u64;\nextern u64 get64(void);\n"
       "extern void *ioremap(unsigned long a, unsigned long s);\nextern int pr(const char *);\n"
       "#define ULONG_MAX (~0UL)\n#define U32_MAX ((u32)~0U)\n#define upper_32_bits(n) ((u32)(((n) >> 16) >> 16))\n"
       "#define unlikely(x) __builtin_expect(!!(x), 0)\n#define WARN_ON(c) ({ int __r = !!(c); __r; })\n"
       "struct u { u64 mchbar; };\nstruct r { unsigned long start; };\n")
CASES = [
    ("a 退出型：u.f != (u32)u.f 后 return", True,
     "void *f(struct u u)\n{\n\tif (u.mchbar != (u32)u.mchbar) {\n\t\tpr(\"x\");\n\t\treturn 0;\n\t}\n\treturn ioremap(u.mchbar, 4); /*@*/\n}\n"),
    ("a 包含型：if (x == (u32)x) { 截断 }", True,
     "void *f(u64 x)\n{\n\tif (x == (u32)x) {\n\t\treturn ioremap(x, 4); /*@*/\n\t}\n\treturn 0;\n}\n"),
    ("b：x > ULONG_MAX 后 return", True,
     "void *f(u64 x)\n{\n\tif (x > ULONG_MAX)\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("c：upper_32_bits(x) 后 goto", True,
     "void *f(u64 x)\n{\n\tvoid *p = 0;\n\tif (upper_32_bits(x))\n\t\tgoto out;\n\tp = ioremap(x, 4); /*@*/\nout:\n\treturn p;\n}\n"),
    ("WARN_ON(x > U32_MAX) 外包一层", True,
     "void *f(u64 x)\n{\n\tif (WARN_ON(x > U32_MAX))\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("unlikely + ||：(!x || x != (u32)x)", True,
     "void *f(u64 x)\n{\n\tif (unlikely(!x || x != (u32)x))\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：检查后只打印、不退出", False,
     "void *f(u64 x)\n{\n\tif (x != (u32)x)\n\t\tpr(\"x\");\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：检查的是别的变量", False,
     "void *f(u64 x, u64 y)\n{\n\tif (y != (u32)y)\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：检查在截断点之后", False,
     "void *f(u64 x)\n{\n\tvoid *p = ioremap(x, 4); /*@*/\n\tif (x != (u32)x)\n\t\treturn 0;\n\treturn p;\n}\n"),
    ("反例：检查后 x 又被赋值", False,
     "void *f(u64 x)\n{\n\tif (x != (u32)x)\n\t\treturn 0;\n\tx = get64();\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：x > C 但 C 超过 32 位", False,
     "void *f(u64 x)\n{\n\tif (x > 0x1ffffffffULL)\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：!upper_32_bits(x) 用作退出条件", False,
     "void *f(u64 x)\n{\n\tif (!upper_32_bits(x))\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
    ("反例：&& 组合的退出条件", False,
     "void *f(u64 x, int y)\n{\n\tif (y && x != (u32)x)\n\t\treturn 0;\n\treturn ioremap(x, 4); /*@*/\n}\n"),
]
WBCASES = [
    ("T-wb：实现里先检查再写回", True,
     "int g(struct r *p)\n{\n\tu64 b = get64();\n\tif (b != (unsigned long)b)\n\t\treturn -1;\n\tp->start = b; /*@*/\n\treturn 0;\n}\n"),
    ("T-wb 反例：实现里不检查", False,
     "int g(struct r *p)\n{\n\tu64 b = get64();\n\tp->start = b; /*@*/\n\treturn 0;\n}\n"),
]


def fixture_unit(name, body):
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    p = fd / name
    src = PRE + body
    p.write_text(src)
    line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
    U = W.Unit("i386", str(p), ["--target=" + S.TGT["i386"], "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
    return U, p, line


def selftest():
    res = []
    for i, (name, want, body) in enumerate(CASES):
        U, p, line = fixture_unit(f"fg{i:02d}.c", body)
        fn = U.find_func("f", p.name)
        call = S.find_call(U, fn, line, None, "ioremap")
        src = list(call.get_arguments())[0]
        g = fit_guard(U, fn, src, call, 32)
        res.append({"case": name, "want": want, "got": g is not None, "guard": g, "ok": (g is not None) == want})
    for i, (name, want, body) in enumerate(WBCASES):
        U, p, line = fixture_unit(f"fgwb{i}.c", body)
        fn = U.find_func("g", p.name)
        U.index(fn)
        asg = next(n for n in W.walk(fn) if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=" and n.extent.start.line == line)
        rhs = list(asg.get_children())[1]
        g = fit_guard(U, fn, rhs, asg, 32)
        res.append({"case": name, "want": want, "got": g is not None, "guard": g, "ok": (g is not None) == want})
    # old fixtures: no guard anywhere -> fit_guard must stay silent
    old = []
    fd = CT / "widthscan_20261128" / "fixtures"
    for (name, want, body, func, iface, mode, _) in S.NEWFIX:
        if mode not in ("T-down",):
            continue
        U, p, line = fixture_unit("old_" + re.sub(r"\W", "_", name)[:20] + ".c", body.replace("unsigned long long", "u64"))
        fn = U.find_func(func, p.name)
        call = S.find_call(U, fn, line, None, iface)
        if call is None:
            continue
        for a in call.get_arguments():
            old.append({"case": name, "guard": fit_guard(U, fn, a, call, 32)})
    r = {"cases": res, "old_fixtures_silent": all(o["guard"] is None for o in old), "old_checked": len(old),
         "pass": all(x["ok"] for x in res) and all(o["guard"] is None for o in old)}
    W.save("G0", r)
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", (x["guard"] or {}).get("how", ""))
    print("old fixtures silent", r["old_fixtures_silent"], r["old_checked"])
    print("G0", r["pass"])


# ------------------------------------------------------------------ rejudge
class Loader:
    def __init__(self):
        self.b = {}

    def unit(self, rnd, u):
        if rnd == "widthscan":
            if "arm" not in S.BUILDS:
                S.init_builds(["arm"])
            return S.BUILDS["arm"].unit(u)
        if rnd not in self.b:
            V.I386 = Path("/root/work/wtrange/i386") if rnd == "w386" else Path("/root/work/wtrange2/i386_allmod")
            self.b[rnd] = V.B386()
        return self.b[rnd].unit(u)

    def has(self, rnd, u):
        if rnd == "widthscan":
            return u in S.BUILDS["arm"].by_rel
        return u in self.b[rnd].by_rel


def locate(L, rnd, t):
    """-> (U, fn, src, site) or (None, why)"""
    N = t["narrow"]
    ffile, fname = t["F"].rsplit(":", 1)
    unit = N.get("unit") or t.get("unit")
    try:
        U = L.unit(rnd, unit)
    except Exception as e:                                # noqa: BLE001
        return None, f"单元解析失败：{e}"
    fn = U.find_func(fname, ffile)
    if fn is None:
        return None, "找不到 F"
    U.index(fn)
    if t["mode"] == "T-down":
        call = S.find_call(U, fn, t["line"], t.get("col"), t["iface"])
        if call is None:
            return None, "找不到调用"
        args = list(call.get_arguments())
        if t.get("arg") is not None and t["arg"] < len(args):
            a = args[t["arg"]]
        else:
            a = next((x for x in args if W.text(W.strip(x)) == N.get("src_text")), None)
        if a is None:
            return None, "找不到实参"
        return (U, fn, a, call), None
    if t["mode"] == "T-wb":
        wf, _, wl = (N.get("wb_at") or "").rpartition(":")
        if not wl.isdigit():
            return None, "没有写回位置"
        wl = int(wl)
        Ux = U
        if wf.endswith(".c") and wf != U.unit:
            L.unit(rnd, U.unit)
            if not L.has(rnd, wf):
                return None, "实现单元不在构建里"
            Ux = L.unit(rnd, wf)
        g = next((f for f in Ux.funcs if f.location.file is not None and Ux.rel(f.location.file) == wf
                  and f.extent.start.line <= wl <= f.extent.end.line), None)
        if g is None:
            return None, "找不到实现函数"
        Ux.index(g)
        asg = next((n for n in W.walk(g) if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=" and n.extent.start.line == wl), None)
        if asg is None:
            return None, "找不到写回语句"
        return (Ux, g, list(asg.get_children())[1], asg), None
    return None, "T-up 不适用（截断发生在调用结果上，之前没有可检查的值）"


SIB = [re.compile(r"([A-Za-z_][\w\.\->\[\]]*)\s*!=\s*\(\s*[\w ]+\s*\)\s*\(?\s*\1\b"),
       re.compile(r"\(\s*[\w ]+\s*\)\s*([A-Za-z_][\w\.\->\[\]]*)\s*!=\s*\1\b"),
       re.compile(r"[>]=?\s*(ULONG_MAX|U32_MAX|UINT_MAX|PHYS_ADDR_MAX)\b|\b(ULONG_MAX|U32_MAX|UINT_MAX)\s*<"),
       re.compile(r"\bif\s*\(.*\bupper_32_bits\s*\("),
       re.compile(r"\boverflows_type\s*\(")]


def siblings(ffile, line):
    try:
        L = (SRC / ffile).read_text(errors="replace").split("\n")
    except OSError:
        return []
    out = []
    for i, l in enumerate(L, 1):
        if i == line:
            continue
        if any(p.search(l) for p in SIB):
            out.append({"line": i, "text": l.strip()[:160]})
    return out


ROUNDS = [("widthscan", "widthscan_20261128"), ("w386", "w386_20261128"), ("w386am", "w386am_20261128")]
G1_EDAC = {"drivers/edac/i3200_edac.c", "drivers/edac/x38_edac.c", "drivers/edac/ie31200_edac.c"}
G2_TRUE = [("w386", "drivers/pnp/quirks.c:quirk_amd_mmconfig_area"), ("w386am", "drivers/pnp/quirks.c:quirk_amd_mmconfig_area"),
           ("widthscan", "kernel/crash_core.c:__crash_shrink_memory"),
           ("w386", "include/acpi/acpi_io.h:acpi_os_ioremap"), ("w386am", "include/acpi/acpi_io.h:acpi_os_ioremap"),
           ("w386am", "drivers/acpi/apei/einj-core.c:__einj_error_trigger"), ("w386am", "drivers/acpi/apei/erst.c:erst_init"),
           ("w386am", "drivers/acpi/apei/bert.c:bert_init"), ("w386am", "drivers/usb/early/xhci-dbc.c:xdbc_init")]


def rejudge():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    W.save("G5", {"src_is_df": head == W.REV, "pass": head == W.REV})
    V._init()                                           # x86_64 / arm build tables for the loaders
    L = Loader()
    rows = []
    for rnd, d in ROUNDS:
        T = json.load(gzip.open(CT / d / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
        sel = [t for t in T if t.get("verdict") in ("候选", "诊断")]
        for t in sel:
            N = dict(t["narrow"])
            r = {"round": rnd, "key": t["key"], "F": t["F"], "line": t["line"], "iface": t["iface"], "mode": t["mode"],
                 "old": t["verdict"], "src_text": N.get("src_text"), "dst_bits": N.get("dst_bits")}
            loc, why = locate(L, rnd, t)
            if loc is None:
                r.update(new=t["verdict"], guard=None, note=why)
            else:
                U, fn, src, site = loc
                g = fit_guard(U, fn, src, site, N.get("dst_bits") or 0)
                if g:
                    N["upper_bound"] = g
                    v, w = S.judge(N, t["wide"])
                    r.update(new=v, why=w, guard=g)
                else:
                    r.update(new=t["verdict"], guard=None)
            rows.append(r)
            if r["guard"]:
                print("  FLIP", rnd, r["F"], r["line"], r["iface"], r["old"], "->", r["new"], "|", r["guard"]["text"][:90], flush=True)
    OUT.mkdir(exist_ok=True)
    # sibling checks for remaining candidates
    sib = []
    for r in rows:
        if r["new"] == "候选":
            ff = r["F"].rsplit(":", 1)[0]
            s = siblings(ff, r["line"])
            r["siblings"] = len(s)
            if s:
                sib.append({"round": r["round"], "F": r["F"], "line": r["line"], "iface": r["iface"], "checks": s[:8]})
    json.dump(rows, open(OUT / "rejudge.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    json.dump(sib, open(OUT / "sibling.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    flips = [r for r in rows if r["guard"]]
    g1 = {"edac": [{"F": r["F"], "line": r["line"], "old": r["old"], "new": r["new"]} for r in rows
                   if r["round"] == "w386am" and r["F"].rsplit(":", 1)[0] in G1_EDAC and r["old"] == "候选"]}
    g1["pass"] = len(g1["edac"]) == 3 and all(x["new"] == "反证" for x in g1["edac"])
    g2 = {"cases": []}
    for rnd, F in G2_TRUE:
        hit = [r for r in rows if r["round"] == rnd and r["F"] == F and r["old"] == "候选"]
        g2["cases"].append({"round": rnd, "F": F, "found": len(hit), "still": all(r["new"] == "候选" for r in hit)})
    g2["pass"] = all(c["found"] and c["still"] for c in g2["cases"])
    g3 = {"by_round": {rnd: {"checked": sum(1 for r in rows if r["round"] == rnd),
                             "located": sum(1 for r in rows if r["round"] == rnd and not r.get("note")),
                             "flipped": sum(1 for r in rows if r["round"] == rnd and r["guard"]),
                             "old": dict(Counter(r["old"] for r in rows if r["round"] == rnd)),
                             "new": dict(Counter(r["new"] for r in rows if r["round"] == rnd))} for rnd, _ in ROUNDS},
          "not_located": dict(Counter(r["note"].split("：")[0] for r in rows if r.get("note"))),
          "flip_how": dict(Counter(r["guard"]["how"].split("，")[0] for r in flips))}
    g4 = {"candidates_left": sum(1 for r in rows if r["new"] == "候选"), "with_sibling_checks": len(sib),
          "files": sorted({s["F"].rsplit(":", 1)[0] for s in sib})}
    W.save("G1", g1)
    W.save("G2", g2)
    W.save("G3", g3)
    W.save("G4", g4)
    print("G1", json.dumps(g1, ensure_ascii=False))
    print("G2", json.dumps(g2, ensure_ascii=False))
    print("G3", json.dumps(g3, ensure_ascii=False))
    print("G4", json.dumps(g4, ensure_ascii=False))


if __name__ == "__main__":
    {"selftest": selftest, "rejudge": rejudge}[sys.argv[1]]()
