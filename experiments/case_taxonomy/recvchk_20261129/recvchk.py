"""recvchk_20261129: sender-side checks against the receiver requirements of recvreq (criteria d6a0679e...).
A: address-class requirements vs. non-linear sources; B1: silent premises not established; B2: premise-guarded operations
called elsewhere without the premise. Text level, no build, no LLM. Imports recvreq read-only. WSL.

    python3 recvchk.py fixtures | df | parent <rev> | recall | sample | g4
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
sys.path.insert(0, str(CT / "recvreq_20261129"))
import recvreq as R  # noqa: E402

GIT = R.GIT
DF = R.DF
OUT = HERE / "out"
WORK = Path("/root/work/recvchk")
SET = CT / "heldout2_20261119" / "set_analysis.json"       # analysis set only
TARGETS = {"9c500835f279": "T1", "2e2713ae1a05": "T2", "532b53cebe58": "T3", "b02019169284": "T4"}

ADDR_PREDS = {"virt_addr_valid", "__virt_addr_valid", "__is_lm_address", "is_linear_mapping", "slow_virt_to_phys", "is_vmalloc_addr",
              "is_kernel_addr", "phys_addr_valid", "__phys_addr_valid", "virt_to_pfn_valid"}
ADDR_COND = re.compile(r"\b(PAGE_OFFSET|high_memory|VMALLOC_START)\b")
SEED = re.compile(r"^(kmap|kmap_atomic|kmap_local_page|kmap_local_folio|kmap_local_page_try_from_panic|vmap|vm_map_ram"     # amendment 1 (1)
                  r"|v[mz]alloc(_node|_user|_32|_32_user|_huge|_array)?|vcalloc|__vmalloc(_node|_node_range)?"
                  r"|kv[mz]alloc(_node|_array)?|kvcalloc|kvrealloc|(devm_)?ioremap(_wc|_uc|_cache|_prot|_np|_wt|_encrypted)?"
                  r"|(devm_)?memremap|execmem_alloc|module_alloc)(_noprof)?$")
KMAP = re.compile(r"^kmap")
FIELD_CAP = 100
AMEND2 = True         # criteria_amendment2: B1 off, globals arrays only, function pointers by struct type
AMEND3 = True         # criteria_amendment3: A only; paths, arch filter, physical-address predicates out, per-file globals
if AMEND3:
    ADDR_PREDS = ADDR_PREDS - {"phys_addr_valid", "__phys_addr_valid"}
ALL5 = frozenset(("riscv", "x86", "arm64", "arm", "powerpc"))
SRC_ARCHS = {"img": frozenset(("arm64", "riscv")), "kmap": frozenset(("arm", "powerpc", "x86")), "any": ALL5}
NL_OK = {"vfree": 0, "kvfree": 0, "vunmap": 0, "vm_unmap_ram": 0, "iounmap": 0, "memunmap": 0, "dma_free_coherent": 2,
         "dma_free_attrs": 2, "kvfree_sensitive": 0}       # amendment 3a: is_vmalloc_addr / is_vmalloc_or_module_addr removed
ARCH_TOK = [(re.compile(r"^(PPC\w*|POWERPC\w*)$"), {"powerpc"}), (re.compile(r"^X86\w*$"), {"x86"}),
            (re.compile(r"^ARM64\w*$"), {"arm64"}), (re.compile(r"^ARM$"), {"arm"}), (re.compile(r"^RISCV\w*$"), {"riscv"}),
            (re.compile(r"^ARCH_(?!HAS|SUPPORTS|WANT|MIGHT|ENABLE|USE|INLINE|DMA|MMAP|SPARSEMEM|PROC|KEEP|CORRECT|SELECT|FLATMEM|HIBERNATION"
                        r"|SUSPEND|STACKWALK|NO_|FORCE|SPLIT|HAVE|MAY|BINFMT|CLOCKSOURCE|USES|SPARSE|MHP|ENABLE)\w+$"), {"arm", "arm64"}),
            (re.compile(r"^(PARISC|M68K|ATARI|AMIGA|MAC|S390|MIPS\w*|SPARC\w*|SUPERH|SH|ALPHA|LOONGARCH|XTENSA|MICROBLAZE|NIOS2|OPENRISC"
                        r"|CSKY|HEXAGON|UML|IA64|ARC)$"), set())]
X_CAP = 20
CALL_RE = re.compile(r"\b([A-Za-z_]\w*)\s*\(")
FIELD_CALL = re.compile(r"(?:->|\.)\s*([A-Za-z_]\w*)\s*\(")
ASSIGN = re.compile(r"([A-Za-z_][\w\.\[\]]*(?:\s*->\s*[A-Za-z_]\w*(?:\[[^\]]*\])?)*)\s*=(?!=)\s*([^;]+);")


# ------------------------------------------------------------------ per-file parsing shared by both passes
def functions(root, rel):
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    lay, arch = R.layer_of(rel)
    t, ifs, defines = R.preproc(R.blank(src))
    nl = [i for i, ch in enumerate(t) if ch == "\n"]
    line_of = lambda off: bisect.bisect_right(nl, off - 1) + 1  # noqa: E731
    out, tops = [], []
    d, last, i, n = 0, 0, 0, len(t)
    while i < n:
        ch = t[i]
        if ch == "{" and d == 0:
            j = R.match_paren(t, i, "{", "}")
            if j < 0:
                break
            hdr = t[last:i]
            f = func_head(hdr)
            if f:
                out.append(dict(f, file=rel, layer=lay, arch=arch, line=line_of(i), body=t[i + 1:j], boff=i + 1))
            else:
                tops.append(("{", hdr, t[i + 1:j]))
            i = j + 1
            last = i
            continue
        if ch == "{":
            d += 1
        elif ch == "}":
            d -= 1
        elif ch == ";" and d == 0:
            tops.append((";", t[last:i], None))
            last = i + 1
        i += 1
    return {"t": t, "funcs": out, "tops": tops, "line_of": line_of, "lay": lay}


def func_head(hdr):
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
    if name in R.KW or "=" in pre or re.search(r"\b(struct|union|enum)\s*$", pre.strip()) or pre.strip().endswith(("(", ",")):
        return None
    raw = R.split_top(h[k + 1:-1])
    ps = [R.param_name(p) for p in raw]
    ps = [p for p in ps if p is not None] if not (len(ps) == 1 and ps[0] is None) else []
    ptypes = {}
    for p in raw:                                   # amendment 2 (3): struct types of parameters
        m = re.search(r"\bstruct\s+(\w+)\s*[\*\s]*(?:const\s+)?\b(\w+)\s*$", p)
        if m:
            ptypes[m.group(2)] = m.group(1)
    return {"name": name, "params": ps, "ptypes": ptypes}


def globals_of(tops):
    g, ext, arr, ext_any = set(), set(), set(), set()
    for kind, s, _body in tops:
        s = s.strip()
        if not s or s.startswith(("typedef", "#")):
            continue
        if kind == "{":
            if "=" in s and "(" not in s.split("=", 1)[0]:       # initialised struct / array global
                m = re.search(r"([A-Za-z_]\w*)\s*((?:\[[^\]]*\])*)\s*$", s.split("=", 1)[0])
                if m and m.group(1) not in R.KW:
                    g.add(m.group(1))
                    if m.group(2):
                        arr.add(m.group(1))
            continue
        if re.match(r"extern\b", s):
            m = re.search(r"\b([A-Za-z_]\w*)\s*\[\s*\]\s*$", s)
            if m:
                ext.add(m.group(1))
                continue
        head = s.split("=", 1)[0]
        if "(" in head:
            continue
        for decl in R.split_top(s):
            dm = re.search(r"([A-Za-z_]\w*)\s*((?:\[[^\]]*\])*)\s*$", decl.split("=", 1)[0].strip(), re.S)
            if dm and dm.group(1) not in R.KW:
                g.add(dm.group(1))
                if dm.group(2):
                    arr.add(dm.group(1))
                if s.startswith("extern"):
                    ext_any.add(dm.group(1))
    return g, ext, arr, ext_any


MEMBERS = {}          # struct name -> {member: struct type}   (amendment 2 (3))


def local_types(body, ptypes):
    v = dict(ptypes)
    for m in re.finditer(r"\bstruct\s+(\w+)\s*\**\s*(\w+)\s*(?=[=;,\[])", body):
        v.setdefault(m.group(2), m.group(1))
    return v


def resolve(recv, vtypes):
    toks = re.split(r"\s*(?:->|\.)\s*", re.sub(r"\[[^\]]*\]", "", recv.strip()))
    if not toks or not re.fullmatch(r"[A-Za-z_]\w*", toks[0]):
        return None
    T = vtypes.get(toks[0])
    for m in toks[1:]:
        if T is None:
            return None
        T = MEMBERS.get(T, {}).get(m)
    return T


def members_file(args):
    root, rel = args
    P = functions(root, rel)
    if P is None:
        return None
    mem, tinit = {}, []
    for kind, hdr, body in P["tops"]:
        if kind != "{":
            continue
        h = hdr.strip()
        m = re.search(r"\bstruct\s+(\w+)\s*$", h)
        if m:
            d = {}
            for decl in body.split(";"):
                dm = re.search(r"\bstruct\s+(\w+)\s*[\*\s]*(?:const\s+)?\b(\w+)\s*(?:\[[^\]]*\])*\s*$", decl)
                if dm:
                    d[dm.group(2)] = dm.group(1)
            if d:
                mem.setdefault(m.group(1), {}).update(d)
            continue
        m = re.search(r"\bstruct\s+(\w+)\s+[\w\s\*]*?\b[A-Za-z_]\w*\s*(?:\[[^\]]*\])*\s*=\s*$", h)
        if m:
            for fm in re.finditer(r"\.\s*([A-Za-z_]\w*)\s*=\s*&?\s*([A-Za-z_]\w*)\s*[,}\n]", body):
                tinit.append((m.group(1) + "." + fm.group(1), fm.group(2)))
    return {"mem": mem, "tinit": tinit}


def flow(body, vtypes=None):
    """lvalue -> (seed, calls, fields); and the same for the return expressions"""
    vtypes = vtypes or {}
    asg = [(re.sub(r"\s+", "", m.group(1)), m.group(2)) for m in ASSIGN.finditer(body)]
    info = {}
    for _ in range(4):
        changed = False
        for lhs, rhs in asg:
            s, c, f = expr_deps(rhs, info, vtypes)
            o = info.get(lhs, (frozenset(), frozenset(), frozenset()))
            nw = (o[0] | s, o[1] | c, o[2] | f)
            if nw != o:
                info[lhs] = nw
                changed = True
        if not changed:
            break
    rs, rc, rf = set(), set(), set()
    for m in re.finditer(r"\breturn\b\s*([^;]*);", body):
        s, c, f = expr_deps(m.group(1), info, vtypes)
        rs, rc, rf = rs | s, rc | c, rf | f
    return info, (rs, rc, rf)


def split_ternary(e):
    d, q = 0, -1
    for i, ch in enumerate(e):
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif ch == "?" and d == 0:
            q = i
            break
    if q < 0:
        return [e]
    d, n = 0, 0
    for i in range(q + 1, len(e)):
        ch = e[i]
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif d == 0 and ch == "?":
            n += 1
        elif d == 0 and ch == ":":
            if n == 0:
                return [e[q + 1:i]] + split_ternary(e[i + 1:])
            n -= 1
    return [e]


def heads(e):
    """amendment 1 (2): only the head of an expression counts: outermost call, outermost ->field(...) call, &name, or an lvalue (+/- offset)"""
    out = []
    for p in split_ternary(R.strip_arg(e)):
        p = R.strip_arg(p)
        if p.startswith("&"):
            m = re.match(r"&\s*([A-Za-z_]\w*)", p)
            if m:
                out.append(("addr", m.group(1)))
            continue
        if p.endswith(")"):
            d, k = 0, len(p) - 1
            while k >= 0:
                if p[k] == ")":
                    d += 1
                elif p[k] == "(":
                    d -= 1
                    if d == 0:
                        break
                k -= 1
            pre = p[:k].rstrip() if k > 0 else ""
            m = re.search(r"(?:->|\.)\s*([A-Za-z_]\w*)$", pre)
            if m:
                out.append(("field", m.group(1), pre[:m.start()]))
                continue
            if re.fullmatch(r"[A-Za-z_]\w*", pre) and pre not in R.KW:
                out.append(("call", pre))
                continue
        m = re.match(r"([A-Za-z_][\w\.\[\]]*(?:\s*->\s*[A-Za-z_]\w*(?:\[[^\]]*\])?)*)\s*(?:[+\-].*)?$", p, re.S)
        if m:
            out.append(("lv", re.sub(r"\s+", "", m.group(1))))
    return out


def field_key(v, recv, vtypes):
    T = resolve(recv, vtypes) if recv is not None else None      # amendment 2 (3): "T.field" or "?.field"
    return (T or "?") + "." + v


def expr_deps(e, info, vtypes=None):
    seed, c, f = set(), set(), set()          # amendment 3 (3): seed classes "kmap" / "any"
    for h in heads(e):
        kind, v = h[0], h[1]
        if kind == "call":
            c.add(v)
            if SEED.match(v):
                seed.add("kmap" if KMAP.match(v) else "any")
        elif kind == "field":
            f.add(field_key(v, h[2], vtypes or {}))
        elif kind == "lv" and v in info:
            s2, c2, f2 = info[v]
            seed, c, f = seed | s2, c | c2, f | f2
    return frozenset(seed), frozenset(c), frozenset(f)


# ------------------------------------------------------------------ pass 1: facts
PREM = {}            # (file, func line) -> [(req line, preds)]


def _init_facts(prem, members):
    PREM.clear()
    PREM.update(prem)
    MEMBERS.clear()
    MEMBERS.update(members)


def facts_file(args):
    root, rel = args
    P = functions(root, rel)
    if P is None:
        return None
    g, ext, arr, ext_any = globals_of(P["tops"])
    finit = [(m.group(1), m.group(2)) for m in re.finditer(r"\.\s*([A-Za-z_]\w*)\s*=\s*&?\s*([A-Za-z_]\w*)\s*[,}\n]", P["t"])]
    summ, callers, xs, accepts = [], Counter(), [], []
    defined = {f["name"] for f in P["funcs"]}
    for f in P["funcs"]:
        _, (rs, rc, rf) = flow(f["body"], local_types(f["body"], f["ptypes"]))
        summ.append((f["name"], sorted(rs), sorted(rc), sorted(rf)))
        acc = set()                                   # amendment 3 (2c): the receiver itself handles non-linear addresses
        for mc in CALL_RE.finditer(f["body"]):
            if mc.group(1) in NL_OK:
                b = R.match_paren(f["body"], mc.end() - 1)
                if b > 0:
                    a_ = R.split_top(f["body"][mc.end():b])
                    k = NL_OK[mc.group(1)]
                    if k < len(a_) and R.strip_arg(a_[k]) in f["params"]:
                        acc.add(f["params"].index(R.strip_arg(a_[k])))
        if acc:
            accepts.append((f["name"], sorted(acc)))
        callers.update({x for x in CALL_RE.findall(f["body"]) if x not in R.KW})
        for rline, preds in PREM.get((rel, f["line"]), ()):
            off = None
            for m in re.finditer(r"\bif\s*\(", f["body"]):
                if P["line_of"](f["boff"] + m.start()) == rline:
                    off = m.start()
                    break
            if off is None:
                continue
            after = f["body"][off:]
            a = after.find("(")
            b = R.match_paren(after, a)
            calls = {x for x in CALL_RE.findall(after[b + 1:]) if x not in R.KW and x not in preds
                     and x in defined and x != f["name"]}          # amendment 1 (4): operations of F's own file
            xs.append({"holder_file": rel, "holder_line": f["line"], "holder": f["name"], "req_line": rline, "preds": preds, "X": sorted(calls)})
    return {"rel": rel, "globals": sorted(g), "arrays": sorted(arr), "externs": sorted(ext), "extern_any": sorted(ext_any), "accepts": accepts, "finit": finit, "summ": summ, "callers": dict(callers), "xs": xs}


# ------------------------------------------------------------------ pass 2: senders
CTX = {}


def _init_send(ctx):
    CTX.clear()
    CTX.update(ctx)
    MEMBERS.clear()
    MEMBERS.update(ctx["members"])


def is_pfield(key, sfx=""):
    if key in CTX["tinit"] and not key.startswith("?."):
        return key in CTX["pf_typed" + sfx]
    return key.split(".", 1)[1] in CTX["pf_untyped" + sfx]


def brace_intervals(body):
    st, out = [], []
    for i, ch in enumerate(body):
        if ch == "{":
            st.append(i)
        elif ch == "}" and st:
            out.append((st.pop(), i))
    return out


def block_path(iv, off):
    return {a for a, b in iv if a < off < b}


def local_sources(v, body, cpos, iv):
    """amendment 3 (2a, 2b): assignments before the call; the last one kills earlier ones if it is in the call's block or an outer one"""
    ms = [m for m in re.finditer(r"(?<![\w>.])" + re.escape(v) + r"\s*=(?!=)\s*([^;]+);", body) if m.start() < cpos]
    if not ms:
        return []
    if block_path(iv, ms[-1].start()) <= block_path(iv, cpos):
        return [ms[-1]]
    return ms


def cond_texts_before(body, pos):
    out = []
    for m in re.finditer(r"\b(if|while)\s*\(", body[:pos]):
        b = R.match_paren(body, m.end() - 1)
        if b > 0:
            out.append(body[m.end():b])
    for m in re.finditer(r"\b(WARN_ON\w*|BUG_ON|VM_BUG_ON\w*)\s*\(", body[:pos]):
        b = R.match_paren(body, m.end() - 1)
        if b > 0:
            out.append(body[m.end():b])
    return out


def classify(e, body, params, locs, depth=0, cpos=None, iv=None, fg=None):
    """reasons (kind, name, source class) why expression e may be a non-linear address"""
    why = []
    for h in heads(e):
        kind, v = h[0], h[1]
        if kind == "addr":
            if v not in params and v not in locs and (v in fg["globals"] or v in CTX["extern_any"] or v in CTX["externs"]):
                why.append(("全局变量取地址", v, "img"))              # amendment 3 (5): this file's globals or extern
        elif kind == "call":
            if SEED.match(v):
                why.append(("种子" + ("（kmap，仅 HIGHMEM）" if KMAP.match(v) else ""), v, "kmap" if KMAP.match(v) else "any"))
            elif v in CTX["producers"]:
                why.append(("返回非线性地址的函数", v, "any" if v in CTX["producers_any"] else "kmap"))
        elif kind == "field":
            k = field_key(v, h[2], CTX["vtypes"])
            if is_pfield(k):
                why.append(("函数指针", v, "any" if is_pfield(k, "_any") else "kmap"))
        elif kind == "lv" and re.fullmatch(r"[A-Za-z_]\w*", v):
            if v in params:
                continue
            if v in locs:
                if depth >= 2:
                    continue
                for rm in local_sources(v, body, cpos, iv):
                    why += classify(rm.group(1), body, params, locs, depth + 1, rm.start(), iv, fg)
            elif v in CTX["externs"]:
                why.append(("链接符号", v, "img"))
            elif v in fg["arrays"]:                        # amendment 3 (5): arrays declared in this file
                why.append(("全局数组", v, "img"))
    return why


def send_file(args):
    root, rel = args
    P = functions(root, rel)
    if P is None or P["lay"] != "common":
        return []
    out = []
    A, B1, B2 = CTX["A"], CTX["B1"], CTX["B2"]
    g_, ext_, arr_, _ = globals_of(P["tops"])
    fg = {"globals": g_, "arrays": arr_ | ext_}
    drv = CTX["drv_archs"].get(rel)
    drv = ALL5 if drv is None else frozenset(drv)
    for f in P["funcs"]:
        body, params = f["body"], f["params"]
        names = {x for x in CALL_RE.findall(body)}
        if not (names & CTX["targets"]):
            continue
        locs = R.locals_of(body, params)
        CTX["vtypes"] = local_types(body, f["ptypes"])
        iv = brace_intervals(body)
        for mc in CALL_RE.finditer(body):
            cal = mc.group(1)
            if cal not in CTX["targets"]:
                continue
            a = mc.end() - 1
            b = R.match_paren(body, a)
            if b < 0:
                continue
            args_ = R.split_top(body[a + 1:b])
            ln = P["line_of"](f["boff"] + mc.start())
            base = {"file": rel, "func": f["name"], "line": ln, "callee": cal}
            for pos, reqs in A.get(cal, {}).items():
                if pos >= len(args_) or f["name"] == cal:
                    continue
                if pos in CTX["accepts"].get(cal, ()):
                    continue                                  # amendment 3 (2c)
                why = classify(args_[pos], body, params, locs, 0, mc.start(), iv, fg)
                rarch = frozenset().union(*[(ALL5 if r["arch"] is None else {r["arch"]}) for r in reqs])
                keep = [w for w in why if rarch & SRC_ARCHS[w[2]] & drv]          # amendment 3 (3)
                if keep:
                    archs = sorted(frozenset().union(*[rarch & SRC_ARCHS[w[2]] & drv for w in keep]))
                    out.append(dict(base, check="A", arg=args_[pos][:120], pos=pos, why=sorted(set(map(tuple, keep)))[:4],
                                    req=reqs[0], req_archs=sorted({r["arch"] or "公共" for r in reqs}), archs=archs,
                                    drv_archs=sorted(drv)))
            conds = None
            for rq in B1.get(cal, ()):
                if f["name"] == cal:
                    continue
                conds = conds if conds is not None else " ".join(cond_texts_before(body, mc.start()))
                if not any(re.search(r"\b" + re.escape(p) + r"\b", conds) for p in rq["preds"]):
                    out.append(dict(base, check="B1", preds=rq["preds"], req=rq))
            for rq in B2.get(cal, ()):
                if f["name"] == rq["holder"] and rel == rq["holder_file"]:
                    continue
                conds = conds if conds is not None else " ".join(cond_texts_before(body, mc.start()))
                if not any(re.search(r"\b" + re.escape(p) + r"\b", conds) for p in rq["preds"]):
                    out.append(dict(base, check="B2", preds=rq["preds"], req=rq))
    return out


# ------------------------------------------------------------------ amendment 3 (3): which archs a file can be built on
def kconfig_depends(root, git):
    if git:
        files = subprocess.run(["git", "-C", str(root), "ls-files", "*Kconfig*"], capture_output=True, text=True, check=True).stdout.split()
    else:
        files = [os.path.relpath(os.path.join(dp, f), root).replace("\\", "/") for dp, _, fs in os.walk(root) for f in fs if f.startswith("Kconfig")]
    dep = defaultdict(list)
    for rel in files:
        try:
            lines = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read().replace("\\\n", " ").split("\n")
        except OSError:
            continue
        ifs, cur = [], None
        for ln in lines:
            t = ln.strip()
            m = re.match(r"(menu)?config\s+(\w+)", t)
            if m:
                cur = m.group(2)
                dep[cur] += list(ifs)
                continue
            m = re.match(r"if\s+(.+)$", t)
            if m:
                ifs.append(m.group(1))
                cur = None
                continue
            if t == "endif":
                if ifs:
                    ifs.pop()
                cur = None
                continue
            if re.match(r"(menu|endmenu|choice|endchoice|comment|source)\b", t):
                cur = None
                continue
            m = re.match(r"depends\s+on\s+(.+)$", t)
            if m and cur:
                dep[cur].append(m.group(1))
    return dep


def make_map(root, d, cache):
    if d in cache:
        return cache[d]
    res, comp = {}, {}
    mk = os.path.join(root, d, "Makefile")
    if os.path.exists(mk):
        txt = open(mk, encoding="utf-8", errors="replace").read().replace("\\\n", " ")
        for m in re.finditer(r"^\s*(\w[\w-]*)-(?:y|objs|\$\(CONFIG_\w+\))\s*[+:]?=\s*(.*)$", txt, re.M):
            if m.group(1) == "obj":
                continue
            for o in m.group(2).split():
                comp.setdefault(o, set()).add(m.group(1) + ".o")
        for m in re.finditer(r"^\s*obj-\$\((CONFIG_\w+)\)\s*[+:]?=\s*(.*)$", txt, re.M):
            for o in m.group(2).split():
                res.setdefault(o, set()).add(m.group(1)[7:])
    out = (res, comp)
    cache[d] = out
    return out


def configs_of(root, rel, cache):
    d, f = os.path.dirname(rel), os.path.basename(rel)[:-2] + ".o"
    res, comp = make_map(root, d, cache)
    cf = set(res.get(f, set()))
    for c in comp.get(f, ()):
        cf |= res.get(c, set())
    for _ in range(3):
        if not d:
            break
        parent, base = os.path.dirname(d), os.path.basename(d) + "/"
        pres, _ = make_map(root, parent, cache)
        cf |= pres.get(base, set())
        d = parent
    return cf


def driver_archs(root, rels, git):
    dep = kconfig_depends(root, git)
    cache, out = {}, {}
    for rel in rels:
        if not rel.endswith(".c") or R.layer_of(rel)[0] != "common":
            continue
        toks = set()
        for c in configs_of(str(root), rel, cache):
            for e in dep.get(c, ()):
                toks |= {t for t in re.findall(r"(?<![!\w])([A-Z][A-Z0-9_]*)", e) if t != "COMPILE_TEST"}
        matched, archs = False, set()
        for t in toks:
            for rx, a in ARCH_TOK:
                if rx.match(t):
                    matched = True
                    archs |= a
                    break
        if matched:
            out[rel] = sorted(archs)
    return out


# ------------------------------------------------------------------ driver
def scan(root, git, j=16, tag="df"):
    t0 = time.time()
    funcs, macros, calls_common, meta = R.build(root, git, j)
    allreq, cross, archdef = R.analyse(funcs, macros, calls_common)
    t1 = time.time()
    areqs = [r for r in cross if r["kind"] == "入参" and (set(r["preds"]) & ADDR_PREDS or ADDR_COND.search(r["cond"]))]
    preq = [r for r in cross if r["kind"] == "前提"]
    prem = defaultdict(list)
    for r in preq:
        if r["depth"] == 0:
            hf, hl = r["holder"].split(":")[0], int(r["holder"].split(":")[1])
            prem[(hf, hl)].append((r["line"], (r.get("bpreds") or r["preds"])[:3]))
    rels = R.file_list(root, git)
    members, tinit = {}, defaultdict(set)                 # amendment 2 (3): pass 0, struct member types + typed initialisers
    with Pool(j) as pool:
        for x in pool.imap_unordered(members_file, [(str(root), r) for r in rels], chunksize=64):
            if not x:
                continue
            for S, d in x["mem"].items():
                members.setdefault(S, {}).update(d)
            for key, fn in x["tinit"]:
                tinit[key].add(fn)
    with Pool(j, initializer=_init_facts, initargs=(dict(prem), members)) as pool:
        facts = [x for x in pool.imap_unordered(facts_file, [(str(root), r) for r in rels], chunksize=64) if x]
    globs, exts, arrays, callers = set(), set(), set(), Counter()
    ext_any, accepts = set(), defaultdict(set)
    finit = defaultdict(set)
    summ = []
    xs = []
    for x in facts:
        globs.update(x["globals"])
        exts.update(x["externs"])
        arrays.update(x["arrays"])
        ext_any.update(x["extern_any"])
        for nm, ps in x["accepts"]:
            accepts[nm].update(ps)
        callers.update(x["callers"])
        for fld, fn in x["finit"]:
            finit[fld].add(fn)
        summ += x["summ"]
        xs += x["xs"]
    # producers fixpoint (names)
    def fixpoint(classes):
        prod = {nm for nm, rs, rc, rf in summ if set(rs) & classes}
        pu, pt = set(), set()

        def pfield(key):
            if key in tinit and not key.startswith("?."):
                return key in pt
            return key.split(".", 1)[1] in pu
        for _ in range(8):
            pu = {fld for fld, fs in finit.items() if len(fs) <= FIELD_CAP and fs & prod}
            pt = {k for k, fs in tinit.items() if fs & prod}
            new = {nm for nm, rs, rc, rf in summ if nm not in prod and (set(rc) & prod or any(SEED.match(c) and
                   ("kmap" if KMAP.match(c) else "any") in classes for c in rc) or any(pfield(k) for k in rf))}
            if not new:
                break
            prod |= new
        return prod, pu, pt
    producers, pf_untyped, pf_typed = fixpoint({"kmap", "any"})        # amendment 3 (3): all sources
    producers_any, pf_untyped_any, pf_typed_any = fixpoint({"any"})    # non-kmap sources only
    t2 = time.time()
    A = defaultdict(lambda: defaultdict(list))
    for r in areqs:
        A[r["holder_name"]][r["pos"][0]].append({"holder": r["holder"], "origin": r["origin"], "arch": r["origin_arch"], "chain": r["chain"],
                                                  "cond": r["cond"][:100], "debug": r["debug"]})
    B1 = defaultdict(list)
    for r in ([] if AMEND2 else preq):                              # amendment 2 (1): B1 dropped
        if r["exit"] == "静默退出" and "c" in r["flags"]:           # amendment 1 (3)
            B1[r["holder_name"]].append({"holder": r["holder"], "arch": r["holder_arch"], "preds": (r.get("bpreds") or r["preds"])[:3],
                                         "cond": r["cond"][:100]})
    B2 = defaultdict(list)
    xdrop = Counter()
    for x in ([] if AMEND3 else xs):                                    # amendment 3 (1): B2 dropped
        for X in x["X"]:
            if callers.get(X, 0) > X_CAP:
                xdrop["called_by_many"] += 1
                continue
            B2[X].append({"holder": x["holder"], "holder_file": x["holder_file"], "preds": x["preds"], "req_line": x["req_line"]})
    ctx = {"A": {k: dict(v) for k, v in A.items()}, "B1": dict(B1), "B2": dict(B2), "globals": globs, "externs": exts,
           "arrays": arrays, "producers": producers, "pf_untyped": pf_untyped, "pf_typed": pf_typed,
           "producers_any": producers_any, "pf_untyped_any": pf_untyped_any, "pf_typed_any": pf_typed_any,
           "extern_any": ext_any, "accepts": {k: sorted(v) for k, v in accepts.items()}, "drv_archs": driver_archs(root, rels, git),
           "tinit": set(tinit), "members": members, "vtypes": {}}
    ctx["targets"] = set(ctx["A"]) | set(ctx["B1"]) | set(ctx["B2"])
    common = [r for r in rels if R.layer_of(r)[0] == "common"]
    with Pool(j, initializer=_init_send, initargs=(ctx,)) as pool:
        raw = [c for cs in pool.imap_unordered(send_file, [(str(root), r) for r in common], chunksize=64) for c in cs]
    cands, seen = [], set()
    for c in sorted(raw, key=lambda c: (c["file"], c["line"], c["check"], c["callee"])):
        k = (c["check"], c["file"], c["line"], c["callee"], tuple(c.get("preds") or ()), c.get("pos"))
        if k not in seen:                    # one row per call site and requirement kind
            seen.add(k)
            cands.append(c)
    stats = {"tag": tag, "files": meta["files"], "cross": len(cross), "A_reqs": len(areqs), "A_receivers": len(A), "B1_holders": len(B1),
             "B2_ops": len(B2), "B2_x_dropped": dict(xdrop), "premise_reqs": len(preq), "producers": len(producers), "producers_any": len(producers_any), "accepts": len(accepts), "pf_untyped": len(pf_untyped), "pf_typed": len(pf_typed),
             "pf_typed_sample": sorted(pf_typed)[:30], "structs_with_members": len(members), "typed_init_keys": len(tinit),
             "arrays": len(arrays), "externs": len(exts), "globals": len(globs),
             "cands": len(cands), "by_check": dict(Counter(c["check"] for c in cands)),
             "A_by_why": dict(Counter(w[0] for c in cands if c["check"] == "A" for w in c["why"])),
             "secs": {"req": round(t1 - t0), "facts": round(t2 - t1), "send": round(time.time() - t2)}}
    return cands, stats


def save(tag, cands, stats):
    d = OUT / tag
    d.mkdir(parents=True, exist_ok=True)
    json.dump(cands, open(d / "cands.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(stats, open(d / "stats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


def run_df():
    cands, stats = scan(GIT, True, tag="df")
    save("df", cands, stats)


def positives():
    s = json.load(open(SET, encoding="utf-8"))
    out = {}
    for p in s["positives"]:
        fx = p["fixes"][0]
        if fx[:12] in TARGETS:               # TARGETS are keyed by the FIX commit (the positive is the bug-introducing commit)
            c = p["commit"][:12]
            par = subprocess.run(["git", "-C", str(GIT), "rev-parse", fx + "^"], capture_output=True, text=True, check=True).stdout.strip()
            out[c] = {"id": TARGETS[fx[:12]], "fix": fx[:12], "parent": par, "fix_funcs": p.get("fix_funcs", [])}
    return out


def run_parent(rev12):
    pos = positives()
    full = next(p["parent"] for p in pos.values() if p["parent"].startswith(rev12))
    d = WORK / full[:12]
    if d.exists():
        subprocess.run(["rm", "-rf", str(d)], check=True)
    d.mkdir(parents=True)
    t0 = time.time()
    subprocess.run(f"git -C {GIT} archive --format=tar {full} | tar -x -C {d}", shell=True, check=True)
    exp = round(time.time() - t0)
    try:
        cands, stats = scan(d, False, tag=full[:12])
    finally:
        subprocess.run(["rm", "-rf", str(d)], check=True)        # 跑完就删
    stats["export_secs"] = exp
    stats["export_removed"] = not d.exists()
    save(full[:12], cands, stats)


def recall():
    pos = positives()
    res = []
    for c, p in pos.items():
        f = OUT / p["parent"][:12] / "cands.json"
        e = {"id": p["id"], "positive": c, "fix": p["fix"], "parent": p["parent"][:12], "fix_funcs": p["fix_funcs"]}
        if not f.exists():
            e["missing"] = True
            res.append(e)
            continue
        cands = json.load(open(f, encoding="utf-8"))
        names = {fn for _, fn in p["fix_funcs"]}
        strict = {(a, b) for a, b in p["fix_funcs"]}
        h = [x for x in cands if x["func"] in names]
        hs = [x for x in h if (x["file"], x["func"]) in strict]
        e.update(hit=bool(h), hit_strict=bool(hs), n=len(h), cands_total=len(cands),
                 rows=[{k: x.get(k) for k in ("check", "file", "func", "line", "callee", "arg", "why", "preds")} for x in h[:6]])
        res.append(e)
    summ = {"main": sum(1 for e in res if e.get("hit")), "strict": sum(1 for e in res if e.get("hit_strict")), "n": len(res)}
    json.dump({"summary": summ, "rows": res}, open(OUT / "recall.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summ), "\n", json.dumps(res, ensure_ascii=False, indent=1)[:6000])


def sample():
    cands = json.load(open(OUT / "df" / "cands.json", encoding="utf-8"))
    idx = list(range(len(cands)))
    if len(cands) > 30:
        idx = random.Random(20261129).sample(idx, 30)
    rows = [dict(cands[i], no=n, idx=i) for n, i in enumerate(idx, 1)]
    json.dump(rows, open(HERE / "sample.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows:
        print(r["no"], r["check"], f'{r["file"]}:{r["line"]}', r["func"], "->", r["callee"], "|", r.get("arg", ""), r.get("why", r.get("preds")),
              "|", r["req"].get("holder"), r["req"].get("cond", "")[:60])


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
        sys.path.insert(0, str(HERE))        # this round's fixtures.py, not recvreq's
        import fixtures as FX
        FX.main(sys.modules[__name__])
    elif step == "parent":
        run_parent(sys.argv[2])
    else:
        {"df": run_df, "recall": recall, "sample": sample, "g4": g4}[step]()
