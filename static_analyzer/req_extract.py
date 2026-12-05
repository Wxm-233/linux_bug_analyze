"""Self-contained whole-tree function and explicit-condition requirement extractor.

Converges recvreq_20261129 + recvrole1 extract into a parameterized, deterministic
module with no hardcoded kernel path or cross-round imports.
"""
import bisect
import os
import re
import subprocess
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from . import textutil as TU

DEBUG_MACROS = re.compile(r"^(VM_|VIRTUAL_BUG_ON)")
ARCH_SWITCH = ("__HAVE_ARCH_", "CONFIG_ARCH_HAS_", "CONFIG_HAVE_ARCH_", "ARCH_HAS_")
FAMILY = re.compile(
    r"^(str(len|nlen|cmp|ncmp|casecmp|ncasecmp|chr|rchr|nchr|str|nstr|cpy|ncpy|scpy|lcpy|cat|ncat|lcat|spn|cspn|pbrk|sep|im|chrnul)"
    r"|mem(cmp|cpy|move|set|chr|chr_inv|scan)|bcmp|kstrto\w+|sscanf|sprintf|snprintf|scnprintf"
    r"|(arch_|generic_)?(__)?(test_and_)?(set|clear|change)_bit(_lock)?|(arch_|generic_)?(__)?test_bit\w*"
    r"|find_\w*bit\w*|(__)?ffs|(__)?fls|fls64|__ffs64|hweight\w*|(arch_)?atomic\w*|cmpxchg\w*|xchg\w*)$"
)
ERR_LABEL = re.compile(r"err|fail|bad|inval|abort|nomem|error", re.I)
LOG_CALL = re.compile(r"\b(pr_\w+|printk\w*|dev_\w+|netdev_\w+|WARN\w*)\s*\(")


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


def is_debug_ifs(ifs):
    return any((not neg) and "DEBUG" in cond and kw != "ifndef" for kw, cond, neg in ifs)


def arch_ifs(ifs, name=None):
    for kw, cond, neg in ifs:
        x = None
        c = cond.strip()
        if (kw == "ifndef" and not neg) or (kw == "ifdef" and neg):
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
    m = re.match(r"return\b\s*(.*?)\s*;?$", stmt, re.S)
    if not m:
        return None
    v = m.group(1).strip()
    while v.startswith("(") and TU.match_paren(v, 0) == len(v) - 1:
        v = v[1:-1].strip()
    if v == "":
        return "静默退出"
    if (
        v == "NULL"
        or v.startswith("ERR_PTR")
        or v.startswith("ERR_CAST")
        or re.match(r"-\s*E[A-Z0-9_]*$", v)
        or v == "-1"
    ):
        return "报错退出"
    if v == "0":
        return "报错退出" if rk == "ptr" else (None if rk == "bool" else "静默退出")
    return None


def only_logging(blk):
    t = blk
    for _ in range(50):
        m = LOG_CALL.search(t)
        if not m:
            break
        b = TU.match_paren(t, m.end() - 1)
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
        b = TU.match_paren(t, m.end() - 1)
        if b < 0:
            return False
        t = t[:m.start()] + " " + t[b + 1:]
    t = re.sub(r"\belse\b|[{}\s]", "", t)
    return t in ("return;", "return0;")


def loop_spans(body):
    out = []
    for m in re.finditer(r"\b(for|while)\s*\(", body):
        a = m.end() - 1
        b = TU.match_paren(body, a)
        if b < 0:
            continue
        r = b + 1
        while r < len(body) and body[r] in " \t\n":
            r += 1
        if r >= len(body) or body[r] == ";":
            continue
        if body[r] == "{":
            e = TU.match_paren(body, r, "{", "}")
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
        e = TU.match_paren(body, r, "{", "}")
        if e > 0:
            out.append((r, e))
    return out


def locals_of(body, params):
    loc = set()
    for m in re.finditer(
        r"(?:^|[;{}(])\s*(?:(?:const|static|volatile|unsigned|signed|struct|union|enum|register|long|short)\s+)*"
        r"[A-Za-z_]\w*\s*\**\s*([A-Za-z_]\w*)\s*(?=[=;,\[])",
        body,
    ):
        loc.add(m.group(1))
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*(?:[+\-*/|&^]|<<|>>)?=(?!=)", body):
        loc.add(m.group(1))
    for m in re.finditer(r",\s*\**\s*([A-Za-z_]\w*)\s*(?=[=;,\[])", body):
        loc.add(m.group(1))
    return loc - set(params) - TU.KW


def aliases_of_req(body, params):
    """Legacy recvreq alias matcher (kept exact for requirement extraction parity)."""
    al = {}
    for m in re.finditer(
        r"(?:^|[;{}])\s*(?:(?:const|unsigned|signed|struct|union|long)\s+)*[A-Za-z_]\w*[\s\*]+([A-Za-z_]\w*)\s*=\s*([^;]+);",
        body,
    ):
        rhs = TU.strip_arg(m.group(2))
        if rhs in params:
            al[m.group(1)] = rhs
    return al


def cond_info(cond, params, al, loc):
    c = TU.strip_wrap(cond)
    calls, vars_ = [], []
    for m in TU.IDENT.finditer(c):
        name, s, e = m.group(0), m.start(), m.end()
        pre = c[:s].rstrip()
        if pre.endswith(".") or pre.endswith("->"):
            continue
        nxt = c[e:].lstrip()
        if nxt.startswith("("):
            if name not in TU.KW:
                calls.append(name)
            continue
        if name in TU.KW or name.isupper() or re.match(r"[A-Z_0-9]+$", name):
            continue
        vars_.append(name)
    pidx = sorted({params.index(al.get(v, v)) for v in vars_ if al.get(v, v) in params})
    locs = [v for v in vars_ if al.get(v, v) not in params and v in loc]
    globs = [v for v in vars_ if al.get(v, v) not in params and v not in loc]
    preds = [x for x in calls if x not in TU.WRAP and x not in ("IS_ENABLED", "IS_BUILTIN", "IS_REACHABLE")]
    direct, constp = [], []
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", c):
        if m.group(1) not in preds:
            continue
        b = TU.match_paren(c, m.end() - 1)
        if b < 0:
            continue
        args = [TU.strip_arg(x) for x in TU.split_top(c[m.end():b]) if x.strip()]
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
    return {
        "kind": kind,
        "shape": shape,
        "params": pidx,
        "preds": preds[:4],
        "globals": globs[:4],
        "cond": c[:200],
        "bpreds": (direct if kind == "入参" else constp)[:4],
    }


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
    if name in TU.KW or "=" in pre or re.search(r"\b(struct|union|enum)\s*$", pre.strip()) or pre.strip().endswith(("(", ",")):
        return None
    params = [TU.param_name(p) for p in TU.split_top(h[k + 1:-1])]
    params = [p for p in params if p is not None] if not (len(params) == 1 and params[0] is None) else []
    body = t[i + 1:j]
    boff = i + 1
    sline = line_of(i)
    fifs = ifs[sline - 1] if sline - 1 < len(ifs) else []
    f = {
        "name": name,
        "file": rel,
        "line": sline,
        "end": line_of(j),
        "layer": lay,
        "arch": arch,
        "params": params,
        "ret": ret_kind(pre),
        "static": bool(re.search(r"\bstatic\b", pre)),
        "overridable": arch_ifs(fifs, name),
        "debug_func": is_debug_ifs(fifs) or dbg_file,
        "reqs": [],
        "pass": [],
    }
    loc = locals_of(body, params)
    al = aliases_of_req(body, params)
    if_spans = []
    loops = loop_spans(body)
    for mi in re.finditer(r"\bif\s*\(", body):
        a = mi.end() - 1
        b = TU.match_paren(body, a)
        if b < 0:
            continue
        if_spans.append((a, b))
        cond = body[a + 1:b]
        r = b + 1
        while r < len(body) and body[r] in " \t\n":
            r += 1
        if r < len(body) and body[r] == "{":
            e = TU.match_paren(body, r, "{", "}")
            if e < 0:
                continue
            blk = body[r + 1:e]
            st = TU.last_stmt(blk)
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
            st = body[r:e + 1].strip()
            blk = st
            if st.startswith("if") or st.startswith("{"):
                continue
        if not st:
            continue
        if st.startswith("return"):
            ex = classify_return(st, f["ret"], params)
        elif re.match(r"goto\s+\w+\s*;", st):
            ex = "跳转退出" if ERR_LABEL.search(st[4:]) else None
        elif re.match(r"(BUG|panic)\s*\(", st):
            ex = "断言"
        else:
            continue
        if ex is None or "__builtin_constant_p" in cond:
            continue
        if ex != "断言" and any(s <= mi.start() <= e2 for s, e2 in loops):
            continue
        ci = cond_info(cond, params, al, loc)
        if not ci:
            continue
        if ex == "静默退出" and not (ci["kind"] == "前提" and only_logging(blk)):
            continue
        ln = line_of(boff + mi.start())
        wrapped = bool(re.match(r"\s*(unlikely\s*\(\s*)?(WARN|VM_WARN)", cond))
        f["reqs"].append(dict(
            ci,
            form="条件退出",
            exit=ex,
            warn=wrapped,
            line=ln,
            debug=f["debug_func"] or is_debug_ifs(ifs[ln - 1] if ln - 1 < len(ifs) else []),
        ))
    for ma in TU.ASSERT_RE.finditer(body):
        a = ma.end() - 1
        if any(s <= a <= e for s, e in if_spans):
            continue
        b = TU.match_paren(body, a)
        if b < 0:
            continue
        cond = TU.split_top(body[a + 1:b])[0]
        if "__builtin_constant_p" in cond:
            continue
        ci = cond_info(cond, params, al, loc)
        if not ci:
            continue
        ln = line_of(boff + ma.start())
        f["reqs"].append(dict(
            ci,
            form="断言",
            exit=ma.group(1),
            warn=ma.group(1).startswith(("WARN", "VM_WARN")),
            line=ln,
            debug=f["debug_func"] or bool(DEBUG_MACROS.match(ma.group(1))) or is_debug_ifs(ifs[ln - 1] if ln - 1 < len(ifs) else []),
        ))
    if params:
        al2 = dict(al)
        for mc in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", body):
            cal = mc.group(1)
            if cal in TU.KW or cal in TU.WRAP:
                continue
            a = mc.end() - 1
            b = TU.match_paren(body, a)
            if b < 0:
                continue
            for ai, arg in enumerate(TU.split_top(body[a + 1:b])):
                x = TU.strip_arg(arg)
                x = al2.get(x, x)
                if x in params:
                    f["pass"].append([cal, ai, params.index(x), line_of(boff + mc.start())])
    return f


def parse_file(args):
    root, rel, dbg_file = args
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    lay, arch = TU.layer_of(rel)
    t0 = TU.blank(src)
    t, ifs, defines = TU.preproc(t0)
    nl = [i for i, ch in enumerate(t) if ch == "\n"]
    line_of = lambda off: bisect.bisect_right(nl, off - 1) + 1  # noqa: E731
    funcs, calls_common = [], set()
    d, last_bound, i, n = 0, 0, 0, len(t)
    while i < n:
        ch = t[i]
        if ch == "{":
            if d == 0:
                hdr = t[last_bound:i]
                j = TU.match_paren(t, i, "{", "}")
                if j < 0:
                    break
                f = func_of(hdr, last_bound, t, i, j, rel, lay, arch, line_of, ifs, dbg_file)
                if f:
                    funcs.append(f)
                    if lay == "common":
                        calls_common.update(x for x in re.findall(r"\b([A-Za-z_]\w*)\s*\(", t[i:j]) if x not in TU.KW)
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
        macros.append({
            "name": m["name"],
            "file": rel,
            "line": m["line"],
            "layer": lay,
            "arch": arch,
            "fn": m["fn"],
            "params": m["params"],
            "body": m["body"][:300],
            "overridable": arch_ifs(m["ifs"], m["name"]),
            "debug": is_debug_ifs(m["ifs"]) or dbg_file,
        })
        if lay == "common" and m["fn"]:
            calls_common.update(x for x in re.findall(r"\b([A-Za-z_]\w*)\s*\(", m["body"]) if x not in TU.KW)
    return {"rel": rel, "funcs": funcs, "macros": macros, "calls_common": sorted(calls_common)}


def file_list(root, use_git=None):
    root = Path(root)
    if use_git is None:
        use_git = (root / ".git").exists()
    if use_git:
        rels = subprocess.run(
            ["git", "-C", str(root), "ls-files", "*.c", "*.h"],
            capture_output=True, text=True, check=True,
        ).stdout.split()
    else:
        rels = [
            os.path.relpath(os.path.join(dp, f), root).replace("\\", "/")
            for dp, _, fs in os.walk(root)
            for f in fs if f.endswith((".c", ".h"))
        ]
    return sorted(r for r in rels if TU.layer_of(r)[0])


def build(root, use_git=None, jobs=16):
    rels = file_list(root, use_git=use_git)
    dbg = debug_objs(root, rels)
    tasks = [(str(root), r, r in dbg) for r in rels]
    if jobs <= 1 or len(tasks) < 32:
        res = [r for r in (parse_file(x) for x in tasks) if r]
    else:
        with Pool(jobs) as pool:
            res = [r for r in pool.imap_unordered(parse_file, tasks, chunksize=64) if r]
    res.sort(key=lambda r: r["rel"])
    funcs = [f for r in res for f in r["funcs"]]
    macros = [m for r in res for m in r["macros"]]
    calls_common = set()
    for r in res:
        calls_common.update(r["calls_common"])
    return funcs, macros, calls_common, {"files": len(rels), "debug_files": len(dbg)}


def def_id(x):
    return f'{x["file"]}:{x["line"]}:{x["name"]}'


def analyse(funcs, macros, calls_common):
    holders = list(funcs)
    for m in macros:
        if not m["fn"] or not m["params"]:
            continue
        b = m["body"].strip()
        mm = re.match(r"\(?\s*([A-Za-z_]\w*)\s*\(", b)
        if not mm:
            continue
        a = b.index("(", mm.start(1))
        e = TU.match_paren(b, a)
        if e < 0 or b[e + 1:].strip().strip(")") != "":
            continue
        pas = []
        for ai, arg in enumerate(TU.split_top(b[a + 1:e])):
            x = TU.strip_arg(arg)
            if x in m["params"]:
                pas.append([mm.group(1), ai, m["params"].index(x), m["line"]])
        if pas:
            holders.append(dict(m, params=m["params"], reqs=[], pass_=pas, macro=True))
    for h in holders:
        h.setdefault("pass_", h.get("pass", []))
    by_name = defaultdict(list)
    for h in holders:
        by_name[h["name"]].append(h)

    allreq = []
    for h in holders:
        for r in h["reqs"]:
            r2 = dict(
                r,
                holder=def_id(h),
                holder_name=h["name"],
                holder_file=h["file"],
                holder_layer=h["layer"],
                holder_arch=h["arch"],
                holder_static=h.get("static", False),
                origin=def_id(h),
                origin_layer=h["layer"],
                origin_arch=h["arch"],
                chain=[h["name"]],
                depth=0,
                pos=r["params"],
            )
            allreq.append(r2)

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
                        continue
                    key = (def_id(g), (pi,), r["origin"], r["line"], r["cond"])
                    if key in seen:
                        continue
                    seen.add(key)
                    r2 = dict(
                        r,
                        holder=def_id(g),
                        holder_name=g["name"],
                        holder_file=g["file"],
                        holder_layer=g["layer"],
                        holder_arch=g["arch"],
                        holder_static=g.get("static", False),
                        chain=[g["name"]] + r["chain"],
                        depth=depth,
                        pos=[pi],
                        via_line=ln,
                    )
                    new.append(r2)
        allreq += new
        frontier = new

    archdef = set()
    for x in holders + list(macros):
        if x["layer"] in ("arch", "generic") or x.get("overridable"):
            archdef.add(x["name"])
    common_fixed = {x["name"] for x in holders + list(macros) if x["layer"] == "common" and not x.get("overridable")}
    archdef = {n for n in archdef if n not in common_fixed and not FAMILY.match(n)}

    defs = defaultdict(dict)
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
            continue
        arch_defs = {}
        for a in TU.ARCHS:
            if a in per:
                arch_defs[a] = per[a]
            elif name in generic:
                arch_defs[a] = generic[name]
        if len(arch_defs) < len(TU.ARCHS) or len(per) < 1:
            continue
        ks = {a: set().union(*(keyset.get(d, set()) for d in ds)) for a, ds in arch_defs.items()}
        allk = set().union(*ks.values())
        for k in allk:
            have = sorted(a for a in TU.ARCHS if k in ks[a])
            if 0 < len(have) < len(TU.ARCHS):
                cflag[(name, k)] = {
                    "have": have,
                    "lack": sorted(a for a in TU.ARCHS if k not in ks[a]),
                    "lack_macro_only": sorted(
                        a for a in TU.ARCHS
                        if k not in ks[a] and all(not any(d == def_id(h) for h in by_name[name]) for d in arch_defs[a])
                    ),
                }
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


def slim_funcs(funcs):
    return [{k: f[k] for k in ("name", "file", "line", "end", "params", "layer", "arch", "static")} for f in funcs]


def extract_funcs_and_reqs(src_root, *, use_git=None, jobs=16):
    t0 = time.time()
    funcs, macros, calls_common, meta = build(src_root, use_git=use_git, jobs=jobs)
    meta.update(funcs=len(funcs), macros=len(macros), parse_secs=round(time.time() - t0, 2))
    allreq, cross, _archdef = analyse(funcs, macros, calls_common)
    meta["total_secs"] = round(time.time() - t0, 2)
    return slim_funcs(funcs), allreq, cross, meta
