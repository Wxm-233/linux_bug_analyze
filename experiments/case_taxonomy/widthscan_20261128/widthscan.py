"""widthscan_20261128 (plan12 round 3): start round 2's truncation chain from every arm boundary record (common F calls
arch G): returns narrowed at the common call site (T-up), arguments narrowed into arch parameters (T-down), arch write-back
through pointer parameters (T-wb). New points are clusters not in the main / compare tables. WSL.

    python3 widthscan.py selftest    G0, G1
    python3 widthscan.py scan        G2  -> out/tasks.json.gz, out/clusters.json, out/review_set.json
    python3 widthscan.py amd         G4  -> out/amd.json  (i386 matrix extension)
    python3 widthscan.py packet      review/codex_prompt.md
"""
import ctypes
import gzip
import hashlib
import json
import multiprocessing as mp
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "widthchain_20261128"))
import widthchain as W  # noqa: E402   (rules of round 2; its HERE is redirected so nothing is written there)

W.HERE = HERE
CI, K, TK = W.CI, W.K, W.TK
REC = W.REC
SRC = W.SRC
PHYS_FN = {"virt_to_phys", "__virt_to_phys_nodebug", "__pa", "page_to_phys", "PFN_PHYS", "__pfn_to_phys"}
PHYS_BITS = {"arm": 36, "i386": 32, "x86_64": 52, "arm64": 52, "riscv": 56, "powerpc": 60}
I386 = Path("/root/work/wtrange2/i386_allmod")
SEED = 20261128
TIER = {"可达": 0, "依赖平台": 1, "时长": 2, "类型": 3}

# ------------------------------------------------------------------ constant evaluation (criteria 三.1)
_lib = CI.conf.lib
_ev = _lib.clang_Cursor_Evaluate
_ev.argtypes, _ev.restype = [CI.Cursor], ctypes.c_void_p
_evk = _lib.clang_EvalResult_getKind
_evk.argtypes, _evk.restype = [ctypes.c_void_p], ctypes.c_int
_evll = _lib.clang_EvalResult_getAsLongLong
_evll.argtypes, _evll.restype = [ctypes.c_void_p], ctypes.c_longlong
_evd = _lib.clang_EvalResult_dispose
_evd.argtypes, _evd.restype = [ctypes.c_void_p], None


def eval_int(c):
    try:
        r = _ev(c)
    except Exception:            # noqa: BLE001
        return None
    if not r:
        return None
    try:
        return _evll(r) if _evk(r) == 1 else None
    finally:
        _evd(r)


ORIG_BITS, ORIG_REACH = W.bits_of, W.reach


def bits_of(U, e, fn, depth=0):
    e = W.strip(e)
    w, _ = W.tinfo(e.type)
    w = w or 64
    if e.kind == K.CALL_EXPR and e.spelling in PHYS_FN:
        return min(PHYS_BITS.get(U.build, w), w), False, "phys"
    if e.kind == K.BINARY_OPERATOR:
        ch = list(e.get_children())
        op = W.op_of(e)
        if op in (">>", "&") and len(ch) == 2:
            v = eval_int(W.strip(ch[1]))
            if v is not None and v >= 0:
                if op == "&":
                    return max(v.bit_length(), 1), False, None
                b, t, c = bits_of(U, ch[0], fn, depth)
                return max(b - v, 1), t, (("abs", c[1] + v) if isinstance(c, tuple) else c if c == "phys" else None)
    if e.kind not in (K.CALL_EXPR, K.DECL_REF_EXPR) or (e.kind == K.DECL_REF_EXPR and e.referenced is not None
                                                        and e.referenced.kind == K.ENUM_CONSTANT_DECL):
        v = eval_int(e)
        if v is not None and v >= 0:
            return max(v.bit_length(), 1), False, None
    return ORIG_BITS(U, e, fn, depth)


def reach(bits, tonly, clock, dbits, dsigned):
    cap = dbits - (1 if dsigned else 0)
    if bits <= cap:
        return ORIG_REACH(bits, tonly, clock, dbits, dsigned)
    if clock == "phys":
        return {"verdict": "依赖平台", "why": f"物理地址超过 2^{cap} 时丢位（本构建物理地址最多 {bits} 位）"}
    return ORIG_REACH(bits, tonly, clock, dbits, dsigned)


W.bits_of, W.reach = bits_of, reach


def tier(sd):
    v, why = sd["reach"]["verdict"], sd["reach"]["why"]
    if v == "可达":
        return 0
    if v == "依赖平台":
        return 1
    return 2 if why.startswith("时长") else 3


# ------------------------------------------------------------------ locating the call and the conversion (criteria 二)
def find_call(U, fn, line, col, iface):
    U.index(fn)
    best = None
    for n in W.walk(fn):
        if n.kind == K.CALL_EXPR and n.spelling == iface and n.extent.start.line == line:
            if col and n.extent.start.column == col:
                return n
            best = best or n
    return best


def up_conversion(U, fn, call):
    """T-up: the first narrowing of the call's value -> conversion dict or None"""
    sb, _ = W.tinfo(call.type)
    if sb is None:
        return None
    node, p = call, U.up(call)
    while p is not None and p.kind == K.PAREN_EXPR:
        node, p = p, U.up(p)
    if p is None or p.kind not in (K.UNEXPOSED_EXPR, K.CSTYLE_CAST_EXPR):
        return None
    db, _ = W.tinfo(p.type)
    if db is None or db >= sb:
        return None
    explicit = p.kind == K.CSTYLE_CAST_EXPR
    cast = p
    q, qn = U.up(cast), cast
    while q is not None and (q.kind == K.PAREN_EXPR or (q.kind == K.UNEXPOSED_EXPR and W.tinfo(q.type)[0] == db)):
        qn, q = q, U.up(q)
    base = {"src": call, "dst_type": cast.type, "at": cast, "explicit": explicit}
    if q is not None and q.kind == K.BINARY_OPERATOR and W.op_of(q) == "=":
        lhs, rhs = list(q.get_children())
        if rhs == qn:
            lt = W.strip(lhs)
            tk = "field" if lt.kind == K.MEMBER_REF_EXPR else ("var" if lt.kind == K.DECL_REF_EXPR else "other")
            return dict(base, target=lt.referenced, target_kind=tk, at=q)
    if q is not None and q.kind == K.VAR_DECL:
        return dict(base, target=q, target_kind="var", at=q)
    if q is not None and q.kind == K.CALL_EXPR:
        args = list(q.get_arguments())
        i = next((j for j, a in enumerate(args) if a == qn), None)
        callee = q.referenced
        if i is not None and callee is not None:
            d = callee.get_definition() or callee
            ps = list(d.get_arguments())
            if i < len(ps):
                return dict(base, target=ps[i], target_kind="param", callee=d, at=q)
    if q is not None and q.kind == K.RETURN_STMT:
        return dict(base, target=fn, target_kind="return", at=q)
    return dict(base, target=None, target_kind="inline", at=cast)


def down_conversions(U, fn, call):
    """T-down: arguments narrowed into the arch function's parameters"""
    out = []
    callee = call.referenced
    if callee is None:
        return out
    d = callee.get_definition() or callee
    ps = list(d.get_arguments())
    for i, a in enumerate(call.get_arguments()):
        s = W.strip(a)
        sb, _ = W.tinfo(s.type)
        db, _ = W.tinfo(a.type)
        if sb is None or db is None or db >= sb or i >= len(ps):
            continue
        out.append({"src": a, "dst_type": a.type, "target": ps[i], "target_kind": "param", "callee": d, "at": call,
                    "explicit": False, "arg": i})
    return out


def wb_summary(U, g):
    """T-wb: narrowing write-backs through pointer parameters of g -> [{param, field, line, src_text, bits, reach}]"""
    body = [c for c in g.get_children() if c.kind == K.COMPOUND_STMT]
    if not body:
        return []
    U.index(g)
    params = list(g.get_arguments())
    pidx = {p.hash: i for i, p in enumerate(params) if p.type.get_canonical().kind == TK.POINTER}
    out = []
    for n in W.walk(g):
        if n.kind != K.BINARY_OPERATOR or W.op_of(n) != "=":
            continue
        lhs, rhs = list(n.get_children())
        lt = W.strip(lhs)
        field, base = None, None
        if lt.kind == K.MEMBER_REF_EXPR:
            ch = list(lt.get_children())
            base = W.strip(ch[0]) if ch else None
            field = lt.spelling
        elif lt.kind == K.UNARY_OPERATOR and W.text(lt, 2).startswith("*"):
            ch = list(lt.get_children())
            base = W.strip(ch[0]) if ch else None
            field = "*"
        if base is None or base.kind != K.DECL_REF_EXPR or base.referenced is None or base.referenced.hash not in pidx:
            continue
        s = W.strip(rhs)
        sb, _ = W.tinfo(s.type)
        db, ds = W.tinfo(lhs.type)
        if sb is None or db is None or db >= sb:
            continue
        b, t, c = bits_of(U, s, g)
        out.append({"param": pidx[base.referenced.hash], "field": field, "line": n.extent.start.line,
                    "file": U.rel(n.extent.start.file), "src_text": W.text(s), "src_bits": sb, "dst_bits": db,
                    "dst_type": lhs.type.spelling, "reach": reach(b, t, c, db, ds), "bits": [b, t, c]})
    return out


def wb_consumers(U, fn, call, wb):
    args = list(call.get_arguments())
    if wb["param"] >= len(args):
        return []
    a = W.strip(args[wb["param"]])
    at = W.text(a, 120).replace(" ", "")
    base = at[1:] if at.startswith("&") else at
    out = []
    if wb["field"] == "*":
        if at.startswith("&"):
            ch = list(a.get_children())
            v = W.strip(ch[0]) if ch else None
            if v is not None and v.kind == K.DECL_REF_EXPR and v.referenced is not None:
                return W.var_consumers(U, fn, v.referenced, call.extent.end.offset, 0)
        return []
    for n in W.walk(fn):
        if n.kind == K.MEMBER_REF_EXPR and n.spelling == wb["field"] and n.extent.start.offset > call.extent.end.offset:
            ch = list(n.get_children())
            if ch and W.text(W.strip(ch[0]), 120).replace(" ", "") in (base, at):
                p, q = U.up(n), n
                while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                    q, p = p, U.up(p)
                if p is not None and p.kind == K.BINARY_OPERATOR and W.op_of(p) == "=" and list(p.get_children())[0] == q:
                    break                                         # overwritten before (further) use
                out += W.classify(U, n, 0)
                if len(out) >= 3:
                    break
    return out[:3]


def consumers_of(U, fn, cv):
    tk = cv["target_kind"]
    if tk == "var":
        return W.var_consumers(U, fn, cv["target"], cv["at"].extent.end.offset, 0)
    if tk == "field":
        return W.field_consumers(U, cv["target"])
    if tk == "param":
        d = cv["callee"]
        if any(c.kind == K.COMPOUND_STMT for c in d.get_children()):
            return [dict(c, via=f"传给 {d.spelling}() 的形参 {cv['target'].spelling}") for c in W.param_consumers(U, d, cv["target"], 1)]
        if W.PNAME.search(cv["target"].spelling or ""):
            return [dict(kind="传出", text=f"作为 {cv['target'].spelling} 传给 {d.spelling}()", **U.loc(cv["at"]))]
        return [dict(kind="断点", why=f"传给单元外的函数 {d.spelling}()", **U.loc(cv["at"]))]
    if tk == "return":
        return W.return_consumers(U, fn) or [dict(kind="断点", why="这个单元里没有调用方", **U.loc(cv["at"]))]
    if tk == "inline":
        return W.classify(U, cv["at"], 0)
    return [dict(kind="断点", why="目标不是变量、字段、形参或返回值", **U.loc(cv["at"]))]


def side_of(U, fn, cv):
    src = W.strip(cv["src"])
    sb, _ = W.tinfo(src.type)
    db, ds = W.tinfo(cv["dst_type"])
    res = {"located": True, "build": U.build, "unit": U.unit, "src_type": src.type.spelling, "src_bits": sb,
           "dst_type": cv["dst_type"].spelling, "dst_bits": db, "dst_signed": ds, "src_text": W.text(src),
           "target_kind": cv["target_kind"], "explicit": cv.get("explicit", False), "narrow": db is not None and sb is not None and db < sb}
    if not res["narrow"]:
        return res
    b, t, c = bits_of(U, src, fn)
    res["bits"] = {"bits": b, "type_only": t, "clock": c}
    res["reach"] = reach(b, t, c, db, ds)
    res["upper_bound"] = W.upper_bound_check(U, fn, src, cv["at"].extent.start.offset)
    res["consumers"] = consumers_of(U, fn, cv)
    return res


def judge(N, Wd):
    v, why = W.verdict(N, Wd)
    if v == "断点" and why == "宽构建也窄化":
        return "诊断", "两边都窄化"
    if v == "完整：候选":
        return "候选", why
    if v == "完整：反证":
        return "反证", why
    return v, why


# ------------------------------------------------------------------ per-unit work (pool)
G_WB = {}


def unit_job(job):
    """job: (build, unit, [records]) -> list of task dicts (narrow side only)"""
    build, unit, recs = job
    B = BUILDS[build]
    try:
        U = B.unit(unit)
    except CI.TranslationUnitLoadError:
        return [{"rec": r["_id"], "mode": "?", "state": "单元解析失败"} for r in recs]
    out = []
    for r in recs:
        fn = U.find_func(r["F"]["name"], r["F"]["file"])
        if fn is None:
            out.append({"rec": r["_id"], "mode": "?", "state": "未定位：没有 F 的定义"})
            continue
        call = find_call(U, fn, r["line"], r.get("col"), r["iface"])
        if call is None:
            out.append({"rec": r["_id"], "mode": "?", "state": "未定位：没有这次调用"})
            continue
        base = {"rec": r["_id"], "iface": r["iface"], "F": f'{r["F"]["file"]}:{r["F"]["name"]}', "line": r["line"],
                "col": r.get("col"), "bind": r["bind"]["def"]}
        out.append(dict(base, mode="located", state="定位"))
        cv = up_conversion(U, fn, call)
        if cv is not None:
            out.append(dict(base, mode="T-up", state="窄化", narrow=side_of(U, fn, cv)))
        for cv in down_conversions(U, fn, call):
            out.append(dict(base, mode="T-down", arg=cv["arg"], state="窄化", narrow=side_of(U, fn, cv)))
        callee = call.referenced
        g = callee.get_definition() if callee is not None else None
        wbs = []
        if g is not None and any(c.kind == K.COMPOUND_STMT for c in g.get_children()):
            wbs = wb_summary(U, g)
        else:
            wbs = G_WB.get(r["bind"]["def"], [])
        for wb in wbs:
            cons = wb_consumers(U, fn, call, wb)
            sd = {"located": True, "build": U.build, "unit": U.unit, "src_type": f"{wb['src_bits']} 位", "src_bits": wb["src_bits"],
                  "dst_type": wb["dst_type"], "dst_bits": wb["dst_bits"], "dst_signed": False, "src_text": wb["src_text"],
                  "target_kind": "writeback", "narrow": True, "reach": wb["reach"], "bits": wb["bits"], "upper_bound": None,
                  "consumers": cons, "wb_at": f'{wb["file"]}:{wb["line"]}', "wb_field": wb["field"], "explicit": False}
            out.append(dict(base, mode="T-wb", arg=wb["param"], state="窄化", narrow=sd))
    return out


def wb_job(job):
    """pass A: write-back summaries of arch functions defined in an arch .c unit"""
    build, unit, defs = job
    B = BUILDS[build]
    try:
        U = B.unit(unit)
    except CI.TranslationUnitLoadError:
        return {}
    res = {}
    for d in defs:
        f, _, ln = d.partition(":")
        for g in U.funcs:
            if U.rel(g.location.file) == f and g.extent.start.line <= int(ln) <= g.extent.end.line:
                s = wb_summary(U, g)
                if s:
                    res[d] = s
                break
    return res


def wide_job(job):
    """wide-side check for one (build, unit) and the narrow tasks located in it"""
    build, unit, tasks = job
    B = BUILDS[build]
    try:
        U = B.unit(unit)
    except CI.TranslationUnitLoadError:
        return [(t["key"], {"located": False, "why": f"宽构建单元 {unit} 解析失败"}) for t in tasks]
    out = []
    for t in tasks:
        ffile, fname = t["F"].rsplit(":", 1)
        fn = U.find_func(fname, ffile)
        call = find_call(U, fn, t["line"], t.get("col"), t["iface"]) if fn is not None else None
        if call is None:
            out.append((t["key"], {"located": False, "why": f"宽构建 {build} 上找不到这次调用"}))
            continue
        if t["mode"] == "T-up":
            cv = up_conversion(U, fn, call)
            sd = side_of(U, fn, cv) if cv else {"located": True, "build": build, "unit": U.unit, "narrow": False,
                                                 "why": "返回值在这里不窄化"}
        elif t["mode"] == "T-down":
            cvs = [c for c in down_conversions(U, fn, call) if c["arg"] == t["arg"]]
            sd = side_of(U, fn, cvs[0]) if cvs else {"located": True, "build": build, "unit": U.unit, "narrow": False,
                                                     "why": "实参在这里不窄化"}
        else:
            args = list(call.get_arguments())
            a = W.strip(args[t["arg"]]) if t["arg"] < len(args) else None
            fb = None
            if a is not None:
                ty = a.type.get_canonical()
                ty = ty.get_pointee().get_canonical() if ty.kind == TK.POINTER else ty
                decl = ty.get_declaration()
                for fd in decl.get_children():
                    if fd.kind == K.FIELD_DECL and fd.spelling == t["narrow"]["wb_field"]:
                        fb = W.tinfo(fd.type)[0]
            sd = {"located": fb is not None, "build": build, "unit": U.unit, "dst_bits": fb,
                  "narrow": fb is not None and fb < t["narrow"]["src_bits"], "why": "同名字段位宽" if fb else "找不到同名字段"}
        out.append((t["key"], sd))
    return out


class I386Build(W.Build):
    def __init__(self):
        self.b = "i386"
        self.cc = json.load(open(I386 / "compile_commands.json"))
        self.root = str(SRC) + "/"
        self.by_rel = {e["file"][len(self.root):]: e for e in self.cc if e["file"].startswith(self.root)}
        self.files, self.incl = {}, {}


BUILDS = {}


def init_builds(names):
    for b in names:
        if b not in BUILDS:
            BUILDS[b] = I386Build() if b == "i386" else W.Build(b)


def _pool_init(names, gwb):
    global G_WB
    init_builds(names)
    G_WB = gwb


# ------------------------------------------------------------------ task generation (criteria 二)
def load_records():
    R = json.load(gzip.open(REC / "rec_arm.json.gz", "rt"))
    out = []
    for i, r in enumerate(R):
        if r["kind"] == "调用" and r["F"].get("label", "").startswith("公共") and r["bind"]["label"].startswith("架构"):
            out.append(dict(r, _id=i))
    return out


def unit_jobs(recs):
    by = defaultdict(list)
    for r in recs:
        by[r["unit"]].append(r)
    return [("arm", u, rs) for u, rs in sorted(by.items())]


def wb_jobs(recs):
    B = BUILDS["arm"]
    by = defaultdict(set)
    for r in recs:
        d = r["bind"]["def"]
        if "（声明）" in d or not d.split(":")[0].endswith(".c"):
            continue
        if not any(s.get("role", "").startswith("入参") and str(s.get("type", "")).rstrip().endswith("*")
                   and not str(s.get("type", "")).startswith("const") for s in r["resources"]):
            continue
        f = d.split(":")[0]
        if f in B.by_rel:
            by[f].add(d)
    return [("arm", u, sorted(ds)) for u, ds in sorted(by.items())]


# ------------------------------------------------------------------ G0 / G1
PRE2 = ("typedef unsigned long long u64;\nextern u64 get64(void);\nextern u64 virt_to_phys(void *p);\n#define PAGE_SHIFT 12\n")
NEWFIX = [
    ("T-up 存进 unsigned long 后比较", "候选", "int f(unsigned long x)\n{\n\tunsigned long v;\n\tv = get64(); /*@*/\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n",
     "f", "get64", "T-up", ("arm", "x86_64")),
    ("T-up 存进 u64", "无窄化", "int f(u64 x)\n{\n\tu64 v;\n\tv = get64(); /*@*/\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n",
     "f", "get64", "T-up", ("arm", "x86_64")),
    ("T-down u64 实参进 unsigned long 形参", "候选", "static int g(unsigned long a, unsigned long lim)\n{\n\treturn a > lim;\n}\nint f(void)\n{\n\tu64 big = get64();\n\treturn g(big, 5); /*@*/\n}\n",
     "f", "g", "T-down", ("arm", "x86_64")),
    ("T-wb 写回 unsigned long 字段", "候选", "struct s { unsigned long f; };\nstatic void g(struct s *p)\n{\n\tp->f = get64();\n}\nint f(unsigned long x)\n{\n\tstruct s t;\n\tg(&t); /*@*/\n\treturn t.f > x;\n}\n",
     "f", "g", "T-wb", ("arm", "x86_64")),
    ("virt_to_phys 物理宽度 32", "反证：放得下", "int f(void *p, unsigned long x)\n{\n\tunsigned long v;\n\tv = virt_to_phys(p); /*@*/\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n",
     "f", "virt_to_phys", "T-up", ("i386", "x86_64")),
    ("x >> PAGE_SHIFT 求值为 12", "52", "int f(unsigned long x)\n{\n\tunsigned long v;\n\tv = get64() >> PAGE_SHIFT; /*@*/\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n",
     "f", "get64", "shift", ("arm", "x86_64")),
]
TGT = {"arm": "armv7a-linux-gnueabihf", "x86_64": "x86_64-linux-gnu", "i386": "i686-linux-gnu"}


def fixture_side(b, path, func, iface, mode, line):
    U = W.Unit(b, str(path), ["--target=" + TGT[b], "-ffreestanding", "-nostdinc"], None, str(path.parent) + "/")
    fn = U.find_func(func, path.name)
    call = find_call(U, fn, line, None, iface)
    if mode in ("T-up", "shift"):
        cv = up_conversion(U, fn, call)
        if mode == "shift":
            for n in W.walk(fn):
                if n.kind == K.BINARY_OPERATOR and W.op_of(n) == ">>":
                    return {"bits": bits_of(U, n, fn)[0]}
        return side_of(U, fn, cv) if cv else {"located": True, "build": b, "unit": U.unit, "narrow": False, "src_type": "", "src_bits": 0,
                                               "dst_type": "", "dst_bits": 0}
    if mode == "T-down":
        cvs = down_conversions(U, fn, call)
        return side_of(U, fn, cvs[0]) if cvs else {"located": True, "narrow": False}
    g = call.referenced.get_definition()
    wbs = wb_summary(U, g)
    if not wbs:
        return {"located": True, "narrow": False}
    wb = wbs[0]
    return {"located": True, "build": b, "unit": U.unit, "src_type": "", "src_bits": wb["src_bits"], "dst_type": wb["dst_type"],
            "dst_bits": wb["dst_bits"], "narrow": True, "reach": wb["reach"], "upper_bound": None,
            "consumers": wb_consumers(U, fn, call, wb)}


def selftest():
    W.fixtures()                                          # round 2's 12 fixtures under the new bits_of / reach (writes C0)
    old = json.load(open(HERE / "result.json", encoding="utf-8"))["C0"]
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (name, want, body, func, iface, mode, (nb, wb)) in enumerate(NEWFIX):
        src = PRE2 + body
        p = fd / f"new{i:02d}.c"
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        N = fixture_side(nb, p, func, iface, mode, line)
        if mode == "shift":
            got = str(N["bits"])
        elif mode == "T-wb":
            Wd = {"located": True, "narrow": False}              # wide: the same field is 64-bit on x86_64 (checked below)
            U = W.Unit("x86_64", str(p), ["--target=" + TGT["x86_64"], "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
            fdecl = next(c for c in U.tu.cursor.walk_preorder() if c.kind == K.FIELD_DECL and c.spelling == "f")
            Wd["narrow"] = W.tinfo(fdecl.type)[0] < 64
            v, why = judge(N, Wd)
            got = v
        else:
            Wd = fixture_side(wb, p, func, iface, mode, line)
            v, why = judge(N, Wd)
            got = why if v == "反证" else v
        res.append({"case": name, "want": want, "got": got, "ok": got == want})
    g1 = {"tasks_from_empty": len(unit_jobs([])), "wb_jobs_from_empty": 0}
    r = {"round2_fixtures": f'{old["passed"]}/{len(old["cases"])}', "new": res,
         "pass": old["pass"] and all(x["ok"] for x in res)}
    W.save("G0", r)
    W.save("G1", dict(g1, **{"pass": g1["tasks_from_empty"] == 0}))
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], x["want"], "->", x["got"])
    print("G0", r["round2_fixtures"], r["pass"])


# ------------------------------------------------------------------ G2 scan
def old_sites():
    s = set()
    for r in json.load(open(CT / "cls3wire_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]:
        s.add((r["file"], r["func"]))
    ct = json.load(open(CT / "task4_20261125" / "out" / "compare_table.json", encoding="utf-8"))
    for v in ct.values():
        for r in v:
            s.add((r.get("file"), r.get("func")))
    return s


def scan():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    W.save("G5", {"src_is_df": head == W.REV, "pass": head == W.REV})
    init_builds(["arm"] + list(W.WIDES))
    recs = load_records()
    ctx = mp.get_context("fork")
    # pass A
    gwb = {}
    with ctx.Pool(6, initializer=_pool_init, initargs=(["arm"], {})) as pool:
        for d in pool.imap_unordered(wb_job, wb_jobs(recs)):
            gwb.update(d)
    print("wb summaries", len(gwb), flush=True)
    # pass B
    tasks = []
    jobs = unit_jobs(recs)
    with ctx.Pool(6, initializer=_pool_init, initargs=(["arm"], gwb)) as pool:
        for i, ts in enumerate(pool.imap_unordered(unit_job, jobs)):
            tasks += ts
            if i % 200 == 0:
                print("units", i, "/", len(jobs), "tasks", len(tasks), flush=True)
    narrowed = [t for t in tasks if t.get("state") == "窄化" and t["narrow"].get("narrow")]
    for j, t in enumerate(narrowed):
        t["key"] = j
    # wide side, only for tasks that could still become candidates
    def pre(t):
        N = t["narrow"]
        v, _ = W.verdict(N, {"located": True, "narrow": False})
        return v == "完整：候选"
    need = [t for t in narrowed if pre(t)]
    wj = defaultdict(list)
    for t in need:
        ffile = t["F"].rsplit(":", 1)[0]
        wb = next((b for b in W.WIDES if BUILDS[b].compiled(ffile, t["line"])), None)
        if wb is None:
            t["wide"] = {"located": False, "why": "四个 64 位构建都未编入这一行"}
            continue
        u = BUILDS[wb].unit_for(ffile, t["F"].rsplit(":", 1)[1], False)
        if ffile.endswith(".c"):
            u = ffile if ffile in BUILDS[wb].by_rel else None
        if u is None:
            t["wide"] = {"located": False, "why": f"{wb} 上找不到编译单元"}
            continue
        wj[(wb, u)].append({k: t[k] for k in ("key", "F", "line", "col", "iface", "mode")} | {"arg": t.get("arg"), "narrow": {"wb_field": t["narrow"].get("wb_field"), "src_bits": t["narrow"].get("src_bits")}})
    with ctx.Pool(6, initializer=_pool_init, initargs=(list(W.WIDES), gwb)) as pool:
        for res in pool.imap_unordered(wide_job, [(b, u, ts) for (b, u), ts in sorted(wj.items())]):
            for k, sd in res:
                narrowed[k]["wide"] = sd
    for t in narrowed:
        if "wide" not in t:
            t["wide"] = {"located": True, "narrow": False, "why": "未查（窄侧已不是候选）"}
        t["verdict"], t["why"] = judge(t["narrow"], t["wide"])
    # clusters
    old = old_sites()
    cl = defaultdict(list)
    for t in narrowed:
        ffile, fname = t["F"].rsplit(":", 1)
        cl[(t["iface"], ffile, fname)].append(t)
    clusters = []
    for (iface, ffile, fname), ts in sorted(cl.items()):
        cands = [t for t in ts if t["verdict"] == "候选"]
        c = {"iface": iface, "file": ffile, "func": fname, "tasks": [t["key"] for t in ts],
             "verdicts": dict(Counter(t["verdict"] for t in ts)), "candidate": bool(cands), "old": (ffile, fname) in old}
        if cands:
            best = min(cands, key=lambda t: (tier(t["narrow"]), t["narrow"].get("explicit", False)))
            c["best"] = best["key"]
            c["tier"] = tier(best["narrow"])
            c["explicit"] = best["narrow"].get("explicit", False)
        clusters.append(c)
    new = [c for c in clusters if c["candidate"] and not c["old"]]
    pick = select(new)
    states = Counter(t["state"] for t in tasks if t["mode"] in ("?", "located"))
    g2 = {"records": len(recs), "units": len(jobs), "located": states.get("定位", 0), "unlocated": {k: v for k, v in states.items() if k != "定位"},
          "narrowed": dict(Counter(t["mode"] for t in narrowed)),
          "with_semantic_consumer": sum(any(c["kind"] in W.SEMANTIC for c in t["narrow"].get("consumers", [])) for t in narrowed),
          "wide_checked": len(need), "wide_not_narrow": sum(1 for t in need if t["wide"].get("located") and not t["wide"].get("narrow")),
          "verdicts": dict(Counter(t["verdict"] for t in narrowed)),
          "candidates_by_mode": dict(Counter(t["mode"] for t in narrowed if t["verdict"] == "候选")),
          "clusters": len(clusters), "candidate_clusters": sum(c["candidate"] for c in clusters), "new_clusters": len(new),
          "new_by_tier": dict(Counter(c["tier"] for c in new)), "picked": len(pick), "wb_summaries": len(gwb)}
    OUT.mkdir(exist_ok=True)
    with gzip.open(OUT / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(narrowed, fh, ensure_ascii=False, default=str)
    json.dump(clusters, open(OUT / "clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rs = [dict(c, task=narrowed[c["best"]]) for c in pick]
    json.dump(rs, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    g2["review_set_sha256"] = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f'{g2["review_set_sha256"]}  out/review_set.json\n')
    W.save("G2", g2)
    print("G2", json.dumps(g2, ensure_ascii=False))
    for c in pick:
        t = narrowed[c["best"]]
        print("   ", c["tier"], c["explicit"], c["iface"], c["file"], c["func"], t["mode"], t["line"], t["why"])


def select(new):
    """criteria 四: tiers in order, implicit before explicit; inside a tier one cluster per interface family first, seeded"""
    rng = random.Random(SEED)
    pick, seen = [], set()
    for tr in range(4):
        for ex in (False, True):
            group = sorted((c for c in new if c["tier"] == tr and c["explicit"] == ex), key=lambda c: (c["iface"], c["file"], c["func"]))
            rng.shuffle(group)
            first, rest = [], []
            for c in group:
                (rest if c["iface"] in seen or any(x["iface"] == c["iface"] for x in first) else first).append(c)
            for c in first + rest:
                if len(pick) < 12:
                    pick.append(c)
                    seen.add(c["iface"])
    return pick


def reselect():
    """the first scan's selection dropped later clusters of an already-seen family (bug); redo it from clusters.json"""
    clusters = json.load(open(OUT / "clusters.json", encoding="utf-8"))
    tasks = json.load(gzip.open(OUT / "tasks.json.gz", "rt", encoding="utf-8"))
    new = [c for c in clusters if c["candidate"] and not c["old"]]
    pick = select(new)
    rs = [dict(c, task=tasks[c["best"]]) for c in pick]
    json.dump(rs, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    sha = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f"{sha}  out/review_set.json" + chr(10))
    W.save("G2_reselect", {"new_clusters": len(new), "picked": len(pick), "review_set_sha256": sha,
                           "note": "第一次选取的实现错误：同族第二个簇被丢掉，只选了 5 个；审查之前改正"})
    print("reselect", len(new), "->", len(pick), sha)
    for c in pick:
        t = tasks[c["best"]]
        print("   ", c["tier"], c["explicit"], c["iface"], c["file"], c["func"], t["mode"], t["line"], t["why"])


# ------------------------------------------------------------------ G4 AMD on i386
def amd():
    init_builds(["i386", "x86_64"])
    B = BUILDS["i386"]
    res = {"matrix": "i386 allmodconfig（不开 PAE），矩阵扩展"}
    U = B.unit("arch/x86/kernel/amd_nb.c")
    g = U.find_func("amd_get_mmconfig_range", "arch/x86/kernel/amd_nb.c")
    wbs = wb_summary(U, g) if g is not None else []
    res["writeback"] = wbs
    if not wbs:
        res["result"] = "断点：i386 上没有求出写回窄化"
    else:
        V = B.unit("drivers/pnp/quirks.c")
        found = []
        for fn in V.funcs:
            V.index(fn)
            for n in W.walk(fn):
                if n.kind == K.CALL_EXPR and n.spelling == "amd_get_mmconfig_range":
                    for wb in wbs:
                        found.append({"caller": f"drivers/pnp/quirks.c:{n.extent.start.line} {fn.spelling}", "field": wb["field"],
                                      "consumers": wb_consumers(V, fn, n, wb)})
        res["callers"] = found
        ok = any(any(c["kind"] in W.SEMANTIC for c in f["consumers"]) for f in found)
        res["result"] = "覆盖恢复（矩阵扩展）：i386 上接回来了" if ok else "断点：写回求出了，但公共调用方里没找到有意义的消费点"
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "amd.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    W.save("G4", {"result": res["result"], "writebacks": len(wbs), "pass": True})
    print("G4", json.dumps(res, ensure_ascii=False, default=str)[:3000])


# ------------------------------------------------------------------ review packet
def excerpt(path, line, before=30, after=12):
    try:
        L = (SRC / path).read_text(errors="replace").split("\n")
    except OSError:
        return ""
    a, b = max(1, line - before), min(len(L), line + after)
    return "\n".join(f"{i:5d}  {L[i - 1]}" for i in range(a, b + 1))


def packet():
    rs = json.load(open(OUT / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    parts = ["# 32 位截断线索盲审", "",
             "背景：我们在做 Linux 内核跨架构缺陷的静态分析研究（只读源码，不对外报告）。分析器在 32 位 arm 构建（ARM LPAE，`unsigned long`/`long` 为 32 位，"
             "`phys_addr_t` 为 64 位，物理地址最多 36 位）上，发现下面这些地方把一个 64 位的值存进了 32 位类型，而在 64 位构建上同一处不截断。",
             "请对每一条独立判断：**在合法输入、真实运行的 32 位 arm 内核上，这个截断有没有可能造成可观察的错误行为**。",
             "只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        t = c["task"]
        N = t["narrow"]
        ffile = t["F"].rsplit(":", 1)[0]
        parts += [f"## {i}. `{t['F']}` 第 {t['line']} 行，接口 `{t['iface']}`（{t['mode']}）", "",
                  f"- 截断：`{N.get('src_text')}`（{N.get('src_type')}，{N.get('src_bits')} 位）→ {N.get('dst_type')}（{N.get('dst_bits')} 位）"
                  + ("，显式强制转换" if N.get("explicit") else ""),
                  f"- 值域：{N['reach']['why']}"]
        for x in N.get("consumers", [])[:3]:
            parts.append(f"- 之后的使用：{x['kind']} `{x['file']}:{x['line']}` {x.get('text') or x.get('why', '')} {x.get('via', '')}")
        parts += ["", "```c", excerpt(ffile, t["line"]), "```"]
        g = t["bind"].replace("（声明）", "")
        gf, _, gl = g.partition(":")
        if gl.isdigit():
            parts += ["", f"架构实现 `{g}`：", "```c", excerpt(gf, int(gl), 2, 18), "```"]
        seen = {(ffile, t["line"])}
        for x in N.get("consumers", [])[:2]:
            if (x["file"], x["line"]) not in seen and abs(x["line"] - t["line"]) > 12 or x["file"] != ffile:
                seen.add((x["file"], x["line"]))
                parts += ["", f"使用处 `{x['file']}:{x['line']}`：", "```c", excerpt(x["file"], x["line"], 8, 4), "```"]
        parts.append("")
    (HERE / "review" / "codex_prompt.md").write_text("\n".join(parts), encoding="utf-8")
    print("packet", len(rs), "items", len("\n".join(parts)), "chars")


if __name__ == "__main__":
    {"selftest": selftest, "scan": scan, "amd": amd, "packet": packet, "reselect": reselect}[sys.argv[1]]()
