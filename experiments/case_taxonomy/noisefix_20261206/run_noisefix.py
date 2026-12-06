#!/usr/bin/env python3
"""noisefix_20261206 — Deterministic noise filter verification (G0-G3).

0 Kimi calls, 0 kernel builds, 0 modifications to historical experiment directories.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze")
sys.path.insert(0, str(ROOT))

from static_analyzer import go_checker as GC
from static_analyzer import noise_filter as NF
from static_analyzer import ranker as RK

EXP = ROOT / "experiments/case_taxonomy/noisefix_20261206"
OUT = EXP / "out"
OUT.mkdir(parents=True, exist_ok=True)
CT = ROOT / "experiments/case_taxonomy"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_rows(p: Path):
    d = json.loads(p.read_text(encoding="utf-8"))
    return d["rows"] if isinstance(d, dict) else d


def run_g0_fixtures():
    """G0: New noise_filter fixtures + existing 160 fixtures + legacy 0-diff."""
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"Fixture failed: {name}: {detail}")

    # 1. N1 pure SWAPFILE_CLUSTER suppressed
    r_n1 = {"no": 1, "engine": "ORD", "sig": "SWAPFILE_CLUSTER", "file": "mm/swapfile.c", "func": "foo"}
    h1 = NF.classify_noise(r_n1, mode="v1")
    check("N1_pure_swapfile_cluster", h1 and h1["noise_rule"] == "ORD_NON_ORDER_SWAP_CLUSTER")

    # 2. N1 whitespace/duplicate pipe token still caught
    r_n1b = {"no": 2, "engine": "ORD", "sig": " SWAPFILE_CLUSTER | SWAPFILE_CLUSTER "}
    h1b = NF.classify_noise(r_n1b, mode="v1")
    check("N1_dup_tokens", h1b and h1b["noise_rule"] == "ORD_NON_ORDER_SWAP_CLUSTER")

    # 3. N1 combo with real order macro MUST BE PRESERVED
    r_combo = {"no": 3, "engine": "ORD", "sig": "SWAPFILE_CLUSTER|SWAP_NR_ORDERS"}
    check("N1_preserve_combo", NF.classify_noise(r_combo, mode="v1") is None)

    # 4. Normal ORD macros MUST BE PRESERVED
    for sig in ("HPAGE_PMD_ORDER", "PMD_ORDER", "HPAGE_PMD_NR", "HPAGE_PUD_ORDER", "MAX_FOLIO_ORDER"):
        check(f"N1_preserve_{sig}", NF.classify_noise({"no": 4, "engine": "ORD", "sig": sig}, mode="v1") is None)

    # 5. Non-ORD engine with SWAPFILE_CLUSTER MUST NOT match N1
    check("N1_non_ord_preserved", NF.classify_noise({"no": 5, "engine": "WS", "sig": "SWAPFILE_CLUSTER"}, mode="v1") is None)

    # 6. N2 unmapped EC id:pfn->transform suppressed (both check="未映射" and rule_id=None/"UNMAPPED")
    r_n2a = {"no": 6, "engine": "EC", "check": "未映射", "rule_id": "UNMAPPED", "sig": "EC|PT|pmd_pfn|id:pfn→transform|pmd_pfn|组合 11|构建 riscv64_thp"}
    r_n2b = {"no": 7, "engine": "EC", "check": "未映射", "rule_id": None, "sig": "EC|PT|pud_pfn|id:pfn→transform|pud_pfn|组合 4|构建 riscv64_thp"}
    check("N2_unmapped_str", NF.classify_noise(r_n2a, mode="v1")["noise_rule"] == "EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM")
    check("N2_unmapped_none", NF.classify_noise(r_n2b, mode="v1")["noise_rule"] == "EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM")

    # 7. Mapped EC rules MUST BE PRESERVED (even if weird sig)
    for rid, sig in [
        ("EC-TR", "EC|SW|__swp_entry|截断:pfn|组合 4|构建 arm_lpae"),
        ("EC-BO", "EC|PT|pud_leaf|true→false|pud_leaf|组合 1|构建 riscv64_thp"),
        ("EC-BM", "EC|PT|pmd_mkinvalid|true→false|pmd_present|组合 12|构建 arm_lpae"),
        ("EC-CK", "EC|PT|pte_wrprotect|改变→保持|pte_dirty|组合 1|构建 loongarch"),
        ("EC-KC", "EC|PT|pud_mkyoung|保持→改变|pud_young|组合 1|构建 riscv64_thp"),
    ]:
        r_m = {"no": 8, "engine": "EC", "check": "资源状态失配", "rule_id": rid, "sig": sig}
        check(f"N2_preserve_{rid}", NF.classify_noise(r_m, mode="v1") is None)

    # 8. Unmapped EC with DIFFERENT shape (e.g. hypothetical new truncation shape) MUST NOT be silently dropped
    r_n2_other = {"no": 9, "engine": "EC", "check": "未映射", "rule_id": "UNMAPPED", "sig": "EC|PT|foo|截断:pfn|pmd_pfn|组合 1|构建 riscv64_thp"}
    check("N2_preserve_other_unmapped_shape", NF.classify_noise(r_n2_other, mode="v1") is None)

    # 9. mode="off" never filters anything
    check("mode_off_n1", NF.classify_noise(r_n1, mode="off") is None)
    check("mode_off_n2", NF.classify_noise(r_n2a, mode="off") is None)

    # 10. Invalid mode raises ValueError
    raised = False
    try:
        NF.classify_noise(r_n1, mode="bogus")
    except ValueError:
        raised = True
    check("invalid_mode_raises", raised)

    # 11. ranker mode="off" exact 0-diff vs condpol_20261204/out/ranked_queue.json (ws_t3_mode="legacy")
    df_rows = load_rows(CT / "condpol_20261204/out/table.json")
    old_rq = json.loads((CT / "condpol_20261204/out/ranked_queue.json").read_text(encoding="utf-8"))
    new_rq_off = RK.rank_table(df_rows, ws_t3_mode="legacy", noise_filter_mode="off")
    check("ranker_legacy_off_zero_diff", new_rq_off["ranked"] == old_rq["ranked"] and new_rq_off["t1_nos"] == old_rq["t1_nos"])

    # 12. Run existing legacy pure fixtures read-only (18 polarity + 91 sacore4)
    existing_runs = []
    spec_cp = importlib.util.spec_from_file_location("_ro_cp", str(CT / "condpol_20261204/run_condpol.py"))
    mod_cp = importlib.util.module_from_spec(spec_cp)
    spec_cp.loader.exec_module(mod_cp)
    n_pol, pol_fail = mod_cp._run_polarity_fixtures()
    check("legacy_polarity_18", not pol_fail and n_pol == 18, f"n={n_pol}, fail={pol_fail}")
    existing_runs.append({"suite": "condpol_polarity", "count": n_pol, "pass": not pol_fail})

    spec4 = importlib.util.spec_from_file_location("_ro_v4", str(CT / "sacore4_20261204/verify.py"))
    mod4 = importlib.util.module_from_spec(spec4)
    spec4.loader.exec_module(mod4)
    mod4.save = lambda _k, _v: None
    mod4.g0()
    check("legacy_sacore4_91", True)
    existing_runs.append({"suite": "sacore4_g0_91", "count": 91, "pass": True})

    # 13. Verify go_checker.py mode="off" produces identical count (301) to gocheck2_20261205
    go_off_dir = OUT / "_go_off_check"
    s_off = GC.generate_go_checkers(CT / "condpol_20261204/out/table.json", go_off_dir, rev="df2908090cda", noise_filter_mode="off")
    check("go_checker_off_301", s_off["total_checkers"] == 301 and "noise_filter" not in s_off)

    # 14. Verify pipeline.py CLI accepts --noise-filter off / v1
    cli_help = subprocess.run([sys.executable, "-m", "static_analyzer.pipeline", "--help"], capture_output=True, text=True, cwd=str(ROOT))
    check("pipeline_cli_flag", cli_help.returncode == 0 and "--noise-filter" in cli_help.stdout)

    return {"new_fixtures_count": len(checks), "all_pass": all(c["pass"] for c in checks), "existing_runs": existing_runs}


def run_g1_8versions():
    """G1: 8-version zero-loss & noise reduction replay."""
    versions = [
        ("df2908090cda", CT / "condpol_20261204/out/table.json"),
        ("6617da8fb565", CT / "pareval_ws_20261204/out/6617da8fb565/ablation/W0_Sk/table.json"),
        ("5c7388bcd59d", CT / "pareval_ws_20261204/out/5c7388bcd59d/ablation/W0_Sk/table.json"),
        ("97156a6c355c", CT / "pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json"),
        ("cd4a3ced4d1c", CT / "pareval_ws_20261204/out/cd4a3ced4d1c/ablation/W1_Sk/table.json"),
        ("1a087033a6ba", CT / "blindeval_20261205/out/1a087033a6ba/ablation/W1_v2_Sk/table.json"),
        ("121f9fd1c308", CT / "blindeval_20261205/out/121f9fd1c308/ablation/W1_v2_Sk/table.json"),
        ("07b4377bdbe7", CT / "blindeval_20261205/out/07b4377bdbe7/ablation/W1_v2_Sk/table.json"),
    ]

    df_bug_reg = json.loads((CT / "condpol_20261204/out/equal_budget_eval.json").read_text(encoding="utf-8"))["row_family_mapping"]
    df_bug_nos = {m["no"]: m["label"] for m in df_bug_reg}

    per_ver = {}
    all_checks_ok = True

    for rev, tpath in versions:
        rows = load_rows(tpath)
        rq_off = RK.rank_table(rows, ws_t3_mode="v2", noise_filter_mode="off")
        rq_v1 = RK.rank_table(rows, ws_t3_mode="v2", noise_filter_mode="v1")

        off_by_no = {x["no"]: x for x in rq_off["ranked"]}
        v1_by_no = {x["no"]: x for x in rq_v1["ranked"]}

        # Track Top 99 evictions and promotions
        off_top99 = {x["no"] for x in rq_off["ranked"] if x["rank"] <= 99}
        v1_top99 = {x["no"] for x in rq_v1["ranked"] if x["rank"] <= 99}
        evicted_top99 = sorted(off_top99 - v1_top99)
        promoted_top99 = sorted(v1_top99 - off_top99)

        promoted_details = [
            {
                "no": no,
                "old_rank": off_by_no[no]["rank"],
                "new_rank": v1_by_no[no]["rank"],
                "tier": v1_by_no[no]["tier"],
                "engine": v1_by_no[no]["engine"],
                "file": v1_by_no[no]["file"],
                "func": v1_by_no[no]["func"],
                "sig": v1_by_no[no]["sig"],
            }
            for no in promoted_top99
        ]
        evicted_details = [
            {
                "no": no,
                "old_rank": off_by_no[no]["rank"],
                "tier": off_by_no[no]["tier"],
                "engine": off_by_no[no]["engine"],
                "file": off_by_no[no]["file"],
                "func": off_by_no[no]["func"],
                "sig": off_by_no[no]["sig"],
            }
            for no in evicted_top99
        ]

        t1_exact = rq_v1["noise_filter"]["t1_preserved_exact"]
        if not t1_exact:
            all_checks_ok = False

        # Ground-truth preservation checks
        gt_checks = []
        if rev == "df2908090cda":
            for no, label in sorted(df_bug_nos.items()):
                present = no in v1_by_no
                old_r, new_r = off_by_no[no]["rank"], (v1_by_no[no]["rank"] if present else None)
                ok = present and new_r <= old_r
                gt_checks.append({"no": no, "label": label, "old_rank": old_r, "new_rank": new_r, "ok": ok})
                if not ok:
                    all_checks_ok = False
        elif rev == "97156a6c355c":
            for target_file, target_eng in [("kernel/crash_core.c", "WS"), ("mm/rmap.c", "XV")]:
                m_off = [x["rank"] for x in rq_off["ranked"] if x["file"] == target_file and x["engine"] == target_eng]
                m_v1 = [x["rank"] for x in rq_v1["ranked"] if x["file"] == target_file and x["engine"] == target_eng]
                ok = bool(m_v1) and min(m_v1) <= min(m_off)
                gt_checks.append({"target": f"{target_file}:{target_eng}", "old_rank": min(m_off), "new_rank": min(m_v1) if m_v1 else None, "ok": ok})
                if not ok:
                    all_checks_ok = False
        elif rev == "cd4a3ced4d1c":
            for target_file, target_eng in [("kernel/crash_core.c", "WS")]:
                m_off = [x["rank"] for x in rq_off["ranked"] if x["file"] == target_file and x["engine"] == target_eng]
                m_v1 = [x["rank"] for x in rq_v1["ranked"] if x["file"] == target_file and x["engine"] == target_eng]
                ok = bool(m_v1) and min(m_v1) <= min(m_off)
                gt_checks.append({"target": f"{target_file}:{target_eng}", "old_rank": min(m_off), "new_rank": min(m_v1) if m_v1 else None, "ok": ok})
                if not ok:
                    all_checks_ok = False
        elif rev == "07b4377bdbe7":
            m_off = [x["rank"] for x in rq_off["ranked"] if x["file"] == "mm/migrate_device.c" and x["engine"] == "P1"]
            m_v1 = [x["rank"] for x in rq_v1["ranked"] if x["file"] == "mm/migrate_device.c" and x["engine"] == "P1"]
            ok = bool(m_v1) and min(m_v1) == 15 and min(m_v1) <= min(m_off)
            gt_checks.append({"target": "mm/migrate_device.c:P1", "old_ranks": m_off[:2], "new_ranks": m_v1[:2], "ok": ok})
            if not ok:
                all_checks_ok = False

        # Save cleaned ranked_queue for df and 07b4
        if rev in ("df2908090cda", "07b4377bdbe7", "1a087033a6ba", "121f9fd1c308"):
            (OUT / f"ranked_v1_{rev}.json").write_text(json.dumps(rq_v1, indent=2, ensure_ascii=False), encoding="utf-8")

        per_ver[rev] = {
            "before_rows": rq_off["total_rows"],
            "after_rows": rq_v1["total_rows"],
            "suppressed_rows": rq_v1["noise_filter"]["suppressed_rows"],
            "suppressed_pct": round(100.0 * rq_v1["noise_filter"]["suppressed_rows"] / rq_off["total_rows"], 2),
            "by_rule": rq_v1["noise_filter"]["by_rule"],
            "t1_preserved_exact": t1_exact,
            "top99_evicted_count": len(evicted_details),
            "top99_evicted": evicted_details,
            "top99_promoted_count": len(promoted_details),
            "top99_promoted": promoted_details,
            "ground_truth_checks": gt_checks,
        }

    # Also verify cd4a with wdepth_rank v2 table (261 rows)
    cd4a_v2_path = CT / "wdepth_rank_20261205/out/cd4a3ced4d1c/table_ws_v2.json"
    if not cd4a_v2_path.exists():
        cd4a_v2_path = CT / "blindprep_20261205/out/replay/cd4a3ced4d1c/W1_v2_Sk/table.json"
    if cd4a_v2_path.exists():
        rows = load_rows(cd4a_v2_path)
        rq_off = RK.rank_table(rows, ws_t3_mode="v2", noise_filter_mode="off")
        rq_v1 = RK.rank_table(rows, ws_t3_mode="v2", noise_filter_mode="v1")
        gic_off = min(x["rank"] for x in rq_off["ranked"] if "irq-gic-v3-its" in str(x["file"]))
        gic_v1 = min(x["rank"] for x in rq_v1["ranked"] if "irq-gic-v3-its" in str(x["file"]))
        cc_off = min(x["rank"] for x in rq_off["ranked"] if x["file"] == "kernel/crash_core.c" and x["engine"] == "WS")
        cc_v1 = min(x["rank"] for x in rq_v1["ranked"] if x["file"] == "kernel/crash_core.c" and x["engine"] == "WS")
        per_ver["cd4a3ced4d1c_ws_v2"] = {
            "before_rows": rq_off["total_rows"],
            "after_rows": rq_v1["total_rows"],
            "suppressed_rows": rq_v1["noise_filter"]["suppressed_rows"],
            "by_rule": rq_v1["noise_filter"]["by_rule"],
            "gic_v3_its_rank": {"before": gic_off, "after": gic_v1},
            "crash_core_rank": {"before": cc_off, "after": cc_v1},
            "ok": gic_v1 <= gic_off and cc_v1 <= cc_off,
        }
        if not per_ver["cd4a3ced4d1c_ws_v2"]["ok"]:
            all_checks_ok = False

    return {"pass": all_checks_ok, "per_version": per_ver}


def run_g2_go_and_fp():
    """G2: Go Checker v2 real compilation with noise_filter_mode='v1' + Round 3 FP audit consistency."""
    go_results = {}
    go_ok = True
    for rev, tpath in [
        ("df2908090cda", CT / "condpol_20261204/out/table.json"),
        ("07b4377bdbe7", CT / "blindeval_20261205/out/07b4377bdbe7/ablation/W1_v2_Sk/table.json"),
    ]:
        gdir = OUT / f"go_checkers_{rev}_v1"
        summary = GC.generate_go_checkers(tpath, gdir, rev=rev, noise_filter_mode="v1")
        gofmt = subprocess.run(["gofmt", "-l", "."], cwd=str(gdir), capture_output=True, text=True)
        govet = subprocess.run(["go", "vet", "./..."], cwd=str(gdir), capture_output=True, text=True)
        gotest = subprocess.run(["go", "test", "./..."], cwd=str(gdir), capture_output=True, text=True)
        ok = (gofmt.returncode == 0 and gofmt.stdout.strip() == "" and govet.returncode == 0 and gotest.returncode == 0)
        if not ok:
            go_ok = False
        go_results[rev] = {
            "total_checkers": summary["total_checkers"],
            "noise_filter": summary.get("noise_filter"),
            "gofmt_clean": gofmt.returncode == 0 and gofmt.stdout.strip() == "",
            "go_vet_ok": govet.returncode == 0,
            "go_test_ok": gotest.returncode == 0,
            "go_test_out": gotest.stdout.strip(),
            "pass": ok,
        }

    # Check Round 3 blinded FP audit packets
    pkts = json.loads((CT / "blindeval_20261205/out/fp_blind_packets.json").read_text(encoding="utf-8"))["packets"]
    ra = {v["packet_id"]: v for v in json.loads((CT / "blindeval_20261205/out/fp_reviewer_a.json").read_text(encoding="utf-8"))["verdicts"]}
    sec = json.loads((CT / "blindeval_20261205/out/fp_secret_strata.json").read_text(encoding="utf-8"))["secret_map"]

    removed_verdicts = Counter()
    kept_by_stratum = {"top35": Counter(), "mid36_99": Counter(), "tail100p": Counter()}
    removed_by_stratum = {"top35": Counter(), "mid36_99": Counter(), "tail100p": Counter()}
    removed_list = []

    tbl_cache = {}
    for p in pkts:
        pid = p["packet_id"]
        info = sec[pid]
        rev = info["rev"]
        st = info["stratum"]
        vd = ra[pid]["verdict"]
        if rev not in tbl_cache:
            tbl_cache[rev] = load_rows(CT / f"blindeval_20261205/out/{rev}/ablation/W1_v2_Sk/table.json")
        matches = [
            r for r in tbl_cache[rev]
            if r["engine"] == p["engine"] and r["file"] == p["file"] and r["func"] == p["func"] and r["sig"] == p["sig"]
        ]
        nf_hit = NF.classify_noise(matches[0], mode="v1") if matches else None
        if nf_hit is not None:
            removed_verdicts[vd] += 1
            removed_by_stratum[st][vd] += 1
            removed_list.append({
                "packet_id": pid, "rev": rev, "stratum": st, "engine": p["engine"],
                "file": p["file"], "func": p["func"], "verdict": vd, "noise_rule": nf_hit["noise_rule"],
            })
        else:
            kept_by_stratum[st][vd] += 1

    # Pure precision of filter on blinded sample: 100% of removed must be 已被反证
    filter_precision_ok = (
        removed_verdicts.get("静态证据成立", 0) == 0
        and removed_verdicts.get("证据不足", 0) == 0
        and removed_verdicts.get("已被反证", 0) == len(removed_list)
        and len(removed_list) > 0
    )

    # Post-hoc diagnostic stratum rates among surviving sampled packets
    posthoc_strata = {}
    for st in ("top35", "mid36_99", "tail100p"):
        c = kept_by_stratum[st]
        tot = sum(c.values())
        posthoc_strata[st] = {
            "surviving_sampled": tot,
            "removed_fp_sampled": sum(removed_by_stratum[st].values()),
            "counts": dict(c),
            "posthoc_fp_rate": round(c.get("已被反证", 0) / tot, 4) if tot else None,
            "posthoc_valid_rate": round(c.get("静态证据成立", 0) / tot, 4) if tot else None,
            "posthoc_insuff_rate": round(c.get("证据不足", 0) / tot, 4) if tot else None,
        }

    return {
        "go_v2_builds": go_results,
        "go_all_pass": go_ok,
        "round3_fp_consistency": {
            "note": "事后诊断复盘（非新的独立盲抽样）：核验 N1+N2 对第 3 轮已冻结 54 个盲审包的命中精度",
            "removed_packets_count": len(removed_list),
            "removed_verdicts": dict(removed_verdicts),
            "zero_valid_or_insuff_removed": filter_precision_ok,
            "removed_packets": removed_list,
            "posthoc_surviving_by_stratum": posthoc_strata,
        },
        "pass": go_ok and filter_precision_ok,
    }


def run_g3_discipline():
    refs = json.loads((EXP / "frozen_refs_sha256.json").read_text(encoding="utf-8"))
    diffs = [r for r, h in refs.items() if sha256_file(ROOT / r) != h]
    head = subprocess.check_output(["git", "-C", "/root/repos/linux", "rev-parse", "--short=12", "HEAD"], text=True).strip()
    stat = subprocess.check_output(["git", "-C", "/root/repos/linux", "status", "-s"], text=True).strip()
    return {
        "live_kimi_calls": 0,
        "kernel_builds": 0,
        "frozen_refs_diffs": diffs,
        "linux_head": head,
        "linux_clean": stat == "",
        "pass": (len(diffs) == 0 and head == "df2908090cda" and stat == ""),
    }


def main():
    g0 = run_g0_fixtures()
    g1 = run_g1_8versions()
    g2 = run_g2_go_and_fp()
    g3 = run_g3_discipline()

    res = {
        "G0_fixtures_and_compat": g0,
        "G1_8versions_zero_loss": g1,
        "G2_go_v2_and_fp_consistency": g2,
        "G3_discipline": g3,
        "ALL_PASS": bool(g0["all_pass"] and g1["pass"] and g2["pass"] and g3["pass"]),
    }
    (EXP / "result.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Record code_sha256.txt
    code_files = [
        "static_analyzer/noise_filter.py",
        "static_analyzer/ranker.py",
        "static_analyzer/pipeline.py",
        "static_analyzer/go_checker.py",
        "static_analyzer/__init__.py",
        "experiments/case_taxonomy/noisefix_20261206/run_noisefix.py",
    ]
    lines = [f"{sha256_file(ROOT / f)}  {f}" for f in code_files]
    (EXP / "code_sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("=== G0 ===", json.dumps(g0, ensure_ascii=False))
    print("=== G1 SUMMARY ===")
    for rev, v in g1["per_version"].items():
        print(f"  {rev:18s}: {v['before_rows']} -> {v['after_rows']} (-{v['suppressed_rows']}) by_rule={v['by_rule']} top99_evicted={v.get('top99_evicted_count')}")
    print("=== 07b4 TOP99 PROMOTED 7 ROWS ===")
    for p in g1["per_version"]["07b4377bdbe7"]["top99_promoted"]:
        print(" ", p)
    print("=== G2 ===", json.dumps({
        "go_all_pass": g2["go_all_pass"],
        "go_counts": {k: v["total_checkers"] for k, v in g2["go_v2_builds"].items()},
        "removed_verdicts": g2["round3_fp_consistency"]["removed_verdicts"],
        "posthoc_strata": g2["round3_fp_consistency"]["posthoc_surviving_by_stratum"],
    }, ensure_ascii=False, indent=2))
    print("=== G3 ===", json.dumps(g3, ensure_ascii=False))
    print("ALL_PASS:", res["ALL_PASS"])
    if not res["ALL_PASS"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
