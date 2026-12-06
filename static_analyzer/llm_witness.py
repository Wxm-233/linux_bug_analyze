"""Evidence-backed cross-function path/invariant verifier powered by Kimi-K3.1-Pro.

Design principles (neuro-symbolic verification):
1. Deterministic extractor builds a grounded source package for each P1/XV candidate
   with path_outcome in ("未找到保护", "未知"): target function source, in-tree callers
   (with completeness + address-taken flags), and key helper definitions.
2. Kimi-K3.1-Pro proposes a structured JSON proof witness citing exact (file, line, quote).
3. Deterministic 5-gate verifier (W1-W5) independently checks JSON schema, exact source-line
   grounding, dominance/line ordering, complete caller coverage, and anti-weak-predicate
   soundness (!pte_none != pte_present). Any unverified or incomplete claim is rejected.
4. Lossless integration: never deletes rows from table.json; verified protected rows are
   annotated with `llm_witness` and demoted out of T1/T2 into T3 when llm_witness_mode="v1".
"""
import concurrent.futures
import copy
import hashlib
import json
import re
import subprocess
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

from . import postproc as PP
from . import recv_premise as RP
from . import textutil as TU

HERE = Path(__file__).resolve().parent
PROMPT_PATH = HERE / "prompt_witness.txt"
PROMPT_V2_PATH = HERE / "prompt_witness_v2.txt"
DEFAULT_MAX_CALLERS = 6
DEFAULT_MAX_HELPERS = 6
DEFAULT_MAX_FUNC_LINES = 360

_SAME_CMP_RE = re.compile(r"\b(?:pte|pmd|pud|p4d|pgd|huge_pte)_same\s*\(|\bpte_same_as_swp\s*\(")
_PT_WRITEBACK_RE = re.compile(
    r"\b(?:set_pte|set_pte_at|set_ptes|set_huge_pte_at|ptep_set_access_flags|ptep_set_wrprotect"
    r"|ptep_modify_prot_commit|set_pmd|set_pmd_at|pmdp_establish|set_pud|set_pud_at"
    r"|clear_flush_young_ptes|test_and_clear_young_ptes|ptep_clear_flush_young|ptep_test_and_clear_young"
    r"|pmdp_clear_flush_young|pmdp_test_and_clear_young|ptep_get_and_clear|pmdp_huge_get_and_clear)\w*\s*\("
)

_CALL_SKIP = frozenset({
    "if", "for", "while", "switch", "return", "sizeof", "typeof", "alignof",
    "likely", "unlikely", "WARN_ON", "WARN_ON_ONCE", "VM_WARN_ON", "VM_WARN_ON_ONCE",
    "VM_WARN_ON_FOLIO", "VM_WARN_ON_ONCE_FOLIO", "BUG_ON", "VM_BUG_ON", "VM_BUG_ON_FOLIO",
    "VM_BUG_ON_VMA", "IS_ENABLED", "min", "max", "min_t", "max_t", "clamp",
    "spin_lock", "spin_unlock", "spin_is_locked", "lockdep_assert_held",
    "rcu_read_lock", "rcu_read_unlock", "cond_resched", "pr_warn", "pr_err", "pr_info",
    "printk", "READ_ONCE", "WRITE_ONCE", "data_race", "BIT", "PTR_ERR", "IS_ERR",
    "IS_ERR_OR_NULL", "ERR_PTR", "page_folio", "folio_page", "pfn_to_page", "page_to_pfn",
    "pte_offset_map", "pte_unmap", "pte_unmap_unlock", "ptep_get", "pmdp_get", "pudp_get",
})

_NONE_ONLY_RE = re.compile(r"\b(?:pte|pmd|pud|p4d|pgd|huge_pte)_none\s*\(")
_STRONG_PRESENT_RE = re.compile(
    r"\b(?:pte|pmd|pud|p4d|pgd|huge_pte)_(?:present|trans_huge|leaf|devmap|protnone|special)\s*\("
    r"|\b(?:mk_pte|pfn_pte|mk_huge_pmd|pmd_mkhuge|pfn_pmd|mk_pud|pfn_pud|pte_mk_savedwrite|folio_mk_pte)\s*\("
    r"|\b(?:is_swap_pte|is_swap_pmd|is_hugetlb_entry_migration|is_hugetlb_entry_hwpoisoned|softleaf_is_none|softleaf_from_)\w*\s*\("
    r"|\b(?:folio_test_hugetlb|pmd_bad|pte_same|pte_val|pmd_val)\s*\("
)
_SWAP_PROOF_RE = re.compile(
    r"\b(?:is_swap_pte|is_swap_pmd|is_migration_entry|is_device_private_entry|is_device_exclusive_entry"
    r"|is_pte_marker|is_hwpoison_entry|is_pfn_swap_entry|swp_entry_to_pte|swp_entry_to_pmd"
    r"|make_migration_entry|make_writable_migration_entry|make_readable_migration_entry"
    r"|make_device_exclusive_entry|make_device_private_entry|make_pte_marker|softleaf_from_)\w*\s*\("
    r"|\b(?:pte|pmd|pud)_present\s*\("
)


class GitSourceReader:
    """Read kernel files and run grep at an exact git commit without modifying the worktree."""

    def __init__(self, repo_dir, rev):
        self.repo_dir = str(repo_dir)
        self.rev = str(rev)
        self._file_cache = {}
        self._grep_cache = {}
        self._lock = threading.Lock()

    def get_lines(self, rel_path):
        rel_path = str(rel_path).lstrip("/")
        with self._lock:
            if rel_path in self._file_cache:
                return self._file_cache[rel_path]
        r = subprocess.run(
            ["git", "-C", self.repo_dir, "show", f"{self.rev}:{rel_path}"],
            capture_output=True, text=True, errors="replace",
        )
        lines = r.stdout.splitlines() if r.returncode == 0 else None
        with self._lock:
            self._file_cache[rel_path] = lines
        return lines

    def grep_word(self, sym, paths=(":(exclude)Documentation", ":(exclude)tools", ":(exclude)samples")):
        key = (sym, tuple(paths))
        with self._lock:
            if key in self._grep_cache:
                return self._grep_cache[key]
        cmd = ["git", "-C", self.repo_dir, "grep", "-n", "-w", sym, self.rev, "--", *paths]
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        hits = []
        prefix = f"{self.rev}:"
        if r.returncode == 0:
            for ln in r.stdout.splitlines():
                if ln.startswith(prefix):
                    ln = ln[len(prefix):]
                parts = ln.split(":", 2)
                if len(parts) == 3 and parts[1].isdigit():
                    hits.append((parts[0], int(parts[1]), parts[2]))
        with self._lock:
            self._grep_cache[key] = hits
        return hits


def _strip_line_comments(line):
    return re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", line))


def extract_func_bounds(lines, target_line, func_name=None):
    """Find 1-based (start_line, end_line) of the C function enclosing `target_line`."""
    if not lines or target_line < 1 or target_line > len(lines):
        return 1, min(len(lines or ()), max(1, target_line + 10))
    # Search upward for opening `{` at column 0 (Linux kernel coding style)
    open_idx = None
    for i in range(target_line - 1, max(-1, target_line - 500), -1):
        if lines[i].startswith("{"):
            open_idx = i
            break
    if open_idx is None:
        # Fallback for inline functions where `{` is on signature line
        pat = re.compile(rf"\b{re.escape(func_name)}\s*\(") if func_name else None
        for i in range(target_line - 1, max(-1, target_line - 200), -1):
            if pat and pat.search(lines[i]) and "{" in lines[i]:
                open_idx = i
                break
    if open_idx is None:
        return max(1, target_line - 60), min(len(lines), target_line + 30)

    # Include function signature lines above `{`
    sig_start = open_idx
    for i in range(open_idx - 1, max(-1, open_idx - 12), -1):
        s = lines[i].strip()
        if not s or s.endswith(";") or s.endswith("}") or s.startswith("#") or s.startswith("*/"):
            break
        sig_start = i

    # Scan forward from open_idx for matching closing `}`
    depth = 0
    end_idx = min(len(lines) - 1, target_line + 40)
    in_blk_comment = False
    for i in range(open_idx, min(len(lines), open_idx + 800)):
        txt = lines[i]
        # Simple comment/string strip
        cleaned = []
        j = 0
        while j < len(txt):
            if in_blk_comment:
                if txt[j:j + 2] == "*/":
                    in_blk_comment = False
                    j += 2
                else:
                    j += 1
            elif txt[j:j + 2] == "/*":
                in_blk_comment = True
                j += 2
            elif txt[j:j + 2] == "//":
                break
            elif txt[j] in ('"', "'"):
                q = txt[j]
                j += 1
                while j < len(txt):
                    if txt[j] == "\\":
                        j += 2
                    elif txt[j] == q:
                        j += 1
                        break
                    else:
                        j += 1
            else:
                cleaned.append(txt[j])
                j += 1
        for ch in cleaned:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end_idx = i
                    return sig_start + 1, end_idx + 1
    return sig_start + 1, end_idx + 1


def _format_numbered(lines, start_1, end_1, allowed_map, rel_path, *, max_lines=DEFAULT_MAX_FUNC_LINES, focus_line=None):
    """Render 1-based numbered source and register exact lines in `allowed_map[rel_path]`."""
    start_1 = max(1, start_1)
    end_1 = min(len(lines), end_1)
    amap = allowed_map.setdefault(rel_path, {})
    chosen = []
    if end_1 - start_1 + 1 <= max_lines:
        chosen = list(range(start_1, end_1 + 1))
    else:
        head_n = 55
        focus = focus_line or end_1
        tail_s = max(start_1 + head_n, focus - (max_lines - head_n - 20))
        tail_e = min(end_1, focus + 20)
        chosen = list(range(start_1, start_1 + head_n)) + [None] + list(range(tail_s, tail_e + 1))
    out = []
    for ln in chosen:
        if ln is None:
            out.append("  ... (中间行略) ...")
        else:
            txt = lines[ln - 1]
            amap[ln] = txt
            out.append(f"{ln:5d}: {txt}")
    return "\n".join(out)


def _is_def_or_decl_line(text, func_name):
    s = _strip_line_comments(text).strip()
    if not s or s.startswith("*") or s.startswith("#define"):
        return True
    # Function definition or prototype: `<type> func_name(` at start without control keyword / assignment
    m = re.search(rf"\b{re.escape(func_name)}\s*\(", s)
    if not m:
        return True
    before = s[:m.start()].strip()
    if not before:
        return False
    # Check if preceded by return type keywords (static/inline/extern/bool/int/void/pte_t/pmd_t/struct ...)
    if re.match(r"^(?:static|inline|__always_inline|extern|noinline|void|bool|int|long|unsigned|signed|pte_t|pmd_t|pud_t|struct|enum|const)\b", before):
        if "=" not in before and "return" not in before and not before.endswith(("(", ",", "!", "&", "|", "?", ":")):
            return True
    return False


def _is_address_taken(text, func_name):
    s = _strip_line_comments(text)
    if re.search(rf"&\s*{re.escape(func_name)}\b", s):
        return True
    if re.search(rf"(?:=\s*|\.\w+\s*=\s*){re.escape(func_name)}\b(?!\s*\()", s):
        return True
    if re.search(rf"[,(]\s*{re.escape(func_name)}\s*[,)]", s):
        return True
    return False


def _find_callers(reader, func_name, def_file, def_start, def_end, *, max_callers=DEFAULT_MAX_CALLERS):
    """Discover in-tree callers of `func_name`, plus completeness & address-taken flags."""
    def_lines = reader.get_lines(def_file) or []
    sig_blob = " ".join(def_lines[max(0, def_start - 1):min(len(def_lines), def_start + 5)])
    is_static_in_c = def_file.endswith(".c") and bool(re.search(r"\bstatic\b", sig_blob))
    if is_static_in_c:
        # Internal linkage in a .c translation unit: callers can only reside in def_file itself.
        word_re = re.compile(rf"\b{re.escape(func_name)}\b")
        hits = [(def_file, i + 1, ln) for i, ln in enumerate(def_lines) if word_re.search(ln)]
    elif def_file.startswith("mm/"):
        hits = reader.grep_word(func_name, paths=("mm/", "include/linux/", "fs/", "kernel/", "arch/", "ipc/", "virt/"))
    else:
        hits = reader.grep_word(func_name)
    call_sites = []
    address_taken = False
    exported = False
    call_re = re.compile(rf"\b{re.escape(func_name)}\s*\(")
    export_re = re.compile(rf"\bEXPORT_SYMBOL(?:_GPL|_NS|_NS_GPL)?\s*\(\s*{re.escape(func_name)}\s*\)")

    for fpath, lno, txt in hits:
        if fpath == def_file and def_start <= lno <= def_end:
            continue
        if export_re.search(txt):
            exported = True
            continue
        st = _strip_line_comments(txt).strip()
        if not st or st.startswith("*"):
            continue
        if _is_address_taken(txt, func_name):
            address_taken = True
            continue
        if not call_re.search(st):
            continue
        if _is_def_or_decl_line(txt, func_name):
            continue
        # Ignore comment-only lines or doc comments
        if st.startswith(("/*", "*", "//")):
            continue
        call_sites.append((fpath, lno, txt))

    # Deduplicate by (file, line)
    seen = set()
    uniq_sites = []
    for item in call_sites:
        k = (item[0], item[1])
        if k not in seen:
            seen.add(k)
            uniq_sites.append(item)

    total_callers = len(uniq_sites)
    shown_sites = uniq_sites[:max_callers]
    callers_complete = (
        total_callers >= 1
        and total_callers <= max_callers
        and not exported
        and not address_taken
    )
    return {
        "total_callers": total_callers,
        "shown_sites": shown_sites,
        "exported": exported,
        "address_taken": address_taken,
        "callers_complete": callers_complete,
    }


def _find_helper_defs(reader, func_lines, func_start, target_line, def_file, *, max_helpers=DEFAULT_MAX_HELPERS):
    """Dynamically pick up to `max_helpers` key mm/predicate/iterator helper definitions used before target_line."""
    pre_text = "\n".join(func_lines[func_start - 1:max(func_start, target_line)])
    cands = []
    seen = set()
    # Prioritize mm / page-table / walk / batch / swap / softleaf helpers called before target_line
    prio_re = re.compile(
        r"(?:^(?:is_|can_|maybe_|has_|check_|vm_normal_)"
        r"|pte|pmd|pud|p4d|pgd|swap|swp|softleaf|folio|page_vma_mapped|walk|batch|hugetlb|thp|migration|device_|writable)"
    )
    for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\s*\(", pre_text):
        name = m.group(1)
        if name in _CALL_SKIP or name in seen:
            continue
        if prio_re.search(name):
            seen.add(name)
            cands.append(name)

    helpers = []
    for hname in cands:
        if len(helpers) >= max_helpers:
            break
        hits = reader.grep_word(hname, paths=("mm/", "include/linux/"))
        def_hit = None
        def_pat = re.compile(rf"^(?:static\s+|inline\s+|__always_inline\s+|bool\s+|int\s+|unsigned\s+|void\s+|pte_t\s+|pmd_t\s+|pud_t\s+|swp_entry_t\s+|softleaf_t\s+|struct\s+\w+\s*\*?\s*)+{re.escape(hname)}\s*\(")
        for fpath, lno, txt in hits:
            if fpath == def_file and func_start <= lno <= target_line + 5:
                continue
            s = txt.strip()
            if s.endswith(";"):
                continue
            if def_pat.search(s) or (f"{hname}(" in s and not s.startswith((" ", "\t")) and not s.endswith(";")):
                def_hit = (fpath, lno)
                break
        if def_hit:
            hfile, hlno = def_hit
            hlines = reader.get_lines(hfile)
            if not hlines:
                continue
            hs, he = extract_func_bounds(hlines, min(len(hlines), hlno + 2), hname)
            if he - hs <= 180:
                helpers.append({"name": hname, "file": hfile, "start": hs, "end": he, "lines": hlines})
    return helpers


def row_requirement(row):
    """Extract (iface, req_state, target_expr) from a P1/XV table row."""
    tasks = PP.path_row_task(row)
    if tasks:
        return tasks[0]
    sig = row.get("sig") or ""
    parts = sig.split("|")
    iface = parts[0] if parts else ""
    target = parts[-1] if len(parts) >= 2 else ""
    req_state = "swap" if "swp" in iface or "swap" in (row.get("properties") or [{}])[0].get("text", "") else "present"
    return iface, req_state, target


def build_context_package(row, reader, *, max_callers=DEFAULT_MAX_CALLERS, max_helpers=DEFAULT_MAX_HELPERS):
    """Build a fully grounded context package + allowed_lines map for one P1/XV row."""
    rel_file = row["file"]
    target_line = int(row["line"])
    func_name = row["func"]
    iface, req_state, target_expr = row_requirement(row)

    lines = reader.get_lines(rel_file) or []
    f_start, f_end = extract_func_bounds(lines, target_line, func_name)

    allowed_lines = {}
    func_snippet = _format_numbered(
        lines, f_start, f_end, allowed_lines, rel_file,
        max_lines=DEFAULT_MAX_FUNC_LINES, focus_line=target_line,
    )

    caller_info = _find_callers(reader, func_name, rel_file, f_start, f_end, max_callers=max_callers)
    caller_blocks = []
    caller_meta = {}
    for idx, (cfile, clno, _ctxt) in enumerate(caller_info["shown_sites"], 1):
        cid = f"C{idx}"
        clines = reader.get_lines(cfile) or []
        cs, ce = extract_func_bounds(clines, clno)
        # Focus snippet around the call site (compact but wide enough for top-of-function guards)
        snip_s = max(cs, clno - 95)
        snip_e = min(ce, clno + 6)
        csnip = _format_numbered(clines, snip_s, snip_e, allowed_lines, cfile, max_lines=105, focus_line=clno)
        caller_blocks.append(f"### 调用方 {cid}: {cfile}:{clno}\n{csnip}")
        caller_meta[cid] = {"file": cfile, "call_line": clno, "func_start": cs, "func_end": ce}

    helpers = _find_helper_defs(reader, lines, f_start, target_line, rel_file, max_helpers=max_helpers)
    helper_blocks = []
    helper_files = set()
    for h in helpers:
        hsnip = _format_numbered(h["lines"], h["start"], h["end"], allowed_lines, h["file"], max_lines=100)
        helper_blocks.append(f"### 辅助函数定义 {h['name']} ({h['file']}:{h['start']}-{h['end']})\n{hsnip}")
        helper_files.add((h["file"], h["start"], h["end"]))

    prop_text = ((row.get("properties") or [{}])[0].get("text")) or ""
    prompt_parts = [
        "=== 待核验告警 ===",
        f"引擎: {row.get('engine')} | 文件: {rel_file} | 函数: {func_name} | 目标行: {target_line}",
        f"受限接口: {iface} | 目标表达式: {target_expr} | 要求状态(required_state): {req_state}",
        f"候选性质: {prop_text}",
        f"单函数路径检查结论: {(row.get('path') or {}).get('outcome')} | 停止原因: {((row.get('path') or {}).get('check') or {}).get('per', [{}])[0].get('stop')}",
        f"调用方统计: total_callers={caller_info['total_callers']}, shown_callers={len(caller_blocks)}, callers_complete={caller_info['callers_complete']}, exported={caller_info['exported']}, address_taken={caller_info['address_taken']}",
        "",
        f"=== 目标函数源码 ({rel_file}:{f_start}-{f_end}) ===",
        func_snippet,
    ]
    if caller_blocks:
        prompt_parts.extend(["", "=== 已检索到的调用方源码 ===", *caller_blocks])
    else:
        prompt_parts.extend(["", "=== 已检索到的调用方源码 ===", "（未检索到直接调用点，可能为回调/外部调用/宏调用）"])
    if helper_blocks:
        prompt_parts.extend(["", "=== 目标函数调用的关键辅助函数定义 ===", *helper_blocks])

    return {
        "row_no": row["no"],
        "engine": row.get("engine"),
        "file": rel_file,
        "func": func_name,
        "line": target_line,
        "iface": iface,
        "req_state": req_state,
        "target_expr": target_expr,
        "func_start": f_start,
        "func_end": f_end,
        "caller_info": {
            "total_callers": caller_info["total_callers"],
            "shown_callers": len(caller_blocks),
            "exported": caller_info["exported"],
            "address_taken": caller_info["address_taken"],
            "callers_complete": caller_info["callers_complete"],
            "callers": caller_meta,
        },
        "helper_ranges": sorted(helper_files),
        "allowed_lines": allowed_lines,
        "prompt_text": "\n".join(prompt_parts),
    }


def _norm_ws(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def _ground_witness_item(item, allowed_lines):
    """Gate W2: verify exact (file, line, quote) grounding against shown source lines (±1 line tolerance)."""
    if not isinstance(item, dict):
        return False, "witness 项不是对象"
    f = str(item.get("file") or "").lstrip("/")
    lno = item.get("line")
    quote = _norm_ws(item.get("quote"))
    if not f or not isinstance(lno, int) or len(quote) < 4:
        return False, "file/line/quote 缺失或过短"
    fmap = allowed_lines.get(f)
    if not fmap:
        return False, f"文件 {f} 不在上下文包中"
    for cand_ln in (lno, lno - 1, lno + 1):
        if cand_ln in fmap:
            src_norm = _norm_ws(fmap[cand_ln])
            if quote in src_norm:
                return True, {"file": f, "line": cand_ln, "quote": quote, "role": item.get("role"), "caller_id": item.get("caller_id")}
    # Also check multi-line join (lno and lno+1)
    if lno in fmap and (lno + 1) in fmap:
        joined = _norm_ws(fmap[lno] + " " + fmap[lno + 1])
        if quote in joined:
            return True, {"file": f, "line": lno, "quote": quote, "role": item.get("role"), "caller_id": item.get("caller_id")}
    return False, f"源码核验失败: {f}:{lno} 中未找到逐字子串 {quote!r}"


def verify_witness(ctx_pkg, llm_ans):
    """Deterministic 5-gate verifier (W1-W5). Only returns `llm_proven_protected` when ALL gates pass."""
    if not isinstance(llm_ans, dict):
        return "llm_uncertain", ["W1: JSON 解析失败"], []

    verdict = llm_ans.get("verdict")
    pkind = llm_ans.get("protection_kind")
    bypass = llm_ans.get("bypass_risk")
    raw_witness = llm_ans.get("witness")

    if verdict == "plausible_unguarded":
        return "llm_plausible_unguarded", [], []
    if verdict == "uncertain":
        return "llm_uncertain", [], []
    if verdict == "benign_temp_copy_compare":
        # Gate W6: XV-only read-only temp-copy comparison (never written back to page tables)
        fails = []
        if ctx_pkg.get("engine") != "XV":
            fails.append(f"W6a: benign_temp_copy_compare 仅允许 XV 引擎，当前为 {ctx_pkg.get('engine')!r}")
        if bypass != "none":
            fails.append(f"W6: bypass_risk={bypass!r} != 'none'")
        if not isinstance(raw_witness, list) or not raw_witness:
            fails.append("W6: witness 为空")
        if fails:
            return "llm_rejected_unverified", fails, []
        verified = []
        for idx, w in enumerate(raw_witness):
            ok, res = _ground_witness_item(w, ctx_pkg["allowed_lines"])
            if not ok:
                fails.append(f"W2[{idx}]: {res}")
            else:
                verified.append(res)
        if fails:
            return "llm_rejected_unverified", fails, verified

        # W6b: must cite at least one real *_same() comparison line
        same_hits = [v for v in verified if _SAME_CMP_RE.search(v["quote"])]
        if not same_hits:
            fails.append("W6b: 缺少逐字核验通过的 *_same() 只读比较行证据")

        tfile = ctx_pkg["file"]
        tline = ctx_pkg["line"]
        cinfo = ctx_pkg["caller_info"]
        fmap_t = ctx_pkg["allowed_lines"].get(tfile) or {}

        # W6c: check target function after tline has NO page-table writeback
        post_t_lines = [
            fmap_t[ln] for ln in sorted(fmap_t)
            if tline <= ln <= ctx_pkg["func_end"]
        ]
        wb_in_t = [ln for ln in post_t_lines if _PT_WRITEBACK_RE.search(_strip_line_comments(ln))]
        if wb_in_t:
            fails.append(f"W6c: 目标函数目标行及之后存在页表写回操作: {_norm_ws(wb_in_t[0])[:60]}")

        # If comparison is NOT inside target function itself, require complete caller coverage + no writeback in callers
        same_in_target = any(
            v["file"] == tfile and tline <= v["line"] <= ctx_pkg["func_end"] for v in same_hits
        )
        if not same_in_target:
            if not cinfo.get("callers_complete"):
                fails.append(
                    f"W6c: 跨调用方临时拷贝比较要求全调用方完备(total={cinfo.get('total_callers')}, "
                    f"shown={cinfo.get('shown_callers')}, exported={cinfo.get('exported')}, addr_taken={cinfo.get('address_taken')})"
                )
            else:
                callers = cinfo.get("callers") or {}
                covered = set()
                for cid, cm in callers.items():
                    cmap = ctx_pkg["allowed_lines"].get(cm["file"]) or {}
                    # Check no writeback on the call line or immediately following lines within caller
                    post_c = [cmap[ln] for ln in sorted(cmap) if cm["call_line"] <= ln <= min(cm["func_end"], cm["call_line"] + 8)]
                    wb_c = [ln for ln in post_c if _PT_WRITEBACK_RE.search(_strip_line_comments(ln))]
                    if wb_c:
                        fails.append(f"W6c: 调用方 {cid} 调用点附近存在页表写回: {_norm_ws(wb_c[0])[:60]}")
                    for v in verified:
                        if v["file"] == cm["file"] and cm["func_start"] <= v["line"] <= cm["func_end"] and (v.get("caller_id") in (None, "", cid)):
                            covered.add(cid)
                            break
                missing = sorted(set(callers.keys()) - covered)
                if missing:
                    fails.append(f"W6c: 跨调用方临时拷贝比较证据未覆盖全部调用方，缺少 {missing}")
        if fails:
            return "llm_rejected_unverified", fails, verified
        return "llm_benign_temp_copy_compare", [], verified
    if verdict != "proven_protected":
        return "llm_rejected_unverified", [f"W1: 非法 verdict={verdict!r}"], []

    # Gate W1: verdict, bypass_risk, protection_kind, non-empty witness
    fails = []
    if bypass != "none":
        fails.append(f"W1: bypass_risk={bypass!r} != 'none'")
    if pkind not in ("in_func_guard", "in_func_constructor", "iterator_or_callee_invariant", "all_callers_guard"):
        fails.append(f"W1: 非法 protection_kind={pkind!r}")
    if not isinstance(raw_witness, list) or not raw_witness:
        fails.append("W1: witness 为空")
    if fails:
        return "llm_rejected_unverified", fails, []

    # Gate W2: every witness item must be strictly grounded in shown source lines
    verified = []
    for idx, w in enumerate(raw_witness):
        ok, res = _ground_witness_item(w, ctx_pkg["allowed_lines"])
        if not ok:
            fails.append(f"W2[{idx}]: {res}")
        else:
            verified.append(res)
    if fails:
        return "llm_rejected_unverified", fails, verified

    tfile = ctx_pkg["file"]
    tline = ctx_pkg["line"]
    req_state = ctx_pkg["req_state"]
    cinfo = ctx_pkg["caller_info"]

    # Gate W3: ordering / dominance gate
    if pkind in ("in_func_guard", "in_func_constructor"):
        in_target_pre = [
            v for v in verified
            if v["file"] == tfile and ctx_pkg["func_start"] <= v["line"] <= tline
        ]
        if not in_target_pre:
            fails.append(f"W3: {pkind} 缺少目标函数内 <= 行 {tline} 的前置证据")
    elif pkind == "iterator_or_callee_invariant":
        in_target_pre = [
            v for v in verified
            if v["file"] == tfile and ctx_pkg["func_start"] <= v["line"] <= tline
        ]
        in_helper = [
            v for v in verified
            if any(hf == v["file"] and hs <= v["line"] <= he for hf, hs, he in ctx_pkg["helper_ranges"])
        ]
        if not in_target_pre or not in_helper:
            fails.append("W3: iterator_or_callee_invariant 需同时提供目标函数前置调用行与已展示辅助函数定义内的证据行")

    # Gate W4: complete caller coverage gate
    if pkind == "all_callers_guard":
        if not cinfo.get("callers_complete"):
            fails.append(
                f"W4: 调用方未穷举(total={cinfo.get('total_callers')}, shown={cinfo.get('shown_callers')}, "
                f"exported={cinfo.get('exported')}, addr_taken={cinfo.get('address_taken')})"
            )
        else:
            callers = cinfo.get("callers") or {}
            covered = set()
            for cid, cm in callers.items():
                for v in verified:
                    if (
                        v["file"] == cm["file"]
                        and cm["func_start"] <= v["line"] <= cm["call_line"]
                        and (v.get("caller_id") in (None, "", cid))
                    ):
                        covered.add(cid)
                        break
            missing = sorted(set(callers.keys()) - covered)
            if missing:
                fails.append(f"W4: 调用方证据未全覆盖，缺少 {missing}")

    # Gate W5: anti-weak-predicate guard (!pte_none != pte_present)
    if req_state == "present" and pkind == "in_func_guard":
        all_quotes = " ; ".join(v["quote"] for v in verified)
        if _NONE_ONLY_RE.search(all_quotes) and not _STRONG_PRESENT_RE.search(all_quotes):
            fails.append("W5: 仅引用 *_none() 判非空不足以证明 present（非空项仍可能为 swap/migration/marker）")

    if fails:
        return "llm_rejected_unverified", fails, verified
    return "llm_proven_protected", [], verified


def load_prompt(prompt_path=PROMPT_PATH):
    txt = Path(prompt_path).read_text(encoding="utf-8")
    return txt, hashlib.sha256(txt.encode("utf-8")).hexdigest()


def ask_witness(
    pkg_text,
    *,
    cache_dir,
    out_dir,
    model=RP.MODEL,
    url=RP.URL,
    key_file=None,
    transport=None,
    prompt_path=PROMPT_PATH,
    cache_only=False,
    budget=250,
    timeout=240,
    _lock=None,
):
    """Cached Kimi-K3.1-Pro call for witness verification (exact sha256 cache, zero temperature)."""
    cache_dir, out_dir = Path(cache_dir), Path(out_dir)
    ptxt, psha = load_prompt(prompt_path)
    key = hashlib.sha256((model + psha + pkg_text).encode("utf-8")).hexdigest()
    cp = cache_dir / f"{key}.json"
    if cp.exists():
        cached_rec = TU.jload(cp)
        if cache_only or transport is RP.no_net_transport or (cached_rec.get("ok") and RP.parse_answer(cached_rec.get("content")) is not None):
            return cached_rec, True
    if cache_only or transport is RP.no_net_transport:
        return {"key": key, "prompt_sha": psha, "model": model, "ok": False, "cache_miss": True, "error": "cache_miss"}, False

    secret = None
    if transport is None:
        if key_file is None:
            raise ValueError("key_file is required when transport is None")
        transport = RP.HttpTransport(key_file, url=url, timeout=timeout)
        secret = Path(key_file).read_text(encoding="utf-8").strip()

    calls_path = out_dir / "calls.json"
    rec = None
    for attempt in (1, 2):
        if _lock:
            with _lock:
                used = TU.jload(calls_path) if calls_path.exists() else []
                if len(used) >= budget:
                    raise SystemExit(f"budget {budget} reached")
        else:
            used = TU.jload(calls_path) if calls_path.exists() else []
            if len(used) >= budget:
                raise SystemExit(f"budget {budget} reached")

        body = {
            "model": model,
            "max_tokens": 16000,
            "messages": [{"role": "system", "content": ptxt}, {"role": "user", "content": pkg_text}],
        }
        t0 = time.time()
        rec = {"key": key, "prompt_sha": psha, "model": model, "attempt": attempt}
        try:
            r = transport(body)
            msg = (r.get("choices") or [{}])[0].get("message") or {}
            content = msg.get("content")
            parsed_ok = RP.parse_answer(content) is not None
            rec.update(
                content=content if content is not None else "",
                usage=r.get("usage"),
                ok=parsed_ok,
                error=None if parsed_ok else "empty_or_unparseable_json",
            )
        except Exception as e:  # noqa: BLE001
            rec.update(content=None, error=RP._err_text(e, secret), ok=False)
        rec["secs"] = round(time.time() - t0, 2)

        def _commit():
            out_dir.mkdir(parents=True, exist_ok=True)
            cur = TU.jload(calls_path) if calls_path.exists() else []
            cur.append({
                "key": key, "attempt": attempt, "secs": rec["secs"],
                "ok": rec["ok"], "usage": rec.get("usage"), "error": rec.get("error"),
            })
            TU.jdump(cur, calls_path)
            if rec["ok"]:
                cache_dir.mkdir(parents=True, exist_ok=True)
                tmp = cache_dir / f".{key}.{threading.get_ident()}.tmp"
                TU.jdump(rec, tmp)
                tmp.replace(cp)

        if _lock:
            with _lock:
                _commit()
        else:
            _commit()

        if rec["ok"]:
            return rec, False
    return rec, False


def is_eligible_row(row):
    return (
        row.get("engine") in ("P1", "XV")
        and (row.get("path") or {}).get("outcome") in ("未找到保护", "未知")
    )


def evaluate_rows(
    table_rows,
    repo_dir,
    rev,
    *,
    cache_dir,
    out_dir,
    model=RP.MODEL,
    url=RP.URL,
    key_file=None,
    transport=None,
    prompt_path=PROMPT_PATH,
    mode="live",
    max_workers=6,
    filter_nos=None,
    budget=250,
):
    """Run evidence-backed witness verification on eligible P1/XV rows; returns (annotated_rows, report)."""
    if mode not in ("off", "cached", "live"):
        raise ValueError(f"invalid mode: {mode}")
    if mode == "off":
        return copy.deepcopy(table_rows), {"mode": "off", "evaluated_tasks": 0, "proven_protected_rows": 0}

    reader = GitSourceReader(repo_dir, rev)
    cache_only = mode == "cached"
    lock = threading.Lock()

    # Group eligible rows by unique verification task signature
    task_map = {}
    row_to_tkey = {}
    for row in table_rows:
        if not is_eligible_row(row):
            continue
        if filter_nos is not None and row["no"] not in filter_nos:
            continue
        iface, req_state, target_expr = row_requirement(row)
        tkey = (row["file"], row["func"], int(row["line"]), iface, req_state, target_expr)
        row_to_tkey[row["no"]] = tkey
        if tkey not in task_map:
            task_map[tkey] = row

    ordered_keys = sorted(task_map.keys())
    if max_workers <= 1:
        packages = {tk: build_context_package(task_map[tk], reader) for tk in ordered_keys}
    else:
        packages = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, 6)) as pex:
            pfuts = {pex.submit(build_context_package, task_map[tk], reader): tk for tk in ordered_keys}
            for fut in concurrent.futures.as_completed(pfuts):
                packages[pfuts[fut]] = fut.result()

    def _run_one(tk):
        pkg = packages[tk]
        rec, hit = ask_witness(
            pkg["prompt_text"],
            cache_dir=cache_dir,
            out_dir=out_dir,
            model=model,
            url=url,
            key_file=key_file,
            transport=transport,
            prompt_path=prompt_path,
            cache_only=cache_only,
            budget=budget,
            _lock=lock,
        )
        ans = RP.parse_answer(rec.get("content")) if rec.get("ok") else None
        if rec.get("cache_miss"):
            status, fails, verified = "llm_cache_miss", ["cache_miss"], []
        else:
            status, fails, verified = verify_witness(pkg, ans)
        return tk, {
            "status": status,
            "cached": hit,
            "ok": bool(rec.get("ok")),
            "model": rec.get("model"),
            "secs": rec.get("secs"),
            "error": rec.get("error"),
            "llm_verdict": (ans or {}).get("verdict") if isinstance(ans, dict) else None,
            "protection_kind": (ans or {}).get("protection_kind") if isinstance(ans, dict) else None,
            "reason": (ans or {}).get("reason") if isinstance(ans, dict) else None,
            "verifier_fails": fails,
            "verified_witness": verified,
            "caller_info": {k: v for k, v in pkg["caller_info"].items() if k != "callers"},
            "task": {
                "file": pkg["file"], "func": pkg["func"], "line": pkg["line"],
                "iface": pkg["iface"], "req_state": pkg["req_state"], "target_expr": pkg["target_expr"],
            },
        }

    results_by_tk = {}
    if max_workers <= 1 or cache_only:
        for tk in ordered_keys:
            k, res = _run_one(tk)
            results_by_tk[k] = res
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = [ex.submit(_run_one, tk) for tk in ordered_keys]
            for fut in concurrent.futures.as_completed(futs):
                k, res = fut.result()
                results_by_tk[k] = res

    annotated = copy.deepcopy(table_rows)
    status_counts = Counter()
    row_details = []
    for row in annotated:
        tk = row_to_tkey.get(row["no"])
        if tk is None:
            continue
        res = results_by_tk[tk]
        row["llm_witness"] = res
        status_counts[res["status"]] += 1
        row_details.append({"no": row["no"], "engine": row.get("engine"), **res})

    task_status = Counter(results_by_tk[tk]["status"] for tk in ordered_keys)
    cache_hits = sum(1 for tk in ordered_keys if results_by_tk[tk]["cached"])
    cache_misses = sum(1 for tk in ordered_keys if results_by_tk[tk]["status"] == "llm_cache_miss")
    report = {
        "mode": mode,
        "rev": str(rev),
        "model": model,
        "prompt_sha": load_prompt(prompt_path)[1],
        "evaluated_tasks": len(ordered_keys),
        "evaluated_rows": len(row_to_tkey),
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "live_calls": len(ordered_keys) - cache_hits - cache_misses,
        "task_status_counts": dict(task_status),
        "row_status_counts": dict(status_counts),
        "proven_protected_rows": status_counts.get("llm_proven_protected", 0),
        "rows": row_details,
    }
    return annotated, report
