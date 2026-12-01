"""hugeread (plan15 round 3): public code reading a hugetlb page-table entry with a plain read where the architecture's
huge_ptep_get() changes the property the consumer uses. Reads the version's source from git only (no checkout, no build).

    python3 hugeread.py g0                 -> g0.json (fixtures)
    python3 hugeread.py run <rev>          -> out/<rev12>/{archtab,rows,controls}.json
    python3 hugeread.py g1                 -> g1.json (calibration 3a01af828138 vs df; controls on df)
    python3 hugeread.py frozen             -> appends to g3.json
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KSRC = "/root/repos/linux"
DF = "df2908090cda"
CALIB = "3a01af828138"
CALIB_FUNCS = [("mm/rmap.c", "try_to_unmap_one"), ("mm/rmap.c", "try_to_migrate_one"), ("mm/migrate.c", "remove_migration_pte"),
               ("mm/page_vma_mapped.c", "check_pte"), ("mm/mprotect.c", "prot_none_hugetlb_entry")]
ECVER = Path("/root/work/ecver/df2908090cda")
EXCLUDE_TOP = ("arch/", "tools/", "Documentation/", "samples/", "scripts/", "usr/")
ARCH_SYM = {"arm64": "ARM64", "riscv": "RISCV", "s390": "S390", "powerpc": "PPC", "arm": "ARM", "x86": "X86",
            "loongarch": "LOONGARCH", "mips": "MIPS", "sparc": "SPARC", "parisc": "PARISC", "sh": "SUPERH", "ia64": "IA64"}
SRC_FUNCS = ("hugetlb_walk", "huge_pte_offset", "huge_pte_alloc")
GUARD = r"(?:folio_test_hugetlb|is_vm_hugetlb_page|PageHuge)\s*\("
EXIT = re.compile(r"\b(return|continue|goto|break)\b")
ACC = {"pte_present": "present", "pte_none": "none", "huge_pte_none": "none", "huge_pte_none_mostly": "none",
       "pte_dirty": "dirty", "huge_pte_dirty": "dirty", "pte_young": "young", "pte_write": "write", "huge_pte_write": "write",
       "pte_pfn": "pfn", "pte_page": "pfn", "pte_huge": "huge", "pte_same": "whole", "pte_val": "whole",
       "pte_soft_dirty": "soft_dirty", "pte_uffd_wp": "uffd_wp", "huge_pte_uffd_wp": "uffd_wp", "huge_pte_uffd": "uffd_wp",
       "is_swap_pte": "swap", "pte_to_swp_entry": "swap", "softleaf_from_pte": "swap", "is_pte_marker": "swap",
       "pte_is_marker": "swap", "pte_swp_uffd_wp": "swap", "pte_swp_uffd_any": "swap", "pte_protnone": "protnone"}


def prop_of(name):
    if name in ACC:
        return ACC[name]
    for p in ("huge_pte_", "pte_"):
        if name.startswith(p):
            return name[len(p):]
    return None


# ------------------------------------------------------------------ source access (git only)
def git(*a):
    return subprocess.run(["git", "-C", KSRC, *a], capture_output=True, text=True, errors="replace").stdout


_SHOW = {}


def show(rev, path):
    k = (rev, path)
    if k not in _SHOW:
        _SHOW[k] = git("show", f"{rev}:{path}")
    return _SHOW[k]


def ggrep_l(rev, pat, paths=()):
    out = git("grep", "-l", "-E", pat, rev, "--", *paths)
    return sorted({ln.split(":", 1)[1] for ln in out.splitlines() if ":" in ln})


def public(path):
    return path.endswith(".c") and not path.startswith(EXCLUDE_TOP)


# ------------------------------------------------------------------ C text helpers
def strip_c(text):
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    text = re.sub(r"/\*.*?\*/", blank, text, flags=re.S)
    text = re.sub(r"//[^\n]*", blank, text)
    text = re.sub(r'"(\\.|[^"\\\n])*"', lambda m: '"' + " " * (len(m.group(0)) - 2) + '"', text)
    text = re.sub(r"'(\\.|[^'\\\n])'", "' '", text)
    return text


def functions(text):
    """kernel-style function definitions: header lines from col 0, '{' alone at col 0, '}' alone at col 0.
    -> list of dict(name, start, open, end, header, params) with 0-based line indexes"""
    lines = text.split("\n")
    out = []
    i = 0
    while i < len(lines):
        if lines[i].rstrip() == "{":
            j = i - 1
            while j >= 0 and not re.match(r"[A-Za-z_]", lines[j][:1]):
                if lines[j].strip() == "" or lines[j].startswith(("}", "#")):
                    j = -1
                    break
                j -= 1
            if j >= 0:
                hdr = " ".join(x.strip() for x in lines[j:i])
                m = re.match(r"[^=;{}]*?\b(\w+)\s*\(", hdr)
                if m and not hdr.rstrip().endswith(";") and not re.match(r"(struct|union|enum)\s+\w+\s*$", hdr):
                    k = i + 1
                    while k < len(lines) and lines[k].rstrip() != "}":
                        k += 1
                    po = hdr.index("(", m.end(1))
                    pc = match_paren(hdr, po)
                    params = [p.strip() for p in split_args(hdr[po + 1:pc])]
                    names = []
                    for p in params:
                        ids = re.findall(r"\w+", p)
                        names.append(ids[-1] if ids else "")
                    out.append({"name": m.group(1), "start": j, "open": i, "end": k, "header": hdr, "params": names,
                                "static": hdr.startswith("static")})
                    i = k
        i += 1
    return out


def match_paren(s, i):
    d = 0
    for k in range(i, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return k
    return len(s)


def split_args(s):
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
    if cur.strip():
        out.append(cur)
    return out


def cond_of(hdr):
    m = re.search(r"\bif\s*\(", hdr)
    if not m:
        return ""
    po = hdr.index("(", m.start())
    return hdr[po:match_paren(hdr, po) + 1]


def guard_sign(cond):
    """+1 positive hugetlb guard, -1 negated, 0 none"""
    s = 0
    for m in re.finditer(GUARD, cond):
        pre = cond[:m.start()].rstrip()
        s = -1 if pre.endswith("!") else (s or 1)
    return s


# ------------------------------------------------------------------ path condition at a position inside a function
def path_excluded(body, pos):
    """body: function text from its '{'; pos: offset of the read. Returns a reason string or ''."""
    stack = [{"kind": "fn", "cond": "", "chain": None, "guards": [], "last_chain": None, "text": ""}]
    cur = ""
    paren = 0
    i = 1
    # drop preprocessor lines, keeping offsets (amendment 1: they were replaced by "" and shifted every later offset)
    clean = "\n".join(" " * len(ln) if ln.lstrip().startswith("#") else ln for ln in body.split("\n"))
    while i < pos:
        ch = clean[i]
        for fr in stack:
            fr["text"] += ch
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        if ch == "{" and paren == 0:
            hdr = cur.strip()
            par = stack[-1]
            if re.match(r"else\s+if\b", hdr):
                fr = {"kind": "elseif", "cond": cond_of(hdr), "chain": list(par["last_chain"] or [])}
            elif hdr.startswith("else"):
                fr = {"kind": "else", "cond": "", "chain": list(par["last_chain"] or [])}
            elif re.match(r"if\b", hdr):
                fr = {"kind": "if", "cond": cond_of(hdr), "chain": []}
            else:
                fr = {"kind": "other", "cond": "", "chain": []}
            if fr["kind"] not in ("elseif", "else"):
                par["last_chain"] = None
            fr.update({"guards": [], "last_chain": None, "text": ""})
            stack.append(fr)
            cur = ""
        elif ch == "}" and paren == 0 and len(stack) > 1:
            fr = stack.pop()
            par = stack[-1]
            if fr["kind"] in ("if", "elseif"):
                par["last_chain"] = fr["chain"] + [fr["cond"]]
                if fr["kind"] == "if" and guard_sign(fr["cond"]) > 0 and EXIT.search(fr["text"]):
                    par["guards"].append(fr["cond"])
            else:
                par["last_chain"] = None if fr["kind"] == "else" else par["last_chain"]
            cur = ""
        elif ch == ";" and paren == 0:
            s = cur.strip()
            par = stack[-1]
            if re.match(r"if\b", s):
                c = cond_of(s)
                par["last_chain"] = [c]
                if guard_sign(c) > 0 and EXIT.search(s[len(c) + 2:]):
                    par["guards"].append(c)
            elif re.match(r"else\s+if\b", s):
                par["last_chain"] = list(par["last_chain"] or []) + [cond_of(s)]
            elif s.startswith("else"):
                par["last_chain"] = None
            else:
                par["last_chain"] = None
            cur = ""
        else:
            cur += ch
        i += 1
    for fr in stack:
        if fr["guards"]:
            return "前面有大页提前退出：" + fr["guards"][0]
        if fr["kind"] in ("else", "elseif") and any(guard_sign(c) > 0 for c in fr["chain"]):
            return "在大页分支的 else 里：" + next(c for c in fr["chain"] if guard_sign(c) > 0)
        if fr["kind"] in ("if", "elseif") and guard_sign(fr["cond"]) < 0:
            return "在非大页分支里：" + fr["cond"]
    s = cur.strip()
    par = stack[-1]
    if s.startswith("else") and par["last_chain"] and any(guard_sign(c) > 0 for c in par["last_chain"]):
        return "在大页分支的 else 里（无括号）"
    if re.match(r"if\b", s) and guard_sign(cond_of(s)) < 0:
        return "在非大页分支里（无括号）"
    m = re.search(GUARD + r".*\?[^:]*:", s)
    if m and guard_sign(s[:s.index("?")]) > 0:
        return "条件表达式的非大页一侧"
    return ""


# ------------------------------------------------------------------ architecture read table
def ifstack(text, line_idx):
    st = []
    for ln in text.split("\n")[:line_idx]:
        t = ln.strip()
        m = re.match(r"#\s*(ifdef|ifndef|if|elif|else|endif)\b(.*)", t)
        if not m:
            continue
        kw, rest = m.group(1), m.group(2).strip()
        if kw in ("ifdef", "ifndef", "if"):
            st.append([kw, rest])
        elif kw == "elif" and st:
            st[-1] = ["if", f"!({st[-1][1]}) && ({rest})" if st[-1][0] == "if" else rest]
        elif kw == "else" and st:
            k, r = st[-1]
            st[-1] = ["ifndef", r] if k == "ifdef" else (["ifdef", r] if k == "ifndef" else ["if", f"!({r})"])
        elif kw == "endif" and st:
            st.pop()
    return st


def eval_stack(st, cfg):
    """-> (ok, approx)"""
    approx = False
    for kw, r in st:
        r = re.sub(r"\\$", "", r).strip()
        if kw in ("ifdef", "ifndef"):
            if r.startswith("CONFIG_"):
                v = cfg.get(r) in ("y", "m")
                if (kw == "ifdef") != v:
                    return False, approx
            elif r == "__ASSEMBLY__" and kw == "ifdef":
                return False, approx
            continue
        e = r
        e = re.sub(r"IS_ENABLED\s*\(\s*(\w+)\s*\)", lambda m: "1" if cfg.get(m.group(1)) in ("y", "m") else "0", e)
        e = re.sub(r"defined\s*\(?\s*(\w+)\s*\)?", lambda m: ("1" if cfg.get(m.group(1)) in ("y", "m") else "0")
                   if m.group(1).startswith("CONFIG_") else ("0" if m.group(1) == "__ASSEMBLY__" else "U"), e)
        e = re.sub(r"\bCONFIG_\w+\b", lambda m: "1" if cfg.get(m.group(0)) in ("y", "m") else "0", e)
        if re.search(r"[A-Za-z_]", e.replace("U", "")) or "U" in e:
            approx = True
            continue
        e = e.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
        try:
            if not eval(e):
                return False, approx
        except Exception:
            approx = True
    return True, approx


def macro_val(rev, arch, name):
    vals = []
    out = git("grep", "-h", "-E", rf"#define\s+{name}\s", rev, "--", f"arch/{arch}/include")
    for ln in out.splitlines():
        body = ln.split(name, 1)[1]
        m = re.search(r"_AT\(\s*\w+\s*,\s*(\w+)\s*\)\s*(?:<<\s*(\d+))?", body) or re.search(r"\(?\s*(0x[0-9a-fA-F]+|\d+)\s*(?:<<\s*(\d+))?", body)
        if m:
            try:
                vals.append(int(m.group(1), 0) << int(m.group(2) or 0))
            except ValueError:
                pass
    return vals


def archtab(rev):
    tab = {}
    hits = git("grep", "-n", "-E", r"#define\s+__HAVE_ARCH_HUGE_PTEP_GET\b", rev, "--", "arch")
    for ln in hits.splitlines():
        _, f, n, _ = ln.split(":", 3)
        arch = f.split("/")[1]
        e = {"arch": arch, "flag_file": f, "flag_line": int(n)}
        defs = git("grep", "-n", "-E", r"^(static inline )?pte_t huge_ptep_get\s*\(", rev, "--", f"arch/{arch}")
        body, dfile, dline = "", "", 0
        for d in defs.splitlines():
            _, df_, dn, _ = d.split(":", 3)
            txt = strip_c(show(rev, df_))
            for fn in functions(txt):
                if fn["name"] == "huge_ptep_get" and fn["start"] + 1 <= int(dn) <= fn["open"] + 1:
                    body = "\n".join(txt.split("\n")[fn["open"]:fn["end"] + 1])
                    dfile, dline = df_, fn["start"] + 1
                    e["params"] = fn["params"]
        e.update({"def_file": dfile, "def_line": dline, "body": body})
        st = ifstack(show(rev, dfile), dline - 1) if dfile else []
        inc = []
        if dfile.endswith(".h") and "/include/" in dfile:
            hpath = dfile.split("/include/", 1)[1]
            for g in git("grep", "-n", "-E", rf"#include\s*[<\"]{re.escape(hpath)}[>\"]", rev, "--", f"arch/{arch}").splitlines():
                _, gf, gn, _ = g.split(":", 3)
                inc = ifstack(show(rev, gf), int(gn) - 1)
                e["included_from"] = f"{gf}:{gn}"
                break
        e["conds"] = [c for c in st + inc if not (c[0] in ("ifdef", "ifndef") and not c[1].startswith("CONFIG_"))]
        e.update(changed_props(rev, arch, body, e.get("params", [])))
        tab[arch] = e
    return tab


def changed_props(rev, arch, body, params):
    ptr = params[2] if len(params) > 2 else "ptep"
    props, how = set(), []
    mk = set(re.findall(r"\bpte_mk(\w+)\s*\(", body))
    if mk:
        props |= mk
        how.append("pte_mk" + "/".join(sorted(mk)))
    ors = set(re.findall(r"\|=\s*([A-Z_][A-Z0-9_]*)", body))
    for M in sorted(ors):
        mv = macro_val(rev, arch, M)
        pref = M.rsplit("_", 1)[0] + "_"
        defs = git("grep", "-h", "-E", r"#define\s+pte_\w+\(", rev, "--", f"arch/{arch}/include")
        for d in defs.splitlines():
            m = re.match(r"#define\s+(pte_\w+)\(", d.strip())
            if not m:
                continue
            refs = set(re.findall(r"\b([A-Z_][A-Z0-9_]*)\b", d))
            hit = M in refs
            for R in refs:
                if R != M and R.startswith(pref) and any(a & b for a in macro_val(rev, arch, R) for b in mv):
                    hit = True
            if hit and prop_of(m.group(1)):
                props.add(prop_of(m.group(1)))
        how.append(f"|= {M}")
    redirect = re.search(rf"\b{re.escape(ptr)}\s*=[^=]", body)
    if redirect:
        props.add("all")
        c = re.search(r"if\s*\(([^\n]*)\)\s*\n?\s*" + re.escape(ptr) + r"\s*=", body)
        how.append("改读另一个表项" + (f"（条件 {c.group(1).strip()}）" if c else ""))
    ret = re.findall(r"return\s+([^;]+);", body)
    conv = [r for r in ret if re.match(r"\s*(\w+)\s*\(", r) and re.match(r"\s*(\w+)", r).group(1)
            not in ("ptep_get", "__ptep_get", "READ_ONCE", "__pte")]
    if conv:
        props.add("all")
        how.append("格式转换：" + re.match(r"\s*(\w+)", conv[0]).group(1))
    trivial = re.fullmatch(r"\{\s*return\s+(ptep_get|__ptep_get)\s*\(\s*\w+\s*\)\s*;\s*\}", body.strip() or "{}")
    if not props and not trivial:
        props.add("all")
        how.append("未解析")
    return {"changed": sorted(props), "how": how}


def configs():
    out = {}
    for d in sorted(ECVER.glob("cfg_*")):
        cfg = {}
        p = d / ".config"
        if not p.exists():
            continue
        for ln in p.read_text(errors="replace").splitlines():
            m = re.match(r"(CONFIG_\w+)=(.*)", ln)
            if m:
                cfg[m.group(1)] = m.group(2).strip('"')
        out[d.name[4:]] = cfg
    return out


def effective(tab, cfgs):
    for a, e in tab.items():
        sym = "CONFIG_" + ARCH_SYM.get(a, a.upper())
        eff, approx = [], False
        for name, cfg in cfgs.items():
            if cfg.get(sym) != "y" or (a == "arm" and cfg.get("CONFIG_ARM64") == "y"):
                continue
            if cfg.get("CONFIG_HUGETLB_PAGE") != "y":
                continue
            ok, ap = eval_stack(e["conds"], cfg)
            approx |= ap
            if ok:
                eff.append(name)
        e["effective_configs"] = eff
        e["cond_approx"] = approx
    return tab


# ------------------------------------------------------------------ seeds, reads, consumers
def seed_pat(path):
    if "->" in path:
        b, f = path.split("->", 1)
        return rf"\b{re.escape(b)}\s*(?:->|\.)\s*{re.escape(f)}\b"
    return rf"\b{re.escape(path)}\b"


def norm(lhs):
    return re.sub(r"\s", "", lhs).replace(".", "->").lstrip("*&")


def enclosing_call(text, pos):
    d = 0
    k = pos - 1
    while k >= 0:
        ch = text[k]
        if ch == ")":
            d += 1
        elif ch == "(":
            if d == 0:
                m = re.search(r"(\w+)\s*$", text[:k])
                return m.group(1) if m else ""
            d -= 1
        elif ch in ";{}" and d == 0:
            return None
        k -= 1
    return None


def consumers(body, start, end, v=None):
    """props used on the value read at body[start:end]; v = variable it was assigned to (or None: inline)"""
    props, passed, notes = set(), set(), []
    if v is None:
        c = enclosing_call(body, start)
        if c is None:
            passed.add("<表达式>")
        else:
            p = prop_of(c)
            (props.add(p) if p else passed.add(c))
        return props, passed
    rest = body[end:]
    for m in re.finditer(rf"\b{re.escape(v)}\b", rest):
        after = rest[m.end():m.end() + 3]
        if re.match(r"\s*=[^=]", after):
            break
        c = enclosing_call(rest, m.start())
        if c is None:
            passed.add("<赋值/返回/比较>")
        elif c in ("if", "while", "switch", "return", "sizeof"):
            passed.add("<条件>")
        else:
            p = prop_of(c)
            (props.add(p) if p else passed.add(c))
    return props, passed


READ_RES = [("ptep_get", r"\bptep_get\s*\(\s*{X}\s*\)"), ("ptep_get_lockless", r"\bptep_get_lockless\s*\(\s*{X}\s*\)"),
            ("READ_ONCE", r"\bREAD_ONCE\s*\(\s*\*\s*{X}\s*\)"), ("deref", r"(?<![\w\)\]])\*\s*{X}(?!\s*(?:=[^=]|\+\+|--|\[))")]


def analyze(files, tab):
    """files: {path: raw text}. -> reads list"""
    S = {p: strip_c(t) for p, t in files.items()}
    F = {p: functions(t) for p, t in S.items()}
    # callbacks
    cbs = set()
    for p, t in S.items():
        for m in re.finditer(r"\.hugetlb_entry\s*=\s*(\w+)", t):
            cbs.add(m.group(1))
    # walkers: P->pte = <src>(...) with P a parameter
    walkers = {}
    for p, fs in F.items():
        lines = S[p].split("\n")
        for fn in fs:
            body = "\n".join(lines[fn["open"]:fn["end"] + 1])
            for m in re.finditer(rf"(\w+)\s*->\s*pte\s*=\s*(?:{'|'.join(SRC_FUNCS)})\s*\(", body):
                if m.group(1) in fn["params"]:
                    walkers[fn["name"]] = fn["params"].index(m.group(1))
    reads, unknown_src, seeds_all = [], [], []
    todo = []   # (path, fn, [(seedpath, kind, from_offset, origin)])
    for p, fs in F.items():
        lines = S[p].split("\n")
        for fn in fs:
            body = "\n".join(lines[fn["open"]:fn["end"] + 1])
            seeds = []
            for m in re.finditer(rf"([\w\.\->\[\]\*]+)\s*=\s*(?:\([^()]*\)\s*)?(?:{'|'.join(SRC_FUNCS)})\s*\(", body):
                seeds.append((norm(m.group(1)), "a:" + re.search(r"(\w+)\s*\($", m.group(0)).group(1), m.end(),
                              fn["open"] + 1 + body[:m.start()].count("\n")))
            if fn["name"] in cbs and fn["params"]:
                seeds.append((fn["params"][0], "b:hugetlb_entry 回调参数", 0, fn["start"] + 1))
            for w, idx in walkers.items():
                if w == fn["name"]:
                    continue
                for m in re.finditer(rf"\b{w}\s*\(", body):
                    po = m.end() - 1
                    args = split_args(body[po + 1:match_paren(body, po)])
                    if len(args) > idx:
                        v = norm(args[idx])
                        sp = f"{v}->pte"
                        ln = fn["open"] + 1 + body[:m.start()].count("\n")
                        if re.search(r"hugetlb", body):
                            seeds.append((sp, f"c:{w} 的出参", m.start(), ln))
                        else:
                            unknown_src.append({"file": p, "func": fn["name"], "line": ln, "obj": sp, "via": w,
                                                "why": "走表函数可能返回大页项，但本函数没有大页分支"})
            if seeds:
                todo.append((p, fn, seeds))
    # one-level pass into static callees in the same file
    done = set()
    k = 0
    while k < len(todo):
        p, fn, seeds = todo[k]
        k += 1
        lines = S[p].split("\n")
        body = "\n".join(lines[fn["open"]:fn["end"] + 1])
        statics = {g["name"]: g for g in F[p] if g["static"] and g["name"] != fn["name"]}
        for sp, kind, frm, ln in list(seeds):
            if kind.startswith("d:"):
                continue
            base = sp.split("->")[0]
            for m in re.finditer(r"\b(\w+)\s*\(", body):
                g = statics.get(m.group(1))
                if not g or m.start() < frm:
                    continue
                if path_excluded(body, m.start()):
                    continue
                po = m.end() - 1
                args = [norm(a) for a in split_args(body[po + 1:match_paren(body, po)])]
                for ai, a in enumerate(args):
                    if ai >= len(g["params"]):
                        break
                    if a == sp:
                        nsp = g["params"][ai]
                    elif "->" in sp and a == base:
                        nsp = g["params"][ai] + "->" + sp.split("->", 1)[1]
                    else:
                        continue
                    key = (p, g["name"], nsp)
                    if key in done:
                        continue
                    done.add(key)
                    cl = fn["open"] + 1 + body[:m.start()].count("\n")
                    todo.append((p, g, [(nsp, f"d:经 {fn['name']}:{cl} 传入", 0, g["start"] + 1)]))
    # reads
    for p, fn, seeds in todo:
        lines = S[p].split("\n")
        body = "\n".join(lines[fn["open"]:fn["end"] + 1])
        for sp, kind, frm, ln in seeds:
            seeds_all.append({"file": p, "func": fn["name"], "obj": sp, "kind": kind, "line": ln})
            X = seed_pat(sp)
            for m in re.finditer(rf"\bhuge_ptep_get\s*\(", body):
                po = m.end() - 1
                args = split_args(body[po + 1:match_paren(body, po)])
                if args and re.fullmatch(r"\s*" + X + r"\s*", args[-1]) and m.start() >= frm:
                    reads.append({"file": p, "func": fn["name"], "line": fn["open"] + 1 + body[:m.start()].count("\n"),
                                  "obj": sp, "src": kind, "src_line": ln, "how": "huge_ptep_get", "status": "等价读取"})
            for how, rr in READ_RES:
                for m in re.finditer(rr.format(X=X), body):
                    if m.start() < frm:
                        continue
                    line = fn["open"] + 1 + body[:m.start()].count("\n")
                    pre = body[max(0, m.start() - 40):m.start()]
                    if how == "deref" and re.search(r"\b(pte_t|pmd_t|pud_t)\s*$", pre):
                        continue
                    r = {"file": p, "func": fn["name"], "line": line, "obj": sp, "src": kind, "src_line": ln, "how": how}
                    ex = path_excluded(body, m.start())
                    if ex:
                        r.update({"status": "上层分支排除", "path": ex})
                    else:
                        stmt_start = max(body.rfind(";", 0, m.start()), body.rfind("{", 0, m.start()), body.rfind("}", 0, m.start())) + 1
                        prefix = body[stmt_start:m.start()]
                        mv = re.search(r"(\w+)\s*=\s*(?:\([^()]*\)\s*)?$", prefix)
                        v = mv.group(1) if mv else None
                        props, passed = consumers(body, m.start(), m.end(), v)
                        r.update({"status": "普通读取", "var": v, "props": sorted(props), "passed": sorted(passed), "path": "无排除"})
                    reads.append(r)
    # dedupe (same site found through two seeds)
    seen, out = set(), []
    for r in reads:
        key = (r["file"], r["line"], r["how"], r["obj"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out, unknown_src, seeds_all


def rows_of(reads, tab):
    rows = []
    for r in reads:
        if r["status"] != "普通读取":
            continue
        need = set(r["props"])
        for a, e in sorted(tab.items()):
            ch = set(e["changed"])
            hit = sorted(need & ch) if "all" not in ch else sorted(need)
            if "whole" in need:
                hit = sorted(need)
            if hit:
                verdict = "候选"
            elif not need and r["passed"]:
                verdict = "未知"
            else:
                continue
            rows.append({**{k: r[k] for k in ("file", "func", "line", "obj", "src", "src_line", "how", "var", "path")},
                         "arch": a, "need": sorted(need), "passed": r["passed"], "changed": e["changed"], "how_arch": e["how"],
                         "hit": hit, "configs": e.get("effective_configs", []),
                         "config_state": "有效实现" if e.get("effective_configs") else "无现成配置",
                         "conds": e["conds"], "verdict": verdict})
    return rows


# ------------------------------------------------------------------ run on a version
def load_files(rev):
    pats = [rf"\b({'|'.join(SRC_FUNCS)})\s*\(", r"\.hugetlb_entry\s*="]
    files = set()
    for pat in pats:
        files |= {f for f in ggrep_l(rev, pat) if public(f)}
    raw = {f: show(rev, f) for f in files}
    # walker callers
    S = {p: strip_c(t) for p, t in raw.items()}
    walkers = set()
    for p, t in S.items():
        for fn in functions(t):
            body = "\n".join(t.split("\n")[fn["open"]:fn["end"] + 1])
            for m in re.finditer(rf"(\w+)\s*->\s*pte\s*=\s*(?:{'|'.join(SRC_FUNCS)})\s*\(", body):
                if m.group(1) in fn["params"]:
                    walkers.add(fn["name"])
    for w in sorted(walkers):
        for f in ggrep_l(rev, rf"\b{w}\s*\("):
            if public(f) and f not in raw:
                raw[f] = show(rev, f)
    return raw


def run(rev):
    full = git("rev-parse", rev).strip()
    r12 = full[:12]
    out = HERE / "out" / r12
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tab = effective(archtab(full), configs())
    files = load_files(full)
    reads, unknown_src, seeds = analyze(files, tab)
    rows = rows_of(reads, tab)
    json.dump({a: {k: v for k, v in e.items() if k != "body"} | {"body": e["body"]} for a, e in tab.items()},
              open(out / "archtab.json", "w"), indent=1, ensure_ascii=False)
    json.dump(rows, open(out / "rows.json", "w"), indent=1, ensure_ascii=False)
    from collections import Counter
    ctl = {"rev": full, "files": len(files), "seeds": Counter(s["kind"].split(":")[0] for s in seeds),
           "reads": Counter(r["status"] for r in reads), "reads_list": reads, "unknown_src": unknown_src, "seeds_list": seeds,
           "rows": Counter(f"{r['verdict']}|{r['config_state']}" for r in rows),
           "cand_funcs_effective": sorted({f"{r['file']}:{r['func']}" for r in rows if r["verdict"] == "候选" and r["config_state"] == "有效实现"}),
           "secs": round(time.time() - t0, 1),
           "note": "有效配置按 df 的 21 种 EC 头文件变体的 .config 判断；老版本沿用这些取值（近似）"}
    json.dump(ctl, open(out / "controls.json", "w"), indent=1, ensure_ascii=False)
    print(r12, "files", len(files), "seeds", dict(ctl["seeds"]), "reads", dict(ctl["reads"]), "rows", dict(ctl["rows"]),
          "unknown_src", len(unknown_src), "secs", ctl["secs"], flush=True)
    for a, e in tab.items():
        print("  arch", a, e["changed"], e["how"], "configs", e["effective_configs"], "approx" if e["cond_approx"] else "")
    for r in rows:
        print(f"  {r['verdict']} {r['config_state']} {r['arch']} {r['file']}:{r['line']} {r['func']} {r['how']}({r['obj']}) need={r['need']} passed={r['passed']} hit={r['hit']}")
    return tab, reads, rows, ctl


# ------------------------------------------------------------------ gates
FIX_TAB = None


def g0():
    res = []
    tab = effective(archtab(DF), configs())

    def ok(name, cond, info=""):
        res.append({"name": name, "ok": bool(cond), "info": info})
    ch = {a: set(e["changed"]) for a, e in tab.items()}
    ok("1a arm64 {dirty,young}", ch.get("arm64") == {"dirty", "young"}, sorted(ch.get("arm64", [])))
    ok("1b riscv {dirty,young} 且条件含 SVNAPOT", ch.get("riscv") == {"dirty", "young"} and
       any("RISCV_ISA_SVNAPOT" in c[1] for c in tab["riscv"]["conds"]), [sorted(ch.get("riscv", [])), tab["riscv"]["conds"]])
    ok("1c s390 全部（转换）", "all" in ch.get("s390", set()) and any("转换" in h for h in tab["s390"]["how"]), tab["s390"]["how"])
    ok("1d ppc8xx 全部（换表项）", "all" in ch.get("powerpc", set()) and any("另一个表项" in h for h in tab["powerpc"]["how"]), tab["powerpc"]["how"])
    ok("1e arm 含 present", "present" in ch.get("arm", set()), sorted(ch.get("arm", [])))
    ok("1f 有效实现：arm64、riscv64、riscv64_thp、s390、ppc8xx", tab["arm64"]["effective_configs"] == ["arm64"] and
       set(tab["riscv"]["effective_configs"]) == {"riscv64", "riscv64_thp"} and tab["s390"]["effective_configs"] == ["s390"] and
       tab["powerpc"]["effective_configs"] == ["ppc8xx"], {a: e["effective_configs"] for a, e in tab.items()})
    W = "int walkx(struct pvw *pw)\n{\n\tpw->pte = hugetlb_walk(a, b, c);\n\treturn 1;\n}\n"

    def case(code):
        reads, unk, _ = analyze({"mm/fx.c": W + code}, tab)
        return rows_of(reads, tab), reads, unk

    def archs(rows, v="候选"):
        return sorted({r["arch"] for r in rows if r["verdict"] == v})
    c2 = "static void f2(struct vm_area_struct *vma)\n{\n\tpte_t *p = hugetlb_walk(vma, 0, 0);\n\tpte_t e = ptep_get(p);\n\tif (pte_dirty(e))\n\t\tfoo();\n}\n"
    r, _, _ = case(c2)
    ok("2 ptep_get+pte_dirty → arm64、riscv、s390、8xx", set(archs(r)) >= {"arm64", "riscv", "s390", "powerpc"}, archs(r))
    r, rd, _ = case(c2.replace("ptep_get(p)", "huge_ptep_get(mm, 0, p)"))
    ok("3 huge_ptep_get → 0 行", not r and any(x["status"] == "等价读取" for x in rd), len(r))
    r, _, _ = case(c2.replace("pte_dirty(e)", "pte_none(e)"))
    ok("4 只用 pte_none → arm64/riscv 不报，s390/8xx 报", "arm64" not in archs(r) and "riscv" not in archs(r)
       and {"s390", "powerpc"} <= set(archs(r)), archs(r))
    c5 = ("static void f5(struct vm_area_struct *vma, struct pvw *pw)\n{\n\tpte_t e;\n\twalkx(pw);\n"
          "\tif (is_vm_hugetlb_page(vma)) {\n\t\te = huge_ptep_get(mm, 0, pw->pte);\n\t} else {\n\t\te = ptep_get(pw->pte);\n\t}\n"
          "\tif (pte_dirty(e))\n\t\tfoo();\n}\n")
    r, rd, _ = case(c5)
    ok("5a else 分支 → 0 行", not r and any(x["status"] == "上层分支排除" for x in rd), [x.get("path") for x in rd])
    c5b = ("static void f6(struct vm_area_struct *vma, struct pvw *pw)\n{\n\tpte_t e;\n\twalkx(pw);\n"
           "\tif (unlikely(is_vm_hugetlb_page(vma))) {\n\t\tbar();\n\t\treturn;\n\t}\n\te = ptep_get(pw->pte);\n"
           "\tif (pte_dirty(e))\n\t\tfoo();\n}\n")
    r, rd, _ = case(c5b)
    ok("5b 提前 return 的守卫之后 → 0 行", not r and any(x["status"] == "上层分支排除" for x in rd), [x.get("path") for x in rd])
    c5c = ("static void f5c(struct folio *folio, struct pvw *pw)\n{\n\tpte_t e;\n\twalkx(pw);\n#ifdef CONFIG_SOMETHING_LONG_NAME\n"
           "\tif (!pw->pte) {\n\t\tbar();\n\t\tcontinue;\n\t}\n#endif\n\tif (folio_test_hugetlb(folio))\n\t\te = huge_ptep_get(mm, 0, pw->pte);\n"
           "\telse\n\t\te = ptep_get(pw->pte);\n\tif (likely(pte_present(e)))\n\t\tfoo();\n}\n")
    r, rd, _ = case(c5c)
    ok("5c（修订 1）#ifdef 之后无括号 else → 0 行", not r and any(x["status"] == "上层分支排除" for x in rd), [x.get("path") for x in rd])
    c6 = ("static int cb6(pte_t *ptep, unsigned long hmask, unsigned long addr, unsigned long end, struct mm_walk *walk)\n{\n"
          "\tpte_t e = ptep_get(ptep);\n\treturn pfn_ok(pte_pfn(e));\n}\nstatic const struct mm_walk_ops o6 = {\n\t.hugetlb_entry = cb6,\n};\n")
    r, _, _ = case(c6)
    ok("6 回调参数 + pte_pfn → s390/8xx 报，arm64 不报", {"s390", "powerpc"} <= set(archs(r)) and "arm64" not in archs(r), archs(r))
    c7 = "static void f7(struct pvw *pw)\n{\n\twalkx(pw);\n\tif (pte_dirty(ptep_get(pw->pte)))\n\t\tfoo();\n}\n"
    r, rd, unk = case(c7)
    ok("7 调用方没有大页分支 → 来源未知、0 行候选", not archs(r) and any(u["func"] == "f7" for u in unk), [len(r), len(unk)])
    out = {"pass": all(x["ok"] for x in res), "rows": res}
    json.dump(out, open(HERE / "g0.json", "w"), indent=1, ensure_ascii=False, default=list)
    for x in res:
        print(("OK " if x["ok"] else "BAD"), x["name"], x["info"])
    print("G0 pass", out["pass"])


def g1():
    _, reads_c, rows_c, _ = run(CALIB)
    _, reads_d, rows_d, ctl_d = run(DF)
    cal = []
    for f, fn in CALIB_FUNCS:
        rc = [r for r in rows_c if r["file"] == f and r["func"] == fn and r["verdict"] == "候选"]
        rd = [r for r in rows_d if r["file"] == f and r["func"] == fn and r["verdict"] == "候选"]
        rr = [r for r in reads_c if r["file"] == f and r["func"] == fn]
        cal.append({"file": f, "func": fn, "calib_rows": len(rc), "calib_archs": sorted({r["arch"] for r in rc}),
                    "calib_lines": sorted({r["line"] for r in rc}), "df_rows": len(rd),
                    "calib_reads": [{k: r.get(k) for k in ("line", "how", "obj", "status", "props", "passed", "path", "src")} for r in rr]})
    hit = sum(1 for c in cal if c["calib_rows"])
    g1ok = hit >= 4 and all(c["df_rows"] == 0 for c in cal)
    # G2 controls on df
    eq = [r for r in reads_d if r["status"] == "等价读取"]
    ex = [r for r in reads_d if r["status"] == "上层分支排除"]
    bad_eq = [r for r in rows_d if any(e["file"] == r["file"] and e["line"] == r["line"] for e in eq)]
    bad_ex = [r for r in rows_d if any(e["file"] == r["file"] and e["line"] == r["line"] and e["obj"] == r["obj"] for e in ex)]
    tabd = json.load(open(HERE / "out" / git("rev-parse", DF).strip()[:12] / "archtab.json"))
    bad_arch = [r for r in rows_d if r["arch"] not in tabd]
    g2 = {"equiv_reads": len(eq), "excluded_reads": len(ex), "rows_on_equiv": len(bad_eq), "rows_on_excluded": len(bad_ex),
          "rows_on_non_override_arch": len(bad_arch), "pass": not bad_eq and not bad_ex and not bad_arch}
    res = {"G1": {"calib": CALIB, "hit": hit, "of": len(cal), "funcs": cal, "pass": g1ok}, "G2": g2}
    json.dump(res, open(HERE / "g1.json", "w"), indent=1, ensure_ascii=False)
    for c in cal:
        print("calib", c["func"], "rows", c["calib_rows"], c["calib_archs"], c["calib_lines"], "df_rows", c["df_rows"])
    print("G1 hit", hit, "/", len(cal), "pass", g1ok, "| G2", g2)


def frozen():
    head = git("rev-parse", "--short=12", "HEAD").strip()
    st = git("status", "--porcelain")
    r = {"head": head, "status_lines": len(st.splitlines()), "pass": head == DF and not st.strip(),
         "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = HERE / "g3.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(r)
    json.dump(d, open(p, "w"), indent=1)
    print(r)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "g0":
        g0()
    elif cmd == "run":
        run(sys.argv[2])
    elif cmd == "g1":
        g1()
    elif cmd == "frozen":
        frozen()
