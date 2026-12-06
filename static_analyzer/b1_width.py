"""B1 Cross-Build Architecture-Width-Divergent Narrowing Prototype (Plan 20 Round 3).

Default OFF in main pipeline (experimental / sidecar module).
Detects common-layer-to-common-layer narrowing where:
  - A common-layer producer returns a 64-bit integer (`src_bits == 64` in BOTH builds),
  - Narrow build (e.g. 32-bit `arm` with LPAE `PHYS_ADDR_T_64BIT=y`) narrows it (`dst_bits < src_bits`, e.g. 64->32),
  - Wide build (e.g. 64-bit `arm64`) preserves it (`dst_bits >= src_bits`, e.g. 64->64),
  - Generic equal-width truncations (B2: e.g. u64->u32, phys_addr_t->int on BOTH builds) are STRICTLY rejected,
  - Explicit casts, bool targets, bitmasks/shifts/mods that mathematically fit, pre-narrowing fits-guards,
    and pure logging/debug sinks are filtered out,
  - A downstream high-bit-dependent consumer (depth <= 3 within TU, cycle-guarded) is required:
    wide writeback (`回写宽类型`), comparison (`比较`), subscript (`下标`), accumulation (`累加`),
    bitwise/command-word write (`位域写入`), or narrow-arg/return propagation.

Zero LLM calls, zero modifications to legacy experiment directories.
"""
from __future__ import annotations

import ctypes
import multiprocessing as mp
import os
import re
import shlex
from collections import Counter
from pathlib import Path

import clang.cindex as CI

K = CI.CursorKind
TK = CI.TypeKind

SIGNED_KINDS = frozenset({TK.SCHAR, TK.CHAR_S, TK.SHORT, TK.INT, TK.LONG, TK.LONGLONG, TK.INT128})
UNSIGNED_KINDS = frozenset({TK.UCHAR, TK.CHAR_U, TK.USHORT, TK.UINT, TK.ULONG, TK.ULONGLONG, TK.UINT128, TK.BOOL})
INT_KINDS = SIGNED_KINDS | UNSIGNED_KINDS

CMP_OPS = frozenset({"<", ">", "<=", ">=", "==", "!="})
ARITH_OPS = frozenset({"+", "-", "*", "/", "%", "<<", ">>", "&", "|", "^"})
BITWISE_COMPOUND_OPS = frozenset({"|=", "&=", "^="})
BITWISE_SHIFT_OPS = frozenset({"|", "&", "^", "<<", ">>"})
TIME_MACROS = frozenset({"time_after", "time_before", "time_after_eq", "time_before_eq", "time_in_range"})

LOG_SINK_RE = re.compile(
    r"^(?:_?printk|pr_[a-z0-9_]+|dev_[a-z0-9_]+|netdev_[a-z0-9_]+|seq_(?:printf|puts|putc|write)|"
    r"s?c?n?printf|v?s?n?printf|kasprintf|kvasprintf|trace_[a-z0-9_]+|audit_log[a-z0-9_]*|"
    r"WARN[A-Z0-9_]*|BUG[A-Z0-9_]*|__warn_printk|dump_stack|show_[a-z0-9_]+|debugfs_[a-z0-9_]+|"
    r"sysfs_emit[a-z0-9_]*|kobject_[a-z0-9_]+|panic)$"
)

FITS_GUARD_RE = re.compile(
    r"\b(?:ULONG_MAX|LONG_MAX|UINT_MAX|INT_MAX|SIZE_MAX|SSIZE_MAX|S32_MAX|U32_MAX|"
    r"overflows_type|check_add_overflow|check_mul_overflow|check_sub_overflow|"
    r"min_t|clamp_t|min3|max_t)\b|>>\s*(?:3[2-9]|[4-5]\d|6[0-3])\b"
)

_lib = CI.conf.lib
_bok = _lib.clang_getCursorBinaryOperatorKind
_bok.argtypes, _bok.restype = [CI.Cursor], ctypes.c_int
_bsp = _lib.clang_getBinaryOperatorKindSpelling
_bsp.argtypes, _bsp.restype = [ctypes.c_int], CI._CXString


def op_of(cur: CI.Cursor) -> str:
    try:
        return CI._CXString.from_result(_bsp(_bok(cur)))
    except Exception:  # noqa: BLE001
        return ""


def compound_op_of(cur: CI.Cursor) -> str:
    op = op_of(cur)
    if op:
        return op
    ch = list(cur.get_children())
    if len(ch) >= 2:
        lhs_end = ch[0].extent.end.offset
        rhs_start = ch[1].extent.start.offset
        for tok in cur.get_tokens():
            if lhs_end <= tok.extent.start.offset <= rhs_start:
                if tok.spelling in ("|=", "&=", "^=", "+=", "-=", "*=", "/=", "%=", "<<=", ">>="):
                    return tok.spelling
    return ""


def cur_text(cur: CI.Cursor, limit: int = 100) -> str:
    try:
        s = " ".join(t.spelling for t in cur.get_tokens())
    except Exception:  # noqa: BLE001
        s = cur.spelling or ""
    return s[:limit]


def type_info(t: CI.Type) -> dict | None:
    if t is None or t.kind == TK.INVALID:
        return None
    can = t.get_canonical()
    if can.kind not in INT_KINDS:
        return None
    sz = can.get_size()
    if sz <= 0:
        return None
    return {
        "spelling": t.spelling,
        "canonical": can.spelling,
        "bits": sz * 8,
        "signed": can.kind in SIGNED_KINDS,
        "is_bool": can.kind == TK.BOOL or t.spelling in ("bool", "_Bool"),
    }


def strip_unexposed(cur: CI.Cursor) -> CI.Cursor:
    while cur is not None and cur.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
        ch = list(cur.get_children())
        if len(ch) == 1:
            cur = ch[0]
        else:
            break
    return cur


def eval_const_int(cur: CI.Cursor) -> int | None:
    cur = strip_unexposed(cur)
    if cur is None:
        return None
    if cur.kind == K.INTEGER_LITERAL:
        toks = [t.spelling for t in cur.get_tokens()]
        if not toks:
            return None
        raw = toks[0].rstrip("uUlL")
        try:
            return int(raw, 0)
        except ValueError:
            return None
    if cur.kind == K.UNARY_OPERATOR:
        toks = [t.spelling for t in cur.get_tokens()]
        ch = list(cur.get_children())
        if toks and ch:
            v = eval_const_int(ch[0])
            if v is not None:
                if toks[0] == "-":
                    return -v
                if toks[0] == "~":
                    return ~v
    if cur.kind == K.BINARY_OPERATOR:
        ch = list(cur.get_children())
        if len(ch) == 2:
            a, b = eval_const_int(ch[0]), eval_const_int(ch[1])
            op = op_of(cur)
            if a is not None and b is not None:
                if op == "<<":
                    return a << b
                if op == ">>":
                    return a >> b
                if op == "-":
                    return a - b
                if op == "+":
                    return a + b
                if op == "&":
                    return a & b
                if op == "|":
                    return a | b
    return None


def is_memory_lhs(lhs: CI.Cursor | None) -> bool:
    lhs = strip_unexposed(lhs)
    if lhs is None:
        return False
    if lhs.kind in (K.ARRAY_SUBSCRIPT_EXPR, K.MEMBER_REF_EXPR):
        return True
    if lhs.kind == K.UNARY_OPERATOR:
        toks = [t.spelling for t in lhs.get_tokens()]
        return bool(toks and toks[0] == "*")
    return False


def cmd_to_clang_args(entry: dict) -> list[str]:
    raw = entry.get("arguments") or shlex.split(entry["command"])
    out: list[str] = []
    skip = False
    for a in raw[1:]:
        if skip:
            skip = False
            continue
        if a == "-c":
            continue
        if a in ("-o", "-MF", "-MT", "-MQ"):
            skip = True
            continue
        if a.startswith(("-Wp,-MMD", "-Wp,-MD")) or a in ("-MD", "-MMD") or a == entry["file"]:
            continue
        out.append(a)
    return out + ["-Wno-everything", "-ferror-limit=0"]


def _is_arch_defined(callee: CI.Cursor | None, src_prefix: str) -> bool:
    if callee is None:
        return False
    loc_f = callee.location.file
    if loc_f is None:
        return False
    fname = loc_f.name
    rel = fname[len(src_prefix):] if src_prefix and fname.startswith(src_prefix) else fname
    return rel.startswith("arch/") or "/arch/" in rel


class TUAnalyzer:
    """Single-translation-unit AST analyzer for B1 narrowing & downstream consumers."""

    def __init__(self, path: str, args: list[str], cwd: str | None, src_prefix: str, target_rel: str):
        self.path = path
        self.src_prefix = src_prefix
        self.target_rel = target_rel
        if cwd:
            os.chdir(cwd)
        self.tu = CI.Index.create().parse(
            path,
            args=args,
            options=CI.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD,
        )
        self.parent: dict[int, tuple[CI.Cursor, CI.Cursor]] = {}
        self.funcs: dict[str, CI.Cursor] = {}
        self.file_funcs: list[CI.Cursor] = []
        self.time_macros: list[tuple[str, int, int]] = []
        self._indexed: set[int] = set()
        for c in self.tu.cursor.get_children():
            if c.kind == K.FUNCTION_DECL and c.is_definition():
                self.funcs[c.spelling] = c
                lf = c.location.file
                if lf is not None:
                    rel = self.rel(lf.name)
                    if rel == target_rel or lf.name == path:
                        self.file_funcs.append(c)
            elif c.kind == K.MACRO_INSTANTIATION and c.spelling in TIME_MACROS and c.location.file is not None:
                self.time_macros.append((c.location.file.name, c.extent.start.offset, c.extent.end.offset))

    def rel(self, fname: str) -> str:
        if self.src_prefix and fname.startswith(self.src_prefix):
            return fname[len(self.src_prefix):]
        return fname

    def index_fn(self, fn: CI.Cursor) -> None:
        if fn.hash in self._indexed:
            return
        self._indexed.add(fn.hash)
        st = [fn]
        while st:
            n = st.pop()
            for ch in n.get_children():
                self.parent[ch.hash] = (n, fn)
                st.append(ch)

    def up(self, cur: CI.Cursor) -> CI.Cursor | None:
        item = self.parent.get(cur.hash)
        return item[0] if item else None

    def in_time_macro(self, cur: CI.Cursor) -> bool:
        if cur.location.file is None:
            return False
        fn = cur.location.file.name
        off = cur.location.offset
        return any(f == fn and a <= off <= b for f, a, b in self.time_macros)

    def _find_var_uses_after(self, fn: CI.Cursor, var_decl: CI.Cursor, after_offset: int) -> list[CI.Cursor]:
        """Collect all DECL_REF_EXPR uses of `var_decl` in `fn` after `after_offset`, stopping on direct overwrite."""
        self.index_fn(fn)
        uses: list[tuple[int, CI.Cursor]] = []
        st = [fn]
        while st:
            n = st.pop()
            if n.kind == K.DECL_REF_EXPR and n.referenced is not None and n.referenced.hash == var_decl.hash:
                if n.extent.start.offset > after_offset:
                    uses.append((n.extent.start.offset, n))
            for ch in n.get_children():
                st.append(ch)
        uses.sort(key=lambda x: x[0])

        kept: list[CI.Cursor] = []
        for _off, u in uses:
            # Skip address-of &v or direct LHS overwrite v = ...
            p = self.up(u)
            while p is not None and p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
                p = self.up(p)
            if p is not None and p.kind == K.BINARY_OPERATOR and op_of(p) == "=":
                lhs = strip_unexposed(list(p.get_children())[0])
                if lhs.hash == u.hash:
                    # Reassigned cleanly — stop following later uses
                    break
            kept.append(u)
        return kept

    def classify_use(self, fn: CI.Cursor, use: CI.Cursor, depth: int = 0, visited: frozenset = frozenset()) -> list[dict]:
        """Trace downstream high-bit-dependent consumer for a narrowed expression/variable use (depth <= 3)."""
        self.index_fn(fn)
        node = use
        bit_encoded = False
        while True:
            p = self.up(node)
            if p is None:
                return []
            if p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
                node = p
                continue
            if p.kind == K.CSTYLE_CAST_EXPR:
                ti = type_info(p.type)
                if ti and ti["bits"] == 64:
                    # Explicit widen back to 64-bit after 32-bit truncation — keep climbing to see where it goes
                    node = p
                    continue
                node = p
                continue
            if p.kind == K.UNARY_OPERATOR:
                node = p
                continue
            if p.kind == K.ARRAY_SUBSCRIPT_EXPR:
                ch = list(p.get_children())
                if len(ch) >= 2 and ch[1].hash == node.hash:
                    return [{"kind": "下标", "line": p.location.line, "text": cur_text(p, 80)}]
                return []
            if p.kind == K.BINARY_OPERATOR:
                op = op_of(p)
                if op in CMP_OPS:
                    if self.in_time_macro(p):
                        return []
                    return [{"kind": "比较", "line": p.location.line, "text": cur_text(p, 80)}]
                if op in ("&&", "||"):
                    return [{"kind": "比较", "line": p.location.line, "text": cur_text(p, 80)}]
                if op == "=":
                    ch = list(p.get_children())
                    if len(ch) == 2:
                        lhs = strip_unexposed(ch[0])
                        if lhs.hash == strip_unexposed(node).hash:
                            return []
                        lti = type_info(lhs.type)
                        if lti and lti["bits"] == 64:
                            return [{
                                "kind": "回写宽类型",
                                "line": p.location.line,
                                "text": cur_text(p, 80),
                                "wide_dst": lti["spelling"],
                            }]
                        if bit_encoded and is_memory_lhs(lhs):
                            return [{"kind": "位域写入", "line": p.location.line, "text": cur_text(p, 80)}]
                    return []
                if op in ARITH_OPS:
                    if op in BITWISE_SHIFT_OPS:
                        bit_encoded = True
                    node = p
                    continue
                return []
            if p.kind == K.COMPOUND_ASSIGNMENT_OPERATOR:
                ch = list(p.get_children())
                if ch and strip_unexposed(ch[0]).hash == strip_unexposed(node).hash:
                    return [{"kind": "累加", "line": p.location.line, "text": cur_text(p, 80)}]
                cop = compound_op_of(p)
                if cop in BITWISE_COMPOUND_OPS:
                    return [{"kind": "位域写入", "line": p.location.line, "text": cur_text(p, 80)}]
                return [{"kind": "累加", "line": p.location.line, "text": cur_text(p, 80)}]
            if p.kind in (K.IF_STMT, K.WHILE_STMT, K.DO_STMT, K.FOR_STMT, K.CONDITIONAL_OPERATOR):
                ch = list(p.get_children())
                idx = {K.IF_STMT: 0, K.WHILE_STMT: 0, K.DO_STMT: 1, K.CONDITIONAL_OPERATOR: 0}.get(p.kind)
                if idx is not None and idx < len(ch) and ch[idx].hash == node.hash:
                    return [{"kind": "比较", "line": p.location.line, "text": cur_text(p, 80)}]
                if p.kind == K.CONDITIONAL_OPERATOR:
                    node = p
                    continue
                return []
            if p.kind == K.RETURN_STMT:
                rti = type_info(fn.result_type)
                if rti and rti["bits"] == 64:
                    return [{
                        "kind": "回写宽类型",
                        "line": p.location.line,
                        "text": cur_text(p, 80),
                        "wide_dst": f"return {rti['spelling']}",
                    }]
                return []
            if p.kind == K.VAR_DECL:
                vti = type_info(p.type)
                if vti and vti["bits"] == 64:
                    return [{
                        "kind": "回写宽类型",
                        "line": p.location.line,
                        "text": cur_text(p, 80),
                        "wide_dst": vti["spelling"],
                    }]
                return []
            if p.kind == K.CALL_EXPR:
                cname = p.spelling or ""
                if cname == "__builtin_expect":
                    node = p
                    continue
                if LOG_SINK_RE.match(cname):
                    return []
                args = list(p.get_arguments())
                arg_idx = next((i for i, a in enumerate(args) if a.hash == node.hash), None)
                if arg_idx is None:
                    return []
                callee = p.referenced
                if callee is not None:
                    params = [c for c in callee.get_children() if c.kind == K.PARM_DECL]
                    if arg_idx < len(params):
                        pti = type_info(params[arg_idx].type)
                        if pti and pti["bits"] == 64:
                            return [{
                                "kind": "回写宽类型",
                                "line": p.location.line,
                                "text": cur_text(p, 80),
                                "wide_dst": f"{cname}#arg{arg_idx}({pti['spelling']})",
                            }]
                    # Inter-procedural follow up to depth <= 3 inside same TU
                    if depth < 2 and cname in self.funcs and (cname, arg_idx) not in visited:
                        hfn = self.funcs[cname]
                        hparams = [c for c in hfn.get_children() if c.kind == K.PARM_DECL]
                        if arg_idx < len(hparams):
                            sub_uses = self._find_var_uses_after(hfn, hparams[arg_idx], hparams[arg_idx].extent.end.offset)
                            out: list[dict] = []
                            nv = visited | {(cname, arg_idx)}
                            for su in sub_uses:
                                for citem in self.classify_use(hfn, su, depth + 1, nv):
                                    citem["via"] = f"{cname}#{arg_idx}" + (f" -> {citem['via']}" if citem.get("via") else "")
                                    out.append(citem)
                            if out:
                                return out
                return []
            return []

    def _has_pre_guard(self, fn: CI.Cursor, line: int) -> bool:
        """Check if lines immediately preceding `line` (or same line) in `fn` have explicit fits-guard/clamp."""
        if fn.location.file is None:
            return False
        try:
            src_lines = Path(fn.location.file.name).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return False
        lo = max(fn.extent.start.line, line - 4)
        hi = min(len(src_lines), line)
        snippet = "\n".join(src_lines[lo - 1 : hi])
        return bool(FITS_GUARD_RE.search(snippet))

    def scan_call_narrowings(self, *, only_keys: set[tuple] | None = None) -> tuple[list[dict], Counter]:
        """Scan all common-producer 64-bit call return sites in functions defined in `target_rel`.

        When `only_keys` is None (narrow-side scan), extracts full narrowing candidates + funnel stats.
        When `only_keys` is provided (wide-side verification), records resolved (src_bits, dst_bits) for
        every matching `(func, line, callee, site_kind)` site.
        """
        stats: Counter = Counter()
        results: list[dict] = []

        for fn in self.file_funcs:
            self.index_fn(fn)
            fn_name = fn.spelling
            st = [fn]
            while st:
                n = st.pop()
                for ch in n.get_children():
                    st.append(ch)
                if n.kind != K.CALL_EXPR:
                    continue
                callee_name = n.spelling or ""
                if not callee_name:
                    continue
                callee = n.referenced
                # Skip arch-defined callees (strictly orthogonal to WS!)
                if _is_arch_defined(callee, self.src_prefix):
                    continue
                sti = type_info(n.type)
                if not sti or sti["bits"] != 64:
                    continue

                # Climb immediate wrappers to find destination & detect bitmask / shift / cast
                node = n
                explicit_cast = False
                fits_by_expr = None
                while True:
                    p = self.up(node)
                    if p is None:
                        break
                    if p.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
                        node = p
                        continue
                    if p.kind == K.CSTYLE_CAST_EXPR:
                        explicit_cast = True
                        node = p
                        continue
                    if p.kind == K.BINARY_OPERATOR:
                        op = op_of(p)
                        ch = list(p.get_children())
                        if len(ch) == 2:
                            other = ch[1] if ch[0].hash == node.hash else ch[0]
                            cval = eval_const_int(other)
                            if op == "&" and cval is not None and 0 <= cval <= 0xFFFFFFFF:
                                fits_by_expr = f"bitmask_fits({hex(cval)})"
                                node = p
                                continue
                            if op == ">>" and ch[0].hash == node.hash and cval is not None and cval >= 32:
                                fits_by_expr = f"rshift_fits(>>{cval})"
                                node = p
                                continue
                            if op == "%" and ch[0].hash == node.hash and cval is not None and 0 < cval <= 0x100000000:
                                fits_by_expr = f"mod_fits(%{cval})"
                                node = p
                                continue
                    break

                if p is None:
                    continue

                # Identify destination type & site kind
                site_kind = None
                dti = None
                var_decl = None
                sink_name = ""
                if p.kind == K.VAR_DECL:
                    dti = type_info(p.type)
                    site_kind = "var_init"
                    var_decl = p
                elif p.kind == K.BINARY_OPERATOR and op_of(p) == "=":
                    ch = list(p.get_children())
                    if len(ch) == 2 and ch[1].hash == node.hash:
                        lhs = strip_unexposed(ch[0])
                        dti = type_info(lhs.type)
                        site_kind = "assign"
                        if lhs.kind == K.DECL_REF_EXPR and lhs.referenced is not None:
                            var_decl = lhs.referenced
                elif p.kind == K.CALL_EXPR:
                    sink_name = p.spelling or ""
                    args = list(p.get_arguments())
                    aidx = next((i for i, a in enumerate(args) if a.hash == node.hash), None)
                    if aidx is not None and p.referenced is not None:
                        params = [c for c in p.referenced.get_children() if c.kind == K.PARM_DECL]
                        if aidx < len(params):
                            dti = type_info(params[aidx].type)
                            site_kind = f"call_arg#{aidx}"
                elif p.kind == K.RETURN_STMT:
                    dti = type_info(fn.result_type)
                    site_kind = "return"

                if not site_kind or dti is None:
                    continue

                line = n.location.line
                key = (fn_name, line, callee_name, site_kind)

                if only_keys is not None:
                    if key in only_keys:
                        results.append({
                            "key": key,
                            "src": sti,
                            "dst": dti,
                            "explicit_cast": explicit_cast,
                            "narrowed": dti["bits"] < sti["bits"],
                        })
                    continue

                # Narrow-side filtering funnel
                if dti["bits"] >= sti["bits"]:
                    continue
                stats["raw_narrowing_arm"] += 1

                if dti["is_bool"]:
                    stats["excl_bool"] += 1
                    continue
                if explicit_cast:
                    stats["excl_explicit_cast"] += 1
                    continue
                if fits_by_expr is not None:
                    stats["excl_expr_fits"] += 1
                    continue
                if site_kind.startswith("call_arg#") and LOG_SINK_RE.match(sink_name):
                    stats["excl_debug_sink"] += 1
                    continue
                if self._has_pre_guard(fn, line):
                    stats["excl_fits_guard"] += 1
                    continue

                # Downstream high-bit-dependent consumer check
                consumers: list[dict] = []
                if var_decl is not None:
                    uses = self._find_var_uses_after(fn, var_decl, p.extent.end.offset)
                    for u in uses:
                        consumers.extend(self.classify_use(fn, u, depth=0))
                elif site_kind.startswith("call_arg#"):
                    # Direct call into non-debug function taking narrow arg (only survives if arm64 param is 64-bit!)
                    consumers.append({
                        "kind": "实参传递",
                        "line": p.location.line,
                        "text": cur_text(p, 80),
                        "sink": sink_name,
                    })
                elif site_kind == "return":
                    consumers.append({
                        "kind": "返回窄化",
                        "line": p.location.line,
                        "text": cur_text(p, 80),
                    })

                if not consumers:
                    stats["excl_no_consumer"] += 1
                    continue

                stats["arm_surviving_candidates"] += 1
                results.append({
                    "file": self.target_rel,
                    "func": fn_name,
                    "line": line,
                    "callee": callee_name,
                    "site_kind": site_kind,
                    "sink_name": sink_name,
                    "arm_src": sti,
                    "arm_dst": dti,
                    "stmt_text": cur_text(p, 110),
                    "consumers": consumers[:6],
                })

        return results, stats


def _worker_arm(task: tuple[str, dict, str]) -> tuple[str, list[dict], dict, str | None]:
    rel, entry, src_prefix = task
    try:
        ana = TUAnalyzer(entry["file"], cmd_to_clang_args(entry), entry["directory"], src_prefix, rel)
        rows, st = ana.scan_call_narrowings(only_keys=None)
        return rel, rows, dict(st), None
    except Exception as e:  # noqa: BLE001
        return rel, [], {}, repr(e)


def _worker_arm64(task: tuple[str, dict, str, list[tuple]]) -> tuple[str, list[dict], str | None]:
    rel, entry, src_prefix, keys = task
    try:
        ana = TUAnalyzer(entry["file"], cmd_to_clang_args(entry), entry["directory"], src_prefix, rel)
        rows, _ = ana.scan_call_narrowings(only_keys=set(keys))
        return rel, rows, None
    except Exception as e:  # noqa: BLE001
        return rel, [], repr(e)


def analyze_paired_source_file(
    c_path: Path,
    *,
    arm_flags: list[str] | None = None,
    arm64_flags: list[str] | None = None,
) -> dict:
    """Analyze a single synthetic/unit-test C file under paired 32-bit arm vs 64-bit arm64 targets."""
    af = list(arm_flags or ["--target=arm-linux-gnueabihf", "-D__ARM_LPAE__", "-Wno-everything"])
    a64f = list(arm64_flags or ["--target=aarch64-linux-gnu", "-Wno-everything"])
    rel = c_path.name
    ana_arm = TUAnalyzer(str(c_path), af, str(c_path.parent), str(c_path.parent) + "/", rel)
    arm_rows, arm_stats = ana_arm.scan_call_narrowings(only_keys=None)
    keys = {(r["func"], r["line"], r["callee"], r["site_kind"]) for r in arm_rows}
    ana_64 = TUAnalyzer(str(c_path), a64f, str(c_path.parent), str(c_path.parent) + "/", rel)
    a64_rows, _ = ana_64.scan_call_narrowings(only_keys=keys)
    a64_map = {r["key"]: r for r in a64_rows}

    accepted: list[dict] = []
    rejected_b2: list[dict] = []
    unmatched: list[dict] = []
    for r in arm_rows:
        k = (r["func"], r["line"], r["callee"], r["site_kind"])
        w = a64_map.get(k)
        if w is None:
            unmatched.append(r)
        elif w["narrowed"]:
            rejected_b2.append({**r, "arm64_src": w["src"], "arm64_dst": w["dst"], "reject_reason": "B2_equal_width_trunc"})
        else:
            accepted.append({**r, "arm64_src": w["src"], "arm64_dst": w["dst"]})

    return {
        "arm_stats": dict(arm_stats),
        "accepted": accepted,
        "rejected_b2": rejected_b2,
        "unmatched": unmatched,
    }


def scan_paired_trees(
    arm_cc_path: Path,
    arm64_cc_path: Path,
    *,
    arm_src_prefix: str,
    arm64_src_prefix: str,
    workers: int = 8,
    limit_units: list[str] | None = None,
) -> dict:
    """Run full paired B1 scan across all shared common-layer translation units of arm vs arm64."""
    import json

    def load_map(p: Path, prefix: str) -> dict[str, dict]:
        data = json.loads(p.read_text(encoding="utf-8"))
        m: dict[str, dict] = {}
        for e in data:
            f = e["file"]
            rel = f[len(prefix):] if f.startswith(prefix) else f
            if not rel.endswith(".c") or rel.startswith(("arch/", "scripts/", "tools/", "usr/", "samples/")):
                continue
            m[rel] = e
        return m

    m_arm = load_map(arm_cc_path, arm_src_prefix)
    m_a64 = load_map(arm64_cc_path, arm64_src_prefix)
    shared = sorted(set(m_arm) & set(m_a64))
    if limit_units is not None:
        allow = set(limit_units)
        shared = [u for u in shared if u in allow]

    funnel: Counter = Counter()
    funnel["shared_common_units"] = len(shared)

    # Phase 1: parallel arm scan
    arm_tasks = [(rel, m_arm[rel], arm_src_prefix) for rel in shared]
    arm_by_unit: dict[str, list[dict]] = {}
    arm_errors: list[tuple[str, str]] = []
    with mp.Pool(processes=workers) as pool:
        for rel, rows, st, err in pool.imap_unordered(_worker_arm, arm_tasks, chunksize=8):
            if err:
                arm_errors.append((rel, err))
                continue
            funnel["arm_units_parsed"] += 1
            for k, v in st.items():
                funnel[k] += v
            if rows:
                arm_by_unit[rel] = rows

    # Phase 2: parallel arm64 verification on units with >=1 arm survivor
    a64_tasks = [
        (rel, m_a64[rel], arm64_src_prefix, [(r["func"], r["line"], r["callee"], r["site_kind"]) for r in rows])
        for rel, rows in sorted(arm_by_unit.items())
    ]
    funnel["arm64_units_to_verify"] = len(a64_tasks)

    a64_by_unit: dict[str, dict[tuple, dict]] = {}
    a64_errors: list[tuple[str, str]] = []
    if a64_tasks:
        with mp.Pool(processes=workers) as pool:
            for rel, rows, err in pool.imap_unordered(_worker_arm64, a64_tasks, chunksize=4):
                if err:
                    a64_errors.append((rel, err))
                    continue
                funnel["arm64_units_parsed"] += 1
                a64_by_unit[rel] = {r["key"]: r for r in rows}

    # Combine paired facts
    qualified: list[dict] = []
    rejected_b2: list[dict] = []
    unmatched: list[dict] = []
    for rel, rows in sorted(arm_by_unit.items()):
        wmap = a64_by_unit.get(rel, {})
        for r in rows:
            k = (r["func"], r["line"], r["callee"], r["site_kind"])
            w = wmap.get(k)
            if w is None:
                funnel["unmatched_in_arm64"] += 1
                unmatched.append(r)
            elif w["narrowed"]:
                funnel["rejected_b2_equal_width"] += 1
                rejected_b2.append({**r, "arm64_src": w["src"], "arm64_dst": w["dst"]})
            else:
                funnel["b1_divergent_candidates"] += 1
                qualified.append({**r, "arm64_src": w["src"], "arm64_dst": w["dst"]})

    # Group into families by (file, func, callee)
    families: dict[str, list[dict]] = {}
    for q in qualified:
        fk = f"B1|{q['file']}|{q['func']}|{q['callee']}"
        families.setdefault(fk, []).append(q)
    funnel["b1_unique_families"] = len(families)

    return {
        "funnel": dict(funnel),
        "arm_errors_count": len(arm_errors),
        "arm64_errors_count": len(a64_errors),
        "qualified_rows": qualified,
        "families": families,
        "rejected_b2_sample": rejected_b2[:30],
    }
