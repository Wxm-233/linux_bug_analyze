"""recvreq_20261129: requirements extracted from how the receiver uses a resource (criteria 18530ee6...).
Text level over the whole df tree (debug-only code included), no build, no LLM. WSL.

    python3 recvreq.py fixtures | run | sample | targets | g4
"""
import bisect
import gzip
import json
import os
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
GIT = Path("/root/repos/linux")
DF = "df2908090cda368b01ff43709f51890076c56157"
ARCHS = ("riscv", "x86", "arm64", "arm", "powerpc")
SKIP_TOP = {"tools", "scripts", "Documentation", "samples", "usr", "LICENSES"}
OUT = HERE / "out"

KW = {"if", "while", "for", "switch", "return", "sizeof", "do", "else", "case", "goto", "typeof", "__typeof__", "defined",
      "__builtin_expect", "asm", "__asm__", "_Static_assert", "static_assert"}
WRAP = {"unlikely", "likely", "WARN_ON", "WARN_ON_ONCE", "WARN", "WARN_ONCE", "data_race", "READ_ONCE", "__tag_reset"}
ASSERT_RE = re.compile(r"\b(BUG_ON|VM_BUG_ON(?:_PAGE|_FOLIO|_VMA|_MM|_PGFLAGS)?|VIRTUAL_BUG_ON|WARN|WARN_ON|WARN_ON_ONCE|WARN_ONCE|"
                       r"VM_WARN_ON(?:_ONCE)?(?:_PAGE|_FOLIO|_VMA|_MM)?|VM_WARN_ONCE|VM_WARN_ON_ONCE_PAGE)\s*\(")
DEBUG_MACROS = re.compile(r"^(VM_|VIRTUAL_BUG_ON)")
IDENT = re.compile(r"[A-Za-z_]\w*")
CAST = re.compile(r"^\(\s*(?:(?:const|volatile|unsigned|signed|struct|union|enum|long|short)\s+)*[A-Za-z_]\w*[\s\*]*\)\s*")
REPR_WRAP = ("__tag_reset", "untagged_addr")


# ------------------------------------------------------------------ text helpers
def blank(src):
    """comments and string/char literal contents -> spaces (newlines kept)"""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", src[i:j]))
            i = j
        elif c == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                if j < n and src[j] == "\n":
                    break
                j += 1
            out.append(c + re.sub(r"[^\n]", " ", src[i + 1:j]) + (c if j < n else ""))
            i = j + 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def preproc(text):
    """record #if stack per line and #defines; blank directives. returns (text, ifstack_per_line, defines)"""
    lines = text.split("\n")
    stack, per, defines = [], [], []
    i = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.lstrip()
        if s.startswith("#"):
            j = i
            full = ln
            while full.endswith("\\") and j + 1 < len(lines):
                j += 1
                full = full[:-1] + " " + lines[j]
            d = full.strip()[1:].strip()
            m = re.match(r"(\w+)\s*(.*)", d)
            kw, rest = (m.group(1), m.group(2)) if m else ("", "")
            if kw in ("if", "ifdef", "ifndef"):
                stack.append((kw, rest.strip(), False))
            elif kw == "elif" and stack:
                stack[-1] = ("elif", rest.strip(), False)
            elif kw == "else" and stack:
                k0, r0, _ = stack[-1]
                stack[-1] = (k0, r0, True)
            elif kw == "endif" and stack:
                stack.pop()
            elif kw == "define":
                md = re.match(r"([A-Za-z_]\w*)(\(([^)]*)\))?\s*(.*)", rest)
                if md:
                    defines.append({"name": md.group(1), "line": i + 1, "fn": md.group(2) is not None,
                                    "params": [p.strip() for p in (md.group(3) or "").split(",") if p.strip()],
                                    "body": md.group(4).strip(), "ifs": list(stack)})
            for k in range(i, j + 1):
                per.append(list(stack))
                lines[k] = " " * len(lines[k])
            i = j + 1
            continue
        per.append(list(stack))
        i += 1
    return "\n".join(lines), per, defines


def match_paren(t, i, o="(", c=")"):
    """t[i] == o; return index of matching c"""
    d = 0
    for j in range(i, len(t)):
        ch = t[j]
        if ch == o:
            d += 1
        elif ch == c:
            d -= 1
            if d == 0:
                return j
    return -1


def split_top(s):
    out, d, cur = [], 0, []
    for ch in s:
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        if ch == "," and d == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [x.strip() for x in out]


def param_name(p):
    p = p.strip()
    if p in ("void", "...", ""):
        return None
    m = re.search(r"\(\s*\*\s*(\w+)\s*\)", p)
    if m:
        return m.group(1)
    p = re.sub(r"\[[^\]]*\]", "", p)
    ids = IDENT.findall(p)
    return ids[-1] if ids else None


def strip_arg(a):
    a = a.strip()
    for _ in range(6):
        while a.startswith("(") and match_paren(a, 0) == len(a) - 1:
            a = a[1:-1].strip()
        m = CAST.match(a)
        if m and m.end() < len(a):
            a = a[m.end():].strip()
            continue
        hit = False
        for w in REPR_WRAP:
            if a.startswith(w) and a[len(w):].lstrip().startswith("("):
                k = a.index("(", len(w))
                if match_paren(a, k) == len(a) - 1:
                    a = a[k + 1:-1].strip()
                    hit = True
        if not hit:
            break
    return a


def strip_wrap(c):
    c = c.strip()
    for _ in range(6):
        while c.startswith("(") and match_paren(c, 0) == len(c) - 1:
            c = c[1:-1].strip()
        m = re.match(r"(\w+)\s*\(", c)
        if m and m.group(1) in WRAP and match_paren(c, m.end() - 1) == len(c) - 1:
            inner = split_top(c[m.end():-1])
            c = inner[0]
            continue
        break
    return c


NOT_KERNEL = re.compile(r"/boot/|/vdso|/purgatory/|/realmode/|^drivers/firmware/efi/libstub/|^mm/kasan/|^mm/kmsan/|^kernel/kcsan/|^lib/ubsan\.c$")


def layer_of(rel):
    if NOT_KERNEL.search(rel):              # amendment 1 (1): not part of the kernel proper / sanitizer runtimes
        return None, None
    parts = rel.split("/")
    if parts[0] == "arch":
        if len(parts) > 1 and parts[1] in ARCHS:
            return "arch", parts[1]
        return None, None
    if rel.startswith("include/asm-generic/"):
        return "generic", None
    if parts[0] in SKIP_TOP:
        return None, None
    return "common", None


# ------------------------------------------------------------------ makefile debug-only objects
def debug_objs(root, rels):
    dirs = {os.path.dirname(r) for r in rels if r.endswith(".c")}
    out = set()
    for d in dirs:
        mk = Path(root) / d / "Makefile"
        if not mk.exists():
            continue
        txt = mk.read_text(errors="replace").replace("\\\n", " ")
        for m in re.finditer(r"^\s*obj-\$\((CONFIG_\w+)\)\s*[+:]?=\s*(.*)$", txt, re.M):
            if "DEBUG" in m.group(1):
                for o in m.group(2).split():
                    if o.endswith(".o"):
                        out.add(os.path.normpath(os.path.join(d, o[:-2] + ".c")))
    return out


# ------------------------------------------------------------------ per file
def is_debug_ifs(ifs):
    return any((not neg) and "DEBUG" in cond and kw != "ifndef" for kw, cond, neg in ifs)


ARCH_SWITCH = ("__HAVE_ARCH_", "CONFIG_ARCH_HAS_", "CONFIG_HAVE_ARCH_", "ARCH_HAS_")


def arch_ifs(ifs, name=None):
    """amendment 3 (2): overridable only inside a 'not provided' branch on the name itself or on an arch-selection switch"""
    for kw, cond, neg in ifs:
        x = None
        c = cond.strip()
        if kw == "ifndef" and not neg or kw == "ifdef" and neg:
            x = (c.split() or [None])[0]
        elif kw in ("if", "elif") and not neg:
            m = re.match(r"!\s*defined\s*\(?\s*(\w+)\s*\)?\s*$", c)
            x = m.group(1) if m else None
        elif kw == "if" and neg:
            m = re.match(r"defined\s*\(?\s*(\w+)\s*\)?\s*$", c)
            x = m.group(1) if m else None
        if x and (x == name or x.startswith(ARCH_SWITCH)):
            return True
    return False


# amendment 3 (1): families whose semantics are fixed by convention, whatever the arch implementation
FAMILY = re.compile(r"^(str(len|nlen|cmp|ncmp|casecmp|ncasecmp|chr|rchr|nchr|str|nstr|cpy|ncpy|scpy|lcpy|cat|ncat|lcat|spn|cspn|pbrk|sep|im|chrnul)"
                    r"|mem(cmp|cpy|move|set|chr|chr_inv|scan)|bcmp|kstrto\w+|sscanf|sprintf|snprintf|scnprintf"
                    r"|(arch_|generic_)?(__)?(test_and_)?(set|clear|change)_bit(_lock)?|(arch_|generic_)?(__)?test_bit\w*"
                    r"|find_\w*bit\w*|(__)?ffs|(__)?fls|fls64|__ffs64|hweight\w*|(arch_)?atomic\w*|cmpxchg\w*|xchg\w*)$")


def ret_kind(pre):
    p = pre.replace("\n", " ")
    if "*" in p:
        return "ptr"
    if re.search(r"\bbool\b", p):
        return "bool"
    if re.search(r"\bvoid\b", p):
        return "void"
    return "int"


def classify_return(stmt, rk, params):
    """amendment 2 (1b): only error returns and void/0 returns; false, variables and expressions are not requirements"""
    m = re.match(r"return\b\s*(.*?)\s*;?$", stmt, re.S)
    if not m:
        return None
    v = m.group(1).strip()
    while v.startswith("(") and match_paren(v, 0) == len(v) - 1:
        v = v[1:-1].strip()
    if v == "":
        return "静默退出"
    if v == "NULL" or v.startswith("ERR_PTR") or v.startswith("ERR_CAST") or re.match(r"-\s*E[A-Z0-9_]*$", v) or v == "-1":
        return "报错退出"
    if v == "0":
        return "报错退出" if rk == "ptr" else (None if rk == "bool" else "静默退出")
    return None


ERR_LABEL = re.compile(r"err|fail|bad|inval|abort|nomem|error", re.I)
LOG_CALL = re.compile(r"\b(pr_\w+|printk\w*|dev_\w+|netdev_\w+|WARN\w*)\s*\(")


def only_logging(blk):
    """amendment 2 (1b): the exit branch holds nothing but `return;` / `return 0;` and logging"""
    t = blk
    for _ in range(50):
        m = LOG_CALL.search(t)
        if not m:
            break
        b = match_paren(t, m.end() - 1)
        if b < 0:
            return False
        k = b + 1
        while k < len(t) and t[k] in " \t\n":
            k += 1
        if k < len(t) and t[k] == ";":
            k += 1
        t = t[:m.start()] + " " + t[k:]
    for _ in range(20):
        m = re.search(r"\bif\s*\(", t)
        if not m:
            break
        b = match_paren(t, m.end() - 1)
        if b < 0:
            return False
        t = t[:m.start()] + " " + t[b + 1:]
    t = re.sub(r"\belse\b|[{}\s]", "", t)
    return t in ("return;", "return0;")


def loop_spans(body):
    out = []
    for m in re.finditer(r"\b(for|while)\s*\(", body):
        a = m.end() - 1
        b = match_paren(body, a)
        if b < 0:
            continue
        r = b + 1
        while r < len(body) and body[r] in " \t\n":
            r += 1
        if r >= len(body) or body[r] == ";":
            continue                         # do-while tail or empty loop
        if body[r] == "{":
            e = match_paren(body, r, "{", "}")
        else:
            e, dd = r, 0
            while e < len(body):
                if body[e] in "([{":
                    dd += 1
                elif body[e] in ")]}":
                    dd -= 1
                elif body[e] == ";" and dd == 0:
                    break
                e += 1
        if e > 0:
            out.append((r, e))
    for m in re.finditer(r"\bdo\s*\{", body):
        r = m.end() - 1
        e = match_paren(body, r, "{", "}")
        if e > 0:
            out.append((r, e))
    return out


def last_stmt(body):
    """body: block content or a single statement. return its last top-level statement text"""
    d, start, last = 0, 0, None
    for i, ch in enumerate(body):
        if ch in "({[":
            d += 1
        elif ch in ")]}":
            d -= 1
            if ch == "}" and d == 0:
                start = i + 1
        elif ch == ";" and d == 0:
            last = body[start:i + 1].strip()
            start = i + 1
    return last


def locals_of(body, params):
    loc = set()
    for m in re.finditer(r"(?:^|[;{}(])\s*(?:(?:const|static|volatile|unsigned|signed|struct|union|enum|register|long|short)\s+)*"
                         r"[A-Za-z_]\w*\s*\**\s*([A-Za-z_]\w*)\s*(?=[=;,\[])", body):
        loc.add(m.group(1))
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*(?:[+\-*/|&^]|<<|>>)?=(?!=)", body):
        loc.add(m.group(1))
    for m in re.finditer(r",\s*\**\s*([A-Za-z_]\w*)\s*(?=[=;,\[])", body):
        loc.add(m.group(1))
    return loc - set(params) - KW


def aliases_of(body, params):
    al = {}
    for m in re.finditer(r"(?:^|[;{}])\s*(?:(?:const|unsigned|signed|struct|union|long)\s+)*[A-Za-z_]\w*[\s\*]+([A-Za-z_]\w*)\s*=\s*([^;]+);", body):
        rhs = strip_arg(m.group(2))
        if rhs in params:
            al[m.group(1)] = rhs
    return al


def cond_info(cond, params, al, loc):
    c = strip_wrap(cond)
    calls, vars_ = [], []
    for m in IDENT.finditer(c):
        name, s, e = m.group(0), m.start(), m.end()
        pre = c[:s].rstrip()
        if pre.endswith(".") or pre.endswith("->"):
            continue
        nxt = c[e:].lstrip()
        if nxt.startswith("("):
            if name not in KW:
                calls.append(name)
            continue
        if name in KW or name.isupper() or re.match(r"[A-Z_0-9]+$", name):
            continue
        vars_.append(name)
    pidx = sorted({params.index(al.get(v, v)) for v in vars_ if al.get(v, v) in params})
    locs = [v for v in vars_ if al.get(v, v) not in params and v in loc]
    globs = [v for v in vars_ if al.get(v, v) not in params and v not in loc]
    preds = [x for x in calls if x not in WRAP and x not in ("IS_ENABLED", "IS_BUILTIN", "IS_REACHABLE")]
    # amendment 1 (3): predicates applied to the parameter itself, and predicates with no / constant-only arguments
    direct, constp = [], []
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", c):
        if m.group(1) not in preds:
            continue
        b = match_paren(c, m.end() - 1)
        if b < 0:
            continue
        args = [strip_arg(x) for x in split_top(c[m.end():b]) if x.strip()]
        if any(al.get(x, x) in params for x in args):
            direct.append(m.group(1))
        if all(re.fullmatch(r"[A-Z_0-9]+|\d+[uUlL]*|0x[0-9a-fA-F]+[uUlL]*", x) for x in args):
            constp.append(m.group(1))
    if pidx:
        kind = "入参"
        v = next(x for x in vars_ if al.get(x, x) in params)
        vv = re.escape(v)
        if re.fullmatch(rf"!\s*{vv}|{vv}\s*==\s*NULL|NULL\s*==\s*{vv}", c):
            shape = "判空"
        elif re.match(r"IS_ERR(_OR_NULL)?\s*\(", c):
            shape = "错误指针"
        elif re.search(r"IS_ALIGNED|PAGE_ALIGNED|offset_in_page|&\s*~?\s*\(?\s*[A-Z\w]*MASK|&\s*\(?\s*[A-Z_]*SIZE\s*-\s*1", c):
            shape = "对齐"
        elif preds:
            shape = "谓词"
        elif re.search(r"[<>]=?", c.replace("->", "")):
            shape = "范围"
        else:
            shape = "其他"
    elif locs:
        return None
    else:
        kind = "前提"
        if preds:
            shape = "前提谓词"
        elif globs:
            shape = "前提全局变量"
        elif "IS_ENABLED" in calls or "CONFIG_" in c:
            shape = "配置"
        else:
            return None
    return {"kind": kind, "shape": shape, "params": pidx, "preds": preds[:4], "globals": globs[:4], "cond": c[:200],
            "bpreds": (direct if kind == "入参" else constp)[:4]}


def parse_file(args):
    root, rel, dbg_file = args
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    lay, arch = layer_of(rel)
    t0 = blank(src)
    t, ifs, defines = preproc(t0)
    nl = [i for i, ch in enumerate(t) if ch == "\n"]
    line_of = lambda off: bisect.bisect_right(nl, off - 1) + 1  # noqa: E731
    funcs, calls_common = [], set()
    d, last_bound, i, n = 0, 0, 0, len(t)
    while i < n:
        ch = t[i]
        if ch == "{":
            if d == 0:
                hdr = t[last_bound:i]
                j = match_paren(t, i, "{", "}")
                if j < 0:
                    break
                f = func_of(hdr, last_bound, t, i, j, rel, lay, arch, line_of, ifs, dbg_file)
                if f:
                    funcs.append(f)
                    if lay == "common":
                        calls_common.update(x for x in re.findall(r"\b([A-Za-z_]\w*)\s*\(", t[i:j]) if x not in KW)
                i = j + 1
                last_bound = i
                continue
            d += 1
        elif ch == "}":
            d -= 1
        elif ch == ";" and d == 0:
            last_bound = i + 1
        i += 1
    macros = []
    for m in defines:
        macros.append({"name": m["name"], "file": rel, "line": m["line"], "layer": lay, "arch": arch, "fn": m["fn"],
                       "params": m["params"], "body": m["body"][:300],
                       "overridable": arch_ifs(m["ifs"], m["name"]), "debug": is_debug_ifs(m["ifs"]) or dbg_file})
        if lay == "common" and m["fn"]:
            calls_common.update(x for x in re.findall(r"\b([A-Za-z_]\w*)\s*\(", m["body"]) if x not in KW)
    return {"rel": rel, "funcs": funcs, "macros": macros, "calls_common": sorted(calls_common)}


def func_of(hdr, hoff, t, i, j, rel, lay, arch, line_of, ifs, dbg_file):
    h = hdr.rstrip()
    for _ in range(6):
        m = re.search(r"(?:\b__\w+\s*(?:\([^()]*(?:\([^()]*\)[^()]*)*\))?|\bconst)\s*$", h)
        if m and m.start() > 0 and h[:m.start()].rstrip().endswith(")"):
            h = h[:m.start()].rstrip()
        else:
            break
    if not h.endswith(")"):
        return None
    d, k = 0, len(h) - 1
    while k >= 0:
        if h[k] == ")":
            d += 1
        elif h[k] == "(":
            d -= 1
            if d == 0:
                break
        k -= 1
    if k <= 0:
        return None
    m = re.search(r"([A-Za-z_]\w*)\s*$", h[:k])
    if not m:
        return None
    name, pre = m.group(1), h[:m.start()]
    if name in KW or "=" in pre or re.search(r"\b(struct|union|enum)\s*$", pre.strip()) or pre.strip().endswith(("(", ",")):
        return None
    params = [param_name(p) for p in split_top(h[k + 1:-1])]
    params = [p for p in params if p is not None] if not (len(params) == 1 and params[0] is None) else []
    body = t[i + 1:j]
    boff = i + 1
    start = line_of(hoff + len(hdr) - len(hdr.lstrip()))
    sline = line_of(i)
    fifs = ifs[sline - 1] if sline - 1 < len(ifs) else []
    f = {"name": name, "file": rel, "line": sline, "end": line_of(j), "layer": lay, "arch": arch, "params": params,
         "ret": ret_kind(pre), "static": bool(re.search(r"\bstatic\b", pre)), "overridable": arch_ifs(fifs, name), "debug_func": is_debug_ifs(fifs) or dbg_file,
         "reqs": [], "pass": []}
    loc = locals_of(body, params)
    al = aliases_of(body, params)
    if_spans = []
    loops = loop_spans(body)
    for mi in re.finditer(r"\bif\s*\(", body):
        a = mi.end() - 1
        b = match_paren(body, a)
        if b < 0:
            continue
        if_spans.append((a, b))
        cond = body[a + 1:b]
        r = b + 1
        while r < len(body) and body[r] in " \t\n":
            r += 1
        if r < len(body) and body[r] == "{":
            e = match_paren(body, r, "{", "}")
            if e < 0:
                continue
            blk = body[r + 1:e]
            st = last_stmt(blk)
        else:
            e = r
            dd = 0
            while e < len(body):
                if body[e] in "([{":
                    dd += 1
                elif body[e] in ")]}":
                    dd -= 1
                elif body[e] == ";" and dd == 0:
                    break
                e += 1
            st = body[r:e + 1].strip()
            blk = st
            if st.startswith("if") or st.startswith("{"):
                continue
        if not st:
            continue
        if st.startswith("return"):
            ex = classify_return(st, f["ret"], params)
        elif re.match(r"goto\s+\w+\s*;", st):
            ex = "跳转退出" if ERR_LABEL.search(st[4:]) else None      # amendment 2: error labels only
        elif re.match(r"(BUG|panic)\s*\(", st):
            ex = "断言"
        else:
            continue
        if ex is None or "__builtin_constant_p" in cond:
            continue
        if ex != "断言" and any(s <= mi.start() <= e2 for s, e2 in loops):
            continue                                                      # amendment 2: exits inside loops
        ci = cond_info(cond, params, al, loc)
        if not ci:
            continue
        if ex == "静默退出" and not (ci["kind"] == "前提" and only_logging(blk)):
            continue                                                      # amendment 2: silent exits only for premises
        ln = line_of(boff + mi.start())
        wrapped = bool(re.match(r"\s*(unlikely\s*\(\s*)?(WARN|VM_WARN)", cond))
        f["reqs"].append(dict(ci, form="条件退出", exit=ex, warn=wrapped, line=ln,
                              debug=f["debug_func"] or is_debug_ifs(ifs[ln - 1] if ln - 1 < len(ifs) else [])))
    for ma in ASSERT_RE.finditer(body):
        a = ma.end() - 1
        if any(s <= a <= e for s, e in if_spans):
            continue
        b = match_paren(body, a)
        if b < 0:
            continue
        cond = split_top(body[a + 1:b])[0]
        if "__builtin_constant_p" in cond:
            continue
        ci = cond_info(cond, params, al, loc)
        if not ci:
            continue
        ln = line_of(boff + ma.start())
        f["reqs"].append(dict(ci, form="断言", exit=ma.group(1), warn=ma.group(1).startswith(("WARN", "VM_WARN")), line=ln,
                              debug=f["debug_func"] or bool(DEBUG_MACROS.match(ma.group(1))) or is_debug_ifs(ifs[ln - 1] if ln - 1 < len(ifs) else [])))
    if params:
        al2 = dict(al)
        for mc in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", body):
            cal = mc.group(1)
            if cal in KW or cal in WRAP:
                continue
            a = mc.end() - 1
            b = match_paren(body, a)
            if b < 0:
                continue
            for ai, arg in enumerate(split_top(body[a + 1:b])):
                x = strip_arg(arg)
                x = al2.get(x, x)
                if x in params:
                    f["pass"].append([cal, ai, params.index(x), line_of(boff + mc.start())])
    return f


# ------------------------------------------------------------------ whole tree
def file_list(root, git):
    if git:
        rels = subprocess.run(["git", "-C", str(root), "ls-files", "*.c", "*.h"], capture_output=True, text=True, check=True).stdout.split()
    else:
        rels = [os.path.relpath(os.path.join(dp, f), root).replace("\\", "/") for dp, _, fs in os.walk(root) for f in fs if f.endswith((".c", ".h"))]
    return sorted(r for r in rels if layer_of(r)[0])


def build(root, git=True, j=16):
    rels = file_list(root, git)
    dbg = debug_objs(root, rels)
    with Pool(j) as pool:
        res = [r for r in pool.imap_unordered(parse_file, [(str(root), r, r in dbg) for r in rels], chunksize=64) if r]
    funcs = [f for r in res for f in r["funcs"]]
    macros = [m for r in res for m in r["macros"]]
    calls_common = set()
    for r in res:
        calls_common.update(r["calls_common"])
    return funcs, macros, calls_common, {"files": len(rels), "debug_files": len(dbg)}


def def_id(x):
    return f'{x["file"]}:{x["line"]}:{x["name"]}'


def analyse(funcs, macros, calls_common):
    # forwarding macros become holders with one pass edge
    holders = list(funcs)
    for m in macros:
        if not m["fn"] or not m["params"]:
            continue
        b = m["body"].strip()
        mm = re.match(r"\(?\s*([A-Za-z_]\w*)\s*\(", b)
        if not mm:
            continue
        a = b.index("(", mm.start(1))
        e = match_paren(b, a)
        if e < 0 or b[e + 1:].strip().strip(")") != "":
            continue
        pas = []
        for ai, arg in enumerate(split_top(b[a + 1:e])):
            x = strip_arg(arg)
            if x in m["params"]:
                pas.append([mm.group(1), ai, m["params"].index(x), m["line"]])
        if pas:
            holders.append(dict(m, params=m["params"], reqs=[], pass_=pas, macro=True))
    for h in holders:
        h.setdefault("pass_", h.get("pass", []))
    by_name = defaultdict(list)
    for h in holders:
        by_name[h["name"]].append(h)
    # own requirements
    allreq = []
    for h in holders:
        for r in h["reqs"]:
            r2 = dict(r, holder=def_id(h), holder_name=h["name"], holder_file=h["file"], holder_layer=h["layer"], holder_arch=h["arch"],
                      holder_static=h.get("static", False), origin=def_id(h), origin_layer=h["layer"], origin_arch=h["arch"], chain=[h["name"]], depth=0, pos=r["params"])
            allreq.append(r2)
    req_by_holder = defaultdict(list)
    for r in allreq:
        req_by_holder[r["holder"]].append(r)
    # propagate (param requirements only), depth <= 3
    seen = {(r["holder"], tuple(r["pos"]), r["origin"], r["line"], r["cond"]) for r in allreq}
    frontier = [r for r in allreq if r["kind"] == "入参"]
    for depth in (1, 2, 3):
        new = []
        idx = defaultdict(list)
        for r in frontier:
            idx[r["holder_name"]].append(r)
        for g in holders:
            for cal, ai, pi, ln in g["pass_"]:
                for r in idx.get(cal, ()):
                    if ai not in r["pos"]:
                        continue
                    if g["layer"] == "arch" and r["holder_layer"] == "arch" and r["holder_arch"] != g["arch"]:
                        continue
                    if g["layer"] != "arch" and r["holder_layer"] == "arch" and g["name"] == r["holder_name"]:
                        continue
                    if r["holder_static"] and r["holder_file"].endswith(".c") and r["holder_file"] != g["file"]:
                        continue            # amendment 1 (2): a static function is visible only in its own file
                    key = (def_id(g), (pi,), r["origin"], r["line"], r["cond"])
                    if key in seen:
                        continue
                    seen.add(key)
                    r2 = dict(r, holder=def_id(g), holder_name=g["name"], holder_file=g["file"], holder_layer=g["layer"], holder_arch=g["arch"],
                              holder_static=g.get("static", False), chain=[g["name"]] + r["chain"], depth=depth, pos=[pi], via_line=ln)
                    new.append(r2)
        allreq += new
        frontier = new
    for r in allreq:
        req_by_holder[r["holder"]]  # noqa: B018
    # arch-defined names
    archdef = set()
    for x in holders + [m for m in macros]:
        if x["layer"] in ("arch", "generic") or x.get("overridable"):
            archdef.add(x["name"])
    # amendment 3 (3): a name with a non-overridable common definition is not arch-defined; (1) convention families
    common_fixed = {x["name"] for x in holders + macros if x["layer"] == "common" and not x.get("overridable")}
    archdef = {n for n in archdef if n not in common_fixed and not FAMILY.match(n)}
    # (c) cross-arch comparison of requirement keys
    defs = defaultdict(dict)       # name -> arch -> [def ids]
    generic = defaultdict(list)
    for x in holders + [m for m in macros if m["fn"]]:
        if x["layer"] == "arch":
            defs[x["name"]].setdefault(x["arch"], []).append(def_id(x))
        elif x["layer"] == "generic" or x.get("overridable"):
            generic[x["name"]].append(def_id(x))
    keyset = defaultdict(set)
    for r in allreq:
        k = (r["kind"], tuple(r["pos"]) if r["kind"] == "入参" else (), r["shape"], tuple(r["preds"][:1]))
        keyset[r["holder"]].add(k)
    cflag = {}
    for name, per in defs.items():
        if re.fullmatch(r"[A-Z0-9_]+", name):
            continue                         # amendment 2: macro-generated names (SYSCALL_DEFINE1 ...) are not compared
        arch_defs = {}
        for a in ARCHS:
            if a in per:
                arch_defs[a] = per[a]
            elif name in generic:
                arch_defs[a] = generic[name]
        if len(arch_defs) < len(ARCHS) or len(per) < 1:
            continue
        ks = {a: set().union(*(keyset.get(d, set()) for d in ds)) for a, ds in arch_defs.items()}
        allk = set().union(*ks.values())
        for k in allk:
            have = sorted(a for a in ARCHS if k in ks[a])
            if 0 < len(have) < len(ARCHS):
                cflag[(name, k)] = {"have": have, "lack": sorted(a for a in ARCHS if k not in ks[a]),
                                    "lack_macro_only": sorted(a for a in ARCHS if k not in ks[a] and all(not any(d == def_id(h) for h in by_name[name]) for d in arch_defs[a]))}
    cross = []
    for r in allreq:
        if r["shape"] == "配置":
            continue
        flags = []
        if r["origin_layer"] in ("arch", "generic") and (r["holder_layer"] == "common" or r["holder_name"] in calls_common):
            flags.append("a")
        if r["holder_layer"] == "common" and any(p in archdef for p in r.get("bpreds", [])):
            flags.append("b")
        k = (r["kind"], tuple(r["pos"]) if r["kind"] == "入参" else (), r["shape"], tuple(r["preds"][:1]))
        c = cflag.get((r["holder_name"], k))
        if c and r["holder_layer"] in ("arch", "generic"):
            flags.append("c")
            r = dict(r, c_have=c["have"], c_lack=c["lack"])
        if flags:
            cross.append(dict(r, flags=flags))
    return allreq, cross, archdef


def g1_stats(allreq, cross, meta):
    C = lambda it: dict(Counter(it).most_common())  # noqa: E731
    own = [r for r in allreq if r["depth"] == 0]
    return {"meta": meta, "reqs_total": len(allreq), "own": len(own), "inherited": len(allreq) - len(own),
            "by_kind": C(r["kind"] for r in allreq), "by_shape": C(r["shape"] for r in allreq), "by_exit": C(r["exit"] for r in allreq),
            "by_form": C(r["form"] for r in allreq), "debug_only": sum(1 for r in allreq if r["debug"]),
            "by_layer": C(f'{r["holder_layer"]}' for r in allreq),
            "cross_total": len(cross), "cross_flags": C(f for r in cross for f in r["flags"]),
            "cross_flag_combo": C("".join(r["flags"]) for r in cross), "cross_by_shape": C(r["shape"] for r in cross),
            "cross_by_kind": C(r["kind"] for r in cross), "cross_debug_only": sum(1 for r in cross if r["debug"]),
            "cross_inherited": sum(1 for r in cross if r["depth"] > 0),
            "cross_holders": len({r["holder"] for r in cross})}


# ------------------------------------------------------------------ steps
def run():
    t0 = time.time()
    funcs, macros, calls_common, meta = build(GIT, True)
    meta.update(funcs=len(funcs), macros=len(macros), common_call_names=len(calls_common), parse_secs=round(time.time() - t0))
    allreq, cross, archdef = analyse(funcs, macros, calls_common)
    meta["total_secs"] = round(time.time() - t0)
    OUT.mkdir(exist_ok=True)
    with gzip.open(OUT / "reqs.json.gz", "wt") as fh:
        json.dump(allreq, fh, ensure_ascii=False)
    json.dump(cross, open(OUT / "cross.json", "w", encoding="utf-8"), ensure_ascii=False)
    g = g1_stats(allreq, cross, meta)
    json.dump(g, open(OUT / "g1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(g, ensure_ascii=False, indent=1))


def sample():
    cross = json.load(open(OUT / "cross.json", encoding="utf-8"))
    rnd = random.Random(20261201)            # amendment 3: new seed
    pick = rnd.sample(range(len(cross)), 30)
    rows = []
    for n, i in enumerate(pick, 1):
        r = cross[i]
        rows.append({"no": n, "idx": i, "flags": r["flags"], "holder": r["holder"], "chain": r["chain"], "origin": r["origin"],
                     "line": r["line"], "kind": r["kind"], "shape": r["shape"], "form": r["form"], "exit": r["exit"],
                     "pos": r["pos"], "preds": r["preds"], "cond": r["cond"], "debug": r["debug"],
                     "c_have": r.get("c_have"), "c_lack": r.get("c_lack")})
    json.dump(rows, open(HERE / "sample.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows:
        print(r["no"], "".join(r["flags"]), r["holder"], "<-", "/".join(r["chain"]), "|", r["origin"], r["line"], r["kind"], r["shape"],
              r["exit"], r["pos"], "|", r["cond"][:100], "| dbg" if r["debug"] else "", r.get("c_have") or "")


TARGETS = [
    {"id": "T1", "positive": "9c500835f279", "holders": ["sg_set_buf", "sg_init_one"], "pred": "virt_addr_valid", "kind": "入参", "flag": "b", "arch": None},
    {"id": "T2", "positive": "2e2713ae1a05", "holders": ["__virt_to_phys", "virt_to_phys"], "pred": "__is_lm_address", "kind": "入参", "flag": "a", "arch": "arm64", "flag_c": "virt_to_phys"},
    {"id": "T3", "positive": "532b53cebe58", "holders": ["set_direct_map_invalid_noflush", "set_direct_map_default_noflush"], "pred": "can_set_direct_map", "kind": "前提", "flag": "a", "arch": "arm64", "flag_c": "set_direct_map_invalid_noflush"},
    {"id": "T4", "positive": "b02019169284", "holders": ["hugetlb_init"], "pred": "hugepages_supported", "kind": "前提", "flag": "b", "arch": None},
]


def targets():
    allreq = json.load(gzip.open(OUT / "reqs.json.gz", "rt"))
    cross = json.load(open(OUT / "cross.json", encoding="utf-8"))
    res = []
    for t in TARGETS:
        e = {"id": t["id"], "positive": t["positive"], "per_holder": {}}
        ok = False                          # amendment 1 (4): the flag is required of the requirement (any holder), not of every holder
        for h in t["holders"]:
            rs = [r for r in allreq if r["holder_name"] == h and t["pred"] in r["preds"] and r["kind"] == t["kind"]
                  and (t["arch"] is None or r["holder_arch"] == t["arch"])]
            cs = [r for r in cross if r["holder_name"] == h and t["pred"] in r["preds"] and r["kind"] == t["kind"]
                  and (t["arch"] is None or r["holder_arch"] == t["arch"])]
            flags = sorted({f for r in cs for f in r["flags"]})
            e["per_holder"][h] = {"extracted": len(rs), "in_cross": len(cs), "flags": flags,
                                  "rows": [{k: r.get(k) for k in ("holder", "chain", "line", "shape", "exit", "debug", "cond", "c_have", "c_lack")} for r in (cs or rs)[:3]]}
            if rs and t["flag"] in flags:
                ok = True
        e["all_holders_extracted"] = all(x["extracted"] for x in e["per_holder"].values())
        ok = ok and e["all_holders_extracted"]
        if t.get("flag_c"):
            fc = e["per_holder"].get(t["flag_c"], {}).get("flags", [])
            e["flag_c_ok"] = "c" in fc
            ok = ok and e["flag_c_ok"]
        e["ok"] = ok
        res.append(e)
    json.dump(res, open(HERE / "targets.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


def g4():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    res = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "pass": head == DF and not st,
           "at": time.strftime("%F %T")}
    p = HERE / "g4.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(res)
    json.dump(d, open(p, "w"), indent=1)
    print(res)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    step = sys.argv[1]
    if step == "fixtures":
        import fixtures as FX
        FX.main(sys.modules[__name__])
    else:
        {"run": run, "sample": sample, "targets": targets, "g4": g4}[step]()
