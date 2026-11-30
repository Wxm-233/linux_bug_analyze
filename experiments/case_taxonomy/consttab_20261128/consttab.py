"""consttab_20261128: a narrowed value that can only come from constants (fields of a file-local struct written only
with constants, elements of a const array, locals assigned only constants) is bounded by the largest constant. WSL.

    python3 consttab.py selftest   G0
    python3 consttab.py rejudge    G1..G4 -> out/
"""
import gzip
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "fitguard_20261128"))
import fitguard as G  # noqa: E402   (imports w386, widthscan, widthchain)

S, W, V = G.S, G.W, G.V
W.HERE = S.HERE = V.HERE = G.HERE = HERE                # nothing is written into the old rounds
CI, K, TK = W.CI, W.K, W.TK


# ------------------------------------------------------------------ constants
def cval(c):
    """integer value of a constant expression (macros expanded by clang), unsigned-adjusted; None if not constant"""
    c = W.strip(c)
    if c is None:
        return None
    if c.kind == K.CONDITIONAL_OPERATOR:
        ch = list(c.get_children())
        if len(ch) == 3:
            a, b = cval(ch[1]), cval(ch[2])
            return None if a is None or b is None else max(a, b)
    if c.kind == K.CSTYLE_CAST_EXPR:
        ch = list(c.get_children())
        inner = cval(ch[-1]) if ch else None
        b, _ = W.tinfo(c.type)
        if inner is not None and b:
            return inner % (2 ** b)
    v = S.eval_int(c)
    if v is None:
        return None
    if v < 0:
        b, _ = W.tinfo(c.type)
        if b and c.type.get_canonical().spelling.startswith("unsigned"):
            v += 2 ** b
        else:
            return None
    return v


def main_nodes(U):
    """all cursors located in the unit's own .c file"""
    for top in U.tu.cursor.get_children():
        f = top.location.file
        if f is None or U.rel(f) != U.unit:
            continue
        yield from top.walk_preorder()


def lhs_of(n):
    ch = list(n.get_children())
    return W.strip(ch[0]) if ch else None


def rhs_of(n):
    ch = list(n.get_children())
    return ch[1] if len(ch) > 1 else None


def is_incdec_or_addr(n, target):
    """unary ++/--/& applied to target (a predicate on the operand cursor)"""
    if n.kind != K.UNARY_OPERATOR:
        return False
    t = G.toks(n)
    ch = list(n.get_children())
    if not ch or not target(W.strip(ch[0])):
        return False
    return bool(t) and (t[0] in ("&", "++", "--") or t[-1] in ("++", "--"))


# ------------------------------------------------------------------ 1. field of a file-local struct
def struct_fields(sd):
    return [c for c in sd.get_children() if c.kind == K.FIELD_DECL]


def tok_items(il):
    """split an init list's tokens at depth 1 -> [(tokens, token objects)]"""
    ts = list(il.get_tokens())
    if not ts or ts[0].spelling != "{":
        return None
    items, cur, d = [], [], 0
    for t in ts[1:]:
        s = t.spelling
        if s in ("{", "(", "["):
            d += 1
        elif s in ("}", ")", "]"):
            if d == 0:
                break
            d -= 1
        if d == 0 and s == ",":
            items.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        items.append(cur)
    return items


def expr_at(il, a, b):
    """outermost descendant of il whose extent is exactly [a, b]"""
    for n in il.walk_preorder():
        if n == il:
            continue
        if n.extent.start.offset == a and n.extent.end.offset == b:
            return n
    return None


def field_value(il, fld, fields):
    """value given to fld by one init list; 0 when not mentioned; None when not understood"""
    items = tok_items(il)
    if items is None:
        return None
    idx = 0
    names = [f.spelling for f in fields]
    for it in items:
        sp = [t.spelling for t in it]
        if len(sp) >= 3 and sp[0] == "." and sp[2] == "=":
            if sp[1] not in names:
                return None
            idx = names.index(sp[1])
            ex = it[3:]
        elif sp and sp[0] in (".", "["):
            return None                                  # nested designators: not handled
        else:
            ex = it
        if idx < len(fields) and fields[idx] == fld:
            if not ex:
                return None
            n = expr_at(il, ex[0].extent.start.offset, ex[-1].extent.end.offset)
            return cval(n) if n is not None else None
        idx += 1
    return 0


def field_source(U, x):
    fld = x.referenced
    if fld is None or fld.kind != K.FIELD_DECL:
        return None
    sd = fld.semantic_parent
    if sd is None or sd.location.file is None or U.rel(sd.location.file) != U.unit:
        return None, "结构体定义不在本单元的 .c 里"
    sdef = sd.get_definition() or sd
    fields = struct_fields(sdef)

    def is_f(c):
        return c is not None and c.kind == K.MEMBER_REF_EXPR and c.referenced == fld
    vals, inits, writes = [], 0, 0
    for n in main_nodes(U):
        if n.kind == K.INIT_LIST_EXPR:
            d = n.type.get_canonical().get_declaration()
            if d is not None and (d == sdef or d == sd):
                v = field_value(n, fld, fields)
                if v is None:
                    return None, f"第 {n.extent.start.line} 行的初始化求不出"
                vals.append(v)
                inits += 1
        elif n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=":
            l = lhs_of(n)
            if is_f(l):
                v = cval(rhs_of(n))
                if v is None:
                    return None, f"第 {n.extent.start.line} 行运行时赋了非常量"
                vals.append(v)
                writes += 1
            elif l is not None and l.type.get_canonical().get_declaration() in (sd, sdef) and l.type.get_canonical().kind == TK.RECORD:
                r = W.strip(rhs_of(n))
                if r is None or r.kind != K.INIT_LIST_EXPR:
                    return None, f"第 {n.extent.start.line} 行整个结构体被赋值"
        elif n.kind == K.COMPOUND_ASSIGNMENT_OPERATOR and is_f(lhs_of(n)):
            return None, f"第 {n.extent.start.line} 行有复合赋值"
        elif is_incdec_or_addr(n, is_f):
            return None, f"第 {n.extent.start.line} 行有自增、自减或取地址"
    if not vals:
        return None, "没有找到任何写入"
    return (max(vals), f"字段 {sd.spelling}.{fld.spelling}：{inits} 处初始化、{writes} 处运行时赋值，最大 {max(vals):#x}", len(vals)), None


# ------------------------------------------------------------------ 2. element of a const array
def array_source(U, x):
    ch = list(x.get_children())
    base = W.strip(ch[0]) if ch else None
    if base is None or base.kind != K.DECL_REF_EXPR or base.referenced is None or base.referenced.kind != K.VAR_DECL:
        return None, "不是数组变量"
    v = base.referenced
    t = v.type.get_canonical()
    is_const = (t.element_type.is_const_qualified() or t.is_const_qualified()
                or v.type.spelling.lstrip().startswith("const ") or t.element_type.spelling.lstrip().startswith("const "))
    if t.kind not in (TK.CONSTANTARRAY, TK.INCOMPLETEARRAY) or not is_const:
        return None, "数组不带 const"
    d = v.get_definition() or v
    il = next((c for c in d.get_children() if c.kind == K.INIT_LIST_EXPR), None)
    if il is None:
        return None, "数组没有初始化列表"
    vals = []
    for e in il.get_children():
        c = cval(e)
        if c is None:
            return None, "有元素求不出"
        vals.append(c)
    if not vals:
        return None, "数组为空"
    return (max(vals), f"const 数组 {v.spelling}：{len(vals)} 个元素，最大 {max(vals):#x}", len(vals)), None


# ------------------------------------------------------------------ 3. local variable assigned only constants
def local_source(U, fn, x):
    v = x.referenced
    if v is None or v.kind != K.VAR_DECL or v.semantic_parent != fn:
        return None, "不是本函数的局部变量"

    def is_v(c):
        return c is not None and c.kind == K.DECL_REF_EXPR and c.referenced == v
    vals = []
    init = [c for c in v.get_children() if c.kind not in (K.TYPE_REF, K.ANNOTATE_ATTR) and c.kind.is_expression()]
    if init:
        c = cval(init[-1])
        if c is None:
            return None, "声明时的初值不是常量"
        vals.append(c)
    for n in W.walk(fn):
        if n.kind == K.BINARY_OPERATOR and W.op_of(n) == "=" and is_v(lhs_of(n)):
            c = cval(rhs_of(n))
            if c is None:
                return None, f"第 {n.extent.start.line} 行赋了非常量"
            vals.append(c)
        elif n.kind == K.COMPOUND_ASSIGNMENT_OPERATOR and is_v(lhs_of(n)):
            return None, f"第 {n.extent.start.line} 行有复合赋值"
        elif is_incdec_or_addr(n, is_v):
            return None, f"第 {n.extent.start.line} 行有自增、自减或取地址"
    if not vals:
        return None, "没有找到任何赋值"
    return (max(vals), f"局部变量 {v.spelling}：{len(vals)} 处赋值，最大 {max(vals):#x}", len(vals)), None


def const_source(U, fn, src):
    """-> ((max, how, n), None) or (None, why)"""
    x = W.strip(src)
    while x is not None and x.kind == K.CSTYLE_CAST_EXPR:
        ch = list(x.get_children())
        x = W.strip(ch[-1]) if ch else None
    if x is None:
        return None, "空表达式"
    if x.kind == K.MEMBER_REF_EXPR:
        r = field_source(U, x)
        return r if r is not None else (None, "不是字段")
    if x.kind == K.ARRAY_SUBSCRIPT_EXPR:
        return array_source(U, x)
    if x.kind == K.DECL_REF_EXPR:
        return local_source(U, fn, x)
    return None, "不是字段、数组元素或局部变量"


def const_bound(U, fn, src, dst_bits):
    r, why = const_source(U, fn, src)
    if r is None:
        return None, why
    mx, how, n = r
    if mx.bit_length() > dst_bits:
        return None, f"{how}，超过 {dst_bits} 位"
    return {"kind": "反证：值只来自常量", "text": how, "how": f"常量 {n} 个，最大 {mx:#x}（{mx.bit_length()} 位）"}, None


# ------------------------------------------------------------------ G0
PRE = ("typedef unsigned int u32;\ntypedef unsigned long long u64;\nextern u64 get64(void);\n"
       "extern void *ioremap(unsigned long a, unsigned long s);\n#define BIT_ULL(n) (1ULL << (n))\n")
CASES = [
    ("字段：文件内结构体、多个指定初始化实例", True,
     "struct cfg { int id; u64 win; };\nstatic struct cfg a = { .id = 1, .win = BIT_ULL(15) };\n"
     "static struct cfg b = { .win = BIT_ULL(16), .id = 2 };\n"
     "void *f(struct cfg *c, u64 base)\n{\n\treturn ioremap(base, c->win); /*@*/\n}\n", "c->win"),
    ("字段：按位置初始化（数组里的元素）", True,
     "struct cfg { int id; u64 win; };\nstatic const struct cfg t[] = { { 1, 0x8000 }, { 2, 0x10000 } };\n"
     "void *f(const struct cfg *c, u64 base)\n{\n\treturn ioremap(base, c->win); /*@*/\n}\n", "c->win"),
    ("字段：运行时只被常量赋值", True,
     "struct cfg { u64 win; };\nstatic struct cfg a;\nvoid set(int big)\n{\n\ta.win = big ? BIT_ULL(16) : BIT_ULL(12);\n}\n"
     "void *f(u64 base)\n{\n\treturn ioremap(base, a.win); /*@*/\n}\n", "a.win"),
    ("const 数组元素", True,
     "static const u64 sizes[] = { 0x1000, 0x2000, BIT_ULL(20) };\n"
     "void *f(u64 base, int i)\n{\n\treturn ioremap(base, sizes[i]); /*@*/\n}\n", "sizes[i]"),
    ("局部变量只被常量赋值（if 里换另一个常量）", True,
     "void *f(u64 base, int big)\n{\n\tu64 sz = 0x1000;\n\tif (big)\n\t\tsz = BIT_ULL(16);\n\treturn ioremap(base, sz); /*@*/\n}\n", "sz"),
    ("反例：字段运行时被非常量赋值", False,
     "struct cfg { u64 win; };\nstatic struct cfg a = { .win = 0x1000 };\nvoid set(void)\n{\n\ta.win = get64();\n}\n"
     "void *f(u64 base)\n{\n\treturn ioremap(base, a.win); /*@*/\n}\n", "a.win"),
    ("反例：取了字段的地址", False,
     "struct cfg { u64 win; };\nstatic struct cfg a = { .win = 0x1000 };\nextern void fill(u64 *p);\nvoid set(void)\n{\n\tfill(&a.win);\n}\n"
     "void *f(u64 base)\n{\n\treturn ioremap(base, a.win); /*@*/\n}\n", "a.win"),
    ("反例：结构体定义在头文件里", False,
     '#include "ct_hdr.h"\nstatic struct hcfg a = { .win = 0x1000 };\n'
     "void *f(struct hcfg *c, u64 base)\n{\n\treturn ioremap(base, c->win); /*@*/\n}\n", "c->win"),
    ("反例：常量超过 32 位", False,
     "struct cfg { u64 win; };\nstatic struct cfg a = { .win = BIT_ULL(33) };\n"
     "void *f(struct cfg *c, u64 base)\n{\n\treturn ioremap(base, c->win); /*@*/\n}\n", "c->win"),
    ("反例：局部变量被非常量赋值", False,
     "void *f(u64 base, int big)\n{\n\tu64 sz = 0x1000;\n\tif (big)\n\t\tsz = get64();\n\treturn ioremap(base, sz); /*@*/\n}\n", "sz"),
    ("反例：局部变量取了地址", False,
     "extern void fill(u64 *p);\nvoid *f(u64 base)\n{\n\tu64 sz = 0x1000;\n\tfill(&sz);\n\treturn ioremap(base, sz); /*@*/\n}\n", "sz"),
    ("反例：局部变量有 +=", False,
     "void *f(u64 base, int n)\n{\n\tu64 sz = 0x1000;\n\tsz += n;\n\treturn ioremap(base, sz); /*@*/\n}\n", "sz"),
    ("反例：数组不带 const", False,
     "static u64 sizes[] = { 0x1000, 0x2000 };\n"
     "void *f(u64 base, int i)\n{\n\treturn ioremap(base, sizes[i]); /*@*/\n}\n", "sizes[i]"),
]


def selftest():
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    (fd / "ct_hdr.h").write_text("typedef unsigned long long u64;\nstruct hcfg { u64 win; };\n")
    res = []
    for i, (name, want, body, _) in enumerate(CASES):
        p = fd / f"ct{i:02d}.c"
        src = PRE + body
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        U = W.Unit("i386", str(p), ["--target=" + S.TGT["i386"], "-ffreestanding", "-nostdinc", "-I" + str(fd)], None, str(fd) + "/")
        fn = U.find_func("f", p.name)
        call = S.find_call(U, fn, line, None, "ioremap")
        g, why = const_bound(U, fn, list(call.get_arguments())[1], 32)
        res.append({"case": name, "want": want, "got": g is not None, "how": (g or {}).get("text") or why, "ok": (g is not None) == want})
    r = {"cases": res, "pass": all(x["ok"] for x in res)}
    W.save("G0", r)
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["how"])
    print("G0", r["pass"])


# ------------------------------------------------------------------ rejudge
def rejudge():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(W.SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    W.save("G4", {"src_is_df": head == W.REV, "pass": head == W.REV})
    V._init()
    L = G.Loader()
    rows = []
    for rnd, d in G.ROUNDS:
        T = json.load(gzip.open(CT / d / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
        for t in [t for t in T if t.get("verdict") in ("候选", "诊断")]:
            N = dict(t["narrow"])
            r = {"round": rnd, "key": t["key"], "F": t["F"], "line": t["line"], "iface": t["iface"], "mode": t["mode"],
                 "old": t["verdict"], "src_text": N.get("src_text"), "dst_bits": N.get("dst_bits")}
            loc, why = G.locate(L, rnd, t)
            if loc is None:
                r.update(new=t["verdict"], by=None, note=why)
                rows.append(r)
                continue
            U, fn, src, site = loc
            g = G.fit_guard(U, fn, src, site, N.get("dst_bits") or 0)
            by = "fitguard" if g else None
            if not g:
                g, why2 = const_bound(U, fn, src, N.get("dst_bits") or 0)
                by = "consttab" if g else None
                r["const_why"] = why2
            if g:
                N["upper_bound"] = g
                v, w = S.judge(N, t["wide"])
                r.update(new=v, why=w, by=by, proof=g)
            else:
                r.update(new=t["verdict"], by=None)
            rows.append(r)
            if by == "consttab":
                print("  FLIP", rnd, r["F"], r["line"], r["iface"], r["src_text"], r["old"], "->", r["new"], "|", g["text"], flush=True)
    OUT.mkdir(exist_ok=True)
    json.dump(rows, open(OUT / "rejudge.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    ie = [r for r in rows if r["round"] == "w386am" and "ie31200" in r["F"] and r["old"] == "候选"]
    g1 = {"ie31200": [{k: r.get(k) for k in ("src_text", "old", "new", "by")} for r in ie]}
    g1["pass"] = bool(ie) and all(r["new"] == "反证" for r in ie)
    g2 = {"cases": []}
    for rnd, F in G.G2_TRUE:
        hit = [r for r in rows if r["round"] == rnd and r["F"] == F and r["old"] == "候选"]
        g2["cases"].append({"round": rnd, "F": F, "found": len(hit), "still": all(r["new"] == "候选" for r in hit)})
    g2["pass"] = all(c["found"] and c["still"] for c in g2["cases"])
    ct = [r for r in rows if r["by"] == "consttab"]
    g3 = {"by_round": {rnd: {"checked": sum(1 for r in rows if r["round"] == rnd),
                             "fitguard": sum(1 for r in rows if r["round"] == rnd and r["by"] == "fitguard"),
                             "consttab": sum(1 for r in rows if r["round"] == rnd and r["by"] == "consttab"),
                             "new": dict(Counter(r["new"] for r in rows if r["round"] == rnd))} for rnd, _ in G.ROUNDS},
          "consttab_source": dict(Counter(r["proof"]["text"].split(" ")[0] for r in ct)),
          "not_proven_why": dict(Counter((r.get("const_why") or "")[:12] for r in rows if r.get("const_why")).most_common(12))}
    W.save("G1", g1)
    W.save("G2", g2)
    W.save("G3", g3)
    print("G1", json.dumps(g1, ensure_ascii=False))
    print("G2", g2["pass"])
    print("G3", json.dumps(g3, ensure_ascii=False))


if __name__ == "__main__":
    {"selftest": selftest, "rejudge": rejudge}[sys.argv[1]]()
