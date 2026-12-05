"""Pure C-source text utilities, JSON I/O, and git-independent directory grep.

Self-contained helpers converged from recvreq / recvchk / recvrole1..5 / anyverec3.
No global mutable state.
"""
import bisect
import gzip
import json
import os
import re
import subprocess
from pathlib import Path

ARCHS = ("riscv", "x86", "arm64", "arm", "powerpc")
SKIP_TOP = {"tools", "scripts", "Documentation", "samples", "usr", "LICENSES"}
NOT_KERNEL = re.compile(
    r"/boot/|/vdso|/purgatory/|/realmode/|^drivers/firmware/efi/libstub/"
    r"|^mm/kasan/|^mm/kmsan/|^kernel/kcsan/|^lib/ubsan\.c$"
)

KW = {
    "if", "while", "for", "switch", "return", "sizeof", "do", "else", "case", "goto",
    "typeof", "__typeof__", "defined", "__builtin_expect", "asm", "__asm__",
    "_Static_assert", "static_assert",
}
WRAP = {
    "unlikely", "likely", "WARN_ON", "WARN_ON_ONCE", "WARN", "WARN_ONCE",
    "data_race", "READ_ONCE", "__tag_reset",
}
ASSERT_RE = re.compile(
    r"\b(BUG_ON|VM_BUG_ON(?:_PAGE|_FOLIO|_VMA|_MM|_PGFLAGS)?|VIRTUAL_BUG_ON|WARN|WARN_ON|WARN_ON_ONCE|WARN_ONCE|"
    r"VM_WARN_ON(?:_ONCE)?(?:_PAGE|_FOLIO|_VMA|_MM)?|VM_WARN_ONCE|VM_WARN_ON_ONCE_PAGE)\s*\("
)
IDENT = re.compile(r"[A-Za-z_]\w*")
CAST = re.compile(
    r"^\(\s*(?:(?:const|volatile|unsigned|signed|struct|union|enum|long|short)\s+)*[A-Za-z_]\w*[\s\*]*\)\s*"
)
REPR_WRAP = ("__tag_reset", "untagged_addr")
DECL_MULTI = re.compile(r"(?:^|[;{}])\s*((?:[A-Za-z_]\w*\s*\**\s+)+)\**\s*([A-Za-z_]\w*)\s*=\s*([^;=][^;]*);")


# ------------------------------------------------------------------ JSON I/O
def jload(path):
    p = Path(path)
    if str(p).endswith(".gz"):
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def jdump(obj, path, indent=1):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if str(p).endswith(".gz"):
        with gzip.open(p, "wt", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False)
    else:
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=indent, default=str)


# ------------------------------------------------------------------ C text scanning
def blank(src):
    """Replace comments and string/char literal contents with spaces while keeping newlines."""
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


def strip_comments(s):
    """Remove /* ... */ and // ... comments while preserving string/char literals."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            q, j = c, i + 1
            while j < n and s[j] != q:
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
            out.append(" ")
        else:
            out.append(c)
            i += 1
    return "".join(out)


def clean_text(s):
    return re.sub(r"\s+", " ", strip_comments(s)).strip()


def preproc(text):
    """Record #if stack per line and #defines; blank directive lines with equal-length spaces."""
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
                    defines.append({
                        "name": md.group(1),
                        "line": i + 1,
                        "fn": md.group(2) is not None,
                        "params": [p.strip() for p in (md.group(3) or "").split(",") if p.strip()],
                        "body": md.group(4).strip(),
                        "ifs": list(stack),
                    })
            for k in range(i, j + 1):
                per.append(list(stack))
                lines[k] = " " * len(lines[k])
            i = j + 1
            continue
        per.append(list(stack))
        i += 1
    return "\n".join(lines), per, defines


def match_paren(t, i, o="(", c=")"):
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


def split_bool_ops(x):
    """Split operands joined by && / || at depth 0 (outer parens peeled)."""
    x = x.strip()
    while x.startswith("(") and match_paren(x, 0) == len(x) - 1:
        x = x[1:-1].strip()
    ops, d, last, i = [], 0, 0, 0
    while i < len(x):
        c = x[i]
        if c in "([":
            d += 1
        elif c in ")]":
            d -= 1
        elif d == 0 and x.startswith(("&&", "||"), i):
            ops.append(x[last:i].strip())
            last = i + 2
            i += 1
        i += 1
    ops.append(x[last:].strip())
    return [o for o in ops if o]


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


def strip_wrap(c, extra_wrap=None):
    wr = WRAP if extra_wrap is None else (WRAP | extra_wrap)
    c = c.strip()
    for _ in range(6):
        while c.startswith("(") and match_paren(c, 0) == len(c) - 1:
            c = c[1:-1].strip()
        m = re.match(r"(\w+)\s*\(", c)
        if m and m.group(1) in wr and match_paren(c, m.end() - 1) == len(c) - 1:
            inner = split_top(c[m.end():-1])
            c = inner[0]
            continue
        break
    return c


def inner_cond(stmt):
    """Extract condition inside `if (X)` / `BUG_ON(X)` / `WARN_ON_ONCE(X)` with wrappers stripped."""
    m = re.search(r"\(", stmt)
    if not m:
        return stmt
    b = match_paren(stmt, m.start())
    x = stmt[m.start() + 1:b] if b > 0 else stmt[m.start() + 1:]
    return strip_wrap(x).strip()


def line_starts(t):
    st = [0]
    for i, ch in enumerate(t):
        if ch == "\n":
            st.append(i + 1)
    return st


def line_no(ls, off):
    lo, hi = 0, len(ls)
    while lo < hi:
        mid = (lo + hi) // 2
        if ls[mid] <= off:
            lo = mid + 1
        else:
            hi = mid
    return lo


def stmt_end(t, i, lim):
    """From i, index of first ';' at bracket depth 0 (or lim)."""
    d = 0
    while i < lim:
        c = t[i]
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
            if d < 0:
                return i
        elif c == ";" and d == 0:
            return i
        i += 1
    return lim


def last_stmt(body):
    """Return last top-level statement text inside a block or single statement."""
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


def aliases_of(body, params):
    """Parameter aliases including multi-word type declarations (recvreq + recvrole5)."""
    al = {}
    for m in re.finditer(
        r"(?:^|[;{}])\s*(?:(?:const|unsigned|signed|struct|union|long)\s+)*[A-Za-z_]\w*[\s\*]+([A-Za-z_]\w*)\s*=\s*([^;]+);",
        body,
    ):
        rhs = strip_arg(m.group(2))
        if rhs in params:
            al[m.group(1)] = rhs
    for m in DECL_MULTI.finditer(body):
        words = m.group(1).split()
        if any(w.strip("*") in ("return", "if", "else", "case", "goto") for w in words):
            continue
        rhs = strip_arg(m.group(3))
        if rhs in params and m.group(2) not in params:
            al.setdefault(m.group(2), rhs)
    return al


def layer_of(rel):
    if NOT_KERNEL.search(rel):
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
    if name in KW or "=" in pre or re.search(r"\b(struct|union|enum)\s*$", pre.strip()) or pre.strip().endswith(("(", ",")):
        return None
    raw = split_top(h[k + 1:-1])
    ps = [param_name(p) for p in raw]
    ps = [p for p in ps if p is not None] if not (len(ps) == 1 and ps[0] is None) else []
    ptypes = {}
    for p in raw:
        m2 = re.search(r"\bstruct\s+(\w+)\s*[\*\s]*(?:const\s+)?\b(\w+)\s*$", p)
        if m2:
            ptypes[m2.group(2)] = m2.group(1)
    return {"name": name, "params": ps, "ptypes": ptypes}


def parse_functions(root, rel):
    """Parse top-level function definitions of one file under `root` (pathchk/recvchk compatible)."""
    try:
        src = open(os.path.join(str(root), rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    lay, arch = layer_of(rel)
    t, _ifs, _defines = preproc(blank(src))
    nl = [i for i, ch in enumerate(t) if ch == "\n"]
    line_of = lambda off: bisect.bisect_right(nl, off - 1) + 1  # noqa: E731
    out, tops = [], []
    d, last, i, n = 0, 0, 0, len(t)
    while i < n:
        ch = t[i]
        if ch == "{" and d == 0:
            j = match_paren(t, i, "{", "}")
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


class SourceCache:
    """Bounded LRU-style cache of (raw, blanked) source texts under an explicit source root or git rev."""
    def __init__(self, root, max_entries=400, git_rev=None):
        self.root = Path(root)
        self.max_entries = max_entries
        self.git_rev = git_rev
        self.cache = {}

    def get(self, rel):
        if rel not in self.cache:
            if self.git_rev:
                p = subprocess.run(
                    ["git", "-C", str(self.root), "show", f"{self.git_rev}:{rel}"],
                    capture_output=True,
                )
                raw = p.stdout.decode("utf-8", errors="replace") if p.returncode == 0 else None
            else:
                try:
                    raw = (self.root / rel).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    raw = None
            self.cache[rel] = None if raw is None else (raw, blank(raw))
            if len(self.cache) > self.max_entries:
                self.cache.pop(next(iter(self.cache)))
        return self.cache[rel]


# ------------------------------------------------------------------ git-independent grep
def grep_like_git(root, args):
    """Run GNU grep over `root` matching `git grep` arguments, output format, and byte-path sort order."""
    a = list(args)
    dd = a.index("--") if "--" in a else len(a)
    head, specs = a[:dd], a[dd + 1:]
    flags = [x for x in head[:-1] if x.startswith("-")]
    pat = head[-1]
    globs = [s for s in specs if "*" in s]
    paths = [s for s in specs if "*" not in s] or ["."]
    cmd = ["grep", "-r", "-n"] + [f for f in flags if f != "-n"] + [f"--include={g}" for g in globs] + ["-e", pat, "--"] + paths
    p = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, errors="replace")
    hits = []
    for line in p.stdout.splitlines():
        m = re.match(r"(?:\./)?([^:]+):(\d+):(.*)$", line, re.S)
        if m:
            hits.append((m.group(1), int(m.group(2)), m.group(3)))
    hits.sort(key=lambda h: (h[0].encode(), h[1]))
    return "".join(f"{f}:{n}:{t}\n" for f, n, t in hits)
