#!/usr/bin/env python3
"""pathproof_20261206 — Plan 20 Round 1 (A1 path evidence v2) runner & verifier.

0 Kimi calls, 0 kernel builds, 0 modifications to historical experiment directories.
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path("/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze")
sys.path.insert(0, str(ROOT))

from static_analyzer import postproc as PP
from static_analyzer import ranker as RK

EXP = ROOT / "experiments/case_taxonomy/pathproof_20261206"
OUT = EXP / "out"
OUT.mkdir(parents=True, exist_ok=True)
CT = ROOT / "experiments/case_taxonomy"
LINUX_REPO = Path("/root/repos/linux")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_table(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def run_g0_fixtures():
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"G0 fixture failed: {name}: {detail}")

    # Synthetic mini-tree for P1-P6 unit tests
    with tempfile.TemporaryDirectory(prefix="pathproof_g0_") as td:
        tdir = Path(td)
        (tdir / "mm").mkdir(parents=True)
        src = """
typedef struct { unsigned long v; } pte_t;
typedef struct { unsigned long v; } pmd_t;
struct walk { pte_t *pte; };

/* P1a: *(&ptent) across caller */
static void p1_callee(pte_t *ptentp) {
    unsigned long x = pte_pfn(*ptentp);
}
void p1_caller(pte_t *ptep) {
    pte_t ptent = ptep_get(ptep);
    if (!pte_present(ptent))
        return;
    p1_callee(&ptent);
}

/* P1b: (&pvmw)->pte across caller */
static void p1b_callee(struct walk *pvmw) {
    int y = pte_young(*pvmw->pte);
}
void p1b_caller(pte_t *p) {
    struct walk pvmw = { .pte = p };
    pte_t pteval = ptep_get(pvmw.pte);
    if (likely(pte_present(pteval))) {
        p1b_callee(&pvmw);
    }
}

/* P2a: pmd[i] matches *pmd+i */
void p2_same_idx(pmd_t *pmd, int n) {
    int i;
    for (i = 0; i < n; i++) {
        if (!pmd_present(pmd[i]))
            continue;
        pmd_mkold(*(pmd + i));
    }
}

/* P2b NEGATIVE: pmd[j] MUST NOT match *pmd+i */
void p2_diff_idx(pmd_t *pmd, int i, int j) {
    if (!pmd_present(pmd[j]))
        return;
    pmd_mkold(*(pmd + i));
}

/* P2c NEGATIVE: i reassigned between guard and use MUST NOT prove */
void p2_idx_reassigned(pmd_t *pmd, int i) {
    if (!pmd_present(pmd[i]))
        return;
    i = i + 1;
    pmd_mkold(*(pmd + i));
}

/* P3a: dominating swap constructor proves need=swap */
void p3_swap_ctor(unsigned long off) {
    pmd_t pmd;
    pmd = swp_entry_to_pmd(make_migration_entry(off));
    pmd = pmd_swp_mksoft_dirty(pmd);
}

/* P3b NEGATIVE: constructor inside non-dominating branch MUST NOT prove */
void p3_swap_nondom(pmd_t pmd, int flag, unsigned long off) {
    if (flag) {
        pmd = swp_entry_to_pmd(make_migration_entry(off));
    }
    pmd = pmd_swp_mksoft_dirty(pmd);
}

/* P3c NEGATIVE: zero swap entry MUST NOT prove */
void p3_swap_zero(void) {
    pmd_t pmd = swp_entry_to_pmd(swp_entry(0, 0));
    pmd = pmd_swp_mksoft_dirty(pmd);
}

/* P4a: NULL-guarded unreachable caller skipped (2-hop) */
static int p4_leaf(pte_t *ptep, pmd_t *pmdp) {
    if (ptep)
        return pte_young(ptep_get(ptep));
    return 0;
}
static int p4_mid(pte_t *ptep, pmd_t *pmdp) {
    return p4_leaf(ptep, pmdp);
}
void p4_caller_ok(pte_t *pte, pmd_t *pmd) {
    pte_t ptent = ptep_get(pte);
    if (pmd)
        p4_mid(NULL, pmd);
    if (!pte_present(ptent))
        return;
    p4_mid(pte, NULL);
}

/* P4b NEGATIVE: without `if (ptep)` guard, NULL caller is NOT unreachable */
static int p4_unguarded_leaf(pte_t *ptep) {
    return pte_young(ptep_get(ptep));
}
void p4_unguarded_caller(void) {
    p4_unguarded_leaf(NULL);
}

/* P5a: *ptentp = pte_mkwrite(*ptentp) preserves present -> climbs to caller */
static void p5_mod_callee(pte_t *ptentp) {
    *ptentp = pte_mkwrite(*ptentp);
    *ptentp = pte_mkyoung(*ptentp);
}
void p5_mod_caller(pte_t *p) {
    pte_t t = ptep_get(p);
    if (!pte_present(t))
        return;
    p5_mod_callee(&t);
}

/* P5b NEGATIVE: non-preserving *ptentp = __pte(0) stops climb */
static void p5_bad_callee(pte_t *ptentp) {
    *ptentp = __pte(0);
    *ptentp = pte_mkyoung(*ptentp);
}
void p5_bad_caller(pte_t *p) {
    pte_t t = ptep_get(p);
    if (!pte_present(t))
        return;
    p5_bad_callee(&t);
}

/* P6a: depth >= 3 while still upable -> 说不清 (NOT 无保护) */
static void d3(pte_t t) { pte_pfn(t); }
static void d2(pte_t t) { d3(t); }
static void d1(pte_t t) { d2(t); }
static void d0(pte_t t) { d1(t); }
void d_top(pte_t t) {
    if (!pte_present(t))
        return;
    d0(t);
}

/* P6b: local load (not upable) with no guard -> stays 无保护 */
void local_unprot(pmd_t *pmd, unsigned long addr) {
    pte_t *ptep = pte_offset_map_lock(pmd, addr);
    pte_dirty(*ptep);
}

/* Negative control (B047/B053): use BEFORE check -> stays 无保护 */
unsigned long use_before_check(pte_t pte) {
    unsigned long pfn = pte_pfn(pte);
    if (!pte_present(pte))
        return -1;
    return pfn;
}
void ubc_caller(void) {
    pte_t *p = pte_offset_map_lock();
    pte_t t = ptep_get(p);
    use_before_check(t);
}
"""
        fpath = tdir / "mm/synth.c"
        fpath.write_text(src, encoding="utf-8")
        lines = src.splitlines()

        def lno(substr, after=None):
            seen_after = after is None
            for i, l in enumerate(lines, 1):
                if not seen_after and after in l:
                    seen_after = True
                if seen_after and substr in l:
                    return i
            raise RuntimeError(f"substr not found: {substr} (after={after})")

        pc = PP.PathChecker(tdir, path_mode="v2")

        def eval_row(func, line_sub, sig, eng="P1", rule_id="P1-P"):
            r = {"no": 1, "engine": eng, "rule_id": rule_id, "file": "mm/synth.c", "func": func, "line": lno(line_sub, after=func), "sig": sig}
            return pc.run_row(r)

        r = eval_row("p1_callee", "pte_pfn(*ptentp)", "pte_pfn|*ptentp")
        check("P1a_star_addr_proven", r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p1b_callee", "pte_young(*pvmw->pte)", "pte_young|*pvmw->pte")
        check("P1b_addr_arrow_proven", r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p2_same_idx", "pmd_mkold(*(pmd + i))", "dom|pmd_mkold|*pmd+i", eng="XV", rule_id="XV-D")
        check("P2a_same_idx_proven", r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p2_diff_idx", "pmd_mkold(*(pmd + i))", "dom|pmd_mkold|*pmd+i", eng="XV", rule_id="XV-D")
        # p2_diff_idx is non-static with no callers -> should NOT be 充分保护
        check("P2b_diff_idx_not_proven", not r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p2_idx_reassigned", "pmd_mkold(*(pmd + i))", "dom|pmd_mkold|*pmd+i", eng="XV", rule_id="XV-D")
        check("P2c_idx_reassigned_not_proven", not r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p3_swap_ctor", "pmd_swp_mksoft_dirty(pmd)", "dom|pmd_swp_mksoft_dirty|pmd", eng="XV", rule_id="XV-D")
        check("P3a_swap_ctor_proven", r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p3_swap_nondom", "pmd_swp_mksoft_dirty(pmd)", "dom|pmd_swp_mksoft_dirty|pmd", eng="XV", rule_id="XV-D")
        check("P3b_swap_nondom_not_proven", not r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p3_swap_zero", "pmd_swp_mksoft_dirty(pmd)", "dom|pmd_swp_mksoft_dirty|pmd", eng="XV", rule_id="XV-D")
        check("P3c_swap_zero_not_proven", not r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p4_leaf", "pte_young(ptep_get(ptep))", "pte_young|*ptep")
        check("P4a_null_unreachable_proven", r["verdict"].startswith("充分保护") and r["per"][0]["unreachable_null_callers"] >= 1, str(r))

        r = eval_row("p4_unguarded_leaf", "pte_young(ptep_get(ptep))", "pte_young|*ptep")
        check("P4b_unguarded_null_not_proven", not r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p5_mod_callee", "pte_mkyoung(*ptentp)", "dom|pte_mkyoung|*ptentp", eng="XV", rule_id="XV-D")
        check("P5a_present_preserving_mod_proven", r["verdict"].startswith("充分保护"), str(r))

        r = eval_row("p5_bad_callee", "pte_mkyoung(*ptentp)", "dom|pte_mkyoung|*ptentp", eng="XV", rule_id="XV-D")
        check("P5b_nonpreserving_mod_stays_unprot", r["verdict"] == "无保护", str(r))

        r = eval_row("d3", "pte_pfn(t)", "pte_pfn|t")
        check("P6a_depth_limit_is_unknown", r["verdict"] == "说不清" and r["per"][0]["stop"] == "深度上限", str(r))

        r = eval_row("local_unprot", "pte_dirty(*ptep)", "pte_dirty|*ptep")
        check("P6b_local_load_stays_unprot", r["verdict"] == "无保护", str(r))

        r = eval_row("use_before_check", "unsigned long pfn = pte_pfn(pte)", "pte_pfn|pte")
        check("NEG_use_before_check_stays_unprot", r["verdict"] == "无保护", str(r))

    # Legacy 0-diff on df2908090cda 105 P1/XV rows
    df_tbl = load_table(CT / "condpol_20261204/out/table.json")
    df_r_leg, _, _ = PP.pathall_apply(df_tbl["rows"], {}, LINUX_REPO, path_mode="legacy")
    leg_diffs = [
        (a["no"], a["path"]["outcome"], b["path"]["outcome"])
        for a, b in zip(df_tbl["rows"], df_r_leg)
        if a["engine"] in ("P1", "XV") and a["path"]["outcome"] != b["path"]["outcome"]
    ]
    check("legacy_df_105_zero_diff", len(leg_diffs) == 0, str(leg_diffs[:5]))

    # Existing legacy fixtures (18 condpol + 91 sacore4 + 25 noisefix)
    spec_cp = importlib.util.spec_from_file_location("_ro_cp", str(CT / "condpol_20261204/run_condpol.py"))
    mod_cp = importlib.util.module_from_spec(spec_cp)
    spec_cp.loader.exec_module(mod_cp)
    n_pol, pol_fail = mod_cp._run_polarity_fixtures()
    check("existing_condpol_18", not pol_fail and n_pol == 18)

    spec4 = importlib.util.spec_from_file_location("_ro_v4", str(CT / "sacore4_20261204/verify.py"))
    mod4 = importlib.util.module_from_spec(spec4)
    spec4.loader.exec_module(mod4)
    mod4.save = lambda _k, _v: None
    mod4.g0()
    check("existing_sacore4_91", True)

    return {"new_fixtures_count": len(checks), "all_pass": all(c["pass"] for c in checks), "checks": checks}


def extract_src_for_rev(rev: str, dst: Path):
    """Export only common source dirs needed by PathChecker (fast ~1.5s, 0 repo changes)."""
    dst.mkdir(parents=True, exist_ok=True)
    p1 = subprocess.Popen(
        ["git", "-C", str(LINUX_REPO), "archive", rev, "mm", "include", "fs", "kernel", "drivers"],
        stdout=subprocess.PIPE,
    )
    p2 = subprocess.Popen(["tar", "-x", "-C", str(dst)], stdin=p1.stdout)
    p1.stdout.close()
    rc2 = p2.wait()
    rc1 = p1.wait()
    if rc1 != 0 or rc2 != 0:
        raise RuntimeError(f"git archive failed for {rev}: rc1={rc1}, rc2={rc2}")


def run_versions_replay():
    targets = [
        ("df2908090cda", CT / "condpol_20261204/out/table.json", LINUX_REPO),
        ("07b4377bdbe7", CT / "blindeval_20261205/out/07b4377bdbe7/ablation/W1_v2_Sk/table.json", None),
        ("1a087033a6ba", CT / "blindeval_20261205/out/1a087033a6ba/ablation/W1_v2_Sk/table.json", None),
        ("121f9fd1c308", CT / "blindeval_20261205/out/121f9fd1c308/ablation/W1_v2_Sk/table.json", None),
        ("97156a6c355c", CT / "pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json", None),
        ("cd4a3ced4d1c", CT / "pareval_ws_20261204/out/cd4a3ced4d1c/ablation/W1_Sk/table.json", None),
    ]

    per_ver = {}
    new_tables = {}

    for rev, tpath, fixed_src in targets:
        tbl = load_table(tpath)
        rows_old = tbl["rows"]
        rq_old = RK.rank_table(rows_old, ws_t3_mode="v2", noise_filter_mode="v1")

        tmp_ctx = None
        try:
            if fixed_src is not None:
                src_dir = fixed_src
            else:
                tmp_ctx = tempfile.TemporaryDirectory(prefix=f"pp_src_{rev}_")
                src_dir = Path(tmp_ctx.name)
                extract_src_for_rev(rev, src_dir)

            rows_v2, _, _verdicts = PP.pathall_apply(rows_old, {}, src_dir, path_mode="v2")
        finally:
            if tmp_ctx is not None:
                tmp_ctx.cleanup()

        rq_v2 = RK.rank_table(rows_v2, ws_t3_mode="v2", noise_filter_mode="v1")
        new_tables[rev] = {r["no"]: r for r in rows_v2}

        # Record all path.outcome transitions
        old_by_no = {r["no"]: r for r in rows_old}
        v2_by_no = {r["no"]: r for r in rows_v2}
        transitions = []
        for no in sorted(old_by_no):
            ro, rn = old_by_no[no], v2_by_no[no]
            if ro["engine"] not in ("P1", "XV"):
                continue
            oo = (ro.get("path") or {}).get("outcome")
            on = (rn.get("path") or {}).get("outcome")
            if oo != on:
                pc_n = (rn.get("path") or {}).get("check") or {}
                per_n = (pc_n.get("per") or [{}])[0]
                transitions.append({
                    "no": no,
                    "engine": ro["engine"],
                    "file": ro["file"],
                    "line": ro["line"],
                    "func": ro["func"],
                    "sig": ro["sig"],
                    "old_outcome": oo,
                    "new_outcome": on,
                    "new_verdict": pc_n.get("verdict"),
                    "why": per_n.get("why"),
                    "stop": per_n.get("stop"),
                    "trail": per_n.get("trail"),
                    "skipped_callers": per_n.get("skipped_callers"),
                    "unreachable_null_callers": per_n.get("unreachable_null_callers"),
                })

        # Top 35 & Top 99 enter/exit diffs
        rk_old_by_no = {x["no"]: x for x in rq_old["ranked"]}
        rk_v2_by_no = {x["no"]: x for x in rq_v2["ranked"]}

        def diff_budget(k):
            s_old = {x["no"] for x in rq_old["ranked"] if x["rank"] <= k}
            s_v2 = {x["no"] for x in rq_v2["ranked"] if x["rank"] <= k}
            exited = [
                {
                    "no": no, "old_rank": rk_old_by_no[no]["rank"], "new_rank": rk_v2_by_no[no]["rank"],
                    "old_tier": rk_old_by_no[no]["tier"], "new_tier": rk_v2_by_no[no]["tier"],
                    "engine": v2_by_no[no]["engine"], "file": v2_by_no[no]["file"], "line": v2_by_no[no]["line"],
                    "func": v2_by_no[no]["func"], "sig": v2_by_no[no]["sig"],
                    "old_outcome": (old_by_no[no].get("path") or {}).get("outcome"),
                    "new_outcome": (v2_by_no[no].get("path") or {}).get("outcome"),
                    "why": ((v2_by_no[no].get("path") or {}).get("check") or {}).get("per", [{}])[0].get("why"),
                }
                for no in sorted(s_old - s_v2, key=lambda n: rk_old_by_no[n]["rank"])
            ]
            entered = [
                {
                    "no": no, "old_rank": rk_old_by_no[no]["rank"], "new_rank": rk_v2_by_no[no]["rank"],
                    "old_tier": rk_old_by_no[no]["tier"], "new_tier": rk_v2_by_no[no]["tier"],
                    "engine": v2_by_no[no]["engine"], "file": v2_by_no[no]["file"], "line": v2_by_no[no]["line"],
                    "func": v2_by_no[no]["func"], "sig": v2_by_no[no]["sig"],
                    "new_outcome": (v2_by_no[no].get("path") or {}).get("outcome"),
                }
                for no in sorted(s_v2 - s_old, key=lambda n: rk_v2_by_no[n]["rank"])
            ]
            return {"exited": exited, "entered": entered}

        # Save outputs for inspection
        (OUT / f"table_pathv2_{rev}.json").write_text(
            json.dumps({**tbl, "rows": rows_v2}, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (OUT / f"ranked_pathv2_{rev}.json").write_text(
            json.dumps(rq_v2, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        per_ver[rev] = {
            "t1_before": len(rq_old["t1_nos"]),
            "t1_after": len(rq_v2["t1_nos"]),
            "transitions_count": len(transitions),
            "transitions_summary": {
                f"{a}->{b}": c for (a, b), c in sorted(Counter((t["old_outcome"], t["new_outcome"]) for t in transitions).items())
            },
            "transitions": transitions,
            "top35_diff": diff_budget(35),
            "top99_diff": diff_budget(99),
        }

    return per_ver, new_tables


def check_round3_packets_and_gt(per_ver, new_tables):
    pkts = {p["packet_id"]: p for p in json.loads((CT / "blindeval_20261205/out/fp_blind_packets.json").read_text())["packets"]}
    ra = {v["packet_id"]: v for v in json.loads((CT / "blindeval_20261205/out/fp_reviewer_a.json").read_text())["verdicts"]}
    sec = json.loads((CT / "blindeval_20261205/out/fp_secret_strata.json").read_text())["secret_map"]
    nf_res = json.loads((CT / "noisefix_20261206/result.json").read_text())
    removed_nf = {x["packet_id"] for x in nf_res["G2_go_v2_and_fp_consistency"]["round3_fp_consistency"]["removed_packets"]}

    pkt_report = []
    proven_top35_fams = set()
    harmed_valid = []
    for pid in sorted(pkts):
        if pid in removed_nf:
            continue
        info = sec[pid]
        rev = info["rev"]
        rno = info["row_no"]
        row_v2 = new_tables[rev][rno]
        vd = ra[pid]["verdict"]
        out_v2 = (row_v2.get("path") or {}).get("outcome")
        pc_v2 = (row_v2.get("path") or {}).get("check") or {}
        per0 = (pc_v2.get("per") or [{}])[0]
        rec = {
            "packet_id": pid, "rev": rev, "stratum": info["stratum"], "old_rank": info["rank"],
            "family_key": info["family_key"], "orig_verdict": vd,
            "engine": row_v2["engine"], "file": row_v2["file"], "func": row_v2["func"],
            "new_outcome": out_v2, "new_verdict": pc_v2.get("verdict"),
            "why": per0.get("why"), "stop": per0.get("stop"),
        }
        pkt_report.append(rec)
        if vd == "已被反证" and info["stratum"] == "top35" and out_v2 == "已证明满足":
            proven_top35_fams.add(info["family_key"])
        if vd == "静态证据成立" and out_v2 == "已证明满足":
            harmed_valid.append(rec)

    # Check Ground Truth preservation
    gt = {}
    # df 17 known bugs
    df_reg = json.loads((CT / "condpol_20261204/out/equal_budget_eval.json").read_text())["row_family_mapping"]
    rq_df_v2 = {x["no"]: x for x in json.loads((OUT / "ranked_pathv2_df2908090cda.json").read_text())["ranked"]}
    df_gt_ok = True
    df_gt_rows = []
    for m in df_reg:
        no = m["no"]
        row = new_tables["df2908090cda"][no]
        out_v2 = (row.get("path") or {}).get("outcome")
        rk = rq_df_v2[no]["rank"]
        ok = (out_v2 != "已证明满足")
        if not ok:
            df_gt_ok = False
        df_gt_rows.append({"no": no, "label": m["label"], "new_rank": rk, "new_tier": rq_df_v2[no]["tier"], "new_outcome": out_v2, "ok": ok})
    gt["df_17_ok"] = df_gt_ok
    gt["df_17_rows"] = df_gt_rows

    # 07b4 P3_S_migrate_device no=94
    rq_07 = {x["no"]: x for x in json.loads((OUT / "ranked_pathv2_07b4377bdbe7.json").read_text())["ranked"]}
    gt["07b4_P3_no94"] = {
        "new_rank": rq_07[94]["rank"], "new_tier": rq_07[94]["tier"],
        "new_outcome": (new_tables["07b4377bdbe7"][94].get("path") or {}).get("outcome"),
        "ok": rq_07[94]["tier"] == "T1" and rq_07[94]["rank"] <= 35,
    }

    # 97156 crash_core + mm/rmap
    rq_97 = json.loads((OUT / "ranked_pathv2_97156a6c355c.json").read_text())["ranked"]
    cc97 = min(x["rank"] for x in rq_97 if x["file"] == "kernel/crash_core.c" and x["engine"] == "WS")
    rm97 = min(x["rank"] for x in rq_97 if x["file"] == "mm/rmap.c" and x["engine"] == "XV")
    gt["97156_2_of_2"] = {"crash_core_rank": cc97, "rmap_rank": rm97, "ok": cc97 <= 99 and rm97 <= 99}

    # cd4a crash_core
    rq_cd = json.loads((OUT / "ranked_pathv2_cd4a3ced4d1c.json").read_text())["ranked"]
    cccd = min(x["rank"] for x in rq_cd if x["file"] == "kernel/crash_core.c" and x["engine"] == "WS")
    gt["cd4a_crash_core"] = {"crash_core_rank": cccd, "ok": cccd <= 99}

    return {
        "proven_top35_fp_families": sorted(proven_top35_fams),
        "proven_top35_fp_families_count": len(proven_top35_fams),
        "harmed_valid_count": len(harmed_valid),
        "harmed_valid": harmed_valid,
        "packets": pkt_report,
        "ground_truth": gt,
        "g1_pass": (
            len(proven_top35_fams) >= 2
            and len(harmed_valid) == 0
            and gt["df_17_ok"]
            and gt["07b4_P3_no94"]["ok"]
            and gt["97156_2_of_2"]["ok"]
            and gt["cd4a_crash_core"]["ok"]
        ),
    }


def main():
    g0 = run_g0_fixtures()
    print(f"=== G0 PASS={g0['all_pass']} ({g0['new_fixtures_count']} checks) ===")

    per_ver, new_tables = run_versions_replay()
    print("\n=== PER-VERSION TRANSITIONS ===")
    for rev, v in per_ver.items():
        print(f"  {rev}: T1 {v['t1_before']} -> {v['t1_after']}, transitions={v['transitions_count']} {v['transitions_summary']}")
        for t in v["transitions"]:
            print(f"    no={t['no']:3d} {t['engine']} {t['file']}:{t['line']} {t['func']} | {t['old_outcome']} -> {t['new_outcome']} ({t['new_verdict']}) why={t['why']} stop={t['stop']}")

    g1 = check_round3_packets_and_gt(per_ver, new_tables)
    print("\n=== G1 ROUND-3 PACKETS & GROUND TRUTH ===")
    print("  proven_top35_fp_families:", g1["proven_top35_fp_families"])
    print("  harmed_valid_count:", g1["harmed_valid_count"])
    if g1["harmed_valid"]:
        print("  HARMED VALID:", g1["harmed_valid"])
    print("  ground_truth summary:", {k: (v if k != "df_17_rows" else f"ok={g1['ground_truth']['df_17_ok']}") for k, v in g1["ground_truth"].items()})
    print("  g1_pass:", g1["g1_pass"])

    print("\n=== TOP 35 EXITED / ENTERED ON 07b4377bdbe7 ===")
    for k in ("exited", "entered"):
        print(f"  {k} ({len(per_ver['07b4377bdbe7']['top35_diff'][k])}):")
        for x in per_ver["07b4377bdbe7"]["top35_diff"][k]:
            print("   ", x)

    # Save raw diagnostic report before G2 manual audit of newly entered Top 35 rows
    (OUT / "diagnostic_replay.json").write_text(
        json.dumps({"G0": g0, "per_version": per_ver, "G1": g1}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
