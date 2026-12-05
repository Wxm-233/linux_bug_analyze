"""WS receiver-matching audit & upstream (arch return/outparam -> common) 0-call supply scan.

Self-contained diagnostic utilities with no hardcoded paths or LLM calls.
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import recv_premise as RP
from . import textutil as TU

# Ubiquitous low-level arch primitives whose returns are generic C/MMIO/bitops helpers
UTILITY_IFACES = re.compile(
    r"^(get_current|current_thread_info|memcpy|memset|memmove|memcmp|strcmp|strncmp|strlen|strnlen|strcpy|strncpy|"
    r"__raw_read[bwlq]|read[bwlq](?:_relaxed)?|in[bwl]|__fswab\d+|swab\d+|__arch_swab\d+|"
    r"arch_static_branch(?:_jump)?|find_(?:first|next)_(?:zero_)?bit(?:_le)?|__ffs|__fls|ffs|fls|fls64|hweight\w*|"
    r"arch_local_irq_save|arch_local_save_flags|__kern_my_cpu_offset|__my_cpu_offset|__preempt_count_\w+|"
    r"raw_smp_processor_id|arch_atomic\w*|arch_cmpxchg\w*|arch_xchg\w*|__xchg\w*|__cmpxchg\w*|"
    r"test_bit|test_and_\w+_bit|__test_and_\w+_bit|__access_ok|access_ok|__get_user\w*|__put_user\w*|"
    r"raw_copy_(?:from|to)_user|copy_(?:from|to)_user|clear_user|__clear_user|strnlen_user|strncpy_from_user|"
    r"arch_irqs_disabled_flags|irqs_disabled_flags|native_save_fl|native_read_msr\w*|rdmsr\w*|"
    r"__builtin_\w+|div_u64\w*|do_div|mul_u64\w*|__div64_32)$"
)

HARD_ASSERT_RE = re.compile(
    r"\b(BUG_ON|VM_BUG_ON(?:_\w+)?|VIRTUAL_BUG_ON|WARN_ON|WARN_ON_ONCE|VM_WARN_ON(?:_\w+)?|WARN|WARN_ONCE)\s*\("
)
ERR_CHECK_RE = re.compile(
    r"\bIS_ERR(?:_OR_NULL)?\s*\(|==\s*NULL|!=\s*NULL|<\s*0\b|<=\s*0\b|==\s*0\b|!=\s*0\b|^\s*!\s*[A-Za-z_]\w*\s*$"
)
ALIGN_OR_RANGE_RE = re.compile(
    r"IS_ALIGNED|PAGE_ALIGNED|offset_in_page|&\s*\([^()]+-\s*1\)|&\s*0x(?:[137f]|0[37f]|1f|3f|7f|ff|fff)\b"
    r"|&\s*~?\s*[A-Z_]*(?:PAGE|PMD|PUD|ALIGN)_MASK|<=|>=|<|>"
)


# ------------------------------------------------------------------ 1. WS matching audit
def audit_ws_matching(table_rows, premises_rows, rec_dir, arch_defs, reqs, *, builds=RP.DEFAULT_BUILDS):
    """Audit all WS Q_WS fallback matches and diagnose every unmatched WS row."""
    acc = [p for p in premises_rows if p["outcome"] == "已核对前提"]
    by_recv = defaultdict(list)
    for p in acc:
        for rk in p["receivers"]:
            by_recv[(rk["file"], rk["name"], rk["slot"])].append((p, rk))
    idx = defaultdict(list)
    for r in RP.load_boundary_records(rec_dir, builds=builds):
        idx[(r["build"], r["unit"], r["F"]["file"], r["F"]["name"], r["line"], r["iface"])].append(r)
    by_name = defaultdict(set)
    for f, n, s in by_recv:
        by_name[(n, s)].add((f, n, s))

    reqs_by_holder = defaultdict(set)
    for q in reqs:
        if q.get("kind") == "入参" and q.get("depth", 9) <= 1 and q.get("shape") != "配置":
            for pos in q.get("pos") or []:
                reqs_by_holder[(q["holder_file"], q["holder_name"])].add(pos)

    fallback_entries = []
    nommu_hits = []
    multi_file_hits = []
    unmatched_rows = []
    unmatched_reason = Counter()
    matched_rows = 0

    for row in table_rows:
        if row.get("engine") != "WS":
            continue
        slots = sorted(RP.row_slots(row, idx, by_name, arch_defs=arch_defs, filter_nommu=False))
        row_has_hit = False
        qws_per_iface = defaultdict(set)
        for f, n, s, arg, q in slots:
            ps = by_recv.get((f, n, s), ())
            if ps:
                row_has_hit = True
            if q == RP.Q_WS and ps:
                qws_per_iface[(n, arg)].add(f)
                for p, rk in ps:
                    rec_item = {
                        "no": row["no"], "iface": n, "slot": s, "arg": arg,
                        "receiver_file": f, "origin": p["origin"], "uid": p["uid"],
                        "is_nommu": RP.is_nommu_file(f), "same_arg": (arg == s),
                    }
                    fallback_entries.append(rec_item)
                    if rec_item["is_nommu"]:
                        nommu_hits.append(rec_item)
        for (n, arg), files in qws_per_iface.items():
            if len(files) > 1:
                multi_file_hits.append({"no": row["no"], "iface": n, "arg": arg, "files": sorted(files)})

        if row_has_hit:
            matched_rows += 1
        else:
            # Diagnose why unmatched
            ev_diag = []
            reasons = set()
            for e in row.get("evidence") or []:
                iface = e.get("iface")
                arg = e.get("arg")
                ad = RP.ARCHDIR.get(e.get("mode") or e.get("build"))
                defs = sorted((arch_defs or {}).get((ad, iface), ())) if ad and iface else []
                mmu_defs = RP.filter_arch_files(defs, filter_nommu=True) if defs else []
                slots_in_reqs = sorted({p for df in defs for p in reqs_by_holder.get((df, iface), ())})
                mmu_slots_in_reqs = sorted({p for df in mmu_defs for p in reqs_by_holder.get((df, iface), ())})
                if not defs:
                    reason = "无同架构arch函数定义（通用实现/宏/外部）"
                elif isinstance(arg, int) and arg in mmu_slots_in_reqs:
                    reason = "主构建下行边界未覆盖（ws_seed可补回）"
                elif isinstance(arg, int) and arg in slots_in_reqs:
                    reason = "仅nommu定义有显式要求（MMU构建经函数指针或无显式要求）"
                elif slots_in_reqs:
                    reason = f"架构定义只检查其他形参槽（有槽{slots_in_reqs}，本行arg={arg}）"
                else:
                    reason = "架构定义无显式条件检查（depth<=1）"
                reasons.add(reason)
                ev_diag.append({
                    "mode": e.get("mode") or e.get("build"), "arch": ad, "iface": iface, "arg": arg,
                    "bind": e.get("bind"), "arch_defs": defs, "req_slots": slots_in_reqs, "reason": reason,
                })
            primary = sorted(reasons)[0] if reasons else "无有效证据"
            unmatched_reason[primary] += 1
            unmatched_rows.append({
                "no": row["no"], "sig": row["sig"], "file": row["file"], "line": row["line"],
                "primary_reason": primary, "evidence_diag": ev_diag,
            })

    return {
        "ws_total_rows": matched_rows + len(unmatched_rows),
        "ws_matched_rows": matched_rows,
        "ws_unmatched_rows": len(unmatched_rows),
        "q_ws_fallback_attachments": len(fallback_entries),
        "q_ws_by_iface": dict(Counter(x["iface"] for x in fallback_entries)),
        "q_ws_nommu_hits": len(nommu_hits),
        "q_ws_multi_file_hits": len(multi_file_hits),
        "q_ws_same_arg_all": all(x["same_arg"] for x in fallback_entries),
        "unmatched_reason_counts": dict(unmatched_reason),
        "unmatched_details": unmatched_rows,
    }


# ------------------------------------------------------------------ 2. Upstream supply scan
def _extract_lhs_var(stmt_b, iface):
    """Given a blanked C statement containing `iface(...)`, extract assigned target var or None."""
    m = re.match(
        r"^\s*(?:(?:const|volatile|unsigned|signed|struct|union|enum|long|short|static|__user|__iomem)\s+)*"
        r"(?:[A-Za-z_]\w*\s*\**\s+)?\*?([A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)*)\s*=(?!=)\s*(.*)$",
        stmt_b,
        re.S,
    )
    if m and re.search(rf"\b{re.escape(iface)}\s*\(", m.group(2)):
        lhs = re.sub(r"\s+", "", m.group(1))
        if lhs not in TU.KW:
            return lhs
    return None


def _extract_outparam_var(stmt_b, iface, role):
    """Extract the caller variable passed into an outparam slot (`入参N`)."""
    mr = re.fullmatch(r"入参(\d+)", role or "")
    if not mr:
        return None
    slot = int(mr.group(1)) - 1
    mc = re.search(rf"\b{re.escape(iface)}\s*\(", stmt_b)
    if not mc:
        return None
    b = TU.match_paren(stmt_b, mc.end() - 1)
    if b < 0:
        return None
    args = TU.split_top(stmt_b[mc.end():b])
    if slot >= len(args):
        return None
    arg = TU.strip_arg(args[slot]).lstrip("&*").strip()
    m = re.match(r"([A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)*)$", arg)
    if m and m.group(1) not in TU.KW:
        return re.sub(r"\s+", "", m.group(1))
    return None


def _classify_check_cond(cond_b, target_var):
    """Classify an explicit check condition on `target_var` in a common caller."""
    c = TU.strip_wrap(cond_b).strip()
    c_noshift = c.replace("->", "").replace("<<", " ").replace(">>", " ")
    # Distinguish routine error checks vs alignment/non-zero range checks
    if ERR_CHECK_RE.search(c):
        # Check if it ALSO has non-trivial range/alignment (like `val > MAX` or `val & (PAGE_SIZE - 1)`)
        if re.search(r"IS_ALIGNED|PAGE_ALIGNED|&\s*\([^()]+-\s*1\)", c):
            return "值域或对齐检查"
        return "错误返回检查"
    if ALIGN_OR_RANGE_RE.search(c_noshift):
        return "值域或对齐检查"
    return "条件分支检查"


def _inspect_caller_check(src_cache, rel, line, iface, direction, role):
    """Inspect common-layer caller around `line` for explicit checks on arch return / outparam."""
    s = src_cache.get(rel)
    if not s:
        return "源码缺失", None
    raw, bt = s
    ls = TU.line_starts(bt)
    if line < 1 or line > len(ls):
        return "行号越界", None
    pos0 = ls[line - 1]
    # Find enclosing statement start (search back to previous ; { })
    st_a = pos0
    while st_a > 0 and bt[st_a - 1] not in ";{}":
        st_a -= 1
    # Find statement end
    st_b = TU.stmt_end(bt, pos0, min(len(bt), pos0 + 600))
    stmt_b = bt[st_a:st_b + 1]
    stmt_raw = TU.clean_text(raw[st_a:st_b + 1])

    # Case 1: direct hard assert wrapping the call itself: BUG_ON(arch_fn(...)) / WARN_ON(arch_fn(...))
    if HARD_ASSERT_RE.search(stmt_b):
        return "硬断言", {"line": line, "text": stmt_raw[:200], "var": iface + "()"}

    # Case 2: direct if (arch_fn(...))
    m_if = re.match(r"^\s*(?:else\s+)?if\s*\(", stmt_b)
    if m_if:
        p = stmt_b.index("(", m_if.start())
        q = TU.match_paren(stmt_b, p)
        if q > p:
            cond = stmt_b[p + 1:q]
            if re.search(rf"\b{re.escape(iface)}\s*\(", cond):
                return _classify_check_cond(cond, iface), {"line": line, "text": stmt_raw[:200], "var": iface + "()"}

    # Case 3: assigned to variable (return) or passed as outparam -> scan next <= 12 statements
    if direction == "下行+上行（出参）":
        var = _extract_outparam_var(stmt_b, iface, role)
    else:
        var = _extract_lhs_var(stmt_b, iface)
    if not var:
        return "无显式检查", None

    var_re = re.compile(rf"(?<![\w>.]){re.escape(var)}\b")
    lim = min(len(bt), st_b + 2500)
    i = st_b + 1
    depth = 0
    seen_stmts = 0
    best = ("无显式检查", None)
    while i < lim and seen_stmts < 12:
        while i < lim and bt[i] in " \t\n":
            i += 1
        if i >= lim:
            break
        if bt[i] == "}":
            if depth == 0:
                break
            depth -= 1
            i += 1
            continue
        if bt[i] == "{":
            depth += 1
            i += 1
            continue
        j = i
        while j < lim and bt[j] not in ";{}":
            if bt[j] == "(":
                k = TU.match_paren(bt, j)
                j = k if (k > 0 and k < lim) else j
            j += 1
        seg_b = bt[i:min(j + 1, lim)]
        seg_raw = TU.clean_text(raw[i:min(j + 1, lim)])
        ln = TU.line_no(ls, i)
        seen_stmts += 1

        if var_re.search(seg_b):
            if HARD_ASSERT_RE.search(seg_b):
                return "硬断言", {"line": ln, "text": seg_raw[:200], "var": var}
            mi = re.match(r"^\s*(?:else\s+)?if\s*\(", seg_b)
            if mi:
                p = seg_b.index("(", mi.start())
                q = TU.match_paren(seg_b, p)
                if q > p and var_re.search(seg_b[p + 1:q]):
                    cls = _classify_check_cond(seg_b[p + 1:q], var)
                    # Prefer 值域或对齐检查 over 错误返回检查 / 条件分支检查
                    prio = {"无显式检查": 0, "条件分支检查": 1, "错误返回检查": 2, "值域或对齐检查": 3, "硬断言": 4}
                    if prio[cls] > prio[best[0]]:
                        best = (cls, {"line": ln, "text": seg_raw[:200], "var": var})
            elif re.match(rf"^\s*{re.escape(var)}\s*=(?!=)", seg_b):
                break  # reassigned before check
        i = j + 1
    return best


def scan_upstream_supply(rec_dir, src_root, table_rows=None, *, builds=RP.DEFAULT_BUILDS):
    """0-LLM-call supply inventory of upstream (arch return / outparam -> common) explicit checks."""
    src_cache = TU.SourceCache(src_root)
    table_ifaces = set()
    table_funcs = set()
    for r in table_rows or []:
        table_funcs.add((r.get("file"), r.get("func")))
        for e in r.get("evidence") or []:
            if e.get("iface"):
                table_ifaces.add(e["iface"])

    # Deduplicate by common-layer site (file, func, line, iface, dir, role)
    raw_records = Counter()
    sites = {}
    for r in RP.load_boundary_records(rec_dir, builds=builds):
        bl = (r.get("bind") or {}).get("label") or ""
        if not bl.startswith("架构层") or r.get("kind") not in ("调用", "宏"):
            continue
        F = r.get("F") or {}
        if not F.get("file") or not r.get("iface") or not r.get("line"):
            continue
        for res in r.get("resources") or []:
            d = res.get("dir")
            if d not in ("上行", "下行+上行（出参）"):
                continue
            role = res.get("role") or ""
            raw_records[d] += 1
            key = (F["file"], F.get("name") or "", int(r["line"]), r["iface"], d, role)
            entry = sites.setdefault(key, {
                "file": F["file"], "func": F.get("name") or "", "line": int(r["line"]),
                "iface": r["iface"], "dir": d, "role": role,
                "builds": set(), "archs": set(), "res_type": res.get("type"),
                "is_utility": bool(UTILITY_IFACES.match(r["iface"])),
            })
            entry["builds"].add(r["build"])
            ad = RP.ARCHDIR.get(r["build"])
            if ad:
                entry["archs"].add(ad)

    all_cls = Counter()
    non_util_cls = Counter()
    outparam_cls = Counter()
    hard_assert_ifaces = Counter()
    range_align_ifaces = Counter()
    err_check_ifaces = Counter()
    hard_examples = []
    range_examples = []
    outparam_examples = []
    overlap_hard_ifaces = set()
    overlap_hard_funcs = 0

    for key, info in sorted(sites.items()):
        cls, detail = _inspect_caller_check(
            src_cache, info["file"], info["line"], info["iface"], info["dir"], info["role"],
        )
        all_cls[cls] += 1
        if info["dir"] == "下行+上行（出参）":
            outparam_cls[cls] += 1
            if cls in ("硬断言", "值域或对齐检查", "错误返回检查") and len(outparam_examples) < 15:
                outparam_examples.append({
                    "file": info["file"], "func": info["func"], "line": info["line"],
                    "iface": info["iface"], "role": info["role"], "cls": cls,
                    "builds": sorted(info["builds"]), "detail": detail,
                })
        if info["is_utility"]:
            continue
        non_util_cls[cls] += 1
        if cls == "硬断言":
            hard_assert_ifaces[info["iface"]] += 1
            if info["iface"] in table_ifaces:
                overlap_hard_ifaces.add(info["iface"])
            if (info["file"], info["func"]) in table_funcs:
                overlap_hard_funcs += 1
            if len(hard_examples) < 25:
                hard_examples.append({
                    "file": info["file"], "func": info["func"], "line": info["line"],
                    "iface": info["iface"], "dir": info["dir"], "builds": sorted(info["builds"]),
                    "in_main_table_iface": info["iface"] in table_ifaces,
                    "detail": detail,
                })
        elif cls == "值域或对齐检查":
            range_align_ifaces[info["iface"]] += 1
            if len(range_examples) < 25:
                range_examples.append({
                    "file": info["file"], "func": info["func"], "line": info["line"],
                    "iface": info["iface"], "dir": info["dir"], "builds": sorted(info["builds"]),
                    "in_main_table_iface": info["iface"] in table_ifaces,
                    "detail": detail,
                })
        elif cls == "错误返回检查":
            err_check_ifaces[info["iface"]] += 1

    non_util_sites = [v for v in sites.values() if not v["is_utility"]]
    return {
        "raw_records_by_dir": dict(raw_records),
        "unique_sites_total": len(sites),
        "unique_sites_non_utility": len(non_util_sites),
        "distinct_ifaces_total": len({v["iface"] for v in sites.values()}),
        "distinct_ifaces_non_utility": len({v["iface"] for v in non_util_sites}),
        "classification_all": dict(all_cls),
        "classification_non_utility": dict(non_util_cls),
        "classification_outparam": dict(outparam_cls),
        "hard_assert_distinct_ifaces": len(hard_assert_ifaces),
        "hard_assert_top_ifaces": hard_assert_ifaces.most_common(25),
        "range_align_distinct_ifaces": len(range_align_ifaces),
        "range_align_top_ifaces": range_align_ifaces.most_common(25),
        "err_check_top_ifaces": err_check_ifaces.most_common(20),
        "overlap_hard_ifaces_in_table": sorted(overlap_hard_ifaces),
        "overlap_hard_caller_funcs_in_table": overlap_hard_funcs,
        "hard_assert_examples": hard_examples,
        "range_align_examples": range_examples,
        "outparam_examples": outparam_examples,
    }
