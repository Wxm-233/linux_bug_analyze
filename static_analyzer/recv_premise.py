"""Receiver-use premise extraction and LLM role classification (Source 2).

Self-contained convergence of recvreq + recvrole1..5 + recvmain with explicit
parameters (no hardcoded df2908090cda paths, no cross-round monkey-patching).
Includes:
- state_of_v2: precise condition state classification (alignment / null / errptr /
  predicate / range without shift false-positives / other), plus state_of_v1 for
  exact legacy regression;
- optional pre-condition assignment capture (`include_pre_assign=True`) to supply
  the last assignment to the checked target before the condition (fixing M08-like
  missing context while preserving byte-identical cache replay when False).
"""
import copy
import hashlib
import json
import re
import shutil
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from . import textutil as TU

HERE = Path(__file__).resolve().parent
PROMPT_PATH = HERE / "prompt_role.txt"
MODEL = "Kimi-K3.1-Pro"
LEGACY_CACHE_MODELS = ("Kimi-K3.1-Pro-HighSpeed",)
URL = "https://llmapi.isrc.ac.cn/v1/chat/completions"
MAX_STMTS = 12
MAX_TOK = 3000
DEFAULT_BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")

ROLES = ("使用前提", "前一步失败处理", "正常查询结果", "正常分派", "证据不足")
PROXY2ROLE = {"前提": "使用前提", "失败处理": "前一步失败处理", "查询结果": "正常查询结果", "分派": "正常分派"}
SHAPE2PRED = {"判空": "非空", "错误指针": "非错误指针", "对齐": "对齐", "范围": "范围内", "谓词": "谓词为真", "其他": "其他"}

ROLE_RE = re.compile(r"入参(\d+)")
EXIT_LAST = re.compile(r"(return\b|goto\s+\w+|continue\b|BUG\s*\(|panic\s*\()")
LABEL = re.compile(r"\b(case\b[^:;]*|default\s*):(?!:)")
NULLCHK = r"(?:!\s*{x}\b(?!\s*(?:->|\.|\[|\())|\b{x}\s*==\s*NULL|NULL\s*==\s*\b{x}\b|\b{x}\s*!=\s*NULL)"

PRED_LIKE = re.compile(
    r"^(is_|has_|can_|__is_|may_|need_)|(_valid|_ok|_present|_empty|_none|_aligned|_allowed|_supported|_enabled)$"
    r"|^access_ok$|^virt_addr_valid$"
)
DISPATCH = re.compile(r"\b(strcmp|strncmp|strstarts|memcmp|str_has_prefix|sysfs_streq|parse_\w*|\w*_parse\w*)\s*\(")
QUERY_NAME = re.compile(r"find|lookup|get|_to_|search")

ARCHDIR = {
    "i386": "x86", "i386am": "x86", "x86_64": "x86",
    "arm32": "arm", "arm": "arm", "mips32": "mips",
    "ppc32": "powerpc", "powerpc": "powerpc",
    "rv32": "riscv", "riscv": "riscv", "arm64": "arm64",
}
Q_REC = "边界条目（绑定文件、接口名、入参槽）"
Q_WS = "按架构、接口名和实参位置（32 位构建无边界记录）"

OPS = (
    ("解引用", lambda s, v: re.search(rf"\b{v}\s*->|\*\s*\(?\s*{v}\b|\b{v}\s*\[", s)),
    ("作返回值", lambda s, v: re.match(rf"\s*return\b[^;]*\b{v}\b", s)),
    ("作实参", lambda s, v: re.search(rf"\b[A-Za-z_]\w*\s*\([^;]*\b{v}\b", s)),
    ("赋给别处", lambda s, v: re.search(rf"[^=!<>]=(?!=)[^;]*\b{v}\b", s)),
    ("运算或比较", lambda s, v: True),
)

# ------------------------------------------------------------------ state_of_v2 patterns
_ERR_RE = re.compile(r"\bIS_ERR(?:_OR_NULL)?\s*\(")
_ALIGN_HELP_RE = re.compile(r"\b(?:IS_ALIGNED|PAGE_ALIGNED|offset_in_page)\s*\(")
_ALIGN_SUB1_RE = re.compile(r"&\s*\(\s*[^()&|]+?\s*-\s*1\s*\)")
_ALIGN_NAME_RE = re.compile(
    r"&\s*~?\s*\(?\s*[A-Za-z_]\w*(?:ALIGN|PAGE_MASK|PMD_MASK|PUD_MASK|P4D_MASK|PGDIR_MASK|SECT_MASK|OFFSET_MASK|SHMLBA)\w*"
)
_ALIGN_LOW_RE = re.compile(r"&\s*(?:0x(?:1|3|03|7|07|f|0f|1f|3f|7f|ff|fff)|3|7|15|31|63)\b")
_HIGH_SHIFT_RE = re.compile(
    r"^\s*(?:\([^)]+\)\s*)?[A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)*\s*>>\s*\(?\s*(?:32|64\s*-|32\s*-|[A-Z_]*BITS)"
)


# ------------------------------------------------------------------ version context
class VersionContext:
    """Explicit per-version source tree and function table (replaces global VCtx)."""
    def __init__(self, version, src_root, funcs, *, git_rev=None):
        self.version = version
        self.src_root = Path(src_root)
        self.git_rev = git_rev
        self.funcs = funcs
        self.by_name = defaultdict(list)
        self.fid = {}
        self.arch_defs = {}
        for f in funcs:
            self.by_name[f["name"]].append(f)
            self.fid[f"{f['file']}:{f['line']}:{f['name']}"] = f
            if f.get("layer") == "arch":
                self.arch_defs.setdefault((f["arch"], f["name"]), set()).add(f["file"])
        self.arch_def_pairs = set(self.arch_defs.keys())
        self.src = TU.SourceCache(self.src_root, git_rev=git_rev)

    @classmethod
    def from_files(cls, version, src_root, funcs_path, *, git_rev=None):
        return cls(version, src_root, TU.jload(funcs_path), git_rev=git_rev)


# ------------------------------------------------------------------ 1. downstream receivers
def downstream_slots(rec):
    """Return 0-based argument slots passed downward to an arch definition."""
    if rec.get("kind") not in ("调用", "宏") or not (rec.get("bind") or {}).get("label", "").startswith("架构层"):
        return []
    out = []
    for res in rec.get("resources") or []:
        m = ROLE_RE.fullmatch(res.get("role", ""))
        if m and res.get("dir") == "下行":
            out.append(int(m.group(1)) - 1)
    return out


def is_nommu_file(rel):
    return "nommu" in Path(rel).name.lower()


def filter_arch_files(files, filter_nommu=False):
    files = sorted(files)
    if not filter_nommu:
        return files
    mmu = [f for f in files if not is_nommu_file(f)]
    return mmu if mmu else files


def receiver_of(rec):
    return rec["bind"]["def"].rsplit(":", 1)[0], rec["iface"]


def receivers_of(rec, arch_defs=None, filter_nommu=False):
    """Resolve declaration bindings to same-name arch definitions in that arch directory."""
    f, n = receiver_of(rec)
    if "（声明）" in rec["bind"]["def"]:
        m = re.match(r"arch/([^/]+)/", f)
        hit = (arch_defs or {}).get((m.group(1), n)) if m else None
        if hit:
            return [(x, n) for x in filter_arch_files(hit, filter_nommu=filter_nommu)]
    return [(f, n)]


def seed_ws_receivers(table_rows, arch_defs, *, filter_nommu=True):
    """Extract (file, iface, slot, caller_tag) receivers from WS table evidence."""
    out = []
    if not table_rows or not arch_defs:
        return out
    for row in table_rows:
        if row.get("engine") != "WS":
            continue
        for e in row.get("evidence") or []:
            arg = e.get("arg")
            iface = e.get("iface")
            if not isinstance(arg, int) or not iface:
                continue
            ad = ARCHDIR.get(e.get("mode") or e.get("build"))
            if not ad:
                continue
            hit = arch_defs.get((ad, iface))
            if not hit:
                continue
            tag = f"{e.get('mode') or e.get('build')}:{e.get('F')}:{e.get('line')}"
            for f in filter_arch_files(hit, filter_nommu=filter_nommu):
                out.append((f, iface, arg, tag))
    return out


def load_boundary_records(rec_dir, builds=DEFAULT_BUILDS):
    rec_dir = Path(rec_dir)
    for b in builds:
        p = rec_dir / f"rec_{b}.json.gz"
        if p.exists():
            for r in TU.jload(p):
                yield r


# ------------------------------------------------------------------ 2. matching & S1 binding
def matches(req, recv):
    if req["kind"] != "入参" or req["depth"] > 1 or req["shape"] == "配置":
        return False
    slots = recv.get((req["holder_file"], req["holder_name"]))
    return bool(slots) and bool(set(req["pos"]) & slots)


def s1_ok(req, arch_def_pairs):
    """Chain binding check: arch holder cannot cross arch or inherit an overridden generic name."""
    if req["depth"] == 0 or req["holder_layer"] != "arch":
        return True, None
    arch = req["holder_arch"]
    if req["origin_layer"] == "arch" and req["origin_arch"] != arch:
        return False, f"origin 属于 {req['origin_arch']}，holder 属于 {arch}"
    oname = req["origin"].split(":")[-1]
    if req["origin_layer"] != "arch" and (arch, oname) in arch_def_pairs:
        return False, f"{arch} 自己定义了 {oname}，不用公共 / 通用版"
    return True, None


def proxy_label(req, cond, exit_text, origin_name, setup_fns, pnames=()):
    c = TU.strip_wrap(cond)
    m = re.match(r"\s*!?\s*\(?\s*([A-Za-z_]\w*)\s*\(", c)
    if DISPATCH.search(c) or origin_name in setup_fns:
        return "分派"
    if (
        m and m.group(1) not in TU.KW and m.group(1) not in TU.WRAP
        and not PRED_LIKE.search(m.group(1)) and not re.fullmatch(r"[A-Z0-9_]+", m.group(1))
    ):
        b = TU.match_paren(c, m.end() - 1)
        args = [TU.strip_arg(x) for x in TU.split_top(c[m.end():b])] if b > 0 else []
        if not pnames or any(re.search(rf"\b{re.escape(p)}\b", x) for x in args for p in pnames):
            return "失败处理"
    if exit_text and re.match(r"\s*return\s*(NULL|0|false)\s*;", exit_text) and QUERY_NAME.search(origin_name):
        return "查询结果"
    return "前提"


# ------------------------------------------------------------------ 3. package & control-flow path check
def cond_span(bt, ls, body_a, body_b, line):
    """Locate the condition statement on `line` inside [body_a, body_b]: (stmt_start, cond_close, stmt_last, exit_span)."""
    if line - 1 >= len(ls):
        return None
    a0 = max(ls[line - 1], body_a)
    seg_end = ls[line] if line < len(ls) else body_b
    m_if = re.compile(r"\bif\s*\(").search(bt, a0, min(seg_end + 200, body_b))
    m_as = TU.ASSERT_RE.search(bt, a0, min(seg_end + 200, body_b))
    cand = [m for m in (m_if, m_as) if m and m.start() < seg_end]
    if not cand:
        return None
    m = min(cand, key=lambda x: x.start())
    p = m.end() - 1
    q = TU.match_paren(bt, p)
    if q < 0:
        return None
    if m is m_if:
        r = q + 1
        while r < body_b and bt[r] in " \t\n":
            r += 1
        if r < body_b and bt[r] == "{":
            e = TU.match_paren(bt, r, "{", "}")
            if e < 0:
                return None
        else:
            e = TU.stmt_end(bt, r, body_b)
        return m.start(), q, e, (q + 1, e)
    e = TU.stmt_end(bt, q + 1, body_b)
    return m.start(), q, e, None


def op_kind(stmt, v_pat):
    for name, fn in OPS:
        if fn(stmt, v_pat):
            return name
    return "运算或比较"


def reassigned(stmt, v):
    return (
        bool(re.search(rf"(?:^|[;{{}}(,\s])(?<![.>*&\[]){re.escape(v)}\s*=(?!=)", stmt))
        and not re.search(rf"(->|\.)\s*{re.escape(v)}\s*=(?!=)", stmt)
    )


def signature(raw, bt, ls, f):
    ln = f["line"]
    lines = []
    for k in range(ln, max(0, ln - 6), -1):
        t = raw[ls[k - 1]:ls[k] if k < len(ls) else len(raw)].rstrip("\n")
        lines.insert(0, t.strip())
        if re.search(rf"\b{re.escape(f['name'])}\s*\(", bt[ls[k - 1]:ls[k] if k < len(ls) else len(bt)]):
            break
    s = " ".join(x for x in lines if x)
    return re.sub(r"\s*\{\s*$", "", s)[:300]


def blocks_of(bt, a, b):
    st, out = [], []
    for i in range(a, b + 1):
        c = bt[i]
        if c == "{":
            st.append(i)
        elif c == "}" and st:
            out.append((st.pop(), i))
    return out


def block_exits(bt, blk):
    s = (TU.last_stmt(bt[blk[0] + 1:blk[1]]) or "").strip()
    return bool(EXIT_LAST.match(s))


def is_switch(bt, blk):
    return bool(re.search(r"\bswitch\s*\([^{}]*\)\s*$", bt[max(0, blk[0] - 200):blk[0]]))


def case_labels(bt, blk, blocks):
    inner = [x for x in blocks if blk[0] < x[0] and x[1] < blk[1]]
    out = []
    for m in LABEL.finditer(bt, blk[0] + 1, blk[1]):
        if not any(x[0] < m.start() < x[1] for x in inner):
            out.append(m.start())
    return out


def region(labels, p):
    r = [x for x in labels if x <= p]
    return r[-1] if r else -1


def else_span(bt, blk, lim):
    i = blk[1] + 1
    while i < lim and bt[i] in " \t\n":
        i += 1
    if not bt.startswith("else", i) or (i + 4 < lim and (bt[i + 4].isalnum() or bt[i + 4] == "_")):
        return None
    a = i
    i += 4
    while i < lim and bt[i] in " \t\n":
        i += 1
    if bt.startswith("if", i):
        j = bt.find("(", i)
        q = TU.match_paren(bt, j)
        k = q + 1
        while k < lim and bt[k] in " \t\n":
            k += 1
        if k < lim and bt[k] == "{":
            e = TU.match_paren(bt, k, "{", "}")
            nxt = else_span(bt, (k, e), lim)
            return (a, nxt[1] if nxt else e)
        e = TU.stmt_end(bt, k, lim)
        return (a, e)
    if i < lim and bt[i] == "{":
        return (a, TU.match_paren(bt, i, "{", "}"))
    return (a, TU.stmt_end(bt, i, lim))


def on_path(bt, body, cond_pos, cond_last, exit_span, p):
    """Return True iff offset p is on the continuing execution path after the condition."""
    ba, bb = body
    if p <= cond_last or (exit_span and exit_span[0] <= p <= exit_span[1]):
        return False
    blocks = blocks_of(bt, ba, bb)
    encl = sorted([x for x in blocks if x[0] < cond_pos < x[1]], key=lambda x: x[1] - x[0])
    child = None
    for B in encl:
        if B[0] < p < B[1]:
            if is_switch(bt, B):
                labs = case_labels(bt, B, blocks)
                if region(labs, cond_pos) != region(labs, p):
                    return False
            if child is not None:
                es = else_span(bt, child, B[1])
                if es and es[0] <= p <= es[1]:
                    return False
            return True
        if is_switch(bt, B):
            labs = case_labels(bt, B, blocks)
            r0 = region(labs, cond_pos)
            nxt = [x for x in labs if x > r0]
            seg_end = nxt[0] if nxt else B[1]
            last = (TU.last_stmt(bt[r0:seg_end]) or "").strip() if r0 >= 0 else ""
            if EXIT_LAST.match(last):
                return False
        elif block_exits(bt, B):
            return False
        child = B
    return False


def uses_after(raw, bt, ls, body_a, body_b, start, exit_span, names):
    out, stop = [], None
    pat = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b")
    i = start
    while i < body_b:
        if exit_span and exit_span[0] <= i < exit_span[1]:
            i = exit_span[1] + 1
            continue
        j = i
        while j < body_b and bt[j] not in ";{}":
            if bt[j] == "(":
                k = TU.match_paren(bt, j)
                j = k if k > 0 else j
            j += 1
        s_b = bt[i:j + 1]
        m = pat.search(s_b)
        if m and s_b.strip():
            v = m.group(1)
            p0 = i + len(s_b) - len(s_b.lstrip())
            ln = TU.line_no(ls, p0)
            if reassigned(s_b, v):
                stop = {"line": ln, "text": TU.clean_text(raw[i:j + 1])[:160]}
                break
            out.append({"line": ln, "text": TU.clean_text(raw[i:j + 1]), "op": op_kind(s_b, re.escape(v)), "var": v, "pos": p0})
        i = j + 1
    return out, stop


def cond_targets(cond_inner, names):
    """Extract target lvalue expressions rooted at `names` inside condition (e.g. mdesc->vmpck, p)."""
    if not names:
        return set()
    vs = "|".join(map(re.escape, names))
    found = set()
    for m in re.finditer(rf"\b(?:{vs})(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)*", cond_inner):
        expr = re.sub(r"\s+", "", m.group(0))
        found.add(expr)
        # Also include the root parameter/alias if a member was accessed (e.g. mdesc = get_desc(...))
        root = re.split(r"->|\.", expr)[0]
        if root in names:
            found.add(root)
    return found


def find_pre_assign(raw, bt, ls, body_a, cond_start, cond_inner, names):
    """Find the last plain assignment statement before `cond_start` targeting a checked value/field."""
    targets = cond_targets(cond_inner, names)
    if not targets:
        return None
    field_targets = {t for t in targets if "->" in t or "." in t}
    var_targets = {t for t in targets if t not in field_targets}
    last_hit = None
    i = body_a
    while i < cond_start:
        j = i
        while j < cond_start and bt[j] not in ";{}":
            if bt[j] == "(":
                k = TU.match_paren(bt, j)
                j = k if (k > 0 and k < cond_start) else j
            j += 1
        end = min(j + 1, cond_start)
        s_b = bt[i:end]
        st = s_b.strip()
        if st and st.endswith(";"):
            head = re.match(r"^([A-Za-z_]\w*)\b", st)
            if not (head and head.group(1) in ("if", "for", "while", "switch", "return", "goto", "case", "default", "else")):
                matched_target = None
                if field_targets:
                    mf = re.match(r"^\s*([A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)+)\s*=(?!=)", s_b)
                    if mf:
                        lhs = re.sub(r"\s+", "", mf.group(1))
                        if lhs in field_targets:
                            matched_target = lhs
                if matched_target is None and var_targets:
                    mv = re.match(
                        r"^\s*(?:(?:const|volatile|unsigned|signed|struct|union|enum|long|short|static|__user|__iomem)\s+)*"
                        r"(?:[A-Za-z_]\w*\s*\**\s+)?\*?([A-Za-z_]\w*)\s*=(?!=)",
                        s_b,
                    )
                    if mv and mv.group(1) in var_targets:
                        matched_target = mv.group(1)
                if matched_target is not None:
                    p0 = i + len(s_b) - len(s_b.lstrip())
                    last_hit = {
                        "line": TU.line_no(ls, p0),
                        "text": TU.clean_text(raw[i:end]),
                        "target": matched_target,
                    }
        i = j + 1
    return last_hit


def build_package(ctx, anchor, include_pre_assign=False):
    f = ctx.fid.get(anchor["origin"])
    rel = anchor["origin"].split(":")[0]
    s = ctx.src.get(rel) if f else None
    if not s:
        return None, "缺源码或定义"
    raw, bt = s
    ls = TU.line_starts(bt)
    ba = bt.find("{", ls[f["line"] - 1])
    bb = TU.match_paren(bt, ba, "{", "}")
    cs = cond_span(bt, ls, ba + 1, bb, anchor["line"])
    if not cs:
        return None, "条件定位失败"
    st0, cq, last, ex = cs
    params = f["params"]
    pname = params[anchor["slot"]] if anchor["slot"] < len(params) else None
    if not pname:
        return None, "形参缺名"
    al = TU.aliases_of(bt[ba + 1:bb], params)
    names = [pname] + [k for k, x in al.items() if x == pname]
    use, stop = uses_after(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
    for x in use:
        x["on_path"] = on_path(bt, (ba, bb), st0, last, ex, x["pos"])
    cond_raw = TU.clean_text(raw[st0:cq + 1])
    stm = [{"n": 1, "role": "签名", "line": f["line"], "text": TU.clean_text(signature(raw, bt, ls, f))}]
    pre_assign = None
    if include_pre_assign:
        pre_assign = find_pre_assign(raw, bt, ls, ba + 1, st0, TU.inner_cond(cond_raw), names)
        if pre_assign:
            stm.append({"n": len(stm) + 1, "role": "前赋值", "line": pre_assign["line"], "text": pre_assign["text"]})
    stm.append({"n": len(stm) + 1, "role": "条件", "line": anchor["line"], "text": cond_raw})
    if ex:
        stm.append({"n": len(stm) + 1, "role": "出口", "line": TU.line_no(ls, ex[0]), "text": TU.clean_text(raw[ex[0]:ex[1] + 1])})
    for c in anchor.get("chains") or []:
        if c["depth"] == 1 and c.get("via_line"):
            hs = ctx.src.get(c["holder"].split(":")[0])
            if hs:
                stm.append({
                    "n": len(stm) + 1,
                    "role": "调用者传值",
                    "line": c["via_line"],
                    "text": TU.clean_text(hs[0].split("\n")[c["via_line"] - 1]),
                })
            break
    room = MAX_STMTS - len(stm)
    uses = use[:room]
    dropped = max(0, len(use) - room)
    while uses and (sum(len(x["text"]) for x in stm) + sum(len(x["text"]) for x in uses)) // 3 > MAX_TOK:
        uses.pop()
        dropped += 1
    for x in uses:
        stm.append({"n": len(stm) + 1, "role": "使用", "line": x["line"], "text": x["text"], "op": x["op"], "on_path": x["on_path"]})
    callees = sorted({
        m for x in stm[1:] for m in re.findall(r"\b([A-Za-z_]\w*)\s*\(", x["text"])
        if m not in TU.KW and m not in TU.WRAP and m in ctx.by_name and not re.fullmatch(r"[A-Z0-9_]+", m)
    })
    pkg = {
        "stmts": stm,
        "n": len(stm),
        "tok_est": sum(len(x["text"]) for x in stm) // 3,
        "callees": callees,
        "dropped_uses": dropped,
        "on_path_uses": [x["n"] for x in stm if x.get("on_path")],
    }
    if include_pre_assign:
        pkg["pre_assign"] = pre_assign
    return {"package": pkg, "param": pname, "aliases": names[1:], "params": params, "use_stop": stop}, (
        "有使用证据" if uses else "没有使用语句"
    )


def unit_from(ctx, anchor, uid, extra=None, include_pre_assign=False):
    r, st = build_package(ctx, anchor, include_pre_assign=include_pre_assign)
    if not r:
        return dict(uid=uid, status=st)
    u = dict(anchor, uid=uid, status=st, file=anchor["origin"].split(":")[0], **r, **(extra or {}))
    u["depth"] = min([c["depth"] for c in anchor.get("chains") or []] or [anchor.get("depth", 0)])
    return u


def package_text(u, extra=None):
    lines = [
        f"函数所在文件：{u['file']}",
        f"候选值：{', '.join([u['param']] + u['aliases'])}",
        "编号语句（程序挑出，按出现顺序）：",
    ]
    for x in u["package"]["stmts"]:
        lines.append(f"#{x['n']} [{x['role']}] 第 {x['line']} 行：{x['text']}")
    lines.append(f"判断语句是 #{next(x['n'] for x in u['package']['stmts'] if x['role'] == '条件')}。")
    lines.append(f"可以点名要定义的函数：{', '.join(u['package']['callees']) or '（无）'}")
    if extra:
        lines.append(
            f"\n你上一次点名要的函数 {extra['name']} 的定义（{extra['where']}，至多 20 行）：\n{extra['text']}\n这一次 need 填 null。"
        )
    return "\n".join(lines)


def callee_def(ctx, u, name):
    fs = ctx.by_name.get(name, [])
    pick = [f for f in fs if f["layer"] == "arch" and f["arch"] == u.get("origin_arch")] or [
        f for f in fs if f["layer"] != "arch"
    ] or fs
    if not pick:
        return None
    f = sorted(pick, key=lambda x: (x["file"], x["line"]))[0]
    s = ctx.src.get(f["file"])
    if not s:
        return None
    raw = s[0].split("\n")
    a = max(0, f["line"] - 4)
    while a < f["line"] - 1 and not re.search(rf"\b{re.escape(name)}\s*\(", raw[a]):
        a += 1
    b = min(len(raw), a + 20, f["end"])
    return {"name": name, "where": f"{f['file']}:{f['line']}", "text": "\n".join(raw[a:b])}


# ------------------------------------------------------------------ 4. verifier & state classifiers
def only_call_arg(cond, v):
    s = list(cond)
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", cond):
        if m.group(1) in TU.KW or m.group(1) in TU.WRAP:
            continue
        b = TU.match_paren(cond, m.end() - 1)
        if b > 0:
            for k in range(m.end(), b):
                s[k] = " "
    blanked = "".join(s)
    return bool(re.search(rf"\b{re.escape(v)}\b", cond)) and not re.search(rf"\b{re.escape(v)}\b", blanked)


def pred_range_fixed(cond, names):
    vs = "|".join(map(re.escape, names))
    return bool(
        re.search(rf"\b(?:{vs})\b[^&|?:;]*?(<=|>=|<|>|==|!=)|(<=|>=|<|>|==|!=)[^&|?:;]*?\b(?:{vs})\b", cond)
    )


def check5(u, ans):
    """Mechanical verification of a role-only model answer."""
    if not isinstance(ans, dict):
        return "拒收", ["格式：不是 JSON 对象"]
    st = {x["n"]: x for x in u["package"]["stmts"]}
    role = ans.get("role")
    if role not in ROLES or "value" not in ans or "condition" not in ans:
        return "拒收", ["格式：字段或角色不对"]
    ev = ans.get("evidence") or []
    if not isinstance(ev, list) or any(not isinstance(e, int) or e not in st for e in ev):
        return "拒收", ["格式：证据编号不在包里"]
    if role == "证据不足":
        return "未解决", []
    names = [u["param"]] + (u.get("aliases") or [])
    if ans.get("value") not in names:
        return "拒收", [f"错对象：{ans.get('value')}"]
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    if ans.get("condition") != cno:
        return "拒收", [f"错条件：{ans.get('condition')}"]
    cond = TU.inner_cond(st[cno]["text"])
    ops = TU.split_bool_ops(cond)
    if len(ops) >= 2:
        others = [x for x in (u.get("params") or []) if x not in names]
        nulled = [x for x in others for o in ops if re.fullmatch(NULLCHK.format(x=re.escape(x)), o.strip())]
        if nulled and all(only_call_arg(cond, x) for x in names if re.search(rf"\b{re.escape(x)}\b", cond)):
            return "拒收", [f"C10：值归错（条件判空的是另一个形参 {nulled[0]}）"]
    if role != "使用前提":
        return "非前提角色", []
    if not u["package"].get("on_path_uses"):
        return "待补证", ["路径检查没挑出继续路径上的使用语句"]
    return "已核对前提", []


def correct5(lab, u, ans, outcome):
    if lab["role"] == "不能裁定" or ans is None or outcome in ("拒收", "未解决"):
        return False
    return ans.get("role") == lab["role"] and ans.get("value") in [lab["value"]] + (u.get("aliases") or [])


def state_of_v1(u):
    """Legacy state mapping from recvreq shape (kept for exact recvmain_20261203 regression)."""
    p = SHAPE2PRED.get(u["shape"], "其他")
    arg = (u["preds"][0] if u["preds"] else "") if p == "谓词为真" else (u["cond"] if p == "其他" else "")
    return {"predicate": p, "arg": arg}


def state_of_v2(u):
    """Upgraded condition state classifier (fixes shift-as-range and bitmask-alignment misses)."""
    cond = re.sub(r"\s+", " ", u.get("cond") or "").strip()
    c = TU.strip_wrap(cond)
    preds = u.get("preds") or []
    names = [x for x in ([u.get("param")] + (u.get("aliases") or [])) if x]

    # 1. Error pointer
    if _ERR_RE.search(c):
        return {"predicate": "非错误指针", "arg": ""}

    # 2. Alignment (before range/predicate so `(addr - (pgoff << PAGE_SHIFT)) & (SHMLBA - 1)` is 对齐)
    if _ALIGN_HELP_RE.search(c) or _ALIGN_SUB1_RE.search(c) or _ALIGN_NAME_RE.search(c) or _ALIGN_LOW_RE.search(c):
        return {"predicate": "对齐", "arg": ""}

    # 3. Direct null check on the parameter or alias itself
    if names:
        vs = "|".join(map(re.escape, names))
        if re.fullmatch(rf"!\s*\(?\s*(?:{vs})\s*\)?|(?:{vs})\s*[!=]=\s*NULL|NULL\s*[!=]=\s*(?:{vs})", c):
            return {"predicate": "非空", "arg": ""}

    # 4. Named predicate call
    if preds:
        return {"predicate": "谓词为真", "arg": preds[0]}

    # 5. Range: strip `->`, `<<`, `>>` BEFORE checking relational operators; keep pure high-bit overflow shift
    c_noshift = c.replace("->", "").replace("<<", " ").replace(">>", " ")
    if re.search(r"<=|>=|<|>", c_noshift) or _HIGH_SHIFT_RE.match(c):
        return {"predicate": "范围内", "arg": ""}

    # 6. Fallback
    return {"predicate": "其他", "arg": u.get("cond") or ""}


# ------------------------------------------------------------------ 4b. Deterministic condition polarity resolver
HARD_BUG_EXITS = frozenset({
    "BUG_ON", "VM_BUG_ON", "VIRTUAL_BUG_ON",
    "VM_BUG_ON_PAGE", "VM_BUG_ON_FOLIO", "VM_BUG_ON_VMA", "BUILD_BUG_ON",
})
WARN_ONLY_EXITS = frozenset({
    "WARN_ON", "WARN_ON_ONCE", "VM_WARN_ON", "VM_WARN_ON_ONCE", "WARN", "WARN_ONCE",
})
_EXIT_ACTION_TEXT = {
    "报错退出": "提前返回错误",
    "跳转退出": "跳转至出错出口",
    "断言": "条件成立即触发断言",
}
_CMP_FLIP = {"==": "!=", "!=": "==", "<": ">=", "<=": ">", ">": "<=", ">=": "<"}
_ATOM_EXPR_RE = re.compile(r"^(?:\*+)?[A-Za-z_]\w*(?:(?:\.|->)[A-Za-z_]\w*|\[[^\]]+\]|\([^()]*\))*$")
_BITMASK_HINT_RE = re.compile(r"(?:MASK|ALIGN|SHMLBA|0x[0-9a-fA-F]+|\bPAGE_SIZE\b|-\s*1\b|~)")


def _collapse_ws(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def _strip_outer_parens(expr):
    s = _collapse_ws(expr)
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        in_str = None
        esc = False
        matched_end = False
        for i, ch in enumerate(s):
            if esc:
                esc = False
                continue
            if in_str:
                if ch == "\\":
                    esc = True
                elif ch == in_str:
                    in_str = None
                continue
            if ch in ("'", '"'):
                in_str = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    matched_end = (i == len(s) - 1)
                    break
        if matched_end:
            s = s[1:-1].strip()
        else:
            break
    return s


def _scan_top_level(s):
    """Yield (index, char) for positions at bracket/paren depth 0 outside strings."""
    depth_p = depth_b = depth_c = 0
    in_str = None
    esc = False
    for i, ch in enumerate(s):
        if esc:
            esc = False
            continue
        if in_str:
            if ch == "\\":
                esc = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ("'", '"'):
            in_str = ch
            continue
        if ch == "(":
            depth_p += 1
        elif ch == ")":
            depth_p = max(0, depth_p - 1)
        elif ch == "[":
            depth_b += 1
        elif ch == "]":
            depth_b = max(0, depth_b - 1)
        elif ch == "{":
            depth_c += 1
        elif ch == "}":
            depth_c = max(0, depth_c - 1)
        elif depth_p == 0 and depth_b == 0 and depth_c == 0:
            yield i, ch


def _has_unsafe_top_level(s):
    """Detect top-level assignment, ternary, or comma operators."""
    n = len(s)
    for i, ch in _scan_top_level(s):
        if ch in ("?", ":", ","):
            return True
        if ch == "=":
            prev_ch = s[i - 1] if i > 0 else ""
            next_ch = s[i + 1] if i + 1 < n else ""
            if prev_ch not in ("=", "!", "<", ">") and next_ch != "=":
                return True
    return False


def _split_top_level_binop(s, op):
    """Split `s` on top-level 2-char operator `op` (e.g. '||' or '&&')."""
    parts, start = [], 0
    n = len(s)
    top = set(i for i, _ in _scan_top_level(s))
    i = 0
    while i < n - 1:
        if i in top and s[i:i + 2] == op:
            parts.append(s[start:i].strip())
            i += 2
            start = i
            continue
        i += 1
    parts.append(s[start:].strip())
    return parts


def _find_top_level_cmp(s):
    """Find a unique top-level relational/equality operator, ignoring ->, <<, >>."""
    n = len(s)
    top = set(i for i, _ in _scan_top_level(s))
    hits = []
    i = 0
    while i < n:
        if i not in top:
            i += 1
            continue
        two = s[i:i + 2]
        if two in ("->", "<<", ">>", "||", "&&"):
            i += 2
            continue
        if two in ("==", "!=", "<=", ">="):
            hits.append((i, i + 2, two))
            i += 2
            continue
        if s[i] in ("<", ">"):
            prev_ch = s[i - 1] if i > 0 else ""
            if prev_ch != "-":
                hits.append((i, i + 1, s[i]))
        i += 1
    return hits[0] if len(hits) == 1 else None


def _find_top_level_bitand(s):
    """Find a unique top-level bitwise `&` (not `&&` and not unary address-of)."""
    n = len(s)
    top = set(i for i, _ in _scan_top_level(s))
    hits = []
    i = 0
    while i < n:
        if i in top and s[i] == "&":
            prev_ch = s[i - 1] if i > 0 else ""
            next_ch = s[i + 1] if i + 1 < n else ""
            if prev_ch != "&" and next_ch != "&":
                lhs = s[:i].rstrip()
                if lhs and not lhs.endswith(("(", ",", "!", "~", "+", "-", "*", "/", "|", "^", "=", "<", ">")):
                    hits.append(i)
        i += 1
    return hits[0] if len(hits) == 1 else None


def _has_any_top_level_binary(s):
    """Check if `s` has any top-level binary operator (so `!s` needs parentheses)."""
    if len(_split_top_level_binop(s, "||")) > 1 or len(_split_top_level_binop(s, "&&")) > 1:
        return True
    if _find_top_level_cmp(s) is not None or _find_top_level_bitand(s) is not None:
        return True
    n = len(s)
    for i, ch in _scan_top_level(s):
        if ch in ("|", "^", "+", "-", "*", "/", "%"):
            if ch == "-" and i + 1 < n and s[i + 1] == ">":
                continue
            if ch == "*" and (i == 0 or s[:i].rstrip().endswith(("(", ",", "!", "~"))):
                continue
            if ch in ("+", "-") and (i == 0 or s[:i].rstrip().endswith(("(", ",", "!", "~", "=", "<", ">", "&", "|"))):
                continue
            return True
    return False


def negate_c_expr(expr):
    """Safely negate a C guard/assertion condition without dropping parentheses or operands."""
    s = _strip_outer_parens(expr)
    if not s:
        return ""
    if _has_unsafe_top_level(s):
        return f"!({s})"

    # 1. Top-level OR: !(A || B) -> neg(A) && neg(B)
    or_parts = _split_top_level_binop(s, "||")
    if len(or_parts) > 1:
        negs = []
        for part in or_parts:
            np = negate_c_expr(part)
            if len(_split_top_level_binop(np, "||")) > 1:
                np = f"({np})"
            negs.append(np)
        return " && ".join(negs)

    # 2. Top-level AND: keep `!(A && B)` to preserve exact operand grouping and readability
    and_parts = _split_top_level_binop(s, "&&")
    if len(and_parts) > 1:
        return f"!({s})"

    # 3. Leading unary `!` applying to the whole expression
    if s.startswith("!") and not s.startswith("!="):
        inner = s[1:].strip()
        inner_stripped = _strip_outer_parens(inner)
        if inner.startswith("(") and inner.endswith(")") and inner_stripped == _strip_outer_parens(inner):
            # Only unwrap if the outer parens match the entire `inner`
            if _strip_outer_parens(inner) != inner:
                return inner_stripped
        if not _has_any_top_level_binary(inner):
            return inner_stripped

    # 4. Unique top-level comparison operator
    cmp_hit = _find_top_level_cmp(s)
    if cmp_hit is not None:
        i, j, op = cmp_hit
        lhs, rhs = s[:i].strip(), s[j:].strip()
        if lhs and rhs:
            return f"{lhs} {_CMP_FLIP[op]} {rhs}"

    # 5. Unique top-level bitmask non-zero test (e.g. `addr & ~HPAGE_PMD_MASK`)
    band = _find_top_level_bitand(s)
    if band is not None:
        lhs, rhs = s[:band].strip(), s[band + 1:].strip()
        if lhs and rhs and _BITMASK_HINT_RE.search(rhs):
            return f"({lhs} & {rhs}) == 0"

    # 6. Simple atomic identifier / call / dereference / member expression
    if not _has_any_top_level_binary(s):
        return f"!{s}"

    return f"!({s})"


def resolve_condition_polarity(u, *, model_value=None):
    """Determine condition polarity, trigger action, resource reference, and required positive condition."""
    raw_cond = _collapse_ws(u.get("cond") or "")
    form = u.get("form")
    ex = u.get("exit")
    has_pa = bool((u.get("package") or {}).get("pre_assign"))
    param = u.get("param")
    resource_ref = {
        "param": param,
        "model_value": model_value or param,
        "slot": u.get("slot"),
        "value_version": "含前赋值(局部改写后)" if has_pa else "入参原值",
    }

    if not raw_cond:
        return {
            "raw_cond": "",
            "trigger_action": f"未确认动作(form={form or '?'}, exit={ex or '?'})",
            "resource_ref": resource_ref,
            "required_cond": None,
            "polarity_status": "未知",
        }

    if form == "条件退出" and ex in _EXIT_ACTION_TEXT:
        return {
            "raw_cond": raw_cond,
            "trigger_action": _EXIT_ACTION_TEXT[ex],
            "resource_ref": resource_ref,
            "required_cond": negate_c_expr(raw_cond),
            "polarity_status": "已定向",
        }
    if form == "断言" and ex in HARD_BUG_EXITS:
        return {
            "raw_cond": raw_cond,
            "trigger_action": f"硬断言中止({ex})",
            "resource_ref": resource_ref,
            "required_cond": negate_c_expr(raw_cond),
            "polarity_status": "已定向",
        }
    if form == "断言" and ex in WARN_ONLY_EXITS:
        return {
            "raw_cond": raw_cond,
            "trigger_action": f"仅告警后可能继续({ex})",
            "resource_ref": resource_ref,
            "required_cond": negate_c_expr(raw_cond),
            "polarity_status": "告警期望（可能继续）",
        }
    return {
        "raw_cond": raw_cond,
        "trigger_action": f"未确认动作(form={form or '?'}, exit={ex or '?'})",
        "resource_ref": resource_ref,
        "required_cond": None,
        "polarity_status": "未知",
    }


def format_receiver_prop_text(rk, p, *, polarity_mode="legacy"):
    if polarity_mode == "legacy" or "polarity_status" not in p:
        return f"接收方 {rk['name']}() 要求第 {rk['slot'] + 1} 个入参满足：{p['cond']}"
    st = p["polarity_status"]
    req_c = p.get("required_cond")
    raw_c = p.get("raw_cond") or _collapse_ws(p.get("cond") or "")
    act = p.get("trigger_action") or "退出/断言"
    if st == "已定向" and req_c:
        return f"接收方 {rk['name']}() 要求第 {rk['slot'] + 1} 个入参满足：{req_c}（原{act}条件：{raw_c}）"
    if st == "告警期望（可能继续）" and req_c:
        return f"接收方 {rk['name']}() 期望第 {rk['slot'] + 1} 个入参满足（{act}，不等于已保护）：{req_c}（原告警条件：{raw_c}）"
    return f"接收方 {rk['name']}() 含未定方向守卫（{act}）：{raw_c}"


# ------------------------------------------------------------------ 5. LLM client & cache layer
_STMT_LINE_RE = re.compile(r"^(#\d+\s+\[[^\]]+\])\s+第\s+\d+\s+行：", re.M)
_CALLEE_LINE_RE = re.compile(r"（([^，）]+?):\d+，至多 20 行）")


def normalize_package_text(text):
    """Strip only line numbers from package_text while keeping file, vars, roles, and C text intact."""
    t = _STMT_LINE_RE.sub(r"\1：", text)
    return _CALLEE_LINE_RE.sub(r"（\1，至多 20 行）", t)


def norm_cache_key(text, prompt_sha, model=MODEL):
    return hashlib.sha256((model + prompt_sha + normalize_package_text(text)).encode()).hexdigest()


def build_norm_index(
    units_list,
    cache_dirs,
    norm_dir,
    *,
    ctx=None,
    prompt_path=PROMPT_PATH,
    model=MODEL,
):
    """Build a read-only line-normalized secondary cache index from existing exact caches (0 calls)."""
    norm_dir = Path(norm_dir)
    norm_dir.mkdir(parents=True, exist_ok=True)
    _ptxt, psha = load_prompt(prompt_path)
    cdirs = [Path(d) for d in cache_dirs if Path(d).exists()]

    def find_exact(text):
        for m in (model, *(m2 for m2 in LEGACY_CACHE_MODELS if m2 != model)):
            ek = hashlib.sha256((m + psha + text).encode()).hexdigest()
            for d in cdirs:
                cp = d / f"{ek}.json"
                if cp.exists():
                    return ek, TU.jload(cp)
        return hashlib.sha256((model + psha + text).encode()).hexdigest(), None

    seen = {}       # nk -> (ek, sig)
    collisions = []
    indexed = 0

    def register(text, uid, round_no):
        nonlocal indexed
        ek, rec = find_exact(text)
        if not rec or not rec.get("ok"):
            return None
        nk = norm_cache_key(text, psha, model=model)
        ans = parse_answer(rec.get("content"))
        sig = (ans.get("role"), ans.get("value")) if isinstance(ans, dict) else None
        if nk in seen:
            prev_ek, prev_sig = seen[nk]
            if prev_ek != ek and prev_sig != sig:
                collisions.append({
                    "norm_key": nk, "uid": uid, "round": round_no,
                    "prev_exact": prev_ek, "prev_sig": prev_sig,
                    "new_exact": ek, "new_sig": sig,
                })
                badp = norm_dir / f"{nk}.json"
                if badp.exists():
                    badp.unlink()
                seen[nk] = (prev_ek, "__COLLISION__")
                return ans
            if prev_sig == "__COLLISION__":
                return ans
            return ans
        seen[nk] = (ek, sig)
        entry = dict(rec, norm_key=nk, source_exact_key=ek)
        TU.jdump(entry, norm_dir / f"{nk}.json")
        indexed += 1
        return ans

    for u in units_list:
        if u.get("status") != "有使用证据":
            continue
        ans1 = register(package_text(u), u.get("uid"), 1)
        need = ans1.get("need") if isinstance(ans1, dict) else None
        if ctx is not None and need and need in (u.get("package") or {}).get("callees", []):
            d = callee_def(ctx, u, need)
            if d:
                register(package_text(u, d), u.get("uid"), 2)

    valid_keys = sum(1 for _ek, sig in seen.values() if sig != "__COLLISION__")
    return {
        "indexed": indexed,
        "unique_norm_keys": valid_keys,
        "collisions": collisions,
        "collision_count": len(collisions),
    }


def load_prompt(prompt_path=PROMPT_PATH):
    t = Path(prompt_path).read_text(encoding="utf-8")
    return t, hashlib.sha256(t.encode()).hexdigest()


class HttpTransport:
    def __init__(self, key_file, url=URL, timeout=240):
        self.key_file = Path(key_file)
        self.url = url
        self.timeout = timeout

    def __call__(self, body):
        req = urllib.request.Request(
            self.url,
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.key_file.read_text().strip(),
            },
        )
        return json.load(urllib.request.urlopen(req, timeout=self.timeout))


def no_net_transport(_body):
    raise RuntimeError("offline replay must hit the cache")


def _err_text(e, secret=None):
    try:
        body = e.read().decode(errors="replace") if hasattr(e, "read") else str(e)
    except Exception:  # noqa: BLE001
        body = str(e)
    if secret:
        body = body.replace(secret, "<KEY>")
    return f"{type(e).__name__} {getattr(e, 'code', '')} {body[:300]}".strip()


def ask(
    text,
    *,
    cache_dir,
    out_dir,
    budget=320,
    transport=None,
    key_file=None,
    prompt_path=PROMPT_PATH,
    model=MODEL,
    url=URL,
    secret=None,
    extra_cache_dirs=(),
    norm_cache_dirs=(),
    cache_only=False,
):
    """Cached Kimi call layer (exact sha256 first, optional line-normalized secondary index)."""
    cache_dir, out_dir = Path(cache_dir), Path(out_dir)
    ptxt, psha = load_prompt(prompt_path)
    key = hashlib.sha256((model + psha + text).encode()).hexdigest()
    lookup_models = (
        (model, *(m2 for m2 in LEGACY_CACHE_MODELS if m2 != model))
        if (cache_only or transport is no_net_transport)
        else (model,)
    )
    for m in lookup_models:
        mk = hashlib.sha256((m + psha + text).encode()).hexdigest()
        for d in (cache_dir, *(Path(x) for x in extra_cache_dirs)):
            cp = d / f"{mk}.json"
            if cp.exists():
                return TU.jload(cp), True
    if norm_cache_dirs:
        for m in lookup_models:
            nk = norm_cache_key(text, psha, model=m)
            for d in (Path(x) for x in norm_cache_dirs):
                np = d / f"{nk}.json"
                if np.exists():
                    rec = TU.jload(np)
                    rec["_norm_hit"] = True
                    return rec, True
    if cache_only:
        return {"key": key, "prompt_sha": psha, "model": model, "ok": False, "cache_miss": True, "error": "cache_miss"}, False
    cp = cache_dir / f"{key}.json"
    if transport is None:
        if key_file is None:
            raise ValueError("key_file is required when transport is None")
        transport = HttpTransport(key_file, url=url)
        secret = Path(key_file).read_text().strip()
    rec = None
    calls_path = out_dir / "calls.json"
    for attempt in (1, 2):
        used = TU.jload(calls_path) if calls_path.exists() else []
        if len(used) >= budget:
            raise SystemExit(f"budget {budget} reached")
        last3 = used[-3:]
        if len(last3) == 3 and all(not u["ok"] for u in last3) and len({u.get("error") for u in last3}) == 1:
            raise SystemExit(f"3 identical failures in a row: {last3[-1].get('error')}")
        body = {
            "model": model,
            "max_tokens": 12000,
            "messages": [{"role": "system", "content": ptxt}, {"role": "user", "content": text}],
        }
        t0 = time.time()
        rec = {"key": key, "prompt_sha": psha, "model": model, "attempt": attempt}
        try:
            r = transport(body)
            content = r["choices"][0]["message"].get("content")
            rec.update(content=content if content is not None else "", usage=r.get("usage"), ok=True)
        except Exception as e:  # noqa: BLE001
            rec.update(content=None, error=_err_text(e, secret), ok=False)
        rec["secs"] = round(time.time() - t0, 2)
        used.append({
            "key": key, "attempt": attempt, "secs": rec["secs"], "ok": rec["ok"],
            "usage": rec.get("usage"), "error": rec.get("error"),
        })
        out_dir.mkdir(parents=True, exist_ok=True)
        TU.jdump(used, calls_path)
        if rec["ok"]:
            cache_dir.mkdir(parents=True, exist_ok=True)
            TU.jdump(rec, cp)
            return rec, False
    return rec, False


def parse_answer(content):
    if not content:
        return None
    s = re.sub(r"```(?:json)?", "", content)
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        return json.loads(s[i:j + 1])
    except json.JSONDecodeError:
        return None


# ------------------------------------------------------------------ 6. end-to-end pipeline steps
def extract_units(
    ctx,
    rec_dir,
    reqs,
    *,
    builds=DEFAULT_BUILDS,
    include_pre_assign=False,
    ws_seed_rows=None,
    filter_nommu=False,
):
    recv = defaultdict(set)
    callers = defaultdict(list)
    n = 0
    for r in load_boundary_records(rec_dir, builds=builds):
        for s in downstream_slots(r):
            n += 1
            for k in receivers_of(r, ctx.arch_defs, filter_nommu=filter_nommu):
                recv[k].add(s)
                if len(callers[(k, s)]) < 3:
                    callers[(k, s)].append(f"{r['build']}:{r['F']['file']}:{r['line']} {r['F']['name']}")
    ws_seeded = 0
    if ws_seed_rows:
        for f, nm, s, tag in seed_ws_receivers(ws_seed_rows, ctx.arch_defs, filter_nommu=filter_nommu):
            k = (f, nm)
            if s not in recv[k]:
                ws_seeded += 1
            recv[k].add(s)
            if len(callers[(k, s)]) < 3 and tag not in callers[(k, s)]:
                callers[(k, s)].append(tag)
    anchors, s1_drop = {}, 0
    for q in reqs:
        if not matches(q, recv):
            continue
        ok1, _ = s1_ok(q, ctx.arch_def_pairs)
        if not ok1:
            s1_drop += 1
            continue
        key = (q["origin"], q["line"], q["params"][0])
        a = anchors.setdefault(key, {
            "origin": q["origin"], "line": q["line"], "slot": q["params"][0], "cond": q["cond"],
            "shape": q["shape"], "preds": q["preds"], "debug": q["debug"],
            "form": q.get("form"), "exit": q.get("exit"),
            "origin_arch": q["origin_arch"], "origin_layer": q["origin_layer"],
            "chains": [], "receivers": [],
        })
        if a.get("form") != "断言" and q.get("form") == "断言":
            a["form"], a["exit"] = q.get("form"), q.get("exit")
        a["debug"] = a["debug"] and q["debug"]
        a["chains"].append({"holder": q["holder"], "chain": q["chain"], "depth": q["depth"], "via_line": q.get("via_line")})
        for s in q["pos"]:
            if s in recv[(q["holder_file"], q["holder_name"])]:
                rk = {"file": q["holder_file"], "name": q["holder_name"], "slot": s}
                if rk not in a["receivers"]:
                    a["receivers"].append(rk)
    us, st = [], Counter()
    for i, (_k, a) in enumerate(sorted(anchors.items()), 1):
        u = unit_from(ctx, dict(a, ver=ctx.version), f"A{i:03d}", {"proxy": "前提", "fam": None},
                      include_pre_assign=include_pre_assign)
        if not u.get("package"):
            u = dict(a, ver=ctx.version, **u)
        if u.get("package"):
            ex = [x for x in u["package"]["stmts"] if x["role"] == "出口"]
            exit_txt = ex[0]["text"] if ex else ""
            u["proxy"] = proxy_label(a, a["cond"], exit_txt, a["origin"].split(":")[-1], set(), [u["param"]] + u["aliases"])
        u["callers"] = {f"{r['name']}#{r['slot']}": callers[((r["file"], r["name"]), r["slot"])] for r in a["receivers"]}
        st[u.get("status")] += 1
        us.append(u)
    return {
        "downstream_entries": n,
        "receivers": len(recv),
        "ws_seeded_slots": ws_seeded,
        "anchors": len(anchors),
        "s1_dropped": s1_drop,
        "status": dict(st),
        "units": us,
    }


def evaluate_units(
    ctx,
    units_data,
    *,
    cache_dir,
    out_dir,
    budget=320,
    transport=None,
    key_file=None,
    prompt_path=PROMPT_PATH,
    extra_cache_dirs=(),
    norm_cache_dirs=(),
    mode="live",
    model=MODEL,
):
    if mode not in ("off", "cached", "live"):
        raise ValueError(f"invalid mode: {mode}")
    if mode == "off":
        return [{"uid": u["uid"], "outcome": "已跳过", "why": ["mode=off"]} for u in units_data["units"]]
    cache_only = mode == "cached"
    res = []
    for u in units_data["units"]:
        if u.get("status") != "有使用证据":
            res.append({"uid": u["uid"], "outcome": "未送模型", "why": [u.get("status")]})
            continue
        rec, hit = ask(
            package_text(u), cache_dir=cache_dir, out_dir=out_dir, budget=budget,
            transport=transport, key_file=key_file, prompt_path=prompt_path, model=model,
            extra_cache_dirs=extra_cache_dirs, norm_cache_dirs=norm_cache_dirs, cache_only=cache_only,
        )
        if rec.get("cache_miss"):
            res.append({
                "uid": u["uid"],
                "first": {"ok": False, "cached": False, "cache_miss": True, "secs": None, "error": "cache_miss"},
                "final": None,
                "outcome": "缓存未命中",
                "why": ["共享缓存未命中（mode=cached）"],
            })
            continue
        a1 = parse_answer(rec.get("content")) if rec.get("ok") else None
        first_info = {"ok": rec.get("ok"), "cached": hit, "secs": rec.get("secs"), "error": rec.get("error")}
        if rec.get("_norm_hit"):
            first_info["norm_hit"] = True
        e = {"uid": u["uid"], "first": first_info}
        final = a1
        need = a1.get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = callee_def(ctx, u, need)
            if d:
                rec2, _hit2 = ask(
                    package_text(u, d), cache_dir=cache_dir, out_dir=out_dir, budget=budget,
                    transport=transport, key_file=key_file, prompt_path=prompt_path, model=model,
                    extra_cache_dirs=extra_cache_dirs, norm_cache_dirs=norm_cache_dirs, cache_only=cache_only,
                )
                if rec2.get("cache_miss"):
                    e["second"] = {"need": need, "where": d["where"], "ok": False, "cache_miss": True}
                    e.update(final=None, outcome="缓存未命中", why=["补查函数定义缓存未命中（mode=cached）"])
                    res.append(e)
                    continue
                sec_info = {"need": need, "where": d["where"], "ok": rec2.get("ok")}
                if rec2.get("_norm_hit"):
                    sec_info["norm_hit"] = True
                e["second"] = sec_info
                final = parse_answer(rec2.get("content")) if rec2.get("ok") else None
        oc, why = check5(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
    return res


def build_premises(units_data, answers, *, state_mode="v2", polarity_mode="legacy"):
    state_fn = state_of_v1 if state_mode == "v1" else state_of_v2
    amap = {a["uid"]: a for a in answers}
    rows = []
    for u in units_data["units"]:
        a = amap.get(u["uid"], {})
        f = a.get("final") or {}
        rec = {
            "uid": u["uid"], "origin": u["origin"], "line": u["line"], "param": u.get("param"), "cond": u["cond"],
            "receivers": u["receivers"], "callers": u.get("callers"), "debug": u["debug"], "status": u.get("status"),
            "state": state_fn(u), "model_role": f.get("role"), "model_value": f.get("value"), "model_reason": f.get("reason"),
            "outcome": a.get("outcome"), "why": a.get("why"),
            "on_path_uses": [x for x in (u.get("package") or {}).get("stmts", []) if x.get("on_path")],
        }
        if polarity_mode != "legacy":
            pol = resolve_condition_polarity(u, model_value=f.get("value"))
            rec["form"] = u.get("form")
            rec["exit"] = u.get("exit")
            rec.update(pol)
        rows.append(rec)
    return rows


def row_slots(row, idx, by_name, arch_defs=None, filter_nommu=False):
    out = set()
    for e in row.get("evidence") or []:
        if not e.get("F") or not e.get("iface"):
            continue
        ffile, _, rest = e["F"].partition(":")
        fname = rest.split(" ", 1)[1] if " " in rest else rest
        arg = e.get("arg") if isinstance(e.get("arg"), int) else None
        recs = idx.get((e.get("build"), e.get("unit"), ffile, fname, e.get("line"), e["iface"]), ())
        for r in recs:
            for s in downstream_slots(r):
                for f, n in receivers_of(r, arch_defs, filter_nommu=filter_nommu):
                    out.add((f, n, s, arg, Q_REC))
        if not recs and arg is not None and e.get("bind") in (None, ""):
            ad = ARCHDIR.get(e.get("mode") or e.get("build"))
            if ad:
                cands = [(f, n, s) for f, n, s in by_name.get((e["iface"], arg), ()) if f.startswith(f"arch/{ad}/")]
                if filter_nommu and any(not is_nommu_file(f) for f, _, _ in cands):
                    cands = [x for x in cands if not is_nommu_file(x[0])]
                for f, n, s in cands:
                    out.add((f, n, s, arg, Q_WS))
    return out


def append_props(row, hits, *, polarity_mode="legacy"):
    new = copy.deepcopy(row)
    props = new.setdefault("properties", [])
    base = len(props)
    for k, (p, rk, same) in enumerate(hits, 1):
        item = {
            "id": f"{row['no']}.r{k}",
            "text": format_receiver_prop_text(rk, p, polarity_mode=polarity_mode),
            "predicate": p["state"]["predicate"],
            "arg": p["state"]["arg"],
            "rank": base + k,
            "sources": [{"kind": "接收方用法", "tag": "大模型判角色 + 程序复核", "rule": "RECV"}],
            "receiver": rk,
            "anchor": f"{p['origin']}#{p['line']}",
            "model_reason": p["model_reason"],
            "same_arg_as_row": same,
        }
        if polarity_mode != "legacy" and "polarity_status" in p:
            item["raw_cond"] = p["raw_cond"]
            item["trigger_action"] = p["trigger_action"]
            item["resource_ref"] = p["resource_ref"]
            item["required_cond"] = p["required_cond"]
            item["polarity_status"] = p["polarity_status"]
        props.append(item)
    return new


def g2_check(table_old, table_new):
    a, b = table_old["rows"], table_new["rows"]
    bad = []
    if len(a) != len(b):
        return {"pass": False, "why": "行数变了"}
    for x, y in zip(a, b):
        if x["no"] != y["no"]:
            bad.append((x["no"], "行序"))
            continue
        for k in set(x) | set(y):
            if k == "properties":
                px, py = x.get(k) or [], y.get(k) or []
                if py[:len(px)] != px:
                    bad.append((x["no"], "properties 原有部分变了"))
            elif x.get(k) != y.get(k):
                bad.append((x["no"], k))
    return {"pass": not bad, "bad": bad[:20], "rows": len(b)}


def apply_to_table(
    base_table,
    base_cards_dir,
    premises_rows,
    rec_dir,
    out_dir,
    *,
    arch_defs=None,
    builds=DEFAULT_BUILDS,
    filter_nommu=False,
    polarity_mode="legacy",
    criteria_tag="6b021b8b",
    note_suffix="；recvmain_20261203 给接收方有获准使用前提的行追加候选性质（来源：接收方用法，大模型判角色 + 程序复核，门槛 85%）",
):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    TU.jdump(
        {"criteria": criteria_tag, "threshold": "获准精度门槛 85%（用户 12-03 调低，原 90%）", "premises": premises_rows},
        out_dir / "receiver_premises.json",
    )
    acc = [p for p in premises_rows if p["outcome"] == "已核对前提"]
    by_recv = defaultdict(list)
    for p in acc:
        for rk in p["receivers"]:
            by_recv[(rk["file"], rk["name"], rk["slot"])].append((p, rk))
    idx = defaultdict(list)
    for r in load_boundary_records(rec_dir, builds=builds):
        idx[(r["build"], r["unit"], r["F"]["file"], r["F"]["name"], r["line"], r["iface"])].append(r)
    by_name = defaultdict(set)
    for f, n, s in by_recv:
        by_name[(n, s)].add((f, n, s))
    new_rows, touched, quality = [], Counter(), Counter()
    for row in base_table["rows"]:
        hits, seen = [], set()
        for f, n, s, arg, q in sorted(
            row_slots(row, idx, by_name, arch_defs=arch_defs, filter_nommu=filter_nommu),
            key=lambda x: (x[0], x[1], x[2], x[4]),
        ):
            for p, rk in by_recv.get((f, n, s), ()):
                key = (p["uid"], rk["name"], rk["slot"])
                if key in seen:
                    continue
                seen.add(key)
                hits.append((p, dict(rk, match=q), None if arg is None else (arg == s)))
                quality[q] += 1
        if hits:
            new_rows.append(append_props(row, hits, polarity_mode=polarity_mode))
            touched[row["engine"]] += 1
        else:
            new_rows.append(row)
    table_new = dict(base_table, rows=new_rows, note=base_table.get("note", "") + note_suffix)
    TU.jdump(table_new, out_dir / "table.json")
    cards_out = out_dir / "cards"
    if cards_out.exists():
        shutil.rmtree(cards_out)
    cards_out.mkdir(parents=True)
    by_no = {r["no"]: r for r in new_rows}
    if base_cards_dir is not None:
        for c in sorted(Path(base_cards_dir).glob("*.json")):
            card = TU.jload(c)
            r = by_no.get(card.get("no"))
            extra = [x for x in (r or {}).get("properties", []) if any(s.get("kind") == "接收方用法" for s in x.get("sources", []))]
            if extra:
                entries = []
                for x in extra:
                    entry = {
                        "receiver": x["receiver"], "要求": x["text"], "状态": x["predicate"],
                        "锚点": x["anchor"], "模型理由": x["model_reason"], "与本行同一实参": x["same_arg_as_row"],
                    }
                    if polarity_mode != "legacy" and "polarity_status" in x:
                        entry["原条件"] = x["raw_cond"]
                        entry["触发动作"] = x["trigger_action"]
                        entry["资源对象"] = x["resource_ref"]
                        entry["要求满足"] = x["required_cond"]
                        entry["极性状态"] = x["polarity_status"]
                    entries.append(entry)
                card["接收方用法"] = entries
            TU.jdump(card, cards_out / c.name)
    summary = {
        "anchors": len(premises_rows),
        "sent": sum(p["status"] == "有使用证据" for p in premises_rows),
        "outcomes": dict(Counter(p["outcome"] for p in premises_rows)),
        "accepted": len(acc),
        "accepted_states": dict(Counter(p["state"]["predicate"] for p in acc)),
        "rows_with_receiver_property": sum(touched.values()),
        "rows_by_engine": dict(touched),
        "match_quality": dict(quality),
    }
    return table_new, g2_check(base_table, table_new), summary
