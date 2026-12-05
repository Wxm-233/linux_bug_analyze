"""condpol_20261204: Round 1 of Plan 18 — Fix receiver condition polarity, equal-budget baseline & CLI replay.

    python3 run_condpol.py g0     18 polarity fixtures + 91 legacy fixtures + legacy replay 0-diff
    python3 run_condpol.py g1     Build polarity_v2 outputs + 12 mounted & 20 stratified anchors audit
    python3 run_condpol.py g2     Equal-budget eval, diff vs preassign, and 5-artifact CLI offline replay
    python3 run_condpol.py g3     Frozen refs, zero-leak, zero-call, clean linux tree checks
    python3 run_condpol.py all    Run G0 -> G1 -> G2 -> G3 sequentially
"""
import hashlib
import importlib.util
import json
import random
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import pipeline as PL  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

OUT = HERE / "out"
DF_REV = "df2908090cda"
LINUX_GIT = Path("/root/repos/linux")
DF_REC_DIR = Path("/root/work/anyver/df2908090cda")
FUNCS_PATH = CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz"
REQS_PATH = CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz"
BASE_TABLE = CT / "pathall_20261202" / "out" / "table.json"
BASE_CARDS = CT / "pathall_20261202" / "out" / "cards"
PREASSIGN_OUT = CT / "preassign_20261204" / "out"

CACHE_DIR = PREASSIGN_OUT / "cache"
EXTRA_CACHES = (
    CT / "recvmain_20261203" / "out" / "cache",
    CT / "recvrole5_20261203" / "out" / "cache",
    CT / "recvrole4_20261203" / "out" / "cache",
    CT / "recvrole3_20261203" / "out" / "cache",
    CT / "recvrole2_20261203" / "out" / "cache",
)

DF_KNOWN_BUGS = {
    23: "ORD_shmem_K5",
    59: "P1_smaps_pmd_dirty",
    94: "P1_insert_page_pte_pfn",
    140: "XV_insert_page_mkwrite_S4",
    152: "XV_folio_referenced_mkold",
    164: "XV_lru_gen_mkold",
    165: "EC_arm_lpae_pmd_mkinvalid_present_B-2026-11-22-2",
    166: "EC_arm_lpae_pmd_mkinvalid_leaf_B-2026-11-22-2",
    225: "WS_BERT_B-2026-11-28-3",
    226: "WS_EINJ1_B-2026-11-28-3",
    227: "WS_EINJ2_B-2026-11-28-3",
    232: "WS_ERST1_B-2026-11-28-3",
    233: "WS_ERST2_B-2026-11-28-3",
    271: "WS_AMD_MMCFG_B-2026-11-20-2",
    279: "WS_xhci_dbc_B-2026-11-28-3",
    299: "WS_acpi_os_ioremap_B-2026-11-28-3",
    300: "WS_kexec_crash_B-2026-11-28-2",
}

BUG_REGISTRY = {
    23:  {"label": "ORD_shmem_K5", "family_id": "B-2026-11-16-3", "evidence_level": "QEMU确认(已合入mm/core)"},
    59:  {"label": "P1_smaps_pmd_dirty", "family_id": "B-2026-11-15-1", "evidence_level": "QEMU确认"},
    94:  {"label": "P1_insert_page_pte_pfn", "family_id": "B-2026-11-16-1", "evidence_level": "QEMU确认(已合入mm/core)"},
    140: {"label": "XV_insert_page_mkwrite_S4", "family_id": "B-2026-11-16-1", "evidence_level": "QEMU确认(已合入mm/core)"},
    152: {"label": "XV_folio_referenced_mkold", "family_id": "B-2026-11-15-2", "evidence_level": "QEMU确认(上游已修)"},
    164: {"label": "XV_lru_gen_mkold", "family_id": "B-2026-11-16-2", "evidence_level": "QEMU确认(上游已修)"},
    165: {"label": "EC_arm_lpae_pmd_mkinvalid_present_B-2026-11-22-2", "family_id": "B-2026-11-22-2", "evidence_level": "QEMU确认约定违反(低危)"},
    166: {"label": "EC_arm_lpae_pmd_mkinvalid_leaf_B-2026-11-22-2", "family_id": "B-2026-11-22-2", "evidence_level": "QEMU确认约定违反(低危)"},
    225: {"label": "WS_BERT_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    226: {"label": "WS_EINJ1_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    227: {"label": "WS_EINJ2_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    232: {"label": "WS_ERST1_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    233: {"label": "WS_ERST2_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    271: {"label": "WS_AMD_MMCFG_B-2026-11-20-2", "family_id": "B-2026-11-20-2", "evidence_level": "仅静态证据"},
    279: {"label": "WS_xhci_dbc_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    299: {"label": "WS_acpi_os_ioremap_B-2026-11-28-3", "family_id": "B-2026-11-28-3", "evidence_level": "仅静态证据(一组)"},
    300: {"label": "WS_kexec_crash_B-2026-11-28-2", "family_id": "B-2026-11-28-2", "evidence_level": "QEMU确认(已合入kexec-7.5)"},
}


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _src_snippet(origin, line, radius=2):
    rel = origin.split(":")[0]
    fp = LINUX_GIT / rel
    if not fp.exists():
        return []
    lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
    ln = int(line)
    return [f"{i + 1}: {lines[i]}" for i in range(max(0, ln - 1 - radius), min(len(lines), ln + radius))]


# ------------------------------------------------------------------ G0
def _run_polarity_fixtures():
    cases = [
        # (name, fn, expected)
        ("neg_bang_call", lambda: RP.negate_c_expr("!phys_addr_valid(phys_addr)"), "phys_addr_valid(phys_addr)"),
        ("neg_bang_deref", lambda: RP.negate_c_expr("!pmd_present(*pmdp)"), "pmd_present(*pmdp)"),
        ("neg_or_demorgan", lambda: RP.negate_c_expr("!size || last_addr < phys_addr"), "size && last_addr >= phys_addr"),
        ("neg_and_keep_group", lambda: RP.negate_c_expr("pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft()"), "!(pmd_table(READ_ONCE(*pmdp)) && !system_supports_haft())"),
        ("neg_eq", lambda: RP.negate_c_expr("nr == 1"), "nr != 1"),
        ("neg_neq", lambda: RP.negate_c_expr("rdr->magic != RESTORE_MAGIC"), "rdr->magic == RESTORE_MAGIC"),
        ("neg_lt", lambda: RP.negate_c_expr("max_size < sizeof(*hdr)"), "max_size >= sizeof(*hdr)"),
        ("neg_gt", lambda: RP.negate_c_expr("end - start > PAGES_PER_SECTION * sizeof(struct page)"), "end - start <= PAGES_PER_SECTION * sizeof(struct page)"),
        ("neg_bitmask", lambda: RP.negate_c_expr("address & ~HPAGE_PMD_MASK"), "(address & ~HPAGE_PMD_MASK) == 0"),
        ("neg_bitmask_hex", lambda: RP.negate_c_expr("(uintptr_t)tp & 0x3"), "((uintptr_t)tp & 0x3) == 0"),
        ("neg_plain_call", lambda: RP.negate_c_expr("mtrr_check(base, size)"), "!mtrr_check(base, size)"),
        ("neg_arrow_not_cmp", lambda: RP.negate_c_expr("!dev->bus"), "dev->bus"),
        ("neg_shift_not_cmp", lambda: RP.negate_c_expr("(addr >> PAGE_SHIFT) & ~MASK"), "((addr >> PAGE_SHIFT) & ~MASK) == 0"),
        ("neg_ternary_safe", lambda: RP.negate_c_expr("a ? b : c"), "!(a ? b : c)"),
        ("pol_exit_return", lambda: RP.resolve_condition_polarity({"cond": "!phys_addr_valid(phys_addr)", "form": "条件退出", "exit": "报错退出", "param": "phys_addr", "slot": 0})["polarity_status"], "已定向"),
        ("pol_bug_on", lambda: RP.resolve_condition_polarity({"cond": "addr & ~HPAGE_PMD_MASK", "form": "断言", "exit": "VM_BUG_ON", "param": "addr", "slot": 1})["polarity_status"], "已定向"),
        ("pol_warn_only", lambda: RP.resolve_condition_polarity({"cond": "!pmd_present(*pmdp)", "form": "断言", "exit": "VM_WARN_ON_ONCE", "param": "pmdp", "slot": 2})["polarity_status"], "告警期望（可能继续）"),
        ("pol_unknown_fallback", lambda: RP.resolve_condition_polarity({"cond": "x > 0", "form": "其他", "exit": "未知", "param": "x", "slot": 0})["polarity_status"], "未知"),
    ]
    failed = []
    for name, fn, exp in cases:
        got = fn()
        if got != exp:
            failed.append({"name": name, "expected": exp, "got": got})
    return len(cases), failed


def g0():
    n_new, failed = _run_polarity_fixtures()
    assert not failed, f"polarity fixtures failed: {failed}"

    # Read-only regression of Stage 1-4 pure fixtures (91 checks)
    spec4 = importlib.util.spec_from_file_location("_ro_v4", str(CT / "sacore4_20261204" / "verify.py"))
    mod4 = importlib.util.module_from_spec(spec4)
    spec4.loader.exec_module(mod4)
    mod4.save = lambda _k, _v: None
    mod4.g0()

    # Verify polarity_mode="legacy" reproduces preassign_20261204 with 0 diffs
    leg_dir = OUT / "_legacy_check"
    if leg_dir.exists():
        shutil.rmtree(leg_dir)
    PL.run_pipeline(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=DF_REC_DIR,
        base_table_path=BASE_TABLE,
        base_cards_dir=BASE_CARDS,
        out_dir=leg_dir,
        ws_profile="none",
        run_postproc=False,
        recv_mode="cached",
        state_mode="v2",
        polarity_mode="legacy",
        include_pre_assign=True,
        ws_seed=True,
        filter_nommu=True,
        cache_dir=CACHE_DIR,
        extra_cache_dirs=EXTRA_CACHES,
        funcs_path=FUNCS_PATH,
        reqs_path=REQS_PATH,
        emit_sidecar_candidates=False,
        known_bugs=DF_KNOWN_BUGS,
    )
    old_tbl = TU.jload(PREASSIGN_OUT / "table.json")
    new_tbl = TU.jload(leg_dir / "table.json")
    old_rp = TU.jload(PREASSIGN_OUT / "receiver_premises.json")
    new_rp = TU.jload(leg_dir / "receiver_premises.json")
    rows_equal = (old_tbl["rows"] == new_tbl["rows"])
    rp_equal = (old_rp["premises"] == new_rp["premises"])
    old_cards = {p.name: TU.jload(p) for p in sorted((PREASSIGN_OUT / "cards").glob("*.json"))}
    new_cards = {p.name: TU.jload(p) for p in sorted((leg_dir / "cards").glob("*.json"))}
    cards_equal = (old_cards == new_cards)
    shutil.rmtree(leg_dir)

    res = {
        "new_polarity_fixtures": n_new,
        "new_polarity_failed": failed,
        "legacy_91_fixtures_ok": True,
        "legacy_mode_reproduces_preassign_rows": rows_equal,
        "legacy_mode_reproduces_preassign_premises": rp_equal,
        "legacy_mode_reproduces_preassign_cards": cards_equal,
        "pass": (not failed and rows_equal and rp_equal and cards_equal),
    }
    save("G0", res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    assert res["pass"], res
    return res


# ------------------------------------------------------------------ G1
def g1():
    tbl, manifest = PL.run_pipeline(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=DF_REC_DIR,
        base_table_path=BASE_TABLE,
        base_cards_dir=BASE_CARDS,
        out_dir=OUT,
        ws_profile="none",
        run_postproc=False,
        recv_mode="cached",
        state_mode="v2",
        polarity_mode="v2",
        include_pre_assign=True,
        ws_seed=True,
        filter_nommu=True,
        cache_dir=CACHE_DIR,
        extra_cache_dirs=EXTRA_CACHES,
        funcs_path=FUNCS_PATH,
        reqs_path=REQS_PATH,
        emit_sidecar_candidates=True,
        known_bugs=DF_KNOWN_BUGS,
    )
    assert manifest["recv_summary"]["live_calls"] == 0, manifest["recv_summary"]
    assert manifest["recv_summary"]["cache_misses"] == 0, manifest["recv_summary"]

    rp_data = TU.jload(OUT / "receiver_premises.json")
    accepted = [p for p in rp_data["premises"] if p.get("outcome") == "已核对前提"]
    pol_counts = dict(Counter(p.get("polarity_status") for p in accepted))

    # Trace all 163 mounted properties -> 12 unique anchors
    mounted_props = []
    mounted_anchor_rows = {}
    for r in tbl["rows"]:
        for p in r.get("properties") or []:
            if any(s.get("kind") == "接收方用法" for s in (p.get("sources") or [])):
                mounted_props.append((r["no"], r["engine"], p))
                mounted_anchor_rows.setdefault(p["anchor"], []).append(r["no"])

    acc_by_anchor = {f"{p['origin']}#{p['line']}": p for p in accepted}
    mounted_audit = []
    for ak in sorted(mounted_anchor_rows):
        p = acc_by_anchor[ak]
        mounted_audit.append({
            "uid": p["uid"],
            "anchor": ak,
            "mounted_count": len(mounted_anchor_rows[ak]),
            "sample_rows": mounted_anchor_rows[ak][:8],
            "form": p.get("form"),
            "exit": p.get("exit"),
            "raw_cond": p.get("raw_cond"),
            "trigger_action": p.get("trigger_action"),
            "resource_ref": p.get("resource_ref"),
            "required_cond": p.get("required_cond"),
            "polarity_status": p.get("polarity_status"),
            "state": p.get("state"),
            "model_reason": p.get("model_reason"),
            "src_snippet": _src_snippet(p["origin"], p["line"]),
        })

    # Key spot checks: rows 225, 165, 153
    rows_by_no = {r["no"]: r for r in tbl["rows"]}
    spot_rows = {}
    for no in (225, 165, 153):
        rps = [
            {
                "id": p["id"],
                "text": p["text"],
                "raw_cond": p.get("raw_cond"),
                "required_cond": p.get("required_cond"),
                "trigger_action": p.get("trigger_action"),
                "polarity_status": p.get("polarity_status"),
            }
            for p in rows_by_no[no].get("properties") or []
            if any(s.get("kind") == "接收方用法" for s in (p.get("sources") or []))
        ]
        spot_rows[str(no)] = rps

    # Stratified sample of 20 distinct-origin anchors from remaining 188 accepted premises (seed=20261204)
    mounted_origins = {acc_by_anchor[ak]["origin"] for ak in mounted_anchor_rows}
    rem = [p for p in accepted if f"{p['origin']}#{p['line']}" not in mounted_anchor_rows]
    # Pick one representative per distinct origin within each stratum
    rng = random.Random(20261204)
    s_comp, s_warn, s_exit = [], [], []
    for p in rem:
        rc = p.get("raw_cond") or ""
        if "||" in rc or "&&" in rc:
            s_comp.append(p)
        elif p.get("polarity_status") == "告警期望（可能继续）":
            s_warn.append(p)
        else:
            s_exit.append(p)

    chosen = []
    used_origins = set(mounted_origins)

    def _pick(pool, k, stratum_name):
        pool_copy = list(pool)
        rng.shuffle(pool_copy)
        got = 0
        for p in pool_copy:
            if p["origin"] in used_origins:
                continue
            used_origins.add(p["origin"])
            chosen.append((stratum_name, p))
            got += 1
            if got >= k:
                break

    _pick(s_comp, 7, "复合条件")
    _pick(s_warn, 7, "仅告警")
    _pick(s_exit, 6, "提前退出/硬断言")

    stratified_audit = []
    for st_name, p in chosen:
        stratified_audit.append({
            "stratum": st_name,
            "uid": p["uid"],
            "anchor": f"{p['origin']}#{p['line']}",
            "form": p.get("form"),
            "exit": p.get("exit"),
            "raw_cond": p.get("raw_cond"),
            "trigger_action": p.get("trigger_action"),
            "resource_ref": p.get("resource_ref"),
            "required_cond": p.get("required_cond"),
            "polarity_status": p.get("polarity_status"),
            "model_reason": p.get("model_reason"),
            "src_snippet": _src_snippet(p["origin"], p["line"]),
        })

    audit_doc = {
        "accepted_total": len(accepted),
        "polarity_status_counts": pol_counts,
        "mounted_properties_total": len(mounted_props),
        "mounted_unique_anchors": len(mounted_audit),
        "mounted_directed_count": sum(1 for x in mounted_audit if x["polarity_status"] in ("已定向", "告警期望（可能继续）")),
        "spot_rows": spot_rows,
        "mounted_12_anchors": mounted_audit,
        "stratified_seed": 20261204,
        "stratified_20_anchors": stratified_audit,
    }
    TU.jdump(audit_doc, OUT / "polarity_audit.json")

    unknown_n = pol_counts.get("未知", 0)
    r225_ok = any(x["required_cond"] == "phys_addr_valid(phys_addr)" and x["polarity_status"] == "已定向" for x in spot_rows["225"]) and any(x["required_cond"] == "size && last_addr >= phys_addr" for x in spot_rows["225"])
    r165_ok = any(x["required_cond"] == "pmd_present(*pmdp)" and x["polarity_status"] == "告警期望（可能继续）" for x in spot_rows["165"])
    r153_ok = any(x["required_cond"] == "(address & ~HPAGE_PMD_MASK) == 0" and x["polarity_status"] == "已定向" for x in spot_rows["153"])

    res = {
        "live_calls": manifest["recv_summary"]["live_calls"],
        "cache_misses": manifest["recv_summary"]["cache_misses"],
        "accepted_total": len(accepted),
        "polarity_status_counts": pol_counts,
        "unknown_le_20": unknown_n <= 20,
        "mounted_properties_total": len(mounted_props),
        "mounted_unique_anchors": len(mounted_audit),
        "mounted_directed_count": audit_doc["mounted_directed_count"],
        "stratified_20_distinct_origins": len({x["anchor"].split("#")[0] for x in stratified_audit}),
        "row_225_fixed": r225_ok,
        "row_165_fixed": r165_ok,
        "row_153_fixed": r153_ok,
        "pass": (
            manifest["recv_summary"]["live_calls"] == 0
            and len(mounted_props) == 163
            and len(mounted_audit) == 12
            and audit_doc["mounted_directed_count"] >= 10
            and len(stratified_audit) == 20
            and unknown_n <= 20
            and r225_ok and r165_ok and r153_ok
        ),
    }
    save("G1", res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    assert res["pass"], res
    return res


# ------------------------------------------------------------------ G2
def g2():
    tbl = TU.jload(OUT / "table.json")
    rq = TU.jload(OUT / "ranked_queue.json")
    nc = TU.jload(OUT / "new_candidates.json")
    rp = TU.jload(OUT / "receiver_premises.json")
    old_tbl = TU.jload(PREASSIGN_OUT / "table.json")
    base_tbl = TU.jload(BASE_TABLE)

    # 1. Equal-budget evaluation
    eb = RK.evaluate_equal_budget(rq, tbl["rows"], BUG_REGISTRY, budgets=(20, 35, 50, 89, 99))
    TU.jdump(eb, OUT / "equal_budget_eval.json")

    # 2. Field-level diff vs preassign_20261204
    row_keys_identical = ([r["row_key"] for r in tbl["rows"]] == [r["row_key"] for r in old_tbl["rows"]])
    g2_append = RP.g2_check(base_tbl, tbl)
    ws_count = sum(1 for r in tbl["rows"] if r.get("engine") == "WS")

    prop_diffs = []
    other_diffs = []
    for a, b in zip(old_tbl["rows"], tbl["rows"]):
        for k in set(a) | set(b):
            if k == "properties":
                if a.get(k) != b.get(k):
                    prop_diffs.append(a["no"])
            elif a.get(k) != b.get(k):
                other_diffs.append((a["no"], k))
    diff_doc = {
        "total_rows": len(tbl["rows"]),
        "row_keys_identical_vs_preassign": row_keys_identical,
        "ws_rows_count": ws_count,
        "rows_with_property_updates": len(prop_diffs),
        "updated_row_nos": prop_diffs,
        "non_property_field_diffs": other_diffs,
        "g2_append_only_vs_pathall": g2_append,
        "unique_cluster_keys": nc.get("unique_cluster_keys"),
        "clusters_total": nc.get("clusters_total"),
        "cluster_id_collisions": nc.get("cluster_id_collisions"),
    }
    TU.jdump(diff_doc, OUT / "diff_vs_preassign.json")

    # 3. Single-command CLI offline replay into an isolated directory, comparing all 5 artifacts
    replay_dir = OUT / "_cli_replay"
    if replay_dir.exists():
        shutil.rmtree(replay_dir)
    cmd = [
        sys.executable, "-m", "static_analyzer.pipeline",
        "--rev", DF_REV,
        "--src", str(LINUX_GIT),
        "--rec-dir", str(DF_REC_DIR),
        "--base-table", str(BASE_TABLE),
        "--cards", str(BASE_CARDS),
        "--out-dir", str(replay_dir),
        "--ws", "none",
        "--recv", "cached",
        "--state-mode", "v2",
        "--polarity-mode", "v2",
        "--include-pre-assign",
        "--cache-dir", str(CACHE_DIR),
        "--funcs", str(FUNCS_PATH),
        "--reqs", str(REQS_PATH),
        "--emit-sidecar-candidates",
    ]
    for ec in EXTRA_CACHES:
        cmd += ["--extra-cache-dir", str(ec)]
    cp = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, check=True)

    rep_tbl = TU.jload(replay_dir / "table.json")
    rep_rp = TU.jload(replay_dir / "receiver_premises.json")
    rep_rq = TU.jload(replay_dir / "ranked_queue.json")
    rep_nc = TU.jload(replay_dir / "new_candidates.json")
    rep_man = TU.jload(replay_dir / "pipeline_manifest.json")

    cards_a = {p.name: TU.jload(p) for p in sorted((OUT / "cards").glob("*.json"))}
    cards_b = {p.name: TU.jload(p) for p in sorted((replay_dir / "cards").glob("*.json"))}

    # Compare ranked_queue ignoring optional known_bugs_eval (CLI doesn't pass known_bugs)
    rq_cmp_a = {k: v for k, v in rq.items() if k != "known_bugs_eval"}
    rq_cmp_b = {k: v for k, v in rep_rq.items() if k != "known_bugs_eval"}

    replay_checks = {
        "table_identical": (tbl == rep_tbl),
        "cards_301_identical": (len(cards_a) == 301 and cards_a == cards_b),
        "receiver_premises_identical": (rp == rep_rp),
        "ranked_queue_identical": (rq_cmp_a == rq_cmp_b),
        "new_candidates_identical": (nc == rep_nc),
        "replay_live_calls": rep_man["recv_summary"]["live_calls"],
        "cli_stdout_tail": cp.stdout.strip().splitlines()[-3:],
    }
    shutil.rmtree(replay_dir)

    res = {
        "total_rows": len(tbl["rows"]),
        "row_keys_identical": row_keys_identical,
        "ws_rows_count": ws_count,
        "g2_append_only_pass": g2_append["pass"],
        "t1_matches_orig_35": rq["t1_matches_orig_priority_rows"] and eb["baseline_t1_matches_orig"],
        "non_property_field_diffs": other_diffs,
        "rows_with_property_updates": len(prop_diffs),
        "unique_cluster_keys_no_collision": (nc.get("unique_cluster_keys") == nc.get("clusters_total")),
        "cluster_id_collisions_recorded": nc.get("cluster_id_collisions"),
        "equal_budget_all_curves": eb["curves"],
        "cli_5_artifact_replay": replay_checks,
        "pass": (
            row_keys_identical
            and ws_count == 78
            and g2_append["pass"]
            and rq["t1_matches_orig_priority_rows"]
            and eb["baseline_t1_matches_orig"]
            and not other_diffs
            and len(prop_diffs) == 64
            and nc.get("unique_cluster_keys") == nc.get("clusters_total")
            and all(replay_checks[k] for k in (
                "table_identical", "cards_301_identical", "receiver_premises_identical",
                "ranked_queue_identical", "new_candidates_identical",
            ))
            and replay_checks["replay_live_calls"] == 0
        ),
    }
    save("G2", res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    assert res["pass"], res
    return res


# ------------------------------------------------------------------ G3
def g3():
    frozen = TU.jload(HERE / "frozen_refs_sha256.json")
    changed = []
    for rel, exp in frozen.items():
        got = sha_file(REPO / rel)
        if got != exp:
            changed.append({"file": rel, "expected": exp, "got": got})

    secret_re = re.compile(rb"(?:sk-[A-Za-z0-9_-]{20,}|DEEPSEEK_API_KEY\s*=\s*\S+|KIMI_API_KEY\s*=\s*\S+)")
    leaks = []
    for p in HERE.rglob("*"):
        if p.is_file() and p.name != "run_condpol.py":
            if secret_re.search(p.read_bytes()):
                leaks.append(str(p.relative_to(HERE)))

    head = subprocess.check_output(["git", "-C", str(LINUX_GIT), "rev-parse", "--short=12", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(LINUX_GIT), "status", "--porcelain"], text=True).strip()
    man = TU.jload(OUT / "pipeline_manifest.json")

    res = {
        "frozen_refs_checked": len(frozen),
        "frozen_refs_changed": changed,
        "leak_files": leaks,
        "linux_head": head,
        "linux_clean": (dirty == ""),
        "llm_calls": man["recv_summary"]["live_calls"],
        "kernel_builds": 0,
        "pass": (not changed and not leaks and head == DF_REV and dirty == "" and man["recv_summary"]["live_calls"] == 0),
    }
    save("G3", res)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    assert res["pass"], res
    return res


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "g0":
        g0()
    elif cmd == "g1":
        g1()
    elif cmd == "g2":
        g2()
    elif cmd == "g3":
        g3()
    elif cmd == "all":
        g0(); g1(); g2(); g3()
    else:
        raise SystemExit(f"unknown cmd: {cmd}")
