"""llm_witness_v2_20261206: Direction A v2 (W6 benign_temp_copy_compare for XV + plausible > uncertain ranking).

Usage:
    python3 run_witness_v2.py g0       Run W6 + ranker v2 pure fixtures + full regression (0 LLM calls)
    python3 run_witness_v2.py run      Run live Kimi-K3.1-Pro v2 on df XV calib + 07b4 XV & retried P1 + 97156 XV
"""
import copy
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import ec_domain as ED  # noqa: E402
from static_analyzer import llm_witness as LW  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

LINUX_GIT = Path("/root/repos/linux")
KEY_FILE = REPO / ".env.kimi"
OUT = HERE / "out"
CACHE_V2 = OUT / "cache_v2"
CACHE_V1 = CT / "llm_witness_20261206/out/cache"

DF_KNOWN_P1XV = {
    59: "P1_smaps_pmd_dirty",
    94: "P1_insert_page_pte_pfn",
    140: "XV_insert_page_mkwrite_S4",
    152: "XV_folio_referenced_mkold",
    164: "XV_lru_gen_mkold",
}


def run_g0():
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        print(f"{'OK  ' if cond else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))

    # Fake XV helper whose sole caller only passes result into pte_same() with NO writeback
    pkg_xv_ok = {
        "row_no": 1, "engine": "XV", "file": "mm/h.h", "func": "clear_ign", "line": 12,
        "iface": "pte_mkold", "req_state": "present", "target_expr": "pte",
        "func_start": 10, "func_end": 15,
        "caller_info": {
            "total_callers": 1, "shown_callers": 1, "exported": False,
            "address_taken": False, "callers_complete": True,
            "callers": {"C1": {"file": "mm/h.h", "call_line": 30, "func_start": 20, "func_end": 40}},
        },
        "helper_ranges": [],
        "allowed_lines": {
            "mm/h.h": {
                10: "static inline pte_t clear_ign(pte_t pte)",
                11: "{",
                12: "    return pte_mkold(pte);",
                13: "}",
                30: "    pte = clear_ign(pte);",
                31: "    if (!pte_same(pte, expected_pte))",
                32: "        break;",
            }
        },
    }
    st, fails, vw = LW.verify_witness(pkg_xv_ok, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 31, "quote": "if (!pte_same(pte, expected_pte))", "role": "same_compare", "caller_id": "C1"}],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "仅用于 pte_same 比较，无页表写回",
    })
    ok("W6-F01 合法 XV 只读临时拷贝 pte_same 通过", st == "llm_benign_temp_copy_compare" and len(vw) == 1, f"{st} {fails}")

    # W6-F02: Reject on P1 engine!
    pkg_p1 = {**pkg_xv_ok, "engine": "P1"}
    st, fails, _ = LW.verify_witness(pkg_p1, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 31, "quote": "if (!pte_same(pte, expected_pte))", "role": "same_compare", "caller_id": "C1"}],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "误用于P1",
    })
    ok("W6-F02 W6a 严禁 P1 引擎使用 benign_temp_copy_compare", st == "llm_rejected_unverified" and any("W6a" in f for f in fails))

    # W6-F03: Reject when target function has page-table writeback after target line!
    pkg_wb_t = copy.deepcopy(pkg_xv_ok)
    pkg_wb_t["allowed_lines"]["mm/h.h"][13] = "    ptep_set_access_flags(vma, addr, ptep, pte, 1);"
    pkg_wb_t["allowed_lines"]["mm/h.h"][14] = "    if (pte_same(pte, expected_pte)) return;"
    st, fails, _ = LW.verify_witness(pkg_wb_t, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 14, "quote": "if (pte_same(pte, expected_pte))", "role": "same_compare"}],
        "bypass_risk": "none", "reason": "有写回",
    })
    ok("W6-F03 W6c 拒收目标函数存在 ptep_set_access_flags 写回", st == "llm_rejected_unverified" and any("W6c" in f for f in fails))

    # W6-F04: Reject when caller has set_pte_at writeback!
    pkg_wb_c = copy.deepcopy(pkg_xv_ok)
    pkg_wb_c["allowed_lines"]["mm/h.h"][32] = "    set_pte_at(mm, addr, ptep, pte);"
    st, fails, _ = LW.verify_witness(pkg_wb_c, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 31, "quote": "if (!pte_same(pte, expected_pte))", "role": "same_compare", "caller_id": "C1"}],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "调用方有写回",
    })
    ok("W6-F04 W6c 拒收调用方存在 set_pte_at 写回", st == "llm_rejected_unverified" and any("W6c" in f for f in fails))

    # W6-F05: Reject when missing *_same() witness!
    st, fails, _ = LW.verify_witness(pkg_xv_ok, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 30, "quote": "pte = clear_ign(pte);", "role": "same_compare", "caller_id": "C1"}],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "缺少same比较行",
    })
    ok("W6-F05 W6b 拒收不含 *_same() 的引文", st == "llm_rejected_unverified" and any("W6b" in f for f in fails))

    # W6-F06: Reject when callers_complete=False!
    pkg_inc = copy.deepcopy(pkg_xv_ok)
    pkg_inc["caller_info"]["callers_complete"] = False
    pkg_inc["caller_info"]["total_callers"] = 10
    st, fails, _ = LW.verify_witness(pkg_inc, {
        "verdict": "benign_temp_copy_compare", "protection_kind": "temp_copy_compare",
        "witness": [{"file": "mm/h.h", "line": 31, "quote": "if (!pte_same(pte, expected_pte))", "role": "same_compare", "caller_id": "C1"}],
        "all_callers_covered": True, "bypass_risk": "none", "reason": "调用方不全",
    })
    ok("W6-F06 W6c 拒收 callers_complete=False 跨调用方临时拷贝声明", st == "llm_rejected_unverified" and any("W6c" in f for f in fails))

    # W6-F07: ranker llm_witness_mode="v2" demotes benign_temp_copy_compare & ranks plausible > uncertain, while off is 0-diff
    rows = [
        {"no": 1, "engine": "XV", "file": "mm/a.c", "line": 10, "func": "f1", "sig": "dom|pte_mkold|pte",
         "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 4}],
         "llm_witness": {"status": "llm_benign_temp_copy_compare", "protection_kind": "temp_copy_compare"}},
        {"no": 2, "engine": "P1", "file": "mm/b.c", "line": 20, "func": "f2", "sig": "pte_dirty|pte",
         "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 4}],
         "llm_witness": {"status": "llm_uncertain"}},
        {"no": 3, "engine": "P1", "file": "mm/c.c", "line": 30, "func": "f3", "sig": "pte_dirty|pte",
         "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 2}],
         "llm_witness": {"status": "llm_plausible_unguarded"}},
        {"no": 4, "engine": "P1", "file": "mm/d.c", "line": 40, "func": "f4", "sig": "pte_pfn|pte",
         "path": {"outcome": "未知"}, "properties": [{"n_need": 4}],
         "llm_witness": {"status": "llm_uncertain"}},
        {"no": 5, "engine": "P1", "file": "mm/e.c", "line": 50, "func": "f5", "sig": "pte_pfn|pte",
         "path": {"outcome": "未知"}, "properties": [{"n_need": 2}],
         "llm_witness": {"status": "llm_plausible_unguarded"}},
    ]
    r_off = RK.rank_table(rows, rank_mode="v3", llm_witness_mode="off")
    r_v2 = RK.rank_table(rows, rank_mode="v3", llm_witness_mode="v2")
    order_v2 = [x["no"] for x in r_v2["ranked"]]
    ok(
        "W6-F07 ranker v2 排除 temp_copy 且 plausible 排在 uncertain 之前（off 0差异）",
        r_off["t1_nos"] == [1, 2, 3] and order_v2 == [3, 2, 5, 4, 1],
        f"off_t1={r_off['t1_nos']} v2_order={order_v2}",
    )

    # W6-F08: Existing regression suites pass
    r1 = subprocess.run([sys.executable, str(CT / "llm_witness_20261206/run_witness.py"), "g0"], capture_output=True, text=True)
    ok("W6-F08 既有 llm_witness + sacore4 回归全过", r1.returncode == 0)

    all_pass = all(c["pass"] for c in checks)
    OUT.mkdir(parents=True, exist_ok=True)
    TU.jdump({"g0_pass": all_pass, "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}, OUT / "g0_v2_fixtures.json")
    print(f"\nDirection A v2 G0 SUMMARY: {'PASS' if all_pass else 'FAIL'} ({sum(c['pass'] for c in checks)}/{len(checks)})")
    if not all_pass:
        sys.exit(1)


def run_v2():
    OUT.mkdir(parents=True, exist_ok=True)
    # 1. df calibration: all XV rows in B4 Top 99 + known XV bugs (140/152/164)
    df_tbl = TU.jload(CT / "llm_witness_20261206/out/table_witness_df2908090cda.json")
    df_b4 = TU.jload(CT / "plan20_accept_20261206/out/ranked_df2908090cda_B4_full_A.json")
    df_xv_nos = {r["no"] for r in df_b4["ranked"][:99] if r["engine"] == "XV"} | {140, 152, 164}
    print(f"[v2] Running df calibration XV rows ({len(df_xv_nos)} rows)...")
    ann_df, rep_df = LW.evaluate_rows(
        df_tbl["rows"], LINUX_GIT, "df2908090cda",
        cache_dir=CACHE_V2, out_dir=OUT / "calib_df_v2",
        key_file=KEY_FILE, prompt_path=LW.PROMPT_V2_PATH,
        mode="live", max_workers=3, filter_nos=df_xv_nos, budget=200,
    )
    # Merge v1 P1 annotations for non-XV rows
    by_no_v1_df = {r["no"]: r.get("llm_witness") for r in df_tbl["rows"]}
    for r in ann_df:
        if r["no"] not in df_xv_nos and by_no_v1_df.get(r["no"]):
            r["llm_witness"] = by_no_v1_df[r["no"]]
    TU.jdump(rep_df, OUT / "calib_df_v2_report.json")
    TU.jdump({**df_tbl, "rows": ann_df}, OUT / "table_witness_v2_df2908090cda.json")
    by_no_df = {r["no"]: r for r in ann_df}
    print("\n--- df v2 Known P1/XV Bugs Check (MUST BE 0 KILLED) ---")
    for no, lbl in sorted(DF_KNOWN_P1XV.items()):
        lw = by_no_df[no].get("llm_witness") or {}
        print(f"  no={no:>3} {lbl:28s} -> {str(lw.get('status')):28s} | {str(lw.get('reason',''))[:75]}")

    # 2. 07b4 held-out: ALL eligible XV rows + the 5 previously failed P1 rows (reusing 40 ok P1 rows from v1!)
    tbl_07_v1 = TU.jload(CT / "llm_witness_20261206/out/table_witness_07b4377bdbe7.json")
    v1_by_no = {r["no"]: r.get("llm_witness") for r in tbl_07_v1["rows"]}
    target_07_nos = {
        r["no"] for r in tbl_07_v1["rows"]
        if LW.is_eligible_row(r) and (
            r["engine"] == "XV"
            or not (v1_by_no.get(r["no"]) or {}).get("ok")
        )
    }
    print(f"\n[v2] Running held-out 07b4 XV + retried P1 rows ({len(target_07_nos)} rows; reusing {84 - len(target_07_nos)} v1 P1 ok rows)...")
    ann_07, rep_07 = LW.evaluate_rows(
        tbl_07_v1["rows"], LINUX_GIT, "07b4377bdbe7",
        cache_dir=CACHE_V2, out_dir=OUT / "eval_07b4_v2",
        key_file=KEY_FILE, prompt_path=LW.PROMPT_V2_PATH,
        mode="live", max_workers=3, filter_nos=target_07_nos, budget=200,
    )
    for r in ann_07:
        if r["no"] not in target_07_nos and v1_by_no.get(r["no"]):
            r["llm_witness"] = v1_by_no[r["no"]]
    TU.jdump(rep_07, OUT / "eval_07b4_v2_report.json")
    TU.jdump({**tbl_07_v1, "rows": ann_07}, OUT / "table_witness_v2_07b4377bdbe7.json")

    # 3. 97156 held-out: XV rows in mm/rmap.c (incl. folio_referenced_one f3c493d2f42b!)
    tbl_97 = TU.jload(CT / "pathproof_20261206/out/table_pathv2_97156a6c355c.json")
    nos_97_xv = {r["no"] for r in tbl_97["rows"] if r.get("file") == "mm/rmap.c" and r.get("engine") == "XV" and LW.is_eligible_row(r)}
    print(f"\n[v2] Running held-out 97156 mm/rmap.c XV rows ({len(nos_97_xv)} rows)...")
    _ann_97, rep_97 = LW.evaluate_rows(
        tbl_97["rows"], LINUX_GIT, "97156a6c355c",
        cache_dir=CACHE_V2, out_dir=OUT / "eval_97156_v2",
        key_file=KEY_FILE, prompt_path=LW.PROMPT_V2_PATH,
        mode="live", max_workers=3, filter_nos=nos_97_xv, budget=50,
    )
    TU.jdump(rep_97, OUT / "eval_97156_v2_report.json")
    print("97156 v2 XV summary:", rep_97["row_status_counts"])
    for d in rep_97["rows"]:
        print(f"  97156 no={d['no']:>3} {d['task']['func']} -> {d['status']} | {d['reason']}")

    # Print 07b4 v2 summary & status distribution
    all_st = Counter((r.get("llm_witness") or {}).get("status") for r in ann_07 if LW.is_eligible_row(r))
    print("\n=== 07b4 v2 Combined Eligible P1/XV Status Distribution ===")
    print(dict(all_st))
    print("\n--- All 07b4 v2 Demoted Rows (proven_protected + benign_temp_copy_compare) ---")
    for r in ann_07:
        lw = r.get("llm_witness") or {}
        if lw.get("status") in ("llm_proven_protected", "llm_benign_temp_copy_compare"):
            print(f"  [{lw['status']:28s}] no={r['no']:>3} {r['engine']}|{r['file']}|{r['func']}:{r['line']} | {lw.get('reason')}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "g0"
    if cmd == "g0":
        run_g0()
    elif cmd == "run":
        run_v2()
    else:
        raise SystemExit(f"unknown cmd: {cmd}")
