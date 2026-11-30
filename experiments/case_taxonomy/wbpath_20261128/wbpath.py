"""wbpath_20261128 (plan14 round 3): write-back through pointer parameters, "horizontal + vertical, per path" (new Design).
Implementation side: for the arch implementation each build selects, a structured must-write analysis gives, for every return
path, the out locations surely written and the class of the returned value. Caller side: pre-initialisation, the first read of the
storage after the call (dependent operation), and the return-value checks between call and read as reach requirements.
Verdict per build; a site where one build is a candidate and another is satisfied is a cross-architecture candidate. WSL.

    python3 wbpath.py selftest   G0, G1
    python3 wbpath.py scan       G2, G5 -> out/
    python3 wbpath.py spot       G3 material -> out/spot.md
    python3 wbpath.py packet     review/codex_prompt.md
"""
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
sys.path.insert(0, str(CT / "downchk_20261128"))
import widthchain as W  # noqa: E402
import downchk as DK  # noqa: E402

W.HERE = DK.HERE = HERE                                 # nothing is written into the old rounds
CI, K, TK = W.CI, W.K, W.TK
REC = W.REC
SRC = W.SRC
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
ADIR = {"riscv": "arch/riscv/", "arm64": "arch/arm64/", "x86_64": "arch/x86/", "arm": "arch/arm/", "powerpc": "arch/powerpc/"}
EXIT = (K.RETURN_STMT, K.GOTO_STMT, K.BREAK_STMT, K.CONTINUE_STMT)
CLEAR = {"memset", "memzero_explicit", "__memset", "memset_io"}
SEED = 20261128


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ return classes (as callbelief)
ERRNO = set()


def ret_class(e):
    e = re.sub(r"\s+", " ", e or "").strip()
    while e.startswith("(") and e.endswith(")") and e.count("(") == e.count(")"):
        e = e[1:-1].strip()
    if e == "":
        return "无值"
    if re.fullmatch(r"-\s*E[A-Z0-9_]+", e) or re.fullmatch(r"-\s*[1-9][0-9]*", e):
        return "负错误码"
    if e in ERRNO:
        return "正错误码"
    if e in ("0", "false", "NULL", "0UL", "0L", "0U"):
        return "零"
    if e == "true" or re.fullmatch(r"[1-9][0-9]*[uUlL]*", e):
        return "正常量"
    if re.match(r"(ERR_PTR|ERR_CAST)\s*\(", e):
        return "错误指针"
    return "其他"


SIGN = {"零": {"0"}, "负错误码": {"-"}, "正错误码": {"+"}, "正常量": {"+"}, "错误指针": {"!0"}, "无值": None, "其他": None}


def cond_value(form, cls):
    """can the condition `form(ret)` be True / False for a return of class cls -> set of possible bools, or None (unknown)"""
    s = SIGN.get(cls)
    if s is None or form == "unknown":
        return None
    vals = set()
    for v in s:
        if v == "!0":
            if form in ("truth", "ne0"):
                vals.add(True)
            elif form in ("not", "eq0"):
                vals.add(False)
            else:
                return None
            continue
        tbl = {"truth": v != "0", "not": v == "0", "lt0": v == "-", "le0": v in ("-", "0"), "gt0": v == "+", "ge0": v in ("+", "0"),
               "eq0": v == "0", "ne0": v != "0"}
        vals.add(tbl[form])
    return vals


def reaches(cls, reqs):
    """reqs: [(form, need_bool)] -> True / False / None"""
    unknown = False
    for form, need in reqs:
        v = cond_value(form, cls)
        if v is None:
            unknown = True
            continue
        if need not in v:
            return False
    return None if unknown else True


# ------------------------------------------------------------------ implementation side: structured must-write
def loc_of(U, lhs, pidx):
    """the out location an lvalue writes through a pointer parameter -> (param index, loc) or None"""
    e = W.strip(lhs)
    if e.kind == K.MEMBER_REF_EXPR:
        ch = list(e.get_children())
        if not ch:
            return None
        base = W.strip(ch[0])
        # p->f (base is the pointer param) or (*p).f
        if base.kind == K.DECL_REF_EXPR and base.referenced is not None and base.referenced.hash in pidx:
            return pidx[base.referenced.hash], e.spelling
        inner = loc_of(U, ch[0], pidx)                 # p->a.b : the outermost field under p
        return (inner[0], inner[1]) if inner else None
    if e.kind == K.UNARY_OPERATOR and W.text(e, 2).startswith("*"):
        ch = list(e.get_children())
        base = W.strip(ch[0]) if ch else None
        if base is not None and base.kind == K.DECL_REF_EXPR and base.referenced is not None and base.referenced.hash in pidx:
            return pidx[base.referenced.hash], "*"
        return None
    if e.kind == K.ARRAY_SUBSCRIPT_EXPR:
        ch = list(e.get_children())
        base = W.strip(ch[0]) if ch else None
        if base is not None and base.kind == K.DECL_REF_EXPR and base.referenced is not None and base.referenced.hash in pidx:
            return pidx[base.referenced.hash], "*"
    return None


def stmt_writes(U, st, pidx, flags):
    """locations surely written by an expression statement (no control flow inside counted)"""
    out = set()
    for n in W.walk(st):
        if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=":
            lhs = list(n.get_children())[0]
            lo = loc_of(U, lhs, pidx)
            if lo:
                out.add(lo)
        elif n.kind == K.CALL_EXPR:
            args = list(n.get_arguments())
            for i, a in enumerate(args):
                s = W.strip(a)
                tgt = None
                if s.kind == K.DECL_REF_EXPR and s.referenced is not None and s.referenced.hash in pidx:
                    tgt = (pidx[s.referenced.hash], "*")
                elif s.kind == K.UNARY_OPERATOR and W.text(s, 2).startswith("&"):
                    ch = list(s.get_children())
                    lo = loc_of(U, ch[0], pidx) if ch else None
                    tgt = lo
                if tgt is None:
                    continue
                if n.spelling in CLEAR and i == 0 or n.spelling in ("memcpy", "__memcpy") and i == 0:
                    out.add((tgt[0], "*"))
                else:
                    flags[tgt[0]].add(f"委托：{n.spelling}()")
        elif n.kind in (K.ASM_STMT, getattr(K, "MS_ASM_STMT", K.ASM_STMT)) or n.kind.name == "ASM_STMT":
            t = W.text(n, 400)
            for h, i in pidx.items():
                pass
            for pi in set(pidx.values()):
                flags[pi].add("汇编")
    return out


class MW:
    def __init__(self, U, pidx):
        self.U, self.pidx = U, pidx
        self.rets = []                     # (written frozenset, class, line)
        self.flags = defaultdict(set)
        self.labels = defaultdict(list)    # label name -> states from earlier gotos

    def run(self, body):
        st, ft = self.block(body, frozenset())
        if ft:
            self.rets.append((st, "无值", body.extent.end.line))
        return self

    def block(self, n, s):
        """-> (state, falls_through) ; collects returns"""
        k = n.kind
        if k == K.COMPOUND_STMT:
            ft = True
            for c in n.get_children():
                if c.kind == K.LABEL_STMT:
                    ins = self.labels.get(c.spelling, [])
                    cand = ([s] if ft else []) + ins
                    if not cand:
                        continue
                    s = frozenset.intersection(*cand)
                    ft = True
                    for cc in c.get_children():
                        s, ft = self.block(cc, s)
                    continue
                if not ft:
                    continue
                s, ft = self.block(c, s)
            return s, ft
        if k == K.LABEL_STMT:
            ins = self.labels.get(n.spelling, [])
            s = frozenset.intersection(*([s] + ins))
            for c in n.get_children():
                s, ft = self.block(c, s)
                return s, ft
            return s, True
        if k == K.IF_STMT:
            ch = list(n.get_children())
            cond = ch[0]
            s = s | frozenset(stmt_writes(self.U, cond, self.pidx, self.flags)) if False else s
            ts, tft = self.block(ch[1], s) if len(ch) > 1 else (s, True)
            es, eft = self.block(ch[2], s) if len(ch) > 2 else (s, True)
            alive = [x for x, f in ((ts, tft), (es, eft)) if f]
            if not alive:
                return s, False
            return frozenset.intersection(*alive), True
        if k == K.SWITCH_STMT:
            ch = list(n.get_children())
            body = ch[-1]
            breaks, cur, ft, has_default = [], s, False, False
            self._sw_breaks = breaks
            items = list(body.get_children()) if body.kind == K.COMPOUND_STMT else [body]
            for c in items:
                if c.kind in (K.CASE_STMT, K.DEFAULT_STMT):
                    has_default = has_default or c.kind == K.DEFAULT_STMT
                    cur = (cur & s) if ft else s
                    ft = True
                    inner = list(c.get_children())[-1:] if c.kind == K.CASE_STMT else list(c.get_children())
                    for cc in inner:
                        while cc.kind in (K.CASE_STMT, K.DEFAULT_STMT):
                            has_default = has_default or cc.kind == K.DEFAULT_STMT
                            cc = list(cc.get_children())[-1]
                        cur, ft = self.block_sw(cc, cur, breaks)
                    continue
                if not ft:
                    continue
                cur, ft = self.block_sw(c, cur, breaks)
            ends = breaks + ([cur] if ft else []) + ([] if has_default else [s])
            if not ends:
                return s, False
            return frozenset.intersection(*ends), True
        if k in (K.WHILE_STMT, K.FOR_STMT):
            ch = list(n.get_children())
            self.block(ch[-1], s)
            return s, True
        if k == K.DO_STMT:
            ch = list(n.get_children())
            self.block(ch[0], s)
            return s, True
        if k == K.RETURN_STMT:
            ch = list(n.get_children())
            w = s | frozenset(stmt_writes(self.U, n, self.pidx, self.flags))
            e = W.text(ch[0], 200) if ch else ""
            self.rets.append((w, ret_class(e), n.extent.start.line))
            return w, False
        if k == K.GOTO_STMT:
            lab = next((c.spelling for c in n.get_children() if c.kind == K.LABEL_REF), None) or W.text(n, 40).replace("goto", "").strip(" ;")
            self.labels[lab].append(s)
            return s, False
        if k in (K.BREAK_STMT, K.CONTINUE_STMT):
            return s, False
        return s | frozenset(stmt_writes(self.U, n, self.pidx, self.flags)), True

    def block_sw(self, n, s, breaks):
        if n.kind == K.BREAK_STMT:
            breaks.append(s)
            return s, False
        if n.kind == K.COMPOUND_STMT:
            ft = True
            for c in n.get_children():
                if not ft:
                    break
                s, ft = self.block_sw(c, s, breaks)
            return s, ft
        if n.kind == K.IF_STMT:
            ch = list(n.get_children())
            ts, tft = self.block_sw(ch[1], s, breaks) if len(ch) > 1 else (s, True)
            es, eft = self.block_sw(ch[2], s, breaks) if len(ch) > 2 else (s, True)
            alive = [x for x, f in ((ts, tft), (es, eft)) if f]
            return (frozenset.intersection(*alive), True) if alive else (s, False)
        return self.block(n, s)


def summary(U, g):
    """-> {param index: {"paths": [(written locs, class, line)], "flags": [...]}} for pointer params"""
    body = next((c for c in g.get_children() if c.kind == K.COMPOUND_STMT), None)
    if body is None:
        return None
    U.index(g)
    params = list(g.get_arguments())
    pidx = {p.hash: i for i, p in enumerate(params) if p.type.get_canonical().kind == TK.POINTER}
    m = MW(U, pidx).run(body)
    out = {}
    for i in set(pidx.values()):
        out[i] = {"paths": [(sorted(l for pi, l in w if pi == i), c, ln) for w, c, ln in m.rets], "flags": sorted(m.flags.get(i, []))}
    return out


def covered(written, loc):
    return "*" in written or loc in written


# ------------------------------------------------------------------ caller side
def storage_of(U, a):
    """actual argument -> (var decl, field or '*') when it is caller-owned storage, else None"""
    s = W.strip(a)
    if s.kind == K.UNARY_OPERATOR and W.text(s, 2).startswith("&"):
        ch = list(s.get_children())
        if not ch:
            return None
        t = W.strip(ch[0])
        if t.kind == K.DECL_REF_EXPR and t.referenced is not None and t.referenced.kind == K.VAR_DECL and \
                t.referenced.semantic_parent is not None and t.referenced.semantic_parent.kind == K.FUNCTION_DECL and \
                t.referenced.storage_class != CI.StorageClass.STATIC:
            return t.referenced, "*"
        if t.kind == K.MEMBER_REF_EXPR:
            b = list(t.get_children())
            b = W.strip(b[0]) if b else None
            if b is not None and b.kind == K.DECL_REF_EXPR and b.referenced is not None and b.referenced.kind == K.VAR_DECL and \
                    b.referenced.semantic_parent is not None and b.referenced.semantic_parent.kind == K.FUNCTION_DECL and \
                    W.text(t, 200).find("->") < 0:
                return b.referenced, t.spelling
        if t.kind == K.ARRAY_SUBSCRIPT_EXPR:
            b = W.strip(list(t.get_children())[0])
            if b.kind == K.DECL_REF_EXPR and b.referenced is not None and b.referenced.kind == K.VAR_DECL and \
                    b.referenced.semantic_parent is not None and b.referenced.semantic_parent.kind == K.FUNCTION_DECL:
                return b.referenced, "*"
    if s.kind == K.DECL_REF_EXPR and s.referenced is not None and s.referenced.kind == K.VAR_DECL and \
            s.referenced.type.get_canonical().kind == TK.CONSTANTARRAY and \
            s.referenced.semantic_parent is not None and s.referenced.semantic_parent.kind == K.FUNCTION_DECL:
        return s.referenced, "*"
    return None


def pre_init(U, fn, var, loc, call_off):
    """criteria 一.2: initializer (incl. designated / {}), memset-like clear, or an assignment to the var / field before the call"""
    ch = [c for c in var.get_children() if c.kind not in (K.TYPE_REF, K.STRUCT_DECL)]
    if ch:
        return "声明时带初值"
    for n in W.walk(fn):
        if n.extent.start.offset >= call_off:
            continue
        if n.kind == K.CALL_EXPR and n.spelling in CLEAR:
            a = list(n.get_arguments())
            if a:
                t = W.text(W.strip(a[0]), 80).replace(" ", "")
                if t.lstrip("&").split(".")[0].split("[")[0] == var.spelling:
                    return f"调用前 {n.spelling}()"
        if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=":
            lhs = W.strip(list(n.get_children())[0])
            t = W.text(lhs, 80).replace(" ", "")
            if t == var.spelling or (loc != "*" and t == f"{var.spelling}.{loc}"):
                return "调用前赋值"
    return None


COND_FORMS = {"<": "lt0", "<=": "le0", ">": "gt0", ">=": "ge0", "==": "eq0", "!=": "ne0"}
FLIP = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "==": "==", "!=": "!="}


def cond_form(U, cond, is_ret):
    """the condition as a form over the return value; is_ret(node) tells the call / ret variable -> form or None (not about ret)"""
    c = W.strip(cond)
    neg = False
    while c.kind == K.UNARY_OPERATOR and W.text(c, 2).startswith("!"):
        neg = not neg
        c = W.strip(list(c.get_children())[0])
    if c.kind == K.CALL_EXPR and c.spelling in ("__builtin_expect",):
        c = W.strip(list(c.get_arguments())[0])
        while c.kind == K.UNARY_OPERATOR and W.text(c, 2).startswith("!"):
            neg = not neg
            c = W.strip(list(c.get_children())[0])
    if is_ret(c):
        return "not" if neg else "truth"
    if c.kind == K.BINARY_OPERATOR:
        op = W.op_of(c)
        if op in COND_FORMS:
            l, r = [W.strip(x) for x in c.get_children()]
            if is_ret(l) and r.kind == K.INTEGER_LITERAL and W.lit_value(r) == 0:
                f = COND_FORMS[op]
            elif is_ret(r) and l.kind == K.INTEGER_LITERAL and W.lit_value(l) == 0:
                f = COND_FORMS[FLIP[op]]
            elif is_ret(l) or is_ret(r):
                return "unknown"
            else:
                return None
            if neg:
                f = {"lt0": "ge0", "ge0": "lt0", "le0": "gt0", "gt0": "le0", "eq0": "ne0", "ne0": "eq0"}[f]
            return f
        if op in ("&&", "||"):
            fs = [cond_form(U, x, is_ret) for x in c.get_children()]
            fs = [x for x in fs if x is not None]
            return "unknown" if fs else None
    for x in W.walk(c):
        if is_ret(x):
            return "unknown"
    return None


def always_exits(st):
    last = st
    if st.kind == K.COMPOUND_STMT:
        cc = list(st.get_children())
        last = cc[-1] if cc else st
    return last.kind in EXIT


def reach_reqs(U, fn, call, use):
    """requirements on the call's return value for `use` to be reached -> (reqs, how)"""
    retvar = None
    p, q = U.up(call), call
    while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR, K.CSTYLE_CAST_EXPR):
        q, p = p, U.up(p)
    if p is not None and p.kind == K.VAR_DECL:
        retvar = p
    elif p is not None and p.kind == K.BINARY_OPERATOR and W.op_of(p) == "=":
        l = W.strip(list(p.get_children())[0])
        if l.kind == K.DECL_REF_EXPR:
            retvar = l.referenced

    def is_ret(n):
        n2 = W.strip(n)
        if n2 == call or n2.hash == call.hash:
            return True
        return retvar is not None and n2.kind == K.DECL_REF_EXPR and n2.referenced is not None and n2.referenced == retvar
    reqs, how = [], []
    a, b = call.extent.start.offset, use.extent.start.offset
    for n in W.walk(fn):
        if n.kind != K.IF_STMT:
            continue
        ch = list(n.get_children())
        if len(ch) < 2:
            continue
        cs, ce = n.extent.start.offset, n.extent.end.offset
        f = cond_form(U, ch[0], is_ret)
        if f is None:
            continue
        thn, els = ch[1], (ch[2] if len(ch) > 2 else None)
        if thn.extent.start.offset <= b <= thn.extent.end.offset and cs <= b:
            reqs.append((f, True))
            how.append(f"在 `if ({W.text(ch[0], 60)})` 的 then 分支里")
        elif els is not None and els.extent.start.offset <= b <= els.extent.end.offset:
            reqs.append((f, False))
            how.append(f"在 `if ({W.text(ch[0], 60)})` 的 else 分支里")
        elif ce < b and ch[0].extent.end.offset >= a and always_exits(thn):
            reqs.append((f, False))
            how.append(f"前面 `if ({W.text(ch[0], 60)})` 时退出")
    return reqs, how


def first_read(U, fn, var, loc, after):
    """first read of the storage after the call -> (node, read loc, consumer) or (None, why)"""
    U.index(fn)
    evs = []
    for n in W.walk(fn):
        if n.kind == K.DECL_REF_EXPR and n.referenced == var and n.extent.start.offset > after:
            evs.append(n)
    evs.sort(key=lambda x: x.extent.start.offset)
    for n in evs:
        p, q = U.up(n), n
        while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
            q, p = p, U.up(p)
        rloc = "*"
        node = q
        if p is not None and p.kind == K.MEMBER_REF_EXPR and W.text(p, 200).find("->") < 0:
            rloc = p.spelling
            node = p
            p2 = U.up(p)
            while p2 is not None and p2.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                node, p2 = p2, U.up(p2)
            p = p2
        if loc != "*" and rloc != loc and rloc != "*":
            continue                                           # a different field of the struct
        if p is not None and p.kind == K.UNARY_OPERATOR and W.text(p, 2).startswith("&"):
            return None, "地址又被传出（可能再次写入）", rloc
        if p is not None and p.kind == K.BINARY_OPERATOR and W.op_of(p) == "=" and list(p.get_children())[0] in (node, q):
            return None, "读之前被重新赋值", rloc
        cons = W.classify(U, node, 0)
        return node, cons[0] if cons else {"kind": "断点", "why": "无"}, rloc
    return None, "调用后没有读", "*"


# ------------------------------------------------------------------ verdict
def verdict(summ, k, loc, init, reqs):
    if summ is None:
        return "未知", "实现没有函数体或解析失败", []
    s = summ.get(k)
    if s is None:
        return "未知", "形参不是指针", []
    if init:
        return "满足", f"调用方已初始化（{init}）", []
    paths = s["paths"]
    unw = [(c, ln) for w, c, ln in paths if not covered(w, loc)]
    if not unw:
        return "满足", "所有返回路径都写了", []
    if s["flags"]:
        return "未知", f"有路径没写，且{'、'.join(s['flags'][:3])}", unw
    hit, unk = [], []
    for c, ln in unw:
        r = reaches(c, reqs)
        if r is True:
            hit.append((c, ln))
        elif r is None:
            unk.append((c, ln))
    if hit:
        return "候选", f"第 {hit[0][1]} 行返回（{hit[0][0]}）时没写，这条路径能到达依赖操作", unw
    if unk:
        return "未知", f"第 {unk[0][1]} 行返回（{unk[0][0]}）时没写，返回值的检查挡不挡得住无法判断", unw
    return "满足", "没写的路径都被返回值检查挡住", unw


# ------------------------------------------------------------------ per-unit work
BUILDS_OBJ = {}
G_SUMM = {}


def _init(names, gs):
    global G_SUMM
    for b in names:
        if b not in BUILDS_OBJ:
            BUILDS_OBJ[b] = W.Build(b)
    G_SUMM = gs


def caller_job(job):
    """pass B: caller side for one (build, unit) and its records"""
    b, unit, recs = job
    B = BUILDS_OBJ[b]
    try:
        U = B.unit(unit)
    except CI.TranslationUnitLoadError:
        return [{"rid": r["_id"], "state": "单元解析失败"} for r in recs]
    out = []
    for r in recs:
        fn = U.find_func(r["F"]["name"], r["F"]["file"])
        if fn is None:
            out.append({"rid": r["_id"], "state": "没有 F 的定义"})
            continue
        U.index(fn)
        call = None
        for n in W.walk(fn):
            if n.kind == K.CALL_EXPR and n.spelling == r["iface"] and n.extent.start.line == r["line"]:
                call = n
                if r.get("col") and n.extent.start.column == r["col"]:
                    break
        if call is None:
            out.append({"rid": r["_id"], "state": "没找到调用"})
            continue
        g = call.referenced.get_definition() if call.referenced is not None else None
        gin = g is not None and any(c.kind == K.COMPOUND_STMT for c in g.get_children())
        summ = summary(U, g) if gin else None
        for k, a in enumerate(call.get_arguments()):
            st = storage_of(U, a)
            if st is None:
                continue
            var, loc = st
            init = pre_init(U, fn, var, loc, call.extent.start.offset)
            node, cons, rloc = first_read(U, fn, var, loc, call.extent.end.offset)
            if node is None:
                out.append({"rid": r["_id"], "state": "无依赖操作", "why": cons, "arg": k, "var": var.spelling, "loc": loc})
                continue
            rl = loc if loc != "*" else rloc
            reqs, how = reach_reqs(U, fn, call, node)
            out.append({"rid": r["_id"], "state": "有依赖操作", "build": b, "unit": unit, "site": f'{r["F"]["file"]}:{r["line"]}',
                        "F": r["F"]["name"], "iface": r["iface"], "bind": r["bind"]["def"], "arg": k, "var": var.spelling, "loc": rl,
                        "init": init, "use": {"line": node.extent.start.line, "kind": cons.get("kind"), "text": cons.get("text") or cons.get("why")},
                        "reqs": reqs, "how": how, "summ_in_tu": summ is not None, "summary": summ})
    return out


def impl_job(job):
    """pass A: summaries of arch implementations defined in .c units"""
    b, unit, defs = job
    B = BUILDS_OBJ[b]
    try:
        U = B.unit(unit)
    except CI.TranslationUnitLoadError:
        return {}
    res = {}
    for d in defs:
        f, _, ln = d.partition(":")
        for g in U.funcs:
            if U.rel(g.location.file) == f and g.extent.start.line <= int(ln) <= g.extent.end.line:
                res[f"{b}|{d}"] = summary(U, g)
                break
    return res


# ------------------------------------------------------------------ G0 / G1
PRE = "extern int ext(int *p);\nstatic int cond;\n"
FIX = [
    ("所有路径都写 → 满足", "满足",
     "static int g(int *o)\n{\n\tif (cond)\n\t\t*o = 1;\n\telse\n\t\t*o = 2;\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tg(&v); /*@*/\n\treturn v > x;\n}\n"),
    ("错误路径不写，调用方 if (ret) return → 满足", "满足",
     "static int g(int *o)\n{\n\tif (cond)\n\t\treturn -22;\n\t*o = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tif (g(&v)) /*@*/\n\t\treturn 0;\n\treturn v > x;\n}\n"),
    ("错误路径不写，调用方不检查就比较 → 候选", "候选",
     "static int g(int *o)\n{\n\tif (cond)\n\t\treturn -22;\n\t*o = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tg(&v); /*@*/\n\treturn v > x;\n}\n"),
    ("返回 0 的路径不写，调用方 if (ret) return → 候选", "候选",
     "static int g(int *o)\n{\n\tif (cond)\n\t\treturn 0;\n\t*o = 1;\n\treturn 1;\n}\nint f(int x)\n{\n\tint v;\n\tint ret = g(&v); /*@*/\n\tif (ret)\n\t\treturn 0;\n\treturn v > x;\n}\n"),
    ("调用前 = {} → 满足", "满足",
     "struct s { int a; int b; };\nstatic int g(struct s *o)\n{\n\tif (cond)\n\t\treturn -22;\n\to->a = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tstruct s v = { };\n\tg(&v); /*@*/\n\treturn v.a > x;\n}\n"),
    ("调用前 memset → 满足", "满足",
     "extern void *memset(void *, int, unsigned long);\nstruct s { int a; int b; };\nstatic int g(struct s *o)\n{\n\tif (cond)\n\t\treturn -22;\n\to->a = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tstruct s v;\n\tmemset(&v, 0, sizeof(v));\n\tg(&v); /*@*/\n\treturn v.a > x;\n}\n"),
    ("switch 有 default 且各分支都写 → 满足", "满足",
     "static int g(int *o, int k)\n{\n\tswitch (k) {\n\tcase 1:\n\t\t*o = 1;\n\t\tbreak;\n\tdefault:\n\t\t*o = 2;\n\t\tbreak;\n\t}\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tg(&v, x); /*@*/\n\treturn v > x;\n}\n"),
    ("出参传给别的函数 → 未知", "未知",
     "static int g(int *o)\n{\n\tif (cond)\n\t\treturn ext(o);\n\t*o = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tg(&v); /*@*/\n\treturn v > x;\n}\n"),
    ("内联汇编里用到出参 → 未知", "未知",
     "static int g(int *o)\n{\n\tif (cond) {\n\t\t__asm__ volatile(\"\" : \"=m\"(*o));\n\t\treturn 0;\n\t}\n\t*o = 1;\n\treturn 0;\n}\nint f(int x)\n{\n\tint v;\n\tg(&v); /*@*/\n\treturn v > x;\n}\n"),
]


def selftest():
    global ERRNO
    ERRNO = {"EINVAL"}
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (name, want, body) in enumerate(FIX):
        src = PRE + body
        p = fd / f"fx{i:02d}.c"
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        U = W.Unit("arm", str(p), ["--target=armv7a-linux-gnueabihf", "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
        fn = U.find_func("f", p.name)
        U.index(fn)
        call = next(n for n in W.walk(fn) if n.kind == K.CALL_EXPR and n.spelling == "g" and n.extent.start.line == line)
        g = call.referenced.get_definition()
        summ = summary(U, g)
        a = list(call.get_arguments())[0]
        var, loc = storage_of(U, a)
        init = pre_init(U, fn, var, loc, call.extent.start.offset)
        node, cons, rloc = first_read(U, fn, var, loc, call.extent.end.offset)
        reqs, how = reach_reqs(U, fn, call, node) if node is not None else ([], [])
        v, why, _ = verdict(summ, 0, loc if loc != "*" else rloc, init, reqs)
        res.append({"case": name, "want": want, "got": v, "why": why, "reqs": reqs, "ok": v == want})
    r = {"cases": res, "passed": sum(x["ok"] for x in res), "pass": all(x["ok"] for x in res)}
    save("G0", r)
    save("G1", {"tasks_from_empty": len(jobs_of([])), "pass": len(jobs_of([])) == 0})
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["why"], x["reqs"])
    print("G0", r["passed"], "/", len(res))


# ------------------------------------------------------------------ G2 scan
def load_records():
    out = []
    i = 0
    for b in BUILDS:
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            i += 1
            if r["kind"] != "调用" or not r["F"].get("label", "").startswith("公共") or not r["bind"]["label"].startswith("架构"):
                continue
            if not any(str(s.get("type", "")).rstrip().endswith("*") and not str(s.get("type", "")).startswith("const")
                       for s in r["resources"] if s.get("role", "").startswith("入参")):
                continue
            gd, why = DK.g_def(r, b)
            if gd is None or not gd[0].startswith(ADIR[b]):
                continue
            out.append(dict(r, _id=f"{b}#{i}", _b=b, _gdef=f"{gd[0]}:{gd[1]}"))
    return out


def jobs_of(recs):
    by = defaultdict(list)
    for r in recs:
        by[(r["_b"], r["unit"])].append(r)
    return [(b, u, rs) for (b, u), rs in sorted(by.items())]


def scan():
    global ERRNO
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    save("G5", {"src_is_df": head == W.REV, "pass": head == W.REV})
    for f in ("include/uapi/asm-generic/errno-base.h", "include/uapi/asm-generic/errno.h"):
        ERRNO |= set(re.findall(r"#define\s+(E[A-Z0-9]+)\s+\d+", (SRC / f).read_text()))
    recs = load_records()
    byid = {r["_id"]: r for r in recs}
    ctx = mp.get_context("fork")
    rows = []
    jobs = jobs_of(recs)
    with ctx.Pool(6, initializer=_init, initargs=(list(BUILDS), {})) as pool:
        for i, res in enumerate(pool.imap_unordered(caller_job, jobs)):
            rows += res
            if i % 100 == 0:
                print("units", i, "/", len(jobs), flush=True)
    # pass A for implementations not in the caller's unit
    need = defaultdict(set)
    for x in rows:
        if x.get("state") == "有依赖操作" and not x["summ_in_tu"]:
            r = byid[x["rid"]]
            f = r["_gdef"].split(":")[0]
            if f.endswith(".c"):
                need[(r["_b"], f)].add(r["_gdef"])
    summ = {}
    with ctx.Pool(6, initializer=_init, initargs=(list(BUILDS), {})) as pool:
        for d in pool.imap_unordered(impl_job, [(b, u, sorted(ds)) for (b, u), ds in sorted(need.items())]):
            summ.update(d)
    tasks = []
    for x in rows:
        if x.get("state") != "有依赖操作":
            continue
        r = byid[x["rid"]]
        s = x["summary"] if x["summ_in_tu"] else summ.get(f'{r["_b"]}|{r["_gdef"]}')
        s = {int(k): v for k, v in s.items()} if s else s
        v, why, unw = verdict(s, x["arg"], x["loc"], x["init"], x["reqs"])
        tasks.append({k: x[k] for k in ("build", "unit", "site", "F", "iface", "bind", "arg", "var", "loc", "init", "use", "reqs", "how")}
                     | {"impl": r["_gdef"], "verdict": v, "why": why, "unwritten": unw,
                        "paths": (s or {}).get(x["arg"], {}).get("paths") if s else None,
                        "flags": (s or {}).get(x["arg"], {}).get("flags") if s else None})
    # cross-architecture comparison per site + argument
    by = defaultdict(list)
    for t in tasks:
        by[(t["site"], t["iface"], t["arg"], t["var"], t["loc"])].append(t)
    clusters = []
    for k, ts in sorted(by.items()):
        vs = {t["build"]: t["verdict"] for t in ts}
        impls = {t["build"]: t["impl"] for t in ts}
        cand = [b for b, v in vs.items() if v == "候选"]
        ok = [b for b, v in vs.items() if v == "满足"]
        kind = "跨架构候选" if cand and ok and len(set(impls[b] for b in cand) | set(impls[b] for b in ok)) > 1 else \
               ("诊断（各构建都是候选或只有一个构建）" if cand else "无候选")
        clusters.append({"site": k[0], "iface": k[1], "arg": k[2], "var": k[3], "loc": k[4], "verdicts": vs, "impls": impls, "kind": kind})
    cross = [c for c in clusters if c["kind"] == "跨架构候选"]
    # review set: one per interface first, seeded
    rng = random.Random(SEED)
    rng.shuffle(cross)
    pick, seen = [], set()
    for c in cross + cross:
        if len(pick) >= 12:
            break
        if c in pick:
            continue
        if c["iface"] in seen and any(x["iface"] not in seen for x in cross if x not in pick):
            continue
        pick.append(c)
        seen.add(c["iface"])
    states = Counter(x.get("state") for x in rows)
    g2 = {"records": len(recs), "units": len(jobs), "rows": len(rows), "states": dict(states), "tasks": len(tasks),
          "ifaces": len({t["iface"] for t in tasks}), "summ_in_tu": sum(1 for x in rows if x.get("summ_in_tu")),
          "impl_c_units": len(need), "impl_summaries": len(summ),
          "verdicts": dict(Counter(t["verdict"] for t in tasks)),
          "verdicts_by_build": {b: dict(Counter(t["verdict"] for t in tasks if t["build"] == b)) for b in BUILDS},
          "why_unknown": dict(Counter(t["why"].split("，")[0][:24] for t in tasks if t["verdict"] == "未知").most_common(8)),
          "why_ok": dict(Counter(t["why"].split("（")[0] for t in tasks if t["verdict"] == "满足")),
          "clusters": len(clusters), "cluster_kinds": dict(Counter(c["kind"] for c in clusters)), "picked": len(pick)}
    OUT.mkdir(exist_ok=True)
    with gzip.open(OUT / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(tasks, fh, ensure_ascii=False, default=str)
    json.dump(clusters, open(OUT / "clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rs = [dict(c, tasks=[t for t in by[(c["site"], c["iface"], c["arg"], c["var"], c["loc"])]]) for c in pick]
    json.dump(rs, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    g2["review_set_sha256"] = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f'{g2["review_set_sha256"]}  out/review_set.json' + chr(10))
    save("G2", g2)
    print("G2", json.dumps(g2, ensure_ascii=False))
    for c in pick:
        print("   ", c["site"], c["iface"], c["var"], c["loc"], c["verdicts"])
    diag = [c for c in clusters if c["kind"].startswith("诊断")]
    print("diag", len(diag))
    for c in diag[:15]:
        print("    D", c["site"], c["iface"], c["var"], c["loc"], c["verdicts"])


# ------------------------------------------------------------------ G3 spot
def spot():
    tasks = json.load(gzip.open(OUT / "tasks.json.gz", "rt", encoding="utf-8"))
    rng = random.Random(SEED)
    L = ["# G3 抽查（种子 20261128，满足 / 候选 / 未知 各 5 条）", ""]
    for v in ("满足", "候选", "未知"):
        xs = [t for t in tasks if t["verdict"] == v]
        rng.shuffle(xs)
        for t in xs[:5]:
            L += [f"## {v}：`{t['site']}` {t['F']} 调用 `{t['iface']}`（{t['build']}，实现 `{t['impl']}`）",
                  f"- 出参：实参 {t['arg']} → `{t['var']}`，位置 `{t['loc']}`；调用前初始化：{t['init']}",
                  f"- 依赖操作：第 {t['use']['line']} 行 {t['use']['kind']} {t['use']['text']}",
                  f"- 返回值检查：{t['how'] or '无'}；要求 {t['reqs']}",
                  f"- 实现的返回路径（已写位置, 返回类别, 行）：{t['paths']}；标记：{t['flags']}",
                  f"- 判定：{t['verdict']}（{t['why']}）", "- 核对：", ""]
    (OUT / "spot.md").write_text("\n".join(L), encoding="utf-8")
    print("spot written")


# ------------------------------------------------------------------ review packet
def excerpt(path, line, before=20, after=12):
    try:
        L = (SRC / path).read_text(errors="replace").split("\n")
    except OSError:
        return ""
    a, z = max(1, line - before), min(len(L), line + after)
    return "\n".join(f"{i:5d}  {L[i - 1]}" for i in range(a, z + 1))


def packet():
    rs = json.load(open(OUT / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    P = ["# 架构实现写回出参 ↔ 公共调用方使用 盲审", "",
         "背景：Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。",
         "分析器在 5 个构建（riscv、arm64、x86_64、arm LPAE、powerpc64）上，看公共代码把自己的局部变量地址传给架构实现之后，"
         "架构实现在每条返回路径上有没有写这个变量，以及公共代码在使用这个变量之前，对返回值的检查能不能挡住“没写”的路径。",
         "下面每一条：至少一个构建上判为“没写的路径能到达使用处”，另一个构建上的实现判为没问题。",
         "请对每一条独立判断：**在合法输入、真实运行的内核上，公共代码有没有可能读到架构实现没写过（未初始化）的值**。",
         "只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        f, ln = c["site"].rsplit(":", 1)
        t0 = c["tasks"][0]
        P += [f"## {i}. `{c['site']}`（{t0['F']}）调用 `{c['iface']}`，出参是第 {c['arg']} 个实参 `{c['var']}`（位置 `{c['loc']}`）", "",
              f"- 各构建判定：{c['verdicts']}"]
        for t in c["tasks"]:
            P.append(f"- {t['build']}：实现 `{t['impl']}`；{t['verdict']}（{t['why']}）；调用前初始化：{t['init']}；"
                     f"返回值检查：{'；'.join(t['how']) or '无'}；使用处：第 {t['use']['line']} 行 {t['use']['kind']}")
        P += ["", "公共调用方：", "```c", excerpt(f, int(ln)), "```"]
        shown = set()
        for t in c["tasks"]:
            p, _, l2 = t["impl"].rpartition(":")
            if (p, l2) in shown or not l2.isdigit():
                continue
            shown.add((p, l2))
            P += ["", f"{t['build']} 上选中的实现 `{t['impl']}`：", "```c", excerpt(p, int(l2), 2, 40), "```"]
        P.append("")
    (HERE / "review" / "codex_prompt.md").write_text("\n".join(P), encoding="utf-8")
    print("packet", len(rs), "items", len("\n".join(P)), "chars")


if __name__ == "__main__":
    {"selftest": selftest, "scan": scan, "spot": spot, "packet": packet}[sys.argv[1]]()
