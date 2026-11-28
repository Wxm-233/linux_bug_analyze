"""downchk criteria 二-四: missing check, downward. Architecture implementations G bound from the task4 boundary records, their
assertions on parameters (source text at df2908090cda), the actual arguments at the common call sites, judged with the record's
guards (plus one wrapper level). WSL (selftest also runs anywhere).

    python3 downchk.py selftest     G0
    python3 downchk.py run          G1, G2, G5 -> out/asserts.json, out/chains.json.gz, out/candidates.json, result.json
    python3 downchk.py check        G3
    python3 downchk.py packet       G4 material -> review/
    python3 downchk.py score        G4 agreement (after both label files exist)
"""
import gzip
import hashlib
import json
import pickle
import random
import re
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REC = Path("/root/work/task4")
SRC = Path("/root/repos/linux")
REV = "df2908090cda368b01ff43709f51890076c56157"
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
ARCHDIR = {"riscv": "arch/riscv/", "arm64": "arch/arm64/", "x86_64": "arch/x86/", "arm": "arch/arm/", "powerpc": "arch/powerpc/"}
ASSERT = ("BUG_ON", "VM_BUG_ON", "VM_BUG_ON_PAGE", "VM_BUG_ON_FOLIO", "VM_BUG_ON_VMA", "VM_BUG_ON_MM", "WARN_ON", "WARN_ON_ONCE",
          "VM_WARN_ON", "VM_WARN_ON_ONCE", "VM_WARN_ON_FOLIO", "VM_WARN_ON_ONCE_FOLIO", "WARN", "WARN_ONCE")
AS_RE = re.compile(r"\b(" + "|".join(sorted(ASSERT, key=len, reverse=True)) + r")\s*\(")
IDENT = re.compile(r"[A-Za-z_]\w*")
KEYW = {"sizeof", "unsigned", "signed", "long", "int", "short", "char", "const", "volatile", "struct", "union", "enum", "void",
        "NULL", "true", "false", "bool", "u8", "u16", "u32", "u64", "s8", "s16", "s32", "s64", "typeof", "__typeof__",
        "__force", "__user", "__iomem", "__kernel", "__bitwise", "__rcu", "__percpu"}           # sparse annotations, not variables
PT_PRED = re.compile(r"^(pte|pmd|pud|p4d|pgd)_(present|none|leaf|trans_huge|huge)\((.*)\)$")
IMPLY = re.compile(r"^(pte|pmd|pud)_(leaf|trans_huge|huge)\((.*)\)$")
PT_READ = re.compile(r"^(\*|(ptep_get|pmdp_get|pudp_get|p4dp_get|pgdp_get|READ_ONCE)\()")
EXPR_CAP = 60


# ------------------------------------------------------------------ text helpers
def strip_cs(t):
    """blank out comments and string/char literals, keep length and newlines"""
    out, i, n = list(t), 0, len(t)
    while i < n:
        c = t[i]
        if t.startswith("/*", i):
            j = t.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif t.startswith("//", i):
            j = t.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and t[j] != c:
                j += 2 if t[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


def match(s, i, o="(", c=")"):
    d = 0
    for j in range(i, len(s)):
        if s[j] == o:
            d += 1
        elif s[j] == c:
            d -= 1
            if d == 0:
                return j
    return -1


def split_top(s):
    out, d, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        if ch == "," and d == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out]


def line_of(t, off):
    return t.count("\n", 0, off) + 1


def param_names(plist):
    names = []
    for p in split_top(plist):
        if not p or p == "void" or p == "...":
            continue
        m = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)", p)          # function pointer parameter
        if m:
            names.append(m.group(1))
            continue
        ids = [x for x in IDENT.findall(re.sub(r"\[.*?\]", "", p)) if x not in KEYW]
        if ids:
            names.append(ids[-1])
    return names


def func_in_text(t, line, name):
    """-> dict(params, body (stripped text), body_off, start_line, end_line) or None"""
    s = strip_cs(t)
    lines = s.split("\n")
    off = sum(len(x) + 1 for x in lines[:max(line - 1, 0)])
    m = re.compile(r"\b" + re.escape(name) + r"\s*\(").search(s, off, off + 3000)
    if not m:
        return None
    op = m.end() - 1
    cp = match(s, op)
    if cp < 0:
        return None
    k = cp + 1
    while k < len(s) and k < cp + 400 and s[k] not in "{;":
        k += 1
    if k >= len(s) or s[k] != "{":
        return None
    e = match(s, k, "{", "}")
    if e < 0:
        return None
    return {"params": param_names(s[op + 1:cp]), "body": s[k:e + 1], "body_off": k, "start_line": line_of(s, k),
            "end_line": line_of(s, e), "text": s}


_SRC = {}


def src_text(rel):
    if rel not in _SRC:
        try:
            _SRC[rel] = (SRC / rel).read_text(errors="replace")
        except OSError:
            _SRC[rel] = None
    return _SRC[rel]


# ------------------------------------------------------------------ criteria 二.2: assertions in G
def reassigned_before(body, upto, p):
    pre = body[:upto]
    return bool(re.search(r"(?<![=!<>])\b" + re.escape(p) + r"\s*(=(?!=)|\+=|-=|\|=|&=|\+\+|--)", pre) or
                re.search(r"(\+\+|--)\s*" + re.escape(p) + r"\b", pre))


def own_vars(cond, params):
    """identifiers in cond that look like G's own variables (not params, calls, macros, fields, keywords)"""
    out = set()
    for m in IDENT.finditer(cond):
        w = m.group(0)
        if w in params or w in KEYW or w.isupper() or w.startswith("CONFIG_"):
            continue
        before = cond[:m.start()].rstrip()
        after = cond[m.end():].lstrip()
        if before.endswith(".") or before.endswith("->") or after.startswith("("):
            continue
        if re.match(r"^[A-Z_0-9]+$", w):
            continue
        out.add(w)
    return sorted(out)


def asserts_of(fn, active=lambda ln: True):
    body, params, t = fn["body"], fn["params"], fn["text"]
    out = []
    for m in AS_RE.finditer(body):
        op = m.end() - 1
        cp = match(body, op)
        if cp < 0:
            continue
        cond = re.sub(r"\s+", " ", split_top(body[op + 1:cp])[0]).strip()
        used = [p for p in params if re.search(r"\b" + re.escape(p) + r"\b", cond)]
        ln = line_of(t, fn["body_off"] + m.start())
        if not used:
            continue
        if any(reassigned_before(body, m.start(), p) for p in used):
            out.append({"macro": m.group(1), "cond": cond, "line": ln, "params": used, "skip": "断言前形参被重新赋值"})
            continue
        ov = own_vars(cond, params)
        out.append({"macro": m.group(1), "cond": cond, "line": ln, "params": used, "own_vars": ov,
                    "active": active(ln), "skip": None})
    return out


def failbranches_of(fn):
    body, params = fn["body"], fn["params"]
    n = 0
    for m in re.finditer(r"\bif\s*\(", body):
        op = m.end() - 1
        cp = match(body, op)
        if cp < 0:
            continue
        cond = body[op + 1:cp]
        if not any(re.search(r"\b" + re.escape(p) + r"\b", cond) for p in params):
            continue
        rest = body[cp + 1:cp + 200].lstrip()
        if rest.startswith("{"):
            rest = rest[1:].lstrip()
        if rest.startswith("return"):
            n += 1
    return n


# ------------------------------------------------------------------ criteria 二.4: normalization and facts
def norm(e):
    e = re.sub(r"\s+", "", str(e))
    changed = True
    while changed:
        changed = False
        m = re.match(r"^(likely|unlikely)\((.*)\)$", e)
        if m and match(e, len(m.group(1))) == len(e) - 1:
            e, changed = m.group(2), True
        if e.startswith("(") and match(e, 0) == len(e) - 1:
            e, changed = e[1:-1], True
        e2 = re.sub(r"(?<![\w\)\]])\((\*?[A-Za-z_]\w*(?:(?:->|\.)[A-Za-z_]\w*)*)\)", r"\1", e)   # not call parentheses
        e2 = e2.replace("*&", "")
        if e2 != e:
            e, changed = e2, True
    return e


def split_op(e, op):
    out, d, cur, i = [], 0, "", 0
    while i < len(e):
        ch = e[i]
        if ch in "([":
            d += 1
        elif ch in ")]":
            d -= 1
        if d == 0 and e.startswith(op, i):
            out.append(cur)
            cur = ""
            i += len(op)
            continue
        cur += ch
        i += 1
    out.append(cur)
    return out


def _cmp(e):
    for op, pol in (("==", False), ("!=", True)):
        parts = split_op(e, op)
        if len(parts) == 2:
            a, b = parts
            if b in ("0", "NULL", "false"):
                return norm(a), pol
            if a in ("0", "NULL", "false"):
                return norm(b), pol
    return None


def facts_true(e):
    e = norm(e)
    parts = split_op(e, "&&")
    if len(parts) > 1:
        return [f for p in parts for f in facts_true(p)]
    if e.startswith("!") and (e[1:].startswith("(") and match(e, 1) == len(e) - 1 or IDENT.match(e[1:]) and "&&" not in e and "||" not in e):
        return facts_false(e[1:])
    c = _cmp(e)
    if c:
        return [c]
    return [(e, True)]


def facts_false(e):
    e = norm(e)
    parts = split_op(e, "||")
    if len(parts) > 1:
        return [f for p in parts for f in facts_false(p)]
    if e.startswith("!") and (e[1:].startswith("(") and match(e, 1) == len(e) - 1 or IDENT.match(e[1:]) and "&&" not in e and "||" not in e):
        return facts_true(e[1:])
    c = _cmp(e)
    if c:
        return [(c[0], not c[1])]
    return [(e, False)]


def with_implied(facts):
    out = set(facts)
    for a, pol in facts:
        m = IMPLY.match(a)
        if m and pol:
            out.add((f"{m.group(1)}_present({m.group(3)})", True))
    return out


def subst(cond, mapping):
    def rep(m):
        w = m.group(0)
        return f"({mapping[w]})" if w in mapping else w
    return IDENT.sub(rep, cond)


def guard_facts(guards):
    facts, used = set(), []
    for g in guards or []:
        if g.get("reassigned"):
            continue
        k = g.get("kind", "")
        if k == "包住（then）":
            fs = facts_true(g["cond"])
        elif k in ("包住（else）", "提前返回"):
            fs = facts_false(g["cond"])
        else:
            continue
        facts.update(fs)
        used.append(f'{k}：{g["cond"]}')
    return with_implied(facts), used


def witness(atoms, f_body, call_line_text):
    """W1: an atom (or its value's predicate) is judged elsewhere in F; W2: page-table state of a page-table read"""
    if f_body is not None:
        fb = re.sub(r"\s+", "", f_body)
        cl = re.sub(r"\s+", "", call_line_text or "")
        for a, _ in atoms:
            n = fb.count(a)
            if n - (cl.count(a) if cl else 0) > 0:
                return "W1", f"F 的函数体里另有对 `{a}` 的判断"
    for a, _ in atoms:
        m = PT_PRED.match(a)
        if not m:
            continue
        v = m.group(3)
        if PT_READ.match(v):
            return "W2", f"`{v}` 直接读自页表，可能处于任何状态（代理）"
        if f_body is not None and re.search(r"\b" + re.escape(v) + r"\s*=\s*(\*|(ptep_get|pmdp_get|pudp_get|p4dp_get|pgdp_get|READ_ONCE)\s*\()",
                                            f_body):
            return "W2", f"`{v}` 在 F 里赋自页表读取，可能处于任何状态（代理）"
    return None, None


def judge(req_cond, mapping, guards, f_body, call_line_text):
    """-> (verdict, reason, detail)"""
    r = subst(req_cond, mapping)
    atoms = facts_false(r)                    # R = not c
    atoms = [(norm(a), p) for a, p in atoms]
    facts, used = guard_facts(guards)
    if all(a in facts for a in atoms):
        return "满足（守卫）", "守卫证明了要求", {"R": atoms, "guards": used}
    w, why = witness(atoms, f_body, call_line_text)
    if w:
        return "候选", why, {"R": atoms, "guards": used, "witness": w}
    return "未知", "没有证据说明调用点可能违反", {"R": atoms, "guards": used}


# ------------------------------------------------------------------ G0
def selftest():
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})

    E = {
        "e1": ("static inline pud_t foo(pud_t *pudp, int x)\n{\n\tBUG_ON(!pud_present(*pudp));\n\treturn *pudp;\n}\n", "foo"),
        "e2": ("void bar(struct page *p)\n{\n\tif (WARN_ON_ONCE(!p))\n\t\treturn;\n}\n", "bar"),
        "e3": ("int baz(int a)\n{\n\tint loc = 3;\n\tBUG_ON(loc > 2);\n\treturn a;\n}\n", "baz"),
        "e4": ("int qux(int a)\n{\n\ta = a + 1;\n\tVM_BUG_ON(a == 0);\n\treturn a;\n}\n", "qux"),
        "e5": ("int fb(int a)\n{\n\tif (a < 0)\n\t\treturn -EINVAL;\n\treturn a;\n}\n", "fb"),
        "e6": ("int decl_only(int a);\n", "decl_only"),
    }
    F = {k: func_in_text(t, 1, n) for k, (t, n) in E.items()}
    a1 = asserts_of(F["e1"])
    ok("E1 形参上的 BUG_ON 要提取", len(a1) == 1 and a1[0]["cond"] == "!pud_present(*pudp)" and not a1[0]["skip"], a1)
    a2 = asserts_of(F["e2"])
    ok("E2 WARN_ON_ONCE(!p) 要提取", len(a2) == 1 and a2[0]["cond"] == "!p", a2)
    ok("E3 只用局部变量的断言不提取", asserts_of(F["e3"]) == [], asserts_of(F["e3"]))
    a4 = asserts_of(F["e4"])
    ok("E4 断言前形参被重新赋值的不要", len(a4) == 1 and a4[0]["skip"] == "断言前形参被重新赋值", a4)
    ok("E5 失败分支只计数", asserts_of(F["e5"]) == [] and failbranches_of(F["e5"]) == 1, failbranches_of(F["e5"]))
    ok("E6 只有声明的跳过", F["e6"] is None, F["e6"])
    # judge fixtures: requirement of foo: c = "!pud_present(*pudp)"
    c = "!pud_present(*pudp)"
    fbody = "{ pud_t *pud = pud_offset(p4d, addr); if (pud_present(*pud)) other(); foo(pud, 0); }"
    pairs = [
        ("J1 同值守卫", ({"pudp": "pud"}, [{"cond": "!pud_present(*pud)", "kind": "提前返回", "vars": ["pud"], "reassigned": []}], fbody),
         ({"pudp": "pud"}, [], fbody)),
        ("J2 守卫的对象", ({"pudp": "pud"}, [{"cond": "pud_present(*pud)", "kind": "包住（then）", "vars": ["pud"], "reassigned": []}], fbody),
         ({"pudp": "pud"}, [{"cond": "pud_present(*other)", "kind": "包住（then）", "vars": ["other"], "reassigned": []}], fbody)),
        ("J3 守卫后重新赋值", ({"pudp": "pud"}, [{"cond": "!pud_present(*pud)", "kind": "提前返回", "vars": ["pud"], "reassigned": []}], fbody),
         ({"pudp": "pud"}, [{"cond": "!pud_present(*pud)", "kind": "提前返回", "vars": ["pud"], "reassigned": ["pud"]}], fbody)),
        ("J4 外层包装的守卫", ({"pudp": "args->pudp"}, [{"cond": "pud_leaf(*args->pudp)", "kind": "包住（then）", "vars": ["args"], "reassigned": []}],
                          "{ if (x) pud_present(*args->pudp); w(args->pudp); }"),
         ({"pudp": "args->pudp"}, [], "{ if (x) pud_present(*args->pudp); w(args->pudp); }")),
    ]
    for name, good, bad in pairs:
        vg = judge(c, good[0], good[1], good[2], "foo(pud, 0);")[0]
        vb = judge(c, bad[0], bad[1], bad[2], "foo(pud, 0);")[0]
        ok(name + "：满足侧判满足", vg == "满足（守卫）", vg)
        ok(name + "：违反侧判候选", vb == "候选", vb)
    ok("N1 规范化 x == NULL 等价 !x", facts_true("p == NULL") == [("p", False)] and facts_false("!p") == [("p", True)], facts_true("p == NULL"))
    ok("N2 去 unlikely 和括号", norm("unlikely((pud_present((*(pud)))))") == "pud_present(*pud)", norm("unlikely((pud_present((*(pud)))))"))
    ok("N3 不剥函数调用的括号", norm("pud_present(x) && f(a->b)") == "pud_present(x)&&f(a->b)", norm("pud_present(x) && f(a->b)"))
    for x in res:
        print("G0", "OK " if x["ok"] else "BAD", x["case"], "" if x["ok"] else x["got"])
    g0 = {"cases": len(res), "passed": sum(x["ok"] for x in res), "pass": all(x["ok"] for x in res),
          "bad": [x for x in res if not x["ok"]]}
    print("G0", g0["passed"], "/", g0["cases"])
    save("G0", g0)
    return g0


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ run
def g_def(r, b):
    """criteria 二.1 -> (rel, line) or (None, reason)"""
    d = r["bind"]["def"]
    if "（声明）" in d:
        cands = [x for x in r["bind"].get("link", []) if x.startswith(ARCHDIR[b])]
        if len(cands) != 1:
            return None, "绑定不唯一" if cands else "没有本架构的定义"
        d = cands[0]
    if "；" in d:
        cands = [x for x in d.split("；") if x.startswith(ARCHDIR[b])]
        if len(cands) != 1:
            return None, "绑定不唯一"
        d = cands[0]
    rel, _, ln = d.rpartition(":")
    if not rel.startswith("arch/") or not ln.isdigit():
        return None, "不在 arch/ 下或不是文件:行"
    return (rel, int(ln)), None


def family(name):
    return re.sub(r"(pte|pmd|pud|p4d|pgd)", "X", name)


def run():
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    g1 = {"src_head": head, "src_is_df": head == REV, "frozen": True}
    print("G1", g1, flush=True)
    if not g1["src_is_df"]:
        save("G1", dict(g1, **{"pass": False}))
        sys.exit("source tree is not df")
    g1["pass"] = True
    save("G1", g1)
    chains, asserts_out, supply = [], {}, Counter()
    impl_asserts = defaultdict(lambda: defaultdict(set))           # iface -> (build, def) -> set(normalized positional R)
    for b in BUILDS:
        recs = json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt"))
        meta = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        LM = meta["files"]
        wraps = defaultdict(list)
        for r in recs:
            if r["kind"] == "包装一层":
                wraps[r["iface"]].append(r)
        gcache = {}
        for r in recs:
            if r["kind"] != "调用" or not str(r["F"].get("label", "")).startswith("公共层") or \
                    not str(r["bind"].get("label", "")).startswith("架构层"):
                continue
            supply["调用记录"] += 1
            gd, why = g_def(r, b)
            if gd is None:
                supply[f"跳过：{why}"] += 1
                continue
            key = (gd, r["iface"])
            if key not in gcache:
                t = src_text(gd[0])
                fn = func_in_text(t, gd[1], r["iface"]) if t else None
                if fn is None:
                    gcache[key] = None
                else:
                    bm = LM.get(gd[0])
                    bmd = zlib.decompress(bm) if bm is not None else None
                    act = (lambda ln, bmd=bmd: None if bmd is None else (ln < len(bmd) and bmd[ln] == 1))
                    gcache[key] = {"fn": fn, "asserts": asserts_of(fn, act), "fail": failbranches_of(fn)}
                    asserts_out[f"{b}|{gd[0]}:{gd[1]}|{r['iface']}"] = {"params": fn["params"], "asserts": gcache[key]["asserts"],
                                                                        "fail_branches": gcache[key]["fail"]}
                    for a in gcache[key]["asserts"]:
                        if not a.get("skip") and a.get("active"):
                            pos = {p: f"p{fn['params'].index(p) + 1}" for p in a["params"]}
                            impl_asserts[r["iface"]][(b, f"{gd[0]}:{gd[1]}")].add(norm(subst(a["cond"], pos)))
                    impl_asserts[r["iface"]].setdefault((b, f"{gd[0]}:{gd[1]}"), set())
            g = gcache[key]
            if g is None:
                supply["跳过：G 没有函数体"] += 1
                continue
            for a in g["asserts"]:
                if a.get("skip"):
                    continue
                base = {"build": b, "iface": r["iface"], "family": family(r["iface"]), "G": f"{gd[0]}:{gd[1]}",
                        "assert": f"{a['macro']}({a['cond']})", "assert_line": a["line"], "cond": a["cond"],
                        "F": f'{r["F"]["file"]}:{r["F"]["start"]} {r["F"]["name"]}', "site": f'{r["F"]["file"]}:{r["line"]}',
                        "unit": r["unit"], "via": "直接"}
                if a["active"] is None:
                    chains.append(dict(base, verdict="未知", reason="行图缺失"))
                    continue
                if not a["active"]:
                    continue
                if a["own_vars"]:
                    chains.append(dict(base, verdict="未知", reason=f"检查里用了 G 自己的变量：{', '.join(a['own_vars'])}"))
                    continue
                args = {x["role"]: x for x in r.get("resources", []) if str(x.get("role", "")).startswith("入参")}
                mapping, origin, bad = {}, {}, None
                for p in a["params"]:
                    k = g["fn"]["params"].index(p) + 1
                    x = args.get(f"入参{k}")
                    if x is None or not x.get("expr") or len(x["expr"]) >= EXPR_CAP:
                        bad = "实参缺失或被截断"
                        break
                    mapping[p], origin[p] = x["expr"], x.get("origin", "")
                if bad:
                    chains.append(dict(base, verdict="未知", reason=bad))
                    continue
                ft = src_text(r["F"]["file"])
                fn_f = func_in_text(ft, r["F"]["start"], r["F"]["name"]) if ft else None
                fbody = fn_f["body"] if fn_f else None
                cl = ft.split("\n")[r["line"] - 1] if ft else ""
                v, why, det = judge(a["cond"], mapping, r.get("guards"), fbody, cl)
                fparams = [p for p in a["params"] if str(origin[p]).startswith("F 的形参")]
                if v != "满足（守卫）" and fparams and len(fparams) == len(a["params"]):
                    # criteria 二.3: one wrapper level
                    fpidx = {n: i + 1 for i, n in enumerate(fn_f["params"])} if fn_f else {}
                    lifted = 0
                    for w in wraps.get(r["F"]["name"], []):
                        for e in w.get("wrapper", []):
                            if e.get("G") != r["iface"] or e.get("def") != r["bind"]["def"]:
                                continue
                            p2a = {int(k2.split("形参")[1]): int(v2.split("实参")[1]) for k2, v2 in e.get("param_to_arg", {}).items()}
                            m2 = {}
                            for p in a["params"]:
                                k = g["fn"]["params"].index(p) + 1
                                j = next((jj for jj, kk in p2a.items() if kk == k), None)
                                acts = w.get("actuals", [])
                                if j is None or j > len(acts) or not acts[j - 1] or len(acts[j - 1]) >= EXPR_CAP:
                                    m2 = None
                                    break
                                m2[p] = acts[j - 1]
                            if not m2:
                                continue
                            wt = src_text(w["F"]["file"])
                            wf = func_in_text(wt, w["F"]["start"], w["F"]["name"]) if wt else None
                            wcl = wt.split("\n")[w["line"] - 1] if wt else ""
                            v2, why2, det2 = judge(a["cond"], m2, w.get("guards"), wf["body"] if wf else None, wcl)
                            chains.append(dict(base, via=f"一层包装（{r['F']['name']}）", F=f'{w["F"]["file"]}:{w["F"]["start"]} {w["F"]["name"]}',
                                               site=f'{w["F"]["file"]}:{w["line"]}', inner_site=base["site"], actual=m2, verdict=v2,
                                               reason=why2, detail=det2))
                            lifted += 1
                    if lifted:
                        continue
                    # criteria 二.3: an F parameter whose caller is not in the records stays unknown, even with a witness
                    chains.append(dict(base, actual=mapping, verdict="未知", reason="F 的形参，上一层不在边界记录里", detail=det))
                    continue
                chains.append(dict(base, actual=mapping, verdict=v, reason=why, detail=det))
        print("build", b, "chains so far", len(chains), flush=True)
    # dedupe (same build, G, assertion, site, via)
    seen, uniq = set(), []
    for c in chains:
        k = (c["build"], c["G"], c["assert_line"], c["site"], c.get("inner_site"), json.dumps(c.get("actual"), sort_keys=True))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    chains = uniq
    # minority of the assertion among the implementations of the same interface
    for c in chains:
        impls = impl_asserts.get(c["iface"], {})
        try:
            fn = None
            pos_r = None
            for (bb, gdef), rs in impls.items():
                if bb == c["build"] and gdef == c["G"]:
                    pos_r = rs
            have = sum(1 for rs in impls.values() if pos_r and rs & pos_r)
            c["impl_with_assert"], c["impl_total"] = have, len(impls)
        except Exception:                      # noqa: BLE001
            c["impl_with_assert"], c["impl_total"] = None, len(impls)
    complete = [c for c in chains if c["verdict"] in ("满足（守卫）", "候选")]
    fams = sorted({c["family"] for c in complete})
    sites = sorted({c["site"] for c in complete})
    cands = sorted([c for c in chains if c["verdict"] == "候选"],
                   key=lambda c: (c["detail"].get("witness") != "W1", (c["impl_with_assert"] or 0) / max(c["impl_total"] or 1, 1),
                                  c["site"], c["build"]))
    for i, c in enumerate(cands, 1):
        c["cid"] = f"D{i:03d}"
    (HERE / "out").mkdir(exist_ok=True)
    json.dump(asserts_out, open(HERE / "out" / "asserts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with gzip.open(HERE / "out" / "chains.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(chains, fh, ensure_ascii=False)
    json.dump(cands, open(HERE / "out" / "candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    csha = hashlib.sha256((HERE / "out" / "candidates.json").read_bytes()).hexdigest()
    (HERE / "candidates_sha256.txt").write_text(f"{csha}  out/candidates.json\n")
    n_assert = sum(1 for v in asserts_out.values() for a in v["asserts"] if not a.get("skip") and a.get("active"))
    g2 = {"supply": dict(supply), "G_with_body": len(asserts_out), "G_with_param_asserts": sum(1 for v in asserts_out.values()
          if any(not a.get("skip") and a.get("active") for a in v["asserts"])), "param_asserts_active": n_assert,
          "fail_branches": sum(v["fail_branches"] for v in asserts_out.values()),
          "verdicts": dict(Counter(c["verdict"] for c in chains)), "unknown_reasons": dict(Counter(c["reason"] for c in chains if c["verdict"] == "未知")),
          "witness": dict(Counter(c["detail"].get("witness") for c in cands)), "complete_chains": len(complete),
          "families": fams, "sites": len(sites), "by_via": dict(Counter((c["via"][:4], c["verdict"]) for c in chains).most_common()),
          "candidates_sha256": csha}
    g2["by_via"] = {f"{a}|{b}": n for (a, b), n in g2["by_via"].items()}
    g2["pass"] = len(fams) >= 2 and len(sites) >= 6
    save("G2", g2)
    print("G2", json.dumps({k: v for k, v in g2.items() if k != "families"}, ensure_ascii=False))
    print("families", fams)
    # G5 calibration: XA rule B row (powerpc pudp_huge_get_and_clear_full)
    cal = [{k: c.get(k) for k in ("build", "G", "assert", "site", "via", "verdict", "reason")} for c in chains
           if c["iface"] == "pudp_huge_get_and_clear_full"]
    save("G5", {"rows": cal, "n": len(cal)})
    print("G5", json.dumps(cal, ensure_ascii=False)[:1500])


# ------------------------------------------------------------------ G3
def check():
    chains = json.load(gzip.open(HERE / "out" / "chains.json.gz", "rt", encoding="utf-8"))
    complete = [c for c in chains if c["verdict"] in ("满足（守卫）", "候选")]
    rnd = random.Random(20261128)
    sample = rnd.sample(complete, min(20, len(complete)))
    out = []
    for c in sample:
        b = c["build"]
        meta = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        rel, ln = c["G"].rsplit(":", 1)
        fn = func_in_text(src_text(rel), int(ln), c["iface"])
        bm = meta["files"].get(rel)
        bmd = zlib.decompress(bm) if bm is not None else None
        in_body = fn is not None and fn["start_line"] <= c["assert_line"] <= fn["end_line"]
        active = bmd is not None and c["assert_line"] < len(bmd) and bmd[c["assert_line"]] == 1
        # the call and its argument text at the site
        site_rel, site_ln = c["site"].rsplit(":", 1)
        st = strip_cs(src_text(site_rel))
        lines = st.split("\n")
        off = sum(len(x) + 1 for x in lines[:int(site_ln) - 1])
        callee = c["iface"] if c["via"] == "直接" else c["via"][c["via"].find("（") + 1:-1]
        m = re.compile(r"\b" + re.escape(callee) + r"\s*\(").search(st, off, off + 400)
        arg_ok = False
        if m:
            args = split_top(st[m.end():match(st, m.end() - 1)])
            vals = set(norm(a) for a in args)
            arg_ok = all(norm(v) in vals for v in (c.get("actual") or {}).values())
        g_text = src_text(rel).split("\n")[c["assert_line"] - 1]
        assert_ok = c["cond"].split("(")[0].strip("!") in re.sub(r"\s+", "", g_text) or c["assert"].split("(")[0] in g_text
        out.append({"build": b, "G": c["G"], "assert_line": c["assert_line"], "site": c["site"], "via": c["via"],
                    "in_body": in_body, "active": active, "call_found": bool(m), "arg_ok": arg_ok, "assert_text_ok": assert_ok,
                    "ok": in_body and active and bool(m) and arg_ok and assert_ok})
    g3 = {"sampled": len(out), "ok": sum(x["ok"] for x in out), "bad": [x for x in out if not x["ok"]], "pass": all(x["ok"] for x in out)}
    save("G3", g3)
    print("G3", g3["ok"], "/", g3["sampled"])
    for x in g3["bad"]:
        print("  BAD", x)


# ------------------------------------------------------------------ G4
def excerpt(rel, ln, before=4, after=4):
    t = src_text(rel)
    if t is None:
        return ""
    L = t.split("\n")
    return "\n".join(f"{i + 1:5d}  {L[i]}" for i in range(max(0, ln - 1 - before), min(len(L), ln + after)))


def packet():
    cands = json.load(open(HERE / "out" / "candidates.json", encoding="utf-8"))
    tab = json.load(open(CT / "cls3wire_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    known = {(r["file"], r["func"]) for r in tab}
    top = cands[:10]
    (HERE / "review").mkdir(exist_ok=True)
    items = []
    for c in top:
        grel, gln = c["G"].rsplit(":", 1)
        srel, sln = c["site"].rsplit(":", 1)
        fname = c["F"].split(" ")[1]
        items.append({"id": c["cid"], "构建": c["build"], "架构实现": f'{c["iface"]}（{c["G"]}）',
                      "架构侧的检查": f'第 {c["assert_line"]} 行 {c["assert"]}',
                      "架构实现源码": excerpt(grel, c["assert_line"], 10, 3),
                      "公共调用点": f'{c["site"]}，在 {fname}() 里（{c["via"]}）', "实参": c.get("actual"),
                      "公共调用点源码": excerpt(srel, int(sln), 14, 4),
                      "调用点前的守卫": c["detail"].get("guards"), "为什么报出": c["reason"],
                      "在现有主表里": (srel, fname) in known})
    json.dump(items, open(HERE / "review" / "items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("packet", len(items))


def score():
    mine = {x["id"]: x for x in json.load(open(HERE / "claude_labels.json", encoding="utf-8"))}
    cx = {x["id"]: x for x in json.load(open(HERE / "review" / "codex_answers.json", encoding="utf-8"))}
    items = {x["id"]: x for x in json.load(open(HERE / "review" / "items.json", encoding="utf-8"))}
    rows = []
    for i in items:
        a, b = mine.get(i, {}).get("label"), cx.get(i, {}).get("label")
        rows.append({"id": i, "claude": a, "codex": b, "agree": a == b, "new_chain": a == b == "可能" and not items[i]["在现有主表里"]})
    g4 = {"n": len(rows), "agree": sum(r["agree"] for r in rows), "both_possible": sum(r["claude"] == r["codex"] == "可能" for r in rows),
          "new_chains": [r["id"] for r in rows if r["new_chain"]], "rows": rows}
    g4["expand"] = bool(g4["new_chains"])
    save("G4", g4)
    print("G4", json.dumps({k: v for k, v in g4.items() if k != "rows"}, ensure_ascii=False))


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "check": check, "packet": packet, "score": score}[sys.argv[1]]()
