"""widthchain_20261128 (plan12 round 2): for the official table's resource-format rows, rebuild each WT truncation in the
narrow build (arm) and a wide build with libclang: the conversion, the bits the value needs, reachability, the first
meaningful consumer (one direct call deep), and whether the wide build narrows at all. WSL.

    python3 widthchain.py fixtures   C0
    python3 widthchain.py run        C1, C2, C3 -> out/chains.json, out/chains.md
"""
import ctypes
import gzip
import json
import os
import pickle
import re
import subprocess
import sys
import zlib
from pathlib import Path

import clang.cindex as CI

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "xres_20261124"))
import xres as X  # noqa: E402   (cmd_args only)

K = CI.CursorKind
TK = CI.TypeKind
REC = Path("/root/work/task4")
SRC = Path("/root/repos/linux")
REV = "df2908090cda368b01ff43709f51890076c56157"
NARROW = "arm"
WIDES = ("x86_64", "arm64", "riscv", "powerpc")
ABS = {"local_clock", "sched_clock", "running_clock", "ktime_get_ns", "ktime_get_mono_fast_ns", "ktime_get_boot_fast_ns",
       "ktime_get_real_ns"}
TIME_MACROS = {"time_after", "time_before", "time_after_eq", "time_before_eq", "time_in_range"}
PNAME = re.compile(r"pfn|addr|phys|size|len|offset|index|idx")
CMP = {"<", ">", "<=", ">=", "==", "!="}
ARITH = {"+", "-", "*", "/", "%", "<<", ">>", "&", "|", "^"}
SIGNED = {TK.SCHAR, TK.CHAR_S, TK.SHORT, TK.INT, TK.LONG, TK.LONGLONG, TK.INT128}
UNSIGNED = {TK.UCHAR, TK.CHAR_U, TK.USHORT, TK.UINT, TK.ULONG, TK.ULONGLONG, TK.UINT128, TK.BOOL}
SEMANTIC = {"比较", "真值判断", "累加", "下标", "传出"}
YEAR_BITS = 55

_lib = CI.conf.lib
_bok = _lib.clang_getCursorBinaryOperatorKind
_bok.argtypes, _bok.restype = [CI.Cursor], ctypes.c_int
_bsp = _lib.clang_getBinaryOperatorKindSpelling
_bsp.argtypes, _bsp.restype = [ctypes.c_int], CI._CXString


def op_of(c):
    return CI._CXString.from_result(_bsp(_bok(c)))


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ translation unit context
class Unit:
    def __init__(self, build, path, args, cwd, root, unsaved=None):
        self.build, self.root = build, root
        if cwd:
            os.chdir(cwd)
        self.tu = CI.Index.create().parse(path, args=args, unsaved_files=unsaved,
                                          options=CI.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
        self.unit = self.rel(path)
        self.parent = {}
        self.funcs = []
        self.macros = []
        for c in self.tu.cursor.get_children():
            if c.kind == K.FUNCTION_DECL and c.is_definition():
                self.funcs.append(c)
            elif c.kind == K.MACRO_INSTANTIATION and c.spelling in TIME_MACROS and c.location.file is not None:
                self.macros.append((c.location.file.name, c.extent.start.offset, c.extent.end.offset))
        self._indexed = set()

    def rel(self, f):
        f = str(f.name if hasattr(f, "name") else f)
        return f[len(self.root):] if self.root and f.startswith(self.root) else f

    def index(self, fn):
        k = fn.hash
        if k in self._indexed:
            return
        self._indexed.add(k)
        stack = [fn]
        while stack:
            n = stack.pop()
            for ch in n.get_children():
                self.parent[ch.hash] = (n, fn)
                stack.append(ch)

    def up(self, c):
        return self.parent.get(c.hash, (None, None))[0]

    def func_of(self, c):
        return self.parent.get(c.hash, (None, None))[1]

    def loc(self, c):
        s = c.extent.start
        return {"build": self.build, "unit": self.unit, "file": self.rel(s.file) if s.file else "?", "line": s.line}

    def find_func(self, name, file=None):
        for f in self.funcs:
            if f.spelling == name and (file is None or self.rel(f.location.file) == file):
                return f
        return None

    def in_time_macro(self, c):
        s = c.extent.start
        if s.file is None:
            return False
        return any(f == s.file.name and a <= s.offset <= b for f, a, b in self.macros)


def text(c, n=80):
    return " ".join(t.spelling for t in c.get_tokens())[:n]


def strip(c):
    while c is not None and c.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
        ch = list(c.get_children())
        if len(ch) != 1:
            break
        c = ch[0]
    return c


def tinfo(t):
    t = t.get_canonical()
    if t.kind == TK.ENUM:
        return 32, False
    if t.kind not in SIGNED | UNSIGNED:
        return None, None
    return t.get_size() * 8, t.kind in SIGNED


def lit_value(c):
    try:
        tok = [t.spelling for t in c.get_tokens()]
        return int(re.sub(r"[uUlL]+$", "", tok[0]), 0) if tok else None
    except (ValueError, IndexError):
        return None


def walk(c):
    stack = [c]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(list(n.get_children())))


# ------------------------------------------------------------------ bits and clocks (criteria 三.2 + amendment 1)
def bits_of(U, e, fn, depth=0):
    """-> (bits, type_only, clock) clock: None | ('abs', k) | 'dur'"""
    e = strip(e)
    w, _ = tinfo(e.type)
    w = w or 64
    if e.kind == K.INTEGER_LITERAL:
        v = lit_value(e)
        return (max(v.bit_length(), 1), False, None) if v is not None else (w, True, None)
    if e.kind == K.CALL_EXPR:
        return w, True, (("abs", 0) if e.spelling in ABS else None)
    if e.kind == K.BINARY_OPERATOR:
        ch = list(e.get_children())
        op = op_of(e)
        if op == ">>" and strip(ch[1]).kind == K.INTEGER_LITERAL:
            k = lit_value(strip(ch[1])) or 0
            b, t, c = bits_of(U, ch[0], fn, depth)
            return max(b - k, 1), t, (("abs", c[1] + k) if isinstance(c, tuple) else None)
        if op == "&" and strip(ch[1]).kind == K.INTEGER_LITERAL:
            m = lit_value(strip(ch[1]))
            if m is not None:
                return max(m.bit_length(), 1), False, None
        if op in ("+", "-"):
            _, _, cl = bits_of(U, ch[0], fn, depth)
            _, _, cr = bits_of(U, ch[1], fn, depth)
            if op == "-" and isinstance(cl, tuple) and isinstance(cr, tuple):
                return w, True, "dur"
            if isinstance(cl, tuple) and cr is None:
                return w, True, cl
            if op == "+" and isinstance(cr, tuple) and cl is None:
                return w, True, cr
        return w, True, None
    if e.kind == K.DECL_REF_EXPR and e.referenced is not None and e.referenced.kind == K.VAR_DECL and depth < 3 \
            and e.referenced.semantic_parent is not None and e.referenced.semantic_parent.kind == K.FUNCTION_DECL:
        vals = assignments(U, e.referenced, fn)
        if vals is None or not vals:
            return w, True, None
        rs = [bits_of(U, v, fn, depth + 1) for v in vals]
        cls = {json.dumps(r[2]) for r in rs}
        return max(r[0] for r in rs), any(r[1] for r in rs), (rs[0][2] if len(cls) == 1 else None)
    return w, True, None


def assignments(U, var, fn):
    """all values given to local var in fn (initializer + plain '='), None if anything else writes it or takes its address"""
    U.index(fn)
    vals = []
    for n in walk(fn):
        if n.kind == K.VAR_DECL and n == var:
            ch = [c for c in n.get_children() if c.kind not in (K.TYPE_REF,)]
            if ch:
                vals.append(ch[-1])
        elif n.kind == K.DECL_REF_EXPR and n.referenced == var:
            p = U.up(n)
            while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                p = U.up(p)
            if p is None:
                continue
            if p.kind == K.BINARY_OPERATOR and op_of(p) == "=" and strip(list(p.get_children())[0]) == n:
                vals.append(list(p.get_children())[1])
            elif p.kind == K.COMPOUND_ASSIGNMENT_OPERATOR and strip(list(p.get_children())[0]) == n:
                return None
            elif p.kind == K.UNARY_OPERATOR and text(p, 3).startswith("&"):
                return None
    return vals


def reach(bits, tonly, clock, dbits, dsigned):
    cap = dbits - (1 if dsigned else 0)
    if bits <= cap:
        return {"verdict": "反证：放得下", "why": f"值最多 {bits} 位，目标能放 {cap} 位" + ("（类型上界）" if tonly else "")}
    if isinstance(clock, tuple):
        e = cap + clock[1]
        if e <= YEAR_BITS:
            return {"verdict": "可达", "why": f"绝对纳秒时钟{'右移 ' + str(clock[1]) + ' 位' if clock[1] else ''}，开机约 {human(2 ** e)} 后超过 {cap} 位"}
        return {"verdict": "反证：一年内放得下", "why": f"绝对纳秒时钟右移 {clock[1]} 位，要开机约 {human(2 ** e)} 才超过 {cap} 位"}
    if clock == "dur":
        return {"verdict": "可达性待证", "why": f"时长：超过 {human(2 ** cap)} 才丢位"}
    return {"verdict": "可达性待证", "why": f"只有类型上界（{bits} 位 > {cap} 位）"}


def human(ns):
    s = ns / 1e9
    if s < 120:
        return f"{s:.1f} 秒"
    if s < 86400 * 2:
        return f"{s / 3600:.1f} 小时"
    if s < 86400 * 365 * 2:
        return f"{s / 86400:.0f} 天"
    return f"{s / 86400 / 365:.0f} 年"


# ------------------------------------------------------------------ the conversion (criteria 三.1)
def find_conversion(U, fn, line, sig):
    """-> dict(src, dst_type, target, target_kind, at) or None"""
    U.index(fn)
    parts = sig.split("|")
    what = parts[1] if len(parts) > 1 else ""
    kind, _, name = what.partition(":")
    for n in walk(fn):
        s = n.extent.start
        if s.line != line:
            continue
        if kind == "assign":
            want = name.replace(" ", "")
            if n.kind == K.BINARY_OPERATOR and op_of(n) == "=":
                lhs, rhs = list(n.get_children())
                if text(lhs, 200).replace(" ", "") == want:
                    lt = strip(lhs)
                    tk = "field" if lt.kind == K.MEMBER_REF_EXPR else ("var" if lt.kind == K.DECL_REF_EXPR else "other")
                    return {"src": rhs, "dst_type": lhs.type, "target": lt.referenced, "target_kind": tk, "at": n}
            if n.kind == K.VAR_DECL and n.spelling == want:
                ch = [c for c in n.get_children() if c.kind != K.TYPE_REF]
                if ch:
                    return {"src": ch[-1], "dst_type": n.type, "target": n, "target_kind": "var", "at": n}
        elif kind == "arg" and n.kind == K.CALL_EXPR:
            g, _, k = name.partition("#")
            if n.spelling != g:
                continue
            args = list(n.get_arguments())
            k = int(k)
            callee = n.referenced
            if callee is None or k >= len(args):
                continue
            d = callee.get_definition() or callee
            params = list(d.get_arguments())
            if k >= len(params):
                continue
            return {"src": args[k], "dst_type": params[k].type, "target": params[k], "target_kind": "param", "callee": d, "at": n}
        elif kind == "return" and n.kind == K.RETURN_STMT:
            ch = list(n.get_children())
            if ch:
                return {"src": ch[0], "dst_type": fn.result_type, "target": fn, "target_kind": "return", "at": n}
    return None


# ------------------------------------------------------------------ consumers (criteria 三.3)
def classify(U, use, depth):
    """-> list of consumer dicts (one, or several when followed into a callee)"""
    node = use
    while True:
        p = U.up(node)
        if p is None:
            return [dict(kind="断点", why="没有父节点", **U.loc(use))]
        if p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR, K.CSTYLE_CAST_EXPR):
            node = p
            continue
        if p.kind == K.UNARY_OPERATOR:
            node = p
            continue
        if p.kind == K.BINARY_OPERATOR:
            op = op_of(p)
            if op in CMP:
                if U.in_time_macro(p):
                    return [dict(kind="反证：合法回绕比较", text=text(p), **U.loc(p))]
                return [dict(kind="比较", text=text(p), **U.loc(p))]
            if op in ("&&", "||"):
                return [dict(kind="真值判断", text=text(p), **U.loc(p))]
            if op == "=":
                lhs = strip(list(p.get_children())[0])
                if lhs == strip(node) or lhs == node:
                    return [dict(kind="写入自身", **U.loc(p))]
                return [dict(kind="断点", why=f"写入 {text(lhs, 40)}，未继续追", **U.loc(p))]
            if op in ARITH:
                node = p
                continue
            return [dict(kind="断点", why=f"运算 {op}", **U.loc(p))]
        if p.kind == K.COMPOUND_ASSIGNMENT_OPERATOR:
            lhs = list(p.get_children())[0]
            if node == lhs:
                return [dict(kind="累加", why="累加到自身", text=text(p), **U.loc(p))]
            return [dict(kind="累加", text=text(p), **U.loc(p))]
        if p.kind in (K.IF_STMT, K.WHILE_STMT, K.DO_STMT, K.FOR_STMT, K.CONDITIONAL_OPERATOR):
            ch = list(p.get_children())
            idx = {K.IF_STMT: 0, K.WHILE_STMT: 0, K.DO_STMT: 1, K.CONDITIONAL_OPERATOR: 0}.get(p.kind)
            if idx is not None and idx < len(ch) and ch[idx] == node:
                return [dict(kind="真值判断", text=text(p, 60), **U.loc(p))]
            if p.kind == K.CONDITIONAL_OPERATOR:
                node = p
                continue
            return [dict(kind="断点", why=f"语句 {p.kind.name}", **U.loc(p))]
        if p.kind == K.CALL_EXPR:
            if p.spelling == "__builtin_expect":
                return [dict(kind="真值判断", text=text(p, 60), **U.loc(p))]
            args = list(p.get_arguments())
            i = next((j for j, a in enumerate(args) if a == node), None)
            if i is None:
                return [dict(kind="断点", why="作为被调函数表达式", **U.loc(p))]
            callee = p.referenced
            d = callee.get_definition() if callee is not None else None
            if d is not None and depth == 0 and d.semantic_parent is not None:
                params = list(d.get_arguments())
                if i < len(params):
                    sub = param_consumers(U, d, params[i], depth + 1)
                    via = f"传给 {p.spelling}() 的形参 {params[i].spelling}"
                    return [dict(c, via=via) for c in sub] or [dict(kind="断点", why=f"{via}，形参未被使用", **U.loc(p))]
            pn = ""
            decl = callee.get_definition() or callee if callee is not None else None
            if decl is not None:
                ps = list(decl.get_arguments())
                pn = ps[i].spelling if i < len(ps) else ""
            if PNAME.search(pn or ""):
                return [dict(kind="传出", text=f"作为 {pn} 传给 {p.spelling}()", **U.loc(p))]
            return [dict(kind="断点", why=f"传给 {p.spelling}()（{'超出深度' if depth else '单元外'}）的第 {i} 个实参", **U.loc(p))]
        if p.kind == K.ARRAY_SUBSCRIPT_EXPR:
            ch = list(p.get_children())
            if len(ch) > 1 and ch[1] == node:
                return [dict(kind="下标", text=text(p), **U.loc(p))]
            node = p
            continue
        if p.kind == K.RETURN_STMT:
            return [dict(kind="断点", why="返回给调用方", **U.loc(p))]
        if p.kind == K.VAR_DECL:
            return [dict(kind="断点", why=f"写入 {p.spelling}，未继续追", **U.loc(p))]
        return [dict(kind="断点", why=f"上下文 {p.kind.name}", **U.loc(p))]


def var_consumers(U, fn, var, after, depth, limit=3):
    U.index(fn)
    events = []
    for n in walk(fn):
        if n.kind == K.DECL_REF_EXPR and n.referenced == var and n.extent.start.offset > after:
            p = U.up(n)
            q = n
            while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                q, p = p, U.up(p)
            write = p is not None and p.kind == K.BINARY_OPERATOR and op_of(p) == "=" and list(p.get_children())[0] == q
            events.append((n.extent.start.offset, "write" if write else "use", n))
    events.sort(key=lambda x: x[0])
    out = []
    for _, ev, n in events:
        if ev == "write":
            if not out:
                return [dict(kind="反证：重新赋值", why="第一次使用之前被重新赋值", **U.loc(n))]
            break
        out += classify(U, n, depth)
        if len(out) >= limit:
            break
    return out[:limit]


def param_consumers(U, d, param, depth):
    body = [c for c in d.get_children() if c.kind == K.COMPOUND_STMT]
    if not body:
        return []
    return var_consumers(U, d, param, body[0].extent.start.offset, depth)


def field_consumers(U, field, limit=3):
    out = []
    for fn in U.funcs:
        hit = False
        for n in walk(fn):
            if n.kind == K.MEMBER_REF_EXPR and n.referenced == field:
                hit = True
                break
        if not hit:
            continue
        U.index(fn)
        for n in walk(fn):
            if n.kind != K.MEMBER_REF_EXPR or n.referenced != field:
                continue
            p, q = U.up(n), n
            while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
                q, p = p, U.up(p)
            if p is not None and p.kind == K.BINARY_OPERATOR and op_of(p) == "=" and list(p.get_children())[0] == q:
                continue
            out += [dict(c, via=f"读字段 {field.spelling}（{fn.spelling}）") for c in classify(U, n, 0)]
            if len(out) >= limit:
                return out[:limit]
    return out


def return_consumers(U, func, limit=3):
    out = []
    for fn in U.funcs:
        U.index(fn)
        for n in walk(fn):
            if n.kind == K.CALL_EXPR and n.referenced is not None and n.referenced.spelling == func.spelling:
                cs = classify(U, n, 0)
                p = U.up(n)
                while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR, K.CSTYLE_CAST_EXPR):
                    p = U.up(p)
                if p is not None and p.kind == K.VAR_DECL:
                    cs = var_consumers(U, fn, p, n.extent.end.offset, 0)
                elif p is not None and p.kind == K.BINARY_OPERATOR and op_of(p) == "=":
                    lhs = strip(list(p.get_children())[0])
                    if lhs.kind == K.DECL_REF_EXPR and lhs.referenced is not None:
                        cs = var_consumers(U, fn, lhs.referenced, p.extent.end.offset, 0)
                out += [dict(c, via=f"{fn.spelling}() 调用它") for c in cs]
                if len(out) >= limit:
                    return out[:limit]
    return out


def upper_bound_check(U, fn, src, before):
    s = strip(src)
    if s.kind != K.DECL_REF_EXPR or s.referenced is None:
        return None
    for n in walk(fn):
        if n.kind != K.IF_STMT or n.extent.start.offset >= before:
            continue
        ch = list(n.get_children())
        if len(ch) < 2:
            continue
        cond, then = ch[0], ch[1]
        okc = False
        for b in walk(cond):
            if b.kind == K.BINARY_OPERATOR and op_of(b) in (">", ">="):
                l, r = [strip(x) for x in b.get_children()]
                if l.kind == K.DECL_REF_EXPR and l.referenced == s.referenced and r.kind == K.INTEGER_LITERAL:
                    okc = True
        if not okc:
            continue
        last = then
        if then.kind == K.COMPOUND_STMT:
            cc = list(then.get_children())
            last = cc[-1] if cc else then
        if last.kind in (K.RETURN_STMT, K.GOTO_STMT, K.BREAK_STMT):
            return dict(kind="反证：已有上界检查", text=text(cond, 60), **U.loc(n))
    return None


# ------------------------------------------------------------------ one side
def side(U, func, file, line, sig):
    fn = U.find_func(func, file)
    if fn is None:
        return {"located": False, "why": f"单元 {U.unit} 里没有 {func} 的定义"}
    cv = find_conversion(U, fn, line, sig)
    if cv is None:
        return {"located": False, "why": f"{file}:{line} 上找不到 {sig.split('|')[1]}"}
    src = strip(cv["src"])
    sb, ss = tinfo(src.type)
    db, ds = tinfo(cv["dst_type"])
    res = {"located": True, "build": U.build, "unit": U.unit, "func_line": fn.extent.start.line,
           "src_type": src.type.spelling, "src_bits": sb, "dst_type": cv["dst_type"].spelling, "dst_bits": db, "dst_signed": ds,
           "src_text": text(src), "target_kind": cv["target_kind"]}
    if sb is None or db is None:
        res["narrow"] = False
        res["why"] = "不是整数类型"
        return res
    res["narrow"] = db < sb
    b, t, c = bits_of(U, src, fn)
    res["bits"] = {"bits": b, "type_only": t, "clock": c}
    res["reach"] = reach(b, t, c, db, ds)
    res["upper_bound"] = upper_bound_check(U, fn, src, cv["at"].extent.start.offset)
    tk = cv["target_kind"]
    if tk == "var":
        cons = var_consumers(U, fn, cv["target"], cv["at"].extent.end.offset, 0)
    elif tk == "field":
        cons = field_consumers(U, cv["target"])
    elif tk == "param":
        d = cv["callee"]
        if any(c.kind == K.COMPOUND_STMT for c in d.get_children()):
            cons = [dict(c, via=f"传给 {d.spelling}() 的形参 {cv['target'].spelling}") for c in
                    param_consumers(U, d, cv["target"], 1)]
        elif PNAME.search(cv["target"].spelling or ""):
            cons = [dict(kind="传出", text=f"作为 {cv['target'].spelling} 传给 {d.spelling}()", **U.loc(cv["at"]))]
        else:
            cons = [dict(kind="断点", why=f"传给单元外的函数 {d.spelling}()", **U.loc(cv["at"]))]
    elif tk == "return":
        cons = return_consumers(U, fn) or [dict(kind="断点", why="这个单元里没有调用方", **U.loc(cv["at"]))]
    else:
        cons = [dict(kind="断点", why="目标不是变量、字段、形参或返回值", **U.loc(cv["at"]))]
    res["consumers"] = cons
    return res


def verdict(N, W):
    if not N or not N.get("located"):
        return "断点", (N or {}).get("why", "窄构建未定位")
    if not N.get("narrow"):
        return "无窄化", f"{N['src_type']}（{N['src_bits']} 位）→ {N['dst_type']}（{N['dst_bits']} 位）"
    cons = N.get("consumers") or []
    first = cons[0] if cons else None
    anti = None
    if first and first["kind"] == "反证：重新赋值":
        anti = first["kind"]
    elif N.get("upper_bound"):
        anti = N["upper_bound"]["kind"]
    elif N["reach"]["verdict"].startswith("反证"):
        anti = N["reach"]["verdict"]
    elif first and first["kind"].startswith("反证"):
        anti = first["kind"]
    if anti:
        if not W or not W.get("located"):
            return "断点", f"{anti}，但宽构建未定位：{(W or {}).get('why', '')}"
        return "完整：反证", anti
    sem = [c for c in cons if c["kind"] in SEMANTIC]
    if not sem:
        return "断点", "没有有意义的消费点：" + "；".join(c.get("why", c["kind"]) for c in cons[:2])
    if not W or not W.get("located"):
        return "断点", f"宽构建未定位：{(W or {}).get('why', '')}"
    if W.get("narrow"):
        return "断点", "宽构建也窄化"
    return "完整：候选", f"{N['reach']['verdict']}；首个有意义的消费点：{sem[0]['kind']}"


OBSERVE = {"比较": "这个比较的结果在两种构建上不同（宽构建用完整值、窄构建用截断值）",
           "真值判断": "截断后为 0 时条件翻转",
           "累加": "累加出的统计值在窄构建上少计",
           "下标": "下标指向不同的元素",
           "传出": "传给被调函数的页帧号、地址或长度不同"}


# ------------------------------------------------------------------ C0 fixtures
PRE = ("typedef unsigned long long u64;\nextern u64 local_clock(void);\nextern u64 sched_clock(void);\n"
       "#define time_after(a,b) ((long)((b) - (a)) < 0)\n")
FIX = [
    ("符号与时钟", "候选", "long f(long r)\n{\n\tlong t;\n\tt = local_clock() + r; /*@*/\n\tif (local_clock() >= t)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:t|x"),
    ("符号与时钟", "无窄化", "long f(long r)\n{\n\tu64 t;\n\tt = local_clock() + r; /*@*/\n\tif (local_clock() >= t)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:t|x"),
    ("传参", "候选", "static void add(u64 *p, unsigned long v)\n{\n\t*p += v;\n}\nvoid f(u64 *s)\n{\n\tu64 st = sched_clock();\n\tu64 d;\n\td = sched_clock() - st;\n\tadd(s, d); /*@*/\n}\n", "f", "A|arg:add#1|d"),
    ("传参", "无窄化", "static void add(u64 *p, u64 v)\n{\n\t*p += v;\n}\nvoid f(u64 *s)\n{\n\tu64 st = sched_clock();\n\tu64 d;\n\td = sched_clock() - st;\n\tadd(s, d); /*@*/\n}\n", "f", "A|arg:add#1|d"),
    ("字段写回", "候选", "struct s { unsigned long f; };\nvoid w(struct s *x)\n{\n\tx->f = local_clock(); /*@*/\n}\nint r(struct s *y, unsigned long lim)\n{\n\treturn y->f > lim;\n}\n", "w", "A|assign:x->f|x"),
    ("字段写回", "无窄化", "struct s { u64 f; };\nvoid w(struct s *x)\n{\n\tx->f = local_clock(); /*@*/\n}\nint r(struct s *y, u64 lim)\n{\n\treturn y->f > lim;\n}\n", "w", "A|assign:x->f|x"),
    ("重新赋值", "反证：重新赋值", "int f(unsigned long x)\n{\n\tunsigned long v;\n\tv = local_clock(); /*@*/\n\tv = 5;\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:v|x"),
    ("重新赋值", "候选", "int f(unsigned long x)\n{\n\tunsigned long v;\n\tv = local_clock(); /*@*/\n\tif (v > x)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:v|x"),
    ("上界检查", "反证：已有上界检查", "int f(u64 big, unsigned long x)\n{\n\tunsigned long v;\n\tif (big > 0xffffffffULL)\n\t\treturn 0;\n\tv = big; /*@*/\n\tif (v < x)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:v|x"),
    ("上界检查", "候选", "int f(u64 big, unsigned long x)\n{\n\tunsigned long v;\n\tv = big; /*@*/\n\tif (v < x)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:v|x"),
    ("合法回绕", "反证：合法回绕比较", "int f(unsigned long x)\n{\n\tunsigned long j;\n\tj = local_clock(); /*@*/\n\tif (time_after(j, x))\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:j|x"),
    ("合法回绕", "候选", "int f(unsigned long x)\n{\n\tunsigned long j;\n\tj = local_clock(); /*@*/\n\tif (j > x)\n\t\treturn 1;\n\treturn 0;\n}\n", "f", "A|assign:j|x"),
]


def fixtures():
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (pair, want, body, func, sig) in enumerate(FIX):
        src = PRE + body
        p = fd / f"fx{i:02d}.c"
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        sides = {}
        for b, tgt in (("arm", "armv7a-linux-gnueabihf"), ("x86_64", "x86_64-linux-gnu")):
            U = Unit(b, str(p), ["--target=" + tgt, "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
            sides[b] = side(U, func, p.name, line, sig)
        v, why = verdict(sides["arm"], sides["x86_64"])
        got = v if v in ("候选", "无窄化") else why if v == "完整：反证" else v
        got = "候选" if v == "完整：候选" else got
        res.append({"pair": pair, "want": want, "got": got, "why": why, "ok": got == want,
                    "consumers": [c.get("kind") for c in sides["arm"].get("consumers", [])]})
    r = {"cases": res, "passed": sum(x["ok"] for x in res), "pass": all(x["ok"] for x in res)}
    save("C0", r)
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["pair"], x["want"], "->", x["got"], "|", x["why"], x["consumers"])
    print("C0", r["passed"], "/", len(res))


# ------------------------------------------------------------------ real rows
class Build:
    def __init__(self, b):
        self.b = b
        self.cc = json.load(open(REC / f"cc_{b}.json"))
        d = self.cc[0]["directory"]
        self.root = str(Path(d).parent / "src") + "/"
        self.by_rel = {e["file"][len(self.root):]: e for e in self.cc if e["file"].startswith(self.root)}
        m = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        self.files, self.incl = m["files"], m.get("includers", {})

    def compiled(self, f, ln):
        bm = self.files.get(f)
        if bm is None:
            return False
        bm = zlib.decompress(bm)
        return ln < len(bm) and bm[ln] == 1

    def unit_for(self, f, func, prefer_call):
        if f.endswith(".c"):
            return f if f in self.by_rel else None
        us = sorted(u for u in self.incl.get(f, ()) if u in self.by_rel)
        if prefer_call:
            for u in us:
                try:
                    if re.search(r"\b" + re.escape(func) + r"\s*\(", (Path(self.root) / u).read_text(errors="replace")):
                        return u
                except OSError:
                    pass
        return us[0] if us else None

    def units_for(self, f, func, prefer_call):
        """the designated unit first, then other includers (a unit libclang cannot parse is skipped, at most 5 tried)"""
        first = self.unit_for(f, func, prefer_call)
        if first is None:
            return []
        rest = [] if f.endswith(".c") else sorted(u for u in self.incl.get(f, ()) if u in self.by_rel and u != first)
        return [first] + rest[:4]

    def unit(self, u):
        e = self.by_rel[u]
        return Unit(self.b, e["file"], X.cmd_args(e), e["directory"], self.root)


def side_any(Bb, f, ln, func, sig, is_ret):
    tried = []
    for u in Bb.units_for(f, func, is_ret):
        try:
            U = Bb.unit(u)
        except CI.TranslationUnitLoadError:
            tried.append(u)
            continue
        res = side(U, func, f, ln, sig)
        if tried:
            res["skipped_units"] = tried
        return res
    return {"located": False, "why": "找不到能解析的编译单元" + (f"（试过 {tried}）" if tried else "")}


def run():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    save("C3", {"src_is_df": head == REV, "frozen": True, "pass": head == REV})
    rows = json.load(open(CT / "official_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    fmt = [r for r in rows if r["check"] == "资源格式不匹配"]
    B = {b: Build(b) for b in (NARROW,) + WIDES}
    chains, ec = [], []
    for r in fmt:
        if r["engine"] == "EC":
            ec.append({"no": r["no"], "site": f'{r["file"]}:{r["line"]} {r["func"]}', "sig": r["sig"],
                       "evidence_builds": sorted({e.get("build") for e in r.get("evidence") or []}), "kept": True})
            continue
        f, ln, func, sig = r["file"], r["line"], r["func"], r["sig"]
        is_ret = "|return:" in sig
        out = {"no": r["no"], "site": f"{f}:{ln} {func}", "sig": sig}
        nb = B[NARROW]
        if not nb.compiled(f, ln):
            out["narrow"] = {"located": False, "why": f"窄构建（{NARROW}）未编入这一行（缺配置）"}
        else:
            out["narrow"] = side_any(nb, f, ln, func, sig, is_ret)
        wb = next((b for b in WIDES if B[b].compiled(f, ln)), None)
        if wb is None:
            out["wide"] = {"located": False, "why": "四个 64 位构建都未编入这一行"}
        else:
            out["wide"] = side_any(B[wb], f, ln, func, sig, is_ret)
        v, why = verdict(out["narrow"], out["wide"])
        out["verdict"], out["why"] = v, why
        sem = [c for c in out["narrow"].get("consumers", []) if c["kind"] in SEMANTIC]
        out["observe"] = OBSERVE.get(sem[0]["kind"]) if sem and v == "完整：候选" else None
        # wrong-build splicing: every element of each side comes from that side's build and unit
        def same(sd):
            if not sd.get("located"):
                return True
            return all(c.get("build") == sd["build"] and c.get("unit") == sd["unit"] for c in sd.get("consumers", []))
        out["one_build_per_side"] = same(out["narrow"]) and same(out["wide"])
        chains.append(out)
        print("   ", r["no"], v, "|", why)
    complete = [c for c in chains if c["verdict"].startswith("完整")]
    rcu = next(c for c in chains if c["no"] == 220)
    rn = rcu["narrow"]
    rcu_ok = (rcu["verdict"] == "完整：候选" and rn.get("build") == "arm" and rn.get("unit") == "kernel/rcu/tree.c"
              and any(c["kind"] == "比较" and c.get("func_ok", True) and "tlimit" in c.get("text", "") and
                      "rcu_do_batch_check_time" in c.get("via", "") for c in rn.get("consumers", []))
              and rcu["wide"].get("located") and not rcu["wide"].get("narrow"))
    c1 = {"complete": len(complete), "of": len(chains), "rcu_ok": rcu_ok,
          "splice_errors": sum(not c["one_build_per_side"] for c in chains),
          "verdicts": {c["no"]: c["verdict"] for c in chains}}
    c1["pass"] = len(complete) >= 4 and rcu_ok and c1["splice_errors"] == 0
    c2 = {"rows": ec, "pass": len(ec) == 4 and all(x["kept"] for x in ec)}
    OUT.mkdir(exist_ok=True)
    json.dump({"rev": REV, "narrow": NARROW, "chains": chains, "ec_kept": ec}, open(OUT / "chains.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)
    write_md(chains, ec)
    save("C1", c1)
    save("C2", c2)
    print("C1", json.dumps(c1, ensure_ascii=False))
    print("C2", c2["pass"])


def write_md(chains, ec):
    L = ["# 截断候选的双构建使用链（widthchain_20261128）", "", f"窄构建：{NARROW}（32 位）；宽构建：第一个编入该行的 64 位构建。", ""]
    for c in chains:
        L += [f"## 第 {c['no']} 行 `{c['site']}`", "", f"- 签名：`{c['sig']}`", f"- **结论：{c['verdict']}**（{c['why']}）"]
        for nm, sd in (("窄", c["narrow"]), ("宽", c["wide"])):
            if not sd.get("located"):
                L.append(f"- {nm}构建：未定位（{sd.get('why')}）")
                continue
            L.append(f"- {nm}构建 {sd['build']}（单元 `{sd['unit']}`）：`{sd['src_text']}` {sd['src_type']}（{sd['src_bits']} 位）→ "
                     f"{sd['dst_type']}（{sd['dst_bits']} 位）：{'窄化' if sd.get('narrow') else '不窄化'}")
            if sd.get("narrow"):
                L.append(f"  - 可达性：{sd['reach']['verdict']}（{sd['reach']['why']}）")
                if sd.get("upper_bound"):
                    L.append(f"  - 上界检查：{sd['upper_bound']['file']}:{sd['upper_bound']['line']} `{sd['upper_bound']['text']}`")
            for x in sd.get("consumers", [])[:3]:
                L.append(f"  - 消费点：{x['kind']} `{x['file']}:{x['line']}` {x.get('text') or x.get('why', '')}"
                         + (f"（{x['via']}）" if x.get("via") else ""))
        if c.get("observe"):
            L.append(f"- 观察：{c['observe']}")
        L.append("")
    L += ["## EC-TR 行（原样保留）", ""] + [f"- 第 {x['no']} 行 `{x['site']}`，证据构建 {x['evidence_builds']}" for x in ec]
    (OUT / "chains.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"fixtures": fixtures, "run": run}[sys.argv[1]]()
