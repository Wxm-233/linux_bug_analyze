"""Build blinded review packets for Round 2 (sidecar_audit_20261204) and run G0 checks.

Strictly separates:
- out/blind_packets.json & out/blind_packets.md  (NO model_reason, NO C1/C2 tags, NO rank/group)
- out/manifest_secret.json                       (unblinding key — NOT read during review)
"""
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import recv_candidates as RC  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
LINUX_GIT = Path("/root/repos/linux")
DF_REV = "df2908090cda"
DF_REC_DIR = Path("/root/work/anyver/df2908090cda")
FUNCS_PATH = CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz"
REQS_PATH = CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz"
CONDPOL_OUT = CT / "condpol_20261204" / "out"

SEED = 20261204


def norm_cond_sig(cond):
    return re.sub(r"\s+", " ", (cond or "")).strip()


def semantic_family_key(c):
    return (c["iface"], norm_cond_sig(c["cond"]))


def subsystem_of(rel):
    parts = (rel or "").split("/")
    return parts[0] if parts else "other"


def read_snippet(rel, line, before=4, after=6):
    fp = LINUX_GIT / rel
    if not fp.exists():
        return [f"<missing file: {rel}>"]
    lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
    ln = int(line)
    lo = max(0, ln - 1 - before)
    hi = min(len(lines), ln + after)
    return [f"{i + 1}: {lines[i]}" for i in range(lo, hi)]


def read_func_def(funcs_by_name, iface, exclude_arch=None, max_lines=18):
    """Collect real source definitions of `iface` across other archs from funcs.json.gz."""
    defs = []
    seen = set()
    for f in funcs_by_name.get(iface, ()):
        rel = f.get("file") or ""
        if not rel.startswith("arch/"):
            continue
        arch = rel.split("/")[1]
        if arch not in ("arm", "arm64", "powerpc", "riscv", "x86"):
            continue
        if arch == exclude_arch or RP.is_nommu_file(rel):
            continue
        key = (arch, rel, f.get("line"))
        if key in seen:
            continue
        seen.add(key)
        fp = LINUX_GIT / rel
        if not fp.exists():
            continue
        lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        ln = int(f.get("line") or 1)
        lo = max(0, ln - 1)
        hi = min(len(lines), lo + max_lines)
        defs.append({
            "arch": arch,
            "file": rel,
            "line": ln,
            "snippet": [f"{i + 1}: {lines[i]}" for i in range(lo, hi)],
        })
    defs.sort(key=lambda x: (x["arch"], x["file"], x["line"]))
    # Cap at 1 representative per arch to keep blind packet crisp
    by_arch = {}
    for d in defs:
        by_arch.setdefault(d["arch"], d)
    return list(by_arch.values())


def collect_full_calls_and_filtered(prems, reqs, ctx, table_rows):
    """Re-scan df boundary records once to obtain:
    1. Full unguarded new callers for A091:arch_local_irq_restore#0 (not truncated to 15);
    2. All 52 calls filtered out by `_caller_has_matching_guard` for Group D audit.
    """
    acc = [p for p in prems if p.get("outcome") == "已核对前提"]
    rmeta = RC._req_meta_map(reqs)
    table_func_keys = {(r.get("file"), r.get("func")) for r in table_rows}
    table_line_keys = {(r.get("file"), r.get("line")) for r in table_rows}

    impl_archs_by_name = defaultdict(set)
    for (arch, name), files in ctx.arch_defs.items():
        if RP.filter_arch_files(files, filter_nommu=True):
            impl_archs_by_name[name].add(arch)

    prem_archs_by_slot = defaultdict(set)
    by_recv_slot = defaultdict(list)
    for p in acc:
        form, ex, dbg = rmeta.get((p["origin"], p["line"]), ("?", "?", bool(p.get("debug"))))
        is_hard = (form == "断言" or ex == "断言")
        p_ext = dict(p, _form=form, _exit=ex, _debug_assert=dbg, _is_hard=is_hard)
        for rk in p.get("receivers") or []:
            if RP.is_nommu_file(rk["file"]):
                continue
            arch = RC._arch_of_file(rk["file"])
            if arch != "generic":
                prem_archs_by_slot[(rk["name"], rk["slot"])].add(arch)
            by_recv_slot[(rk["file"], rk["name"], rk["slot"])].append((p_ext, rk))

    callers_by_recv = defaultdict(list)
    seen_caller = defaultdict(set)
    for r in RP.load_boundary_records(DF_REC_DIR, builds=RP.DEFAULT_BUILDS):
        slots = RP.downstream_slots(r)
        if not slots:
            continue
        F = r.get("F") or {}
        ffile, fname = F.get("file") or "", F.get("name") or ""
        if not ffile or RC.is_test_file(ffile):
            continue
        res_by_slot = {}
        for res in r.get("resources") or []:
            m = RP.ROLE_RE.fullmatch(res.get("role", ""))
            if m and res.get("dir") == "下行":
                res_by_slot[int(m.group(1)) - 1] = res
        revs = RP.receivers_of(r, ctx.arch_defs, filter_nommu=True)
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

    a091_full_new = []
    filtered_calls = []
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
            for c in callers:
                if RC._caller_has_matching_guard(c["guards"], p["cond"], p.get("preds"), (p.get("state") or {}).get("predicate")):
                    filtered_calls.append({
                        "uid": p["uid"],
                        "iface": rn,
                        "slot": s,
                        "receiver_file": rf,
                        "origin": p["origin"],
                        "origin_line": p["line"],
                        "raw_cond": p.get("raw_cond") or norm_cond_sig(p["cond"]),
                        "required_cond": p.get("required_cond"),
                        "trigger_action": p.get("trigger_action"),
                        "caller": c,
                    })
                    continue
                if p["uid"] == "A091" and rn == "arch_local_irq_restore" and s == 0 and not c["in_table"]:
                    a091_full_new.append(c)

    return a091_full_new, filtered_calls


def main():
    rng = random.Random(SEED)
    nc = TU.jload(CONDPOL_OUT / "new_candidates.json")
    rp_data = TU.jload(CONDPOL_OUT / "receiver_premises.json")
    tbl = TU.jload(CONDPOL_OUT / "table.json")
    funcs = TU.jload(FUNCS_PATH)
    reqs = TU.jload(REQS_PATH)
    ctx = RP.VersionContext(DF_REV, LINUX_GIT, funcs)

    prems = rp_data["premises"]
    prem_by_uid = {p["uid"]: p for p in prems}
    funcs_by_name = defaultdict(list)
    for f in funcs:
        funcs_by_name[f["name"]].append(f)

    clusters = nc["clusters"]

    # Partition clusters
    core_all = [c for c in clusters if c["is_c1"] and c["is_c2_non_debug"]]
    core_large = [c for c in core_all if c["cluster_id"] == "A091:arch_local_irq_restore#0"]
    core_low = [c for c in core_all if c["cluster_id"] != "A091:arch_local_irq_restore#0"]
    assert len(core_large) == 1 and len(core_low) == 28, (len(core_large), len(core_low))

    # Group low-fanout core clusters into distinct semantic families
    def group_families(clist):
        by_fk = defaultdict(list)
        for c in clist:
            by_fk[semantic_family_key(c)].append(c)
        fams = []
        for fk in sorted(by_fk):
            fams.append({"family_key": fk, "clusters": by_fk[fk]})
        return fams

    core_low_fams = group_families(core_low)
    core_low_ifaces = {c["iface"] for c in core_low}

    # Pre-match 12 core families for equal-budget comparison against 12 single-signal families
    core_indices = list(range(len(core_low_fams)))
    rng.shuffle(core_indices)
    matched_12_keys = {core_low_fams[i]["family_key"] for i in core_indices[:12]}

    # Group C1_only and C2_non_debug_only (excluding interfaces already in core_low for clean independence)
    c1_only_all = [c for c in clusters if c["is_c1"] and not c["is_c2"] and c["iface"] not in core_low_ifaces]
    c2_nd_only_all = [c for c in clusters if (not c["is_c1"]) and c["is_c2_non_debug"] and c["iface"] not in core_low_ifaces]
    c1_fams = group_families(c1_only_all)
    c2_fams = group_families(c2_nd_only_all)

    def pick_distinct_iface_fams(fams, k, used_ifaces):
        pool = list(fams)
        rng.shuffle(pool)
        picked = []
        for fam in pool:
            iface = fam["family_key"][0]
            if iface in used_ifaces:
                continue
            used_ifaces.add(iface)
            picked.append(fam)
            if len(picked) >= k:
                break
        return picked

    used_ctrl_ifaces = set(core_low_ifaces)
    c1_picked = pick_distinct_iface_fams(c1_fams, 6, used_ctrl_ifaces)
    c2_picked = pick_distinct_iface_fams(c2_fams, 6, used_ctrl_ifaces)
    assert len(c1_picked) == 6 and len(c2_picked) == 6, (len(c1_picked), len(c2_picked))

    # Build combined family pool (A + C), shuffle for blinding
    combined = []
    for fam in core_low_fams:
        combined.append(("A_core_low", fam["family_key"] in matched_12_keys, fam))
    for fam in c1_picked:
        combined.append(("C1_only_ctrl", False, fam))
    for fam in c2_picked:
        combined.append(("C2_nd_only_ctrl", False, fam))
    rng.shuffle(combined)

    blind_families = []
    secret_families = {}
    for idx, (grp, is_m12, fam) in enumerate(combined, 1):
        fid = f"F{idx:02d}"
        cs = fam["clusters"]
        iface = fam["family_key"][0]
        # Distinct source sites across all clusters in this family
        site_map = {}
        for c in cs:
            for sc in c["sample_callers"]:
                skey = (sc["file"], sc["line"], sc["func"])
                ent = site_map.setdefault(skey, {
                    "file": sc["file"], "line": sc["line"], "func": sc["func"],
                    "subsystem": subsystem_of(sc["file"]),
                    "builds": [], "guards": sc.get("guards") or [],
                })
                if sc["build"] not in ent["builds"]:
                    ent["builds"].append(sc["build"])

        # Collect premise anchor excerpts (dedup by origin+line)
        anchors_info = []
        seen_a = set()
        arch_set = set()
        for c in cs:
            ak = (c["origin"], c["line"])
            arch_set.add(c["receiver_arch"])
            if ak in seen_a:
                continue
            seen_a.add(ak)
            p = prem_by_uid[c["uid"]]
            rel = c["origin"].split(":")[0]
            anchors_info.append({
                "origin": c["origin"],
                "line": c["line"],
                "receiver_arch": c["receiver_arch"],
                "receiver_file": c["receiver_file"],
                "slot": c["slot"],
                "raw_cond": p.get("raw_cond") or norm_cond_sig(c["cond"]),
                "trigger_action": p.get("trigger_action") or f"{c['form']}/{c['exit']}",
                "required_cond": p.get("required_cond"),
                "polarity_status": p.get("polarity_status"),
                "snippet": read_snippet(rel, c["line"], before=5, after=6),
            })

        # Other arch definitions of `iface`
        other_arch_defs = read_func_def(
            funcs_by_name, iface, exclude_arch=(next(iter(arch_set)) if len(arch_set) == 1 else None)
        )

        # Caller site snippets (cap at 5 sites per family for readability; all 45 sites for core_low kept!)
        sites_list = sorted(site_map.values(), key=lambda x: (x["file"], x["line"]))
        site_entries = []
        cap = len(sites_list) if grp == "A_core_low" else min(5, len(sites_list))
        for st in sites_list[:cap]:
            site_entries.append({
                "file": st["file"],
                "line": st["line"],
                "func": st["func"],
                "subsystem": st["subsystem"],
                "builds": sorted(st["builds"]),
                "guards_recorded": st["guards"],
                "snippet": read_snippet(st["file"], st["line"], before=6, after=4),
            })

        blind_families.append({
            "id": fid,
            "iface": iface,
            "slots": sorted({c["slot"] for c in cs}),
            "premise_anchors": anchors_info,
            "other_arch_impls": other_arch_defs,
            "caller_sites_total": len(sites_list),
            "caller_sites": site_entries,
        })
        secret_families[fid] = {
            "group": grp,
            "in_matched_12_core": is_m12,
            "family_key": list(fam["family_key"]),
            "unique_cluster_keys": [c["unique_cluster_key"] for c in cs],
            "cluster_ids": [c["cluster_id"] for c in cs],
            "tags_union": sorted({t for c in cs for t in c["tags"]}),
            "impl_archs": cs[0]["impl_archs"],
            "premise_archs": sorted({a for c in cs for a in c["premise_archs"]}),
            "missing_premise_archs": sorted({a for c in cs for a in c["missing_premise_archs"]}),
        }

    # Group B: full callers for A091 + Group D: filtered calls
    a091_full_new, filtered_calls = collect_full_calls_and_filtered(prems, reqs, ctx, tbl["rows"])

    # Deduplicate A091 by (file, line) and stratify by subsystem -> pick 6
    a091_by_sub = defaultdict(list)
    seen_a091_loc = set()
    for c in a091_full_new:
        loc = (c["file"], c["line"])
        if loc in seen_a091_loc:
            continue
        seen_a091_loc.add(loc)
        a091_by_sub[subsystem_of(c["file"])].append(c)

    sub_names = sorted(a091_by_sub.keys())
    rng.shuffle(sub_names)
    b_picked = []
    # Round-robin across subsystems to ensure stratified coverage
    idx_per_sub = {s: 0 for s in sub_names}
    for s in sub_names:
        rng.shuffle(a091_by_sub[s])
    while len(b_picked) < 6:
        progressed = False
        for s in sub_names:
            if len(b_picked) >= 6:
                break
            if idx_per_sub[s] < len(a091_by_sub[s]):
                b_picked.append((s, a091_by_sub[s][idx_per_sub[s]]))
                idx_per_sub[s] += 1
                progressed = True
        if not progressed:
            break

    a091_p = prem_by_uid["A091"]
    a091_anchor_snip = read_snippet(a091_p["origin"].split(":")[0], a091_p["line"], before=5, after=6)
    a091_other_defs = read_func_def(funcs_by_name, "arch_local_irq_restore", exclude_arch="powerpc")
    blind_large = []
    for i, (sub, c) in enumerate(b_picked, 1):
        blind_large.append({
            "id": f"L{i:02d}",
            "iface": "arch_local_irq_restore",
            "slot": 0,
            "subsystem": sub,
            "file": c["file"],
            "line": c["line"],
            "func": c["func"],
            "build": c["build"],
            "guards_recorded": c.get("guards") or [],
            "snippet": read_snippet(c["file"], c["line"], before=6, after=4),
        })

    # Group D: pick 6 distinct (file, line) from filtered_calls
    filt_locs = {}
    for fc in filtered_calls:
        loc = (fc["caller"]["file"], fc["caller"]["line"], fc["iface"])
        filt_locs.setdefault(loc, fc)
    filt_list = list(filt_locs.values())
    rng.shuffle(filt_list)
    d_picked = filt_list[:6]
    blind_filtered = []
    for i, fc in enumerate(d_picked, 1):
        c = fc["caller"]
        blind_filtered.append({
            "id": f"G{i:02d}",
            "iface": fc["iface"],
            "slot": fc["slot"],
            "origin": fc["origin"],
            "origin_line": fc["origin_line"],
            "raw_cond": fc["raw_cond"],
            "required_cond": fc["required_cond"],
            "trigger_action": fc["trigger_action"],
            "caller_file": c["file"],
            "caller_line": c["line"],
            "caller_func": c["func"],
            "build": c["build"],
            "guards_recorded": c.get("guards") or [],
            "caller_snippet": read_snippet(c["file"], c["line"], before=8, after=4),
            "premise_snippet": read_snippet(fc["origin"].split(":")[0], fc["origin_line"], before=3, after=4),
        })

    blind_doc = {
        "rev": DF_REV,
        "seed": SEED,
        "families_total": len(blind_families),
        "families": blind_families,
        "large_cluster_context": {
            "iface": "arch_local_irq_restore",
            "origin": a091_p["origin"],
            "line": a091_p["line"],
            "raw_cond": a091_p.get("raw_cond"),
            "required_cond": a091_p.get("required_cond"),
            "trigger_action": a091_p.get("trigger_action"),
            "polarity_status": a091_p.get("polarity_status"),
            "snippet": a091_anchor_snip,
            "other_arch_impls": a091_other_defs,
        },
        "large_cluster_samples": blind_large,
        "filtered_guard_samples": blind_filtered,
    }
    TU.jdump(blind_doc, OUT / "blind_packets.json")

    secret_doc = {
        "seed": SEED,
        "core_low_clusters_count": len(core_low),
        "core_low_families_count": len(core_low_fams),
        "matched_12_core_ids": sorted(fid for fid, v in secret_families.items() if v["in_matched_12_core"]),
        "c1_only_ctrl_ids": sorted(fid for fid, v in secret_families.items() if v["group"] == "C1_only_ctrl"),
        "c2_nd_only_ctrl_ids": sorted(fid for fid, v in secret_families.items() if v["group"] == "C2_nd_only_ctrl"),
        "a091_full_new_records": len(a091_full_new),
        "a091_distinct_locations": len(seen_a091_loc),
        "a091_subsystems": {k: len(v) for k, v in sorted(a091_by_sub.items())},
        "filtered_calls_total": len(filtered_calls),
        "filtered_distinct_locations": len(filt_locs),
        "families": secret_families,
    }
    TU.jdump(secret_doc, OUT / "manifest_secret.json")

    # G0 blind-leak verification
    btext = (OUT / "blind_packets.json").read_text(encoding="utf-8")
    leak_hits = [k for k in ("model_reason", "C1_跨架构", "C2_非调试", "C1_only", "C2_nd_only", "matched_12") if k in btext]
    core_low_sites = {
        (sc["file"], sc["line"])
        for c in core_low for sc in c["sample_callers"]
    }
    g0 = {
        "core_low_clusters": len(core_low),
        "core_low_distinct_sites": len(core_low_sites),
        "core_low_families": len(core_low_fams),
        "matched_12_core": len(secret_doc["matched_12_core_ids"]),
        "c1_only_ctrl": len(secret_doc["c1_only_ctrl_ids"]),
        "c2_nd_only_ctrl": len(secret_doc["c2_nd_only_ctrl_ids"]),
        "blind_families_total": len(blind_families),
        "a091_full_new_records": len(a091_full_new),
        "a091_distinct_locations": len(seen_a091_loc),
        "large_cluster_samples": len(blind_large),
        "filtered_calls_total": len(filtered_calls),
        "filtered_guard_samples": len(blind_filtered),
        "blind_packet_leaks": leak_hits,
        "pass": (
            len(core_low) == 28
            and len(core_low_sites) == 45
            and len(secret_doc["matched_12_core_ids"]) == 12
            and len(secret_doc["c1_only_ctrl_ids"]) == 6
            and len(secret_doc["c2_nd_only_ctrl_ids"]) == 6
            and len(blind_large) == 6
            and len(blind_filtered) == 6
            and not leak_hits
        ),
    }
    p_res = HERE / "result.json"
    d_res = TU.jload(p_res) if p_res.exists() else {}
    d_res["G0"] = g0
    TU.jdump(d_res, p_res)
    print(json.dumps(g0, ensure_ascii=False, indent=2))
    assert g0["pass"], g0


if __name__ == "__main__":
    main()
