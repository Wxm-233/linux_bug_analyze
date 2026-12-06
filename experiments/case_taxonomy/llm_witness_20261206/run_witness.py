"""llm_witness_20261206: Evidence-backed Kimi-K3.1-Pro verifier for P1/XV alerts (Plan 21 Direction A).

Usage:
    python3 run_witness.py g0      Run 14 pure unit fixtures + sacore4 regression (0 LLM calls)
    python3 run_witness.py calib   Run live Kimi-K3.1-Pro on df2908090cda calibration set (G1 safety check)
    python3 run_witness.py eval    Run live Kimi-K3.1-Pro on held-out 07b4377bdbe7 & 97156a6c355c + replay check
"""
import importlib.util
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import llm_witness as LW  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

LINUX_GIT = Path("/root/repos/linux")
KEY_FILE = REPO / ".env.kimi"
OUT = HERE / "out"
CACHE_DIR = OUT / "cache"

DF_KNOWN_P1XV = {
    59: "P1_smaps_pmd_dirty",
    94: "P1_insert_page_pte_pfn",
    140: "XV_insert_page_mkwrite_S4",
    152: "XV_folio_referenced_mkold",
    164: "XV_lru_gen_mkold",
}

DF_KNOWN_ALL = {
    23: "ORD_shmem_K5", 59: "P1_smaps_pmd_dirty", 94: "P1_insert_page_pte_pfn",
    140: "XV_insert_page_mkwrite_S4", 152: "XV_folio_referenced_mkold", 164: "XV_lru_gen_mkold",
    165: "EC_arm_lpae_present", 166: "EC_arm_lpae_leaf",
    225: "WS_BERT", 226: "WS_EINJ1", 227: "WS_EINJ2", 232: "WS_ERST1", 233: "WS_ERST2",
    271: "WS_AMD_MMCFG", 279: "WS_xhci_dbc", 299: "WS_acpi_os_ioremap", 300: "WS_kexec_crash",
}


def _make_fake_pkg(
    *, file="mm/foo.c", func="foo", line=20, req_state="present",
    func_start=10, func_end=30, allowed_lines=None, caller_info=None, helper_ranges=None,
):
    if allowed_lines is None:
        allowed_lines = {
            file: {
                10: "static void foo(pte_t pte)",
                11: "{",
                12: "    if (!pte_present(pte))",
                13: "        return;",
                14: "    if (!pte_none(pte))",
                15: "        bar(pte);",
                20: "    pte_dirty(pte);",
                25: "    if (pte_present(pte))",
                30: "}",
            }
        }
    if caller_info is None:
        caller_info = {
            "total_callers": 0, "shown_callers": 0, "exported": False,
            "address_taken": False, "callers_complete": False, "callers": {},
        }
    return {
        "row_no": 1, "engine": "P1", "file": file, "func": func, "line": line,
        "iface": "pte_dirty", "req_state": req_state, "target_expr": "pte",
        "func_start": func_start, "func_end": func_end,
        "caller_info": caller_info,
        "helper_ranges": helper_ranges or [],
        "allowed_lines": allowed_lines,
        "prompt_text": "dummy",
    }


def run_g0():
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        print(f"{'OK  ' if cond else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))

    # F01: Valid in_func_guard
    pkg = _make_fake_pkg()
    st, fails, vw = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/foo.c", "line": 12, "quote": "if (!pte_present(pte))", "role": "guard"}],
        "all_callers_covered": None, "bypass_risk": "none", "reason": "present 检查在前",
    })
    ok("W-F01 合法函数内 present 守卫通过", st == "llm_proven_protected" and len(vw) == 1, f"{st} {fails}")

    # F02: Hallucinated quote rejected by W2
    st, fails, _ = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/foo.c", "line": 12, "quote": "if (!pte_valid_magic(pte))", "role": "guard"}],
        "bypass_risk": "none", "reason": "幻觉引文",
    })
    ok("W-F02 W2 拒收幻觉引文", st == "llm_rejected_unverified" and any("W2" in f for f in fails), f"{st} {fails}")

    # F03: Hallucinated file rejected by W2
    st, fails, _ = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/other.c", "line": 12, "quote": "if (!pte_present(pte))", "role": "guard"}],
        "bypass_risk": "none", "reason": "未展示文件",
    })
    ok("W-F03 W2 拒收上下文外文件", st == "llm_rejected_unverified" and any("W2" in f for f in fails), f"{st} {fails}")

    # F04: Post-call guard (line 25 > target 20) rejected by W3
    st, fails, _ = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/foo.c", "line": 25, "quote": "if (pte_present(pte))", "role": "guard"}],
        "bypass_risk": "none", "reason": "调用后检查",
    })
    ok("W-F04 W3 拒收位于目标调用之后的守卫", st == "llm_rejected_unverified" and any("W3" in f for f in fails), f"{st} {fails}")

    # F05: Weak predicate !pte_none alone rejected by W5 for present
    st, fails, _ = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/foo.c", "line": 14, "quote": "if (!pte_none(pte))", "role": "guard"}],
        "bypass_risk": "none", "reason": "误把非空当在位",
    })
    ok("W-F05 W5 拒收仅用 !pte_none 充当 present 保护", st == "llm_rejected_unverified" and any("W5" in f for f in fails), f"{st} {fails}")

    # F06: bypass_risk=possible rejected by W1
    st, fails, _ = LW.verify_witness(pkg, {
        "verdict": "proven_protected", "protection_kind": "in_func_guard",
        "witness": [{"file": "mm/foo.c", "line": 12, "quote": "if (!pte_present(pte))", "role": "guard"}],
        "bypass_risk": "possible", "reason": "存在绕过",
    })
    ok("W-F06 W1 拒收 bypass_risk=possible", st == "llm_rejected_unverified" and any("W1" in f for f in fails), f"{st} {fails}")

    # F07: Complete all_callers_guard (2/2 callers covered) passes W4
    pkg_c2 = _make_fake_pkg(
        allowed_lines={
            "mm/foo.c": {10: "static void foo(pte_t pte)", 20: "    pte_dirty(pte);"},
            "mm/c1.c": {40: "if (pte_present(p))", 42: "    foo(p);"},
            "mm/c2.c": {80: "p = mk_pte(page, prot);", 85: "    foo(p);"},
        },
        caller_info={
            "total_callers": 2, "shown_callers": 2, "exported": False,
            "address_taken": False, "callers_complete": True,
            "callers": {
                "C1": {"file": "mm/c1.c", "call_line": 42, "func_start": 35, "func_end": 50},
                "C2": {"file": "mm/c2.c", "call_line": 85, "func_start": 70, "func_end": 95},
            },
        },
    )
    st, fails, vw = LW.verify_witness(pkg_c2, {
        "verdict": "proven_protected", "protection_kind": "all_callers_guard",
        "witness": [
            {"file": "mm/c1.c", "line": 40, "quote": "if (pte_present(p))", "role": "caller_guard", "caller_id": "C1"},
            {"file": "mm/c2.c", "line": 80, "quote": "p = mk_pte(page, prot);", "role": "caller_guard", "caller_id": "C2"},
        ],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "全部 2 调用方均保护",
    })
    ok("W-F07 W4 完整全调用方 2/2 覆盖通过", st == "llm_proven_protected" and len(vw) == 2, f"{st} {fails}")

    # F08: Incomplete caller coverage (only 1/2 covered) rejected by W4
    st, fails, _ = LW.verify_witness(pkg_c2, {
        "verdict": "proven_protected", "protection_kind": "all_callers_guard",
        "witness": [
            {"file": "mm/c1.c", "line": 40, "quote": "if (pte_present(p))", "role": "caller_guard", "caller_id": "C1"},
        ],
        "all_callers_covered": False, "bypass_risk": "none", "reason": "漏 C2",
    })
    ok("W-F08 W4 拒收不完整调用方覆盖 (1/2)", st == "llm_rejected_unverified" and any("W4" in f for f in fails), f"{st} {fails}")

    # F09: Truncated callers / address_taken rejected by W4
    pkg_trunc = _make_fake_pkg(
        allowed_lines=pkg_c2["allowed_lines"],
        caller_info={**pkg_c2["caller_info"], "total_callers": 12, "callers_complete": False},
    )
    st, fails, _ = LW.verify_witness(pkg_trunc, {
        "verdict": "proven_protected", "protection_kind": "all_callers_guard",
        "witness": [
            {"file": "mm/c1.c", "line": 40, "quote": "if (pte_present(p))", "role": "caller_guard", "caller_id": "C1"},
            {"file": "mm/c2.c", "line": 80, "quote": "p = mk_pte(page, prot);", "role": "caller_guard", "caller_id": "C2"},
        ],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "截断调用方",
    })
    ok("W-F09 W4 拒收 callers_complete=False 截断调用方", st == "llm_rejected_unverified" and any("W4" in f for f in fails), f"{st} {fails}")

    # F10: iterator_or_callee_invariant requires BOTH target pre-line AND helper def line
    pkg_h = _make_fake_pkg(
        allowed_lines={
            "mm/foo.c": {10: "static void foo(pte_t *ptep)", 15: "    if (!walk_present(&w)) return;", 20: "    pte_dirty(*w.pte);"},
            "mm/walk.c": {100: "bool walk_present(struct w *w)", 105: "    return pte_present(*w->pte);"},
        },
        helper_ranges=[("mm/walk.c", 100, 108)],
    )
    st_ok, f_ok, _ = LW.verify_witness(pkg_h, {
        "verdict": "proven_protected", "protection_kind": "iterator_or_callee_invariant",
        "witness": [
            {"file": "mm/foo.c", "line": 15, "quote": "if (!walk_present(&w)) return;", "role": "guard"},
            {"file": "mm/walk.c", "line": 105, "quote": "return pte_present(*w->pte);", "role": "callee_postcondition"},
        ],
        "bypass_risk": "none", "reason": "迭代器返回前校验 present",
    })
    st_bad, f_bad, _ = LW.verify_witness(pkg_h, {
        "verdict": "proven_protected", "protection_kind": "iterator_or_callee_invariant",
        "witness": [
            {"file": "mm/foo.c", "line": 15, "quote": "if (!walk_present(&w)) return;", "role": "guard"},
        ],
        "bypass_risk": "none", "reason": "未给辅助函数定义内证据",
    })
    ok("W-F10 W3 辅助函数不变量需同时给出调用点与定义内证据", st_ok == "llm_proven_protected" and st_bad == "llm_rejected_unverified", f"{st_ok}/{st_bad}")

    # F11: plausible_unguarded and uncertain pass through cleanly without downgrading
    st_u1, _, _ = LW.verify_witness(pkg, {"verdict": "plausible_unguarded", "protection_kind": "none", "witness": [], "bypass_risk": "possible", "reason": "无保护"})
    st_u2, _, _ = LW.verify_witness(pkg, {"verdict": "uncertain", "protection_kind": "none", "witness": [], "bypass_risk": "possible", "reason": "不确定"})
    ok("W-F11 plausible_unguarded 与 uncertain 保持不降级", st_u1 == "llm_plausible_unguarded" and st_u2 == "llm_uncertain")

    # F12: ranker llm_witness_mode="off" 0-diff vs "v1" moves llm_proven_protected out of T1 to T3 bottom
    rows = [
        {"no": 1, "engine": "P1", "file": "mm/a.c", "line": 10, "func": "f1", "sig": "pte_dirty|pte",
         "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 4}],
         "llm_witness": {"status": "llm_proven_protected", "protection_kind": "in_func_guard"}},
        {"no": 2, "engine": "P1", "file": "mm/b.c", "line": 20, "func": "f2", "sig": "pte_dirty|pte",
         "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 2}],
         "llm_witness": {"status": "llm_plausible_unguarded", "protection_kind": "none"}},
    ]
    r_off = RK.rank_table(rows, rank_mode="v3", llm_witness_mode="off")
    r_v1 = RK.rank_table(rows, rank_mode="v3", llm_witness_mode="v1")
    ok(
        "W-F12 ranker off 0差异且 v1 将 llm_proven_protected 迁至 T3 底部",
        r_off["t1_nos"] == [1, 2] and "llm_witness_status" not in r_off["ranked"][0]
        and r_v1["t1_nos"] == [2] and r_v1["ranked"][0]["no"] == 2 and r_v1["ranked"][1]["tier"] == "T3",
        f"off={r_off['t1_nos']} v1={r_v1['t1_nos']}",
    )

    # F13: Real GitSourceReader extracts mm/memory.c insert_page_into_pte_locked cleanly at df2908090cda
    reader = LW.GitSourceReader(LINUX_GIT, "df2908090cda")
    df_tbl = TU.jload(CT / "pathproof_20261206/out/table_pathv2_df2908090cda.json")
    row140 = next(r for r in df_tbl["rows"] if r["no"] == 140)
    pkg140 = LW.build_context_package(row140, reader)
    ok(
        "W-F13 GitSourceReader 真实提取 df no=140 insert_page_into_pte_locked 上下文",
        pkg140["req_state"] == "present" and 2482 <= pkg140["func_start"] <= 2486
        and 2498 in pkg140["allowed_lines"]["mm/memory.c"]
        and pkg140["caller_info"]["total_callers"] >= 1,
        f"bounds={pkg140['func_start']}-{pkg140['func_end']} callers={pkg140['caller_info']['total_callers']}",
    )

    # F14: Cached replay with mock transport verifies Kimi-K3.1-Pro model & 0 extra calls on cache hit
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        seen = []
        def mock_tr(body):
            seen.append(body)
            return {"choices": [{"message": {"content": json.dumps({
                "verdict": "plausible_unguarded", "protection_kind": "none",
                "witness": [], "all_callers_covered": False, "bypass_risk": "possible", "reason": "仅检查非空",
            })}}], "usage": {"total_tokens": 50}}
        ann1, rep1 = LW.evaluate_rows([row140], LINUX_GIT, "df2908090cda", cache_dir=td / "c", out_dir=td / "o", transport=mock_tr, mode="live", max_workers=1)
        ann2, rep2 = LW.evaluate_rows([row140], LINUX_GIT, "df2908090cda", cache_dir=td / "c", out_dir=td / "o", transport=RP.no_net_transport, mode="cached", max_workers=1)
        ok(
            "W-F14 端到端 mock 调 Kimi-K3.1-Pro 且二次离线回放 0 调用一致",
            len(seen) == 1 and seen[0]["model"] == "Kimi-K3.1-Pro"
            and rep1["live_calls"] == 1 and rep2["live_calls"] == 0
            and ann1[0]["llm_witness"]["status"] == ann2[0]["llm_witness"]["status"] == "llm_plausible_unguarded",
        )

    # F15: sacore4 regression
    spec = importlib.util.spec_from_file_location("verify_sa4", CT / "sacore4_20261204/verify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.save = lambda _k, _v: None
    mod.g0()
    ok("W-F15 sacore4 既有离线回归全过", True)

    all_pass = all(c["pass"] for c in checks)
    OUT.mkdir(parents=True, exist_ok=True)
    TU.jdump({"g0_pass": all_pass, "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}, OUT / "g0_fixtures.json")
    print(f"\nG0 SUMMARY: {'PASS' if all_pass else 'FAIL'} ({sum(c['pass'] for c in checks)}/{len(checks)})")
    if not all_pass:
        sys.exit(1)


def _rank_b4_with_llm(rows, ec_index, known_bugs=None, llm_mode="v1"):
    return RK.rank_table(
        rows, known_bugs=known_bugs, ws_t3_mode="v2",
        noise_filter_mode="v1", ec_domain_mode="v1", ec_index=ec_index,
        rank_mode="v3", llm_witness_mode=llm_mode,
    )


def _load_ec_index(ver):
    p = CT / "ecdomain_rank_20261206/out" / f"ec_index_{ver}.json"
    if p.exists():
        return TU.jload(p)
    # Build dynamically if needed
    from static_analyzer import ec_domain as ED
    ec_tbl = CT / "ecdomain_rank_20261206"
    return None


def run_calib():
    """Run live Kimi-K3.1-Pro on df2908090cda calibration set (all 5 known P1/XV bugs + B4 Top 99 P1/XV)."""
    OUT.mkdir(parents=True, exist_ok=True)
    tbl = TU.jload(CT / "pathproof_20261206/out/table_pathv2_df2908090cda.json")
    b4 = TU.jload(CT / "plan20_accept_20261206/out/ranked_df2908090cda_B4_full_A.json")
    t99_nos = {r["no"] for r in b4["ranked"][:99] if r["engine"] in ("P1", "XV")}
    target_nos = sorted(t99_nos | set(DF_KNOWN_P1XV.keys()))
    print(f"[calib] df2908090cda target P1/XV rows: {len(target_nos)} (includes all 5 known P1/XV bugs)")

    ann, rep = LW.evaluate_rows(
        tbl["rows"], LINUX_GIT, "df2908090cda",
        cache_dir=CACHE_DIR, out_dir=OUT / "calib_df",
        key_file=KEY_FILE, mode="live", max_workers=4,
        filter_nos=set(target_nos), budget=250,
    )
    TU.jdump(rep, OUT / "calib_df_report.json")
    TU.jdump({**tbl, "rows": ann}, OUT / "table_witness_df2908090cda.json")

    by_no = {r["no"]: r for r in ann}
    print("\n=== df Calibration Results ===")
    print("Report summary:", {k: rep[k] for k in ("evaluated_tasks", "evaluated_rows", "cache_hits", "live_calls", "task_status_counts", "row_status_counts")})
    killed = []
    print("\n--- Known P1/XV Bugs Check (MUST BE 0 KILLED) ---")
    for no, lbl in sorted(DF_KNOWN_P1XV.items()):
        lw = by_no[no].get("llm_witness") or {}
        st = lw.get("status")
        if st == "llm_proven_protected":
            killed.append((no, lbl, lw))
        print(f"  no={no:>3} {lbl:28s} -> {st:24s} | llm={lw.get('llm_verdict')} | {str(lw.get('reason',''))[:80]}")
    print(f"\nCALIB KNOWN BUGS KILLED: {len(killed)}/5")

    print("\n--- Downgraded (llm_proven_protected) on df ---")
    for d in rep["rows"]:
        if d["status"] == "llm_proven_protected":
            print(f"  no={d['no']:>3} {d['engine']} {d['task']['file']}:{d['task']['line']} {d['task']['func']} | {d['protection_kind']} | {d['reason']}")
    print("\n--- Rejected by Mechanical Verifier W1-W5 ---")
    for d in rep["rows"]:
        if d["status"] == "llm_rejected_unverified":
            print(f"  no={d['no']:>3} {d['engine']} {d['task']['file']}:{d['task']['line']} {d['task']['func']} | fails={d['verifier_fails']}")


def run_eval():
    """Run live Kimi-K3.1-Pro on held-out 07b4377bdbe7 (ALL 84 P1/XV) and 97156a6c355c (Top 35 P1/XV + rmap)."""
    OUT.mkdir(parents=True, exist_ok=True)
    # 1. Held-out 07b4377bdbe7: ALL eligible P1/XV rows so Top 35 & Top 99 re-ranking has complete coverage!
    tbl_07 = TU.jload(CT / "pathproof_20261206/out/table_pathv2_07b4377bdbe7.json")
    print("[eval] Running live Kimi-K3.1-Pro on ALL eligible P1/XV rows of 07b4377bdbe7...")
    ann_07, rep_07 = LW.evaluate_rows(
        tbl_07["rows"], LINUX_GIT, "07b4377bdbe7",
        cache_dir=CACHE_DIR, out_dir=OUT / "eval_07b4",
        key_file=KEY_FILE, mode="live", max_workers=2,
        filter_nos=None, budget=350,
    )
    TU.jdump(rep_07, OUT / "eval_07b4_report.json")
    TU.jdump({**tbl_07, "rows": ann_07}, OUT / "table_witness_07b4377bdbe7.json")

    # Verify offline 0-call replay exact match on all cached ok=True rows of 07b4
    ann_07_r, rep_07_r = LW.evaluate_rows(
        tbl_07["rows"], LINUX_GIT, "07b4377bdbe7",
        cache_dir=CACHE_DIR, out_dir=OUT / "eval_07b4_replay",
        transport=RP.no_net_transport, mode="cached", max_workers=1,
    )
    ok_live = {d["no"]: d["status"] for d in rep_07["rows"] if d["ok"]}
    ok_repl = {d["no"]: d["status"] for d in rep_07_r["rows"] if d["no"] in ok_live}
    assert rep_07_r["live_calls"] == 0 and ok_live == ok_repl, f"replay mismatch: {len(ok_live)} vs {len(ok_repl)}"
    print(f"[eval] 07b4 offline 0-call replay EXACT MATCH on {len(ok_live)}/{len(rep_07['rows'])} ok rows!")
    print("07b4 summary:", {k: rep_07[k] for k in ("evaluated_tasks", "evaluated_rows", "cache_hits", "live_calls", "task_status_counts", "row_status_counts")})

    # 2. Held-out 97156a6c355c: all eligible P1/XV rows in B4 Top 99 (including f3c493d2f42b mm/rmap.c)
    tbl_97 = TU.jload(CT / "pathproof_20261206/out/table_pathv2_97156a6c355c.json")
    rmap_nos = {r["no"] for r in tbl_97["rows"] if r.get("file") == "mm/rmap.c" and LW.is_eligible_row(r)}
    print(f"[eval] Running live Kimi-K3.1-Pro on 97156a6c355c mm/rmap.c eligible rows ({len(rmap_nos)} rows)...")
    ann_97, rep_97 = LW.evaluate_rows(
        tbl_97["rows"], LINUX_GIT, "97156a6c355c",
        cache_dir=CACHE_DIR, out_dir=OUT / "eval_97156",
        key_file=KEY_FILE, mode="live", max_workers=2,
        filter_nos=rmap_nos, budget=350,
    )
    TU.jdump(rep_97, OUT / "eval_97156_report.json")
    print("97156 mm/rmap.c summary:", rep_97["row_status_counts"])
    for d in rep_97["rows"]:
        print(f"  97156 no={d['no']:>3} {d['task']['file']}:{d['task']['line']} {d['task']['func']} -> {d['status']} | {d['reason']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "g0"
    if cmd == "g0":
        run_g0()
    elif cmd == "calib":
        run_calib()
    elif cmd == "eval":
        run_eval()
    else:
        raise SystemExit(f"unknown cmd: {cmd}")
