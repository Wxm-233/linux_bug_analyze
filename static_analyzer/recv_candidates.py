"""Zero-LLM-call new candidate exploration from accepted Source 2 receiver premises.

Explores two signals outside the existing 301-row main table (strictly sidecar output):
- C1 (cross-arch premise asymmetry): an interface implemented across >=2 archs where
  only a strict subset of archs has an accepted premise on slot `s`, and common-layer
  callers pass an unguarded argument.
- C2 (receiver hard assertion unguarded): an accepted premise backed by a hard assert
  (`BUG_ON`, `WARN_ON`, `VM_BUG_ON`, `VM_WARN_ON`, etc.) with unguarded production
  common-layer callers not already covered by the main table.
"""
import re
from collections import Counter, defaultdict

from . import recv_premise as RP
from . import textutil as TU

TEST_FILE_RE = re.compile(
    r"(?:^|/)(?:debug_vm_pgtable\.c|.*kunit.*\.c|.*selftest.*\.c|test_[^/]*\.c|tests/)"
)
NON_GUARD_TOKENS = frozenset({
    "if", "else", "return", "NULL", "true", "false", "sizeof", "unlikely", "likely",
    "READ_ONCE", "WRITE_ONCE", "WARN_ON", "WARN_ON_ONCE", "BUG_ON", "VM_BUG_ON",
    "VM_WARN_ON", "VM_WARN_ON_ONCE", "addr", "address", "size", "len", "p", "v", "x",
    "mm", "vma", "page", "folio", "pte", "pmd", "pud", "pfn", "cpu", "nr", "flags",
})


def is_test_file(rel):
    return bool(TEST_FILE_RE.search(rel or ""))


def _premise_guard_tokens(cond, preds):
    """Extract distinctive predicate/macro tokens from a premise condition to test caller guards."""
    toks = set(preds or [])
    for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]{3,})\b", cond or ""):
        t = m.group(1)
        if t not in NON_GUARD_TOKENS and not t.isdigit():
            if t.isupper() or "_" in t:
                toks.add(t)
    return toks


def _caller_has_matching_guard(guards, cond, preds, state_pred):
    if not guards:
        return False
    gtext = " ".join(str(g) for g in guards)
    toks = _premise_guard_tokens(cond, preds)
    if any(re.search(rf"\b{re.escape(t)}\b", gtext) for t in toks):
        return True
    if state_pred == "对齐" and re.search(r"ALIGN|PAGE_MASK|PMD_MASK|SHMLBA|&\s*\([^)]*-\s*1\)", gtext):
        return True
    if state_pred == "非错误指针" and "IS_ERR" in gtext:
        return True
    if state_pred == "非空" and re.search(r"!\s*\w+|==\s*NULL|!=\s*NULL", gtext):
        return True
    return False


def _req_meta_map(reqs):
    """Map (origin, line) -> (form, exit, debug) preferring assertion entries."""
    out = {}
    for q in reqs or []:
        k = (q.get("origin"), q.get("line"))
        cur = out.get(k)
        val = (q.get("form"), q.get("exit"), bool(q.get("debug")))
        if cur is None or (cur[0] != "断言" and val[0] == "断言"):
            out[k] = val
    return out


def _arch_of_file(rel):
    parts = (rel or "").split("/")
    if len(parts) > 1 and parts[0] == "arch":
        return parts[1]
    return "generic"


def generate_candidates(
    premises_rows,
    reqs,
    rec_dir,
    arch_defs,
    table_rows,
    *,
    builds=RP.DEFAULT_BUILDS,
    filter_nommu=True,
    max_callers_per_cluster=15,
):
    """Generate C1 (cross-arch asymmetric) and C2 (hard-assert unguarded) sidecar candidates."""
    acc = [p for p in premises_rows if p.get("outcome") == "已核对前提"]
    rmeta = _req_meta_map(reqs)

    # Index existing main-table coverage
    table_func_keys = {(r.get("file"), r.get("func")) for r in (table_rows or [])}
    table_line_keys = {(r.get("file"), r.get("line")) for r in (table_rows or [])}

    # How many architectures define each interface name (from arch_defs)
    impl_archs_by_name = defaultdict(set)
    for (arch, name), files in (arch_defs or {}).items():
        if RP.filter_arch_files(files, filter_nommu=filter_nommu):
            impl_archs_by_name[name].add(arch)

    # Which archs have an accepted premise on (iface, slot)
    prem_archs_by_slot = defaultdict(set)
    by_recv_slot = defaultdict(list)
    for p in acc:
        form, ex, dbg = rmeta.get((p["origin"], p["line"]), ("?", "?", bool(p.get("debug"))))
        is_hard = (form == "断言" or ex == "断言")
        p_ext = dict(p, _form=form, _exit=ex, _debug_assert=dbg, _is_hard=is_hard)
        for rk in p.get("receivers") or []:
            if filter_nommu and RP.is_nommu_file(rk["file"]):
                continue
            arch = _arch_of_file(rk["file"])
            if arch != "generic":
                prem_archs_by_slot[(rk["name"], rk["slot"])].add(arch)
            by_recv_slot[(rk["file"], rk["name"], rk["slot"])].append((p_ext, rk))

    # Index boundary callers for every relevant (receiver_file, iface, slot)
    callers_by_recv = defaultdict(list)
    seen_caller = defaultdict(set)
    for r in RP.load_boundary_records(rec_dir, builds=builds):
        slots = RP.downstream_slots(r)
        if not slots:
            continue
        F = r.get("F") or {}
        ffile, fname = F.get("file") or "", F.get("name") or ""
        if not ffile or is_test_file(ffile):
            continue
        res_by_slot = {}
        for res in r.get("resources") or []:
            m = RP.ROLE_RE.fullmatch(res.get("role", ""))
            if m and res.get("dir") == "下行":
                res_by_slot[int(m.group(1)) - 1] = res
        revs = RP.receivers_of(r, arch_defs, filter_nommu=filter_nommu)
        rec_guards = r.get("guards") or []
        for s in slots:
            res = res_by_slot.get(s) or {}
            guards = list(res.get("guards") or []) + [g for g in rec_guards if g not in (res.get("guards") or [])]
            for rf, rn in revs:
                rk_key = (rf, rn, s)
                if rk_key not in by_recv_slot:
                    continue
                ckey = (ffile, fname, int(r["line"]), r["build"])
                if ckey in seen_caller[rk_key]:
                    continue
                seen_caller[rk_key].add(ckey)
                callers_by_recv[rk_key].append({
                    "build": r["build"], "file": ffile, "func": fname, "line": int(r["line"]),
                    "iface": r["iface"], "guards": guards[:6],
                    "in_table": ((ffile, fname) in table_func_keys or (ffile, int(r["line"])) in table_line_keys),
                })

    clusters = []
    skipped_already_guarded = 0
    skipped_all_in_table = 0

    for (rf, rn, s), plist in sorted(by_recv_slot.items()):
        callers = callers_by_recv.get((rf, rn, s), ())
        if not callers:
            continue
        impl_archs = sorted(impl_archs_by_name.get(rn, set()))
        prem_archs = sorted(prem_archs_by_slot.get((rn, s), set()))
        is_c1 = len(impl_archs) >= 2 and 1 <= len(prem_archs) < len(impl_archs)

        for p, _rk in plist:
            is_c2 = p["_is_hard"]
            if not (is_c1 or is_c2):
                continue
            unguarded = []
            unguarded_new = []
            for c in callers:
                if _caller_has_matching_guard(c["guards"], p["cond"], p.get("preds"), (p.get("state") or {}).get("predicate")):
                    skipped_already_guarded += 1
                    continue
                unguarded.append(c)
                if not c["in_table"]:
                    unguarded_new.append(c)
            if not unguarded_new:
                if unguarded:
                    skipped_all_in_table += 1
                continue
            tags = []
            if is_c1:
                tags.append("C1_跨架构不对称")
            if is_c2:
                tags.append("C2_非调试硬断言" if not p["_debug_assert"] else "C2_调试硬断言")
            r_arch = _arch_of_file(rf)
            clusters.append({
                "cluster_id": f"{p['uid']}:{rn}#{s}",
                "unique_cluster_key": f"{p['uid']}:{rf}:{rn}#{s}:{r_arch}",
                "uid": p["uid"],
                "tags": tags,
                "is_c1": is_c1,
                "is_c2": is_c2,
                "is_c2_non_debug": bool(is_c2 and not p["_debug_assert"]),
                "iface": rn,
                "slot": s,
                "receiver_file": rf,
                "receiver_arch": r_arch,
                "impl_archs": impl_archs,
                "premise_archs": prem_archs,
                "missing_premise_archs": sorted(set(impl_archs) - set(prem_archs)),
                "origin": p["origin"],
                "line": p["line"],
                "form": p["_form"],
                "exit": p["_exit"],
                "debug_assert": p["_debug_assert"],
                "state": p["state"],
                "cond": p["cond"],
                "model_reason": p.get("model_reason"),
                "n_unguarded_total": len(unguarded),
                "n_unguarded_new": len(unguarded_new),
                "n_unguarded_in_table": len(unguarded) - len(unguarded_new),
                "sample_callers": [
                    {k: c[k] for k in ("build", "file", "func", "line", "guards")}
                    for c in unguarded_new[:max_callers_per_cluster]
                ],
                "all_new_caller_funcs": sorted({(c["file"], c["func"]) for c in unguarded_new}),
            })

    # Prioritize C1∩C2_non_debug > C2_non_debug > C1∩C2_debug > C1_only > C2_debug
    def _rank_key(c):
        return (
            0 if (c["is_c1"] and c["is_c2_non_debug"]) else
            1 if c["is_c2_non_debug"] else
            2 if (c["is_c1"] and c["is_c2"]) else
            3 if c["is_c1"] else 4,
            -c["n_unguarded_new"],
            c["cluster_id"],
            c["unique_cluster_key"],
        )
    clusters.sort(key=_rank_key)

    tag_counts = Counter(t for c in clusters for t in c["tags"])
    cid_counts = Counter(c["cluster_id"] for c in clusters)
    return {
        "accepted_premises_input": len(acc),
        "clusters_total": len(clusters),
        "unique_cluster_keys": len({c["unique_cluster_key"] for c in clusters}),
        "cluster_id_collisions": sorted(k for k, v in cid_counts.items() if v > 1),
        "c1_clusters": sum(1 for c in clusters if c["is_c1"]),
        "c2_clusters": sum(1 for c in clusters if c["is_c2"]),
        "c2_non_debug_clusters": sum(1 for c in clusters if c["is_c2_non_debug"]),
        "c1_and_c2_clusters": sum(1 for c in clusters if c["is_c1"] and c["is_c2"]),
        "c1_and_c2_non_debug_clusters": sum(1 for c in clusters if c["is_c1"] and c["is_c2_non_debug"]),
        "tag_counts": dict(tag_counts),
        "distinct_new_caller_sites": sum(c["n_unguarded_new"] for c in clusters),
        "skipped_guarded_calls": skipped_already_guarded,
        "skipped_clusters_all_in_table": skipped_all_in_table,
        "clusters": clusters,
    }
