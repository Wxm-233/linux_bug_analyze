"""preassign_20261204: live Kimi re-evaluation of [前赋值] anchors (<=30 calls) & new official table.

    python3 run_preassign.py g0     Offline preflight + 91 pure fixtures (0 calls)
    python3 run_preassign.py run    Live Kimi run (budget=30) + G1 diff + G2 table & offline replay
    python3 run_preassign.py g3     Discipline & environment checks
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import pipeline as PL  # noqa: E402
from static_analyzer import postproc as PP  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

OUT = HERE / "out"
DF_REV = "df2908090cda"
DF_FULL = "df2908090cda368b01ff43709f51890076c56157"
LINUX_GIT = Path("/root/repos/linux")
DF_REC_DIR = Path("/root/work/anyver/df2908090cda")
KEY_FILE = REPO / ".env.kimi"
BUDGET = 30

SHARED_CACHES = (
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

TARGET_FALSE_PREMISES = {
    ("arch/powerpc/kernel/module_32.c:323:module_finalize_ftrace", 327, "module"): "A098_do_plt_call",
    ("arch/powerpc/kernel/module_64.c:1140:module_finalize_ftrace", 1154, "mod"): "A101_stub_for_addr",
    ("arch/powerpc/kernel/module_64.c:434:module_frob_arch_sections", 475, "me"): "A104_got_section",
    ("arch/riscv/kernel/cpu.c:31:riscv_of_processor_hartid", 35, "hart"): "A176_of_get_cpu_hwid_outparam",
}


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _key_of(p):
    return (p["origin"], p["line"], p.get("param"))


# ------------------------------------------------------------------ G0 (offline preflight + 91 pure fixtures, 0 calls)
def g0():
    # 1. Read-only Stage 1-4 pure fixtures (91 checks)
    spec4 = importlib.util.spec_from_file_location("_ro_v4", str(CT / "sacore4_20261204" / "verify.py"))
    mod4 = importlib.util.module_from_spec(spec4)
    spec4.loader.exec_module(mod4)
    mod4.save = lambda _k, _v: None
    mod4.g0()

    # 2. Offline preflight on df with include_pre_assign=True (0 network calls)
    funcs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz")
    reqs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz")
    base_tbl = TU.jload(CT / "pathall_20261202" / "out" / "table.json")
    ctx = RP.VersionContext(DF_REV, LINUX_GIT, funcs)
    units_pa = RP.extract_units(
        ctx, DF_REC_DIR, reqs,
        include_pre_assign=True, ws_seed_rows=base_tbl["rows"], filter_nommu=True,
    )
    empty_dir = OUT / "_preflight_empty"
    empty_dir.mkdir(parents=True, exist_ok=True)
    ans = RP.evaluate_units(
        ctx, units_pa, cache_dir=empty_dir, out_dir=OUT / "_preflight_eval",
        extra_cache_dirs=SHARED_CACHES, mode="cached",
    )
    amap = {a["uid"]: a for a in ans}

    pa_miss, non_pa_miss, pa_not_sent = [], [], []
    for u in units_pa["units"]:
        has_pa = bool((u.get("package") or {}).get("pre_assign"))
        a = amap[u["uid"]]
        if u.get("status") != "有使用证据":
            if has_pa:
                pa_not_sent.append({"uid": u["uid"], "origin": u["origin"], "line": u["line"], "status": u.get("status")})
            continue
        if a["outcome"] == "缓存未命中":
            item = {
                "uid": u["uid"], "origin": u["origin"], "line": u["line"], "param": u.get("param"),
                "cond": u["cond"][:80],
                "pre_assign": ((u.get("package") or {}).get("pre_assign") or {}).get("text", "")[:100],
            }
            if has_pa:
                pa_miss.append(item)
            else:
                non_pa_miss.append(item)

    g0_res = {
        "pure_fixtures_91_ok": True,
        "key_file_exists": KEY_FILE.exists(),
        "anchors_total": units_pa["anchors"],
        "sent_total": sum(1 for u in units_pa["units"] if u.get("status") == "有使用证据"),
        "pa_need_live_calls": len(pa_miss),
        "pa_not_sent": len(pa_not_sent),
        "non_pa_misses": len(non_pa_miss),
        "budget": BUDGET,
        "pa_targets": pa_miss,
        "pass": KEY_FILE.exists() and len(non_pa_miss) == 0 and 1 <= len(pa_miss) <= 28,
    }
    save("G0", g0_res)
    print(json.dumps({k: v for k, v in g0_res.items() if k != "pa_targets"}, ensure_ascii=False, indent=1))
    print(f"pa_targets ({len(pa_miss)}):")
    for x in pa_miss:
        print(" ", x["uid"], x["origin"], f"L{x['line']}", "|", x["cond"][:45], "| PA:", x["pre_assign"][:55])
    if not g0_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ run (live <=30 calls + G1 + G2)
def run():
    OUT.mkdir(parents=True, exist_ok=True)
    cache_dir = OUT / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    funcs_p = CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz"
    reqs_p = CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz"
    base_tbl_p = CT / "pathall_20261202" / "out" / "table.json"
    base_cards_p = CT / "pathall_20261202" / "out" / "cards"

    # 1. Live pipeline run (only [前赋值] anchors hit Kimi; all others hit SHARED_CACHES)
    tbl_new, man_live = PL.run_pipeline(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=DF_REC_DIR,
        base_table_path=base_tbl_p,
        base_cards_dir=base_cards_p,
        out_dir=OUT,
        ws_profile="none",       # pathall table already includes the 78 WS rows
        run_postproc=False,
        recv_mode="live",
        state_mode="v2",
        include_pre_assign=True,
        ws_seed=True,
        filter_nommu=True,
        cache_dir=cache_dir,
        extra_cache_dirs=SHARED_CACHES,
        funcs_path=funcs_p,
        reqs_path=reqs_p,
        budget=BUDGET,
        key_file=KEY_FILE,
        emit_sidecar_candidates=True,
        known_bugs=DF_KNOWN_BUGS,
    )

    # 2. G1: Compare [前赋值] anchors before (df_enhanced without pre_assign) vs after (with pre_assign)
    old_prems = TU.jload(CT / "sacore2_20261204" / "out" / "df_enhanced" / "receiver_premises.json")["premises"]
    old_orig_uids = {
        _key_of(p): p["uid"]
        for p in TU.jload(CT / "recvmain_20261203" / "out" / "receiver_premises.json")["premises"]
    }
    old_by = {_key_of(p): p for p in old_prems}
    new_prems = TU.jload(OUT / "receiver_premises.json")["premises"]
    new_by = {_key_of(p): p for p in new_prems}

    # Load pre_assign map from units
    funcs = TU.jload(funcs_p)
    reqs = TU.jload(reqs_p)
    base_tbl = TU.jload(base_tbl_p)
    ctx = RP.VersionContext(DF_REV, LINUX_GIT, funcs)
    units_pa = RP.extract_units(
        ctx, DF_REC_DIR, reqs,
        include_pre_assign=True, ws_seed_rows=base_tbl["rows"], filter_nommu=True,
    )
    pa_info_by_key = {
        (u["origin"], u["line"], u.get("param")): (u.get("package") or {}).get("pre_assign")
        for u in units_pa["units"]
        if (u.get("package") or {}).get("pre_assign")
    }

    diff_rows = []
    flips = []
    unresolved_pa = 0
    for k, pa_obj in sorted(pa_info_by_key.items()):
        op = old_by.get(k) or {}
        np_ = new_by.get(k) or {}
        if np_.get("status") != "有使用证据":
            continue
        if np_.get("outcome") == "未解决":
            unresolved_pa += 1
        changed = (op.get("outcome") != np_.get("outcome")) or (op.get("model_role") != np_.get("model_role"))
        row = {
            "old_recvmain_uid": old_orig_uids.get(k),
            "new_uid": np_.get("uid"),
            "target_tag": TARGET_FALSE_PREMISES.get(k),
            "origin": k[0], "line": k[1], "param": k[2],
            "cond": np_.get("cond"),
            "pre_assign": pa_obj,
            "old_outcome": op.get("outcome"), "old_role": op.get("model_role"),
            "new_outcome": np_.get("outcome"), "new_role": np_.get("model_role"),
            "new_reason": np_.get("model_reason"),
            "changed": changed,
        }
        diff_rows.append(row)
        if changed:
            flips.append(row)

    target_results = {}
    for k, tag in TARGET_FALSE_PREMISES.items():
        np_ = new_by.get(k) or {}
        target_results[tag] = {
            "old_outcome": (old_by.get(k) or {}).get("outcome"),
            "new_outcome": np_.get("outcome"),
            "new_role": np_.get("model_role"),
            "removed_as_premise": np_.get("outcome") != "已核对前提",
            "reason": np_.get("model_reason"),
        }
    targets_removed = sum(1 for v in target_results.values() if v["removed_as_premise"])

    calls_path = OUT / "eval" / "calls.json"
    calls = TU.jload(calls_path) if calls_path.exists() else []
    diff_report = {
        "calls_used": len(calls),
        "calls_ok": sum(1 for c in calls if c.get("ok")),
        "pa_sent_total": len(diff_rows),
        "changed_count": len(flips),
        "unresolved_pa": unresolved_pa,
        "old_accepted_total": sum(1 for p in old_prems if p["outcome"] == "已核对前提"),
        "new_accepted_total": sum(1 for p in new_prems if p["outcome"] == "已核对前提"),
        "target_false_premises": target_results,
        "targets_removed": targets_removed,
        "flips": flips,
        "all_pa_rows": diff_rows,
    }
    TU.jdump(diff_report, OUT / "preassign_diff.json")

    g1_res = {
        "calls_used": len(calls),
        "calls_ok": sum(1 for c in calls if c.get("ok")),
        "budget": BUDGET,
        "pa_sent_total": len(diff_rows),
        "changed_count": len(flips),
        "unresolved_pa": unresolved_pa,
        "old_accepted_total": diff_report["old_accepted_total"],
        "new_accepted_total": diff_report["new_accepted_total"],
        "targets_removed": targets_removed,
        "target_false_premises": target_results,
        "pass": len(calls) <= BUDGET and unresolved_pa <= 2 and targets_removed >= 3,
    }
    save("G1", g1_res)

    # 3. G2: Official table checks + offline cached replay parity (0 new calls)
    replay_dir = OUT / "_replay_check"
    tbl_rep, man_rep = PL.run_pipeline(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=DF_REC_DIR,
        base_table_path=base_tbl_p,
        base_cards_dir=base_cards_p,
        out_dir=replay_dir,
        ws_profile="none",
        run_postproc=False,
        recv_mode="cached",
        state_mode="v2",
        include_pre_assign=True,
        ws_seed=True,
        filter_nommu=True,
        cache_dir=cache_dir,
        extra_cache_dirs=SHARED_CACHES,
        funcs_path=funcs_p,
        reqs_path=reqs_p,
        emit_sidecar_candidates=True,
        known_bugs=DF_KNOWN_BUGS,
    )
    replay_eq = tbl_new["rows"] == tbl_rep["rows"]
    orig_pri = TU.jload(CT / "pathall_20261202" / "result.json")["report"]["priority_rows"]
    ranked = TU.jload(OUT / "ranked_queue.json")
    by_no = {r["no"]: r for r in tbl_new["rows"]}
    ic_rows = [225, 226, 227, 232, 233, 299]
    ic_ok = {
        no: any(s.get("kind") == "接收方用法" for p in by_no[no].get("properties", []) for s in p.get("sources", []))
        for no in ic_rows
    }
    g2_res = {
        "total_rows": len(tbl_new["rows"]),
        "g2_append_only_pass": man_live["g2_append_only_pass"],
        "t1_matches_orig_35": ranked["t1_nos"] == orig_pri and len(ranked["t1_nos"]) == 35,
        "tier_counts": ranked["tier_counts"],
        "rows_with_receiver_property": man_live["recv_summary"]["rows_with_receiver_property"],
        "rows_by_engine": man_live["recv_summary"]["rows_by_engine"],
        "ioremap_cache_attached": ic_ok,
        "known_bugs_eval_t1_hits": ranked["known_bugs_eval"]["t1_hits"],
        "known_bugs_eval_t1_or_t2_hits": ranked["known_bugs_eval"]["t1_or_t2_hits"],
        "sidecar_summary": man_live["sidecar_summary"],
        "offline_replay_identical": replay_eq,
        "offline_replay_live_calls": man_rep["recv_summary"]["live_calls"],
        "pass": (
            man_live["g2_append_only_pass"]
            and ranked["t1_nos"] == orig_pri
            and all(ic_ok.values())
            and ranked["known_bugs_eval"]["t1_or_t2_hits"] >= 12
            and replay_eq
            and man_rep["recv_summary"]["live_calls"] == 0
        ),
    }
    save("G2", g2_res)
    print("=== G1 ===")
    print(json.dumps(g1_res, ensure_ascii=False, indent=1))
    print("=== G2 ===")
    print(json.dumps(g2_res, ensure_ascii=False, indent=1))
    if not (g1_res["pass"] and g2_res["pass"]):
        sys.exit(1)


# ------------------------------------------------------------------ G3 (discipline & environment)
def g3():
    frozen = TU.jload(HERE / "frozen_refs_sha256.json")
    sha_changed = [r for r, want in frozen.items() if sha_file(CT / r) != want]
    secret_re = re.compile(rb"(?<![A-Za-z0-9_])sk-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9._-]{16,}")
    leaks = []
    for root in (REPO / "static_analyzer", HERE):
        for p in root.rglob("*"):
            if p.is_file() and p.name != "run_preassign.py" and p.stat().st_size < 20_000_000:
                if secret_re.search(p.read_bytes()):
                    leaks.append(str(p.relative_to(REPO)))
    calls_path = OUT / "eval" / "calls.json"
    calls = TU.jload(calls_path) if calls_path.exists() else []
    head = subprocess.run(["git", "-C", str(LINUX_GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(LINUX_GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    g3_res = {
        "frozen_refs_checked": len(frozen),
        "frozen_refs_changed": sha_changed,
        "leak_files": leaks,
        "linux_head": head[:12],
        "linux_clean": not st,
        "llm_calls": len(calls),
        "budget": BUDGET,
        "kernel_builds": 0,
        "pass": not sha_changed and not leaks and head == DF_FULL and not st and len(calls) <= BUDGET,
    }
    save("G3", g3_res)
    print(json.dumps(g3_res, ensure_ascii=False, indent=1))
    if not g3_res["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    cmd = sys.argv[1]
    {"g0": g0, "run": run, "g3": g3}[cmd]()
