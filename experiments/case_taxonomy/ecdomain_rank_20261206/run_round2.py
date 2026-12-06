#!/usr/bin/env python3
"""ecdomain_rank_20261206 — Plan 20 Round 2 (A2 EC domain/contract + A3 evidence-driven ranking).

0 Kimi calls, 0 kernel builds, 0 modifications to historical experiment directories.
Runs decoupled 4-arm ablation: Baseline (path_v2 + NF v1 + R_v2), A2-only, A3-only, A2+A3.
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

from static_analyzer import ec_domain as ED
from static_analyzer import noise_filter as NF
from static_analyzer import ranker as RK

CT = ROOT / "experiments/case_taxonomy"
EXP = CT / "ecdomain_rank_20261206"
OUT = EXP / "out"
OUT.mkdir(parents=True, exist_ok=True)
EC_R10 = Path("/root/work/ec_cache/r10")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_g0_fixtures():
    checks = []

    def check(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"G0 failed: {name}: {detail}")

    # Synthetic EC archive index
    idx = {
        "by_sig": {
            "EC|PT|pfn_pte|截断:pfn|组合 89|构建 riscv64_thp": {
                "builds": ["riscv64_thp"], "example": "PT|pfn_pte|PAGE_COPY_EXEC|-|pte_pfn",
                "example_deviant": "idlow:pfn:44", "repro": {},
            },
            "EC|SW|__swp_entry|截断:offset|组合 48|构建 ppc44x": {
                "builds": ["ppc44x"], "example": "SW|public|...|softleaf_to_pte",
                "example_deviant": "idlow:offset:24", "repro": {"复现": 48},
            },
            "EC|SW|__swp_entry|截断:offset|组合 48|构建 arm_lpae": {
                "builds": ["arm_lpae"], "example": "SW|public|...|softleaf_to_pte",
                "example_deviant": "idlow:offset:24", "repro": {"复现": 48},
            },
            "EC|PT|pud_mkold|false→true|pud_present|组合 1|构建 ppc64le": {
                "builds": ["ppc64le"], "example": "PT|pfn_pud>pud_mkhuge|PAGE_NONE|pud_mkold|pud_present",
                "example_deviant": "const:1", "repro": {},
            },
            "EC|PT|pud_leaf|true→false|pud_leaf|组合 1|构建 riscv64_thp": {
                "builds": ["riscv64_thp"], "example": "PT|pfn_pud>pud_mkhuge|PAGE_NONE|-|pud_leaf",
                "example_deviant": "const:0", "repro": {},
            },
            "EC|PT|pte_wrprotect|改变→保持|pte_write|组合 3|构建 x86_64": {
                "builds": ["x86_64"], "example": "PT|pfn_pte|PAGE_COPY|pte_wrprotect|pte_write",
                "example_deviant": "const:0", "repro": {},
            },
            "EC|PT|pte_wrprotect|改变→保持|pte_write|组合 3|构建 badarch": {
                "builds": ["badarch"], "example": "PT|pfn_pte|PAGE_KERNEL|pte_wrprotect|pte_write",
                "example_deviant": "const:1", "repro": {},
            },
            "EC|PT|pte_mkdirty|改变→保持|pte_dirty|组合 3|构建 mips32": {
                "builds": ["mips32"], "example": "PT|pfn_pte|PAGE_KERNEL|pte_mkdirty|pte_dirty",
                "example_deviant": "const:other", "repro": {},
            },
            "EC|PT|pmd_pfn|id:pfn→transform|pmd_pfn|组合 11|构建 riscv64_thp": {
                "builds": ["riscv64_thp"], "repro": {},
            },
            "EC|PT|pmd_pfn|id:pfn→transform|pmd_pfn|组合 11|构建 bad_repro": {
                "builds": ["bad_repro"], "repro": {"复现": 1},
            },
        },
        "page_shift": {"riscv64_thp": 12, "ppc44x": 12, "arm_lpae": 12, "ppc64le": 16, "x86_64": 12, "mips32": 12},
    }

    # E1: riscv64_thp 44 >= 56-12 suppressed; ppc44x 24 >= 36-12 suppressed; arm_lpae 24 < 40-12 PRESERVED!
    e_rv = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-TR", "sig": "EC|PT|pfn_pte|截断:pfn|组合 89|构建 riscv64_thp", "evidence": [{}]}, ec_index=idx)
    check("E1_riscv64_44_suppressed", e_rv["suppressed"] and e_rv["rule_id"] == "EC_PHYS_DOMAIN_NO_TRUNC", str(e_rv))

    e_ppc = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-TR", "sig": "EC|SW|__swp_entry|截断:offset|组合 48|构建 ppc44x", "evidence": [{}]}, ec_index=idx)
    check("E1_ppc44x_24_suppressed", e_ppc["suppressed"] and e_ppc["rule_id"] == "EC_PHYS_DOMAIN_NO_TRUNC", str(e_ppc))

    e_arm = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-TR", "sig": "EC|SW|__swp_entry|截断:offset|组合 48|构建 arm_lpae", "evidence": [{}]}, ec_index=idx)
    check("E1_arm_lpae_24_preserved", (not e_arm["suppressed"]) and e_arm["ec_tier"] == "evidenced_contract", str(e_arm))

    # E2: ppc64le PAGE_NONE false->true pud_present suppressed; riscv64_thp PAGE_NONE true->false pud_leaf PRESERVED!
    e_p64 = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-BM", "sig": "EC|PT|pud_mkold|false→true|pud_present|组合 1|构建 ppc64le", "evidence": [{}]}, ec_index=idx)
    check("E2_ppc64le_protnone_present_suppressed", e_p64["suppressed"] and e_p64["rule_id"] == "EC_PROTNONE_PRESENT_CONTRACT", str(e_p64))

    e_pud = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-BO", "sig": "EC|PT|pud_leaf|true→false|pud_leaf|组合 1|构建 riscv64_thp", "evidence": [{}]}, ec_index=idx)
    check("E2_riscv_pud_leaf_preserved", (not e_pud["suppressed"]) and e_pud["ec_tier"] == "evidenced_contract", str(e_pud))

    # E3: x86 wrprotect const:0 suppressed; badarch wrprotect const:1 PRESERVED!
    e_x86 = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-CK", "sig": "EC|PT|pte_wrprotect|改变→保持|pte_write|组合 3|构建 x86_64", "evidence": [{}]}, ec_index=idx)
    check("E3_x86_wrprotect_const0_suppressed", e_x86["suppressed"] and e_x86["rule_id"] == "EC_CLEARING_POSTCOND_SATISFIED", str(e_x86))

    e_bad = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-CK", "sig": "EC|PT|pte_wrprotect|改变→保持|pte_write|组合 3|构建 badarch", "evidence": [{}]}, ec_index=idx)
    check("E3_wrprotect_const1_preserved", not e_bad["suppressed"], str(e_bad))

    # E4/E5: ev==0 -> no_common_consumer (NOT suppressed); const:other -> arch_encoding_diff_only (NOT suppressed)
    e_noev = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-CK", "sig": "EC|PT|pte_mkexec|改变→保持|pte_exec|组合 1|构建 hexagon", "evidence": []}, ec_index=idx)
    check("E4_no_common_consumer", (not e_noev["suppressed"]) and e_noev["ec_tier"] == "no_common_consumer", str(e_noev))

    e_mips = ED.evaluate_ec_row({"engine": "EC", "rule_id": "EC-CK", "sig": "EC|PT|pte_mkdirty|改变→保持|pte_dirty|组合 3|构建 mips32", "evidence": [{}]}, ec_index=idx)
    check("E5_arch_encoding_diff_only", (not e_mips["suppressed"]) and e_mips["ec_tier"] == "arch_encoding_diff_only", str(e_mips))

    # Tightened N2: pmd_pfn with empty repro suppressed; pte_pfn NOT suppressed; pmd_pfn with non-empty repro NOT suppressed!
    n2_ok = NF.classify_noise({"engine": "EC", "check": "未映射", "rule_id": "UNMAPPED", "sig": "EC|PT|pmd_pfn|id:pfn→transform|pmd_pfn|组合 11|构建 riscv64_thp"}, mode="v1", ec_index=idx)
    check("N2_tight_pmd_pfn_empty_repro", n2_ok is not None)

    n2_pte = NF.classify_noise({"engine": "EC", "check": "未映射", "rule_id": "UNMAPPED", "sig": "EC|PT|pte_pfn|id:pfn→transform|pte_pfn|组合 11|构建 riscv64_thp"}, mode="v1", ec_index=idx)
    check("N2_tight_pte_pfn_preserved", n2_pte is None)

    n2_rep = NF.classify_noise({"engine": "EC", "check": "未映射", "rule_id": "UNMAPPED", "sig": "EC|PT|pmd_pfn|id:pfn→transform|pmd_pfn|组合 11|构建 bad_repro"}, mode="v1", ec_index=idx)
    check("N2_tight_nonempty_repro_preserved", n2_rep is None)

    # A3 ordering: evidenced_contract EC & measured WS ahead of unknown P1 ahead of arch_encoding_diff_only EC ahead of proved P1
    synth = [
        {"no": 1, "engine": "P1", "path": {"outcome": "已证明满足"}, "properties": [{"n_need": 0}]},
        {"no": 2, "engine": "EC", "rule_id": "EC-CK", "sig": "EC|PT|pte_mkdirty|改变→保持|pte_dirty|组合 3|构建 mips32", "evidence": [{}], "ec_domain": {"ec_tier": "arch_encoding_diff_only"}},
        {"no": 3, "engine": "P1", "path": {"outcome": "未知"}, "properties": [{"n_need": 1}]},
        {"no": 4, "engine": "EC", "rule_id": "EC-TR", "sig": "EC|SW|__swp_entry|截断:offset|组合 48|构建 arm_lpae", "evidence": [{}], "ec_domain": {"ec_tier": "evidenced_contract"}},
        {"no": 5, "engine": "WS", "各架构的处理": {"状态": "有"}, "properties": [], "evidence": [{"mode": "arm"}]},
    ]
    rk3 = RK.rank_table(synth, rank_mode="v3")
    check("A3_evidence_ordering", [x["no"] for x in rk3["ranked"]] == [5, 4, 3, 2, 1], str([x["no"] for x in rk3["ranked"]]))

    # Legacy 0-diff vs condpol_20261204
    df_rows = json.loads((CT / "condpol_20261204/out/table.json").read_text())["rows"]
    cp_old = json.loads((CT / "condpol_20261204/out/ranked_queue.json").read_text())
    cp_now = RK.rank_table(df_rows, ws_t3_mode="legacy", noise_filter_mode="off", ec_domain_mode="off", rank_mode="v2")
    check("legacy_condpol_zero_diff", cp_now["ranked"] == cp_old["ranked"] and cp_now["t1_nos"] == cp_old["t1_nos"])

    # Existing legacy fixture suites (18 condpol + 91 sacore4)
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

    return {"new_fixtures_count": len(checks), "all_pass": all(c["pass"] for c in checks)}


def ec_archive_for_rev(rev: str):
    if rev == "df2908090cda":
        return EC_R10 / "df2908090cda368b01ff43709f51890076c56157.json"
    return EC_R10 / f"p_{rev}"


def run_ablation_6_versions():
    revs = ["df2908090cda", "07b4377bdbe7", "1a087033a6ba", "121f9fd1c308", "97156a6c355c", "cd4a3ced4d1c"]
    arms = {
        "base":     {"ec_domain_mode": "off", "rank_mode": "v2"},
        "A2_only":  {"ec_domain_mode": "v1",  "rank_mode": "v2"},
        "A3_only":  {"ec_domain_mode": "off", "rank_mode": "v3"},
        "A2_A3":    {"ec_domain_mode": "v1",  "rank_mode": "v3"},
    }

    per_ver = {}
    for rev in revs:
        tpath = CT / f"pathproof_20261206/out/table_pathv2_{rev}.json"
        rows = json.loads(tpath.read_text(encoding="utf-8"))["rows"]
        ec_idx = ED.load_ec_archive_index(ec_archive_for_rev(rev), rev=rev)

        arm_out = {}
        for aname, kw in arms.items():
            rq = RK.rank_table(
                rows,
                ws_t3_mode="v2",
                noise_filter_mode="v1",
                ec_index=ec_idx,
                **kw,
            )
            (OUT / f"ranked_{rev}_{aname}.json").write_text(
                json.dumps(rq, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            arm_out[aname] = rq

        # Record summary stats per arm
        base_q = arm_out["base"]
        comb_q = arm_out["A2_A3"]
        base_by_no = {x["no"]: x for x in base_q["ranked"]}
        comb_by_no = {x["no"]: x for x in comb_q["ranked"]}

        def diff_k(k):
            s0 = {x["no"] for x in base_q["ranked"] if x["rank"] <= k}
            s1 = {x["no"] for x in comb_q["ranked"] if x["rank"] <= k}
            exited = [
                {
                    "no": no, "old_rank": base_by_no[no]["rank"],
                    "new_rank": comb_by_no[no]["rank"] if no in comb_by_no else None,
                    "suppressed": no not in comb_by_no,
                    "engine": base_by_no[no]["engine"], "file": base_by_no[no]["file"],
                    "line": base_by_no[no]["line"], "func": base_by_no[no]["func"], "sig": base_by_no[no]["sig"],
                }
                for no in sorted(s0 - s1, key=lambda n: base_by_no[n]["rank"])
            ]
            entered = [
                {
                    "no": no, "old_rank": base_by_no[no]["rank"], "new_rank": comb_by_no[no]["rank"],
                    "tier": comb_by_no[no]["tier"],
                    "engine": comb_by_no[no]["engine"], "file": comb_by_no[no]["file"],
                    "line": comb_by_no[no]["line"], "func": comb_by_no[no]["func"], "sig": comb_by_no[no]["sig"],
                }
                for no in sorted(s1 - s0, key=lambda n: comb_by_no[n]["rank"])
            ]
            return {"exited": exited, "entered": entered}

        # Check key EC real bugs & ground truth in A2+A3
        key_hits = {}
        for x in comb_q["ranked"]:
            if x["engine"] == "EC" and x["func"] == "__swp_entry" and "arm_lpae" in str(x["sig"]):
                key_hits["arm_lpae_swp_entry"] = x["rank"]
            if x["engine"] == "EC" and x["func"] == "pud_leaf" and "riscv64_thp" in str(x["sig"]):
                key_hits["riscv_pud_leaf"] = x["rank"]
            if x["engine"] == "EC" and x["func"] == "pmd_mkinvalid" and "riscv64" in str(x["sig"]):
                key_hits.setdefault("riscv_pmd_mkinvalid", []).append(x["rank"])
            if x["engine"] == "EC" and x["func"] == "pmd_mkinvalid" and "arm_lpae" in str(x["sig"]):
                key_hits.setdefault("arm_lpae_pmd_mkinvalid", []).append(x["rank"])
            if rev == "07b4377bdbe7" and x["no"] == 94:
                key_hits["P3_S_migrate_device"] = x["rank"]
            if rev == "97156a6c355c" and x["file"] == "kernel/crash_core.c" and x["engine"] == "WS":
                key_hits["crash_core"] = min(key_hits.get("crash_core", 999), x["rank"])
            if rev == "97156a6c355c" and x["file"] == "mm/rmap.c" and x["engine"] == "XV":
                key_hits["rmap"] = min(key_hits.get("rmap", 999), x["rank"])
            if rev == "cd4a3ced4d1c" and x["file"] == "kernel/crash_core.c" and x["engine"] == "WS":
                key_hits["crash_core"] = min(key_hits.get("crash_core", 999), x["rank"])

        per_ver[rev] = {
            "ec_archive": ec_idx["archive_path"],
            "arm_totals": {a: arm_out[a]["total_rows"] for a in arms},
            "ec_domain_stats": comb_q.get("ec_domain"),
            "ec_in_top99_by_arm": {
                a: sum(1 for x in arm_out[a]["ranked"] if x["rank"] <= 99 and x["engine"] == "EC")
                for a in arms
            },
            "top35_diff": diff_k(35),
            "top99_diff": diff_k(99),
            "key_hits_A2_A3": key_hits,
        }

    return per_ver


def inspect_round3_ec_packets():
    pkts = {p["packet_id"]: p for p in json.loads((CT / "blindeval_20261205/out/fp_blind_packets.json").read_text())["packets"]}
    ra = {v["packet_id"]: v for v in json.loads((CT / "blindeval_20261205/out/fp_reviewer_a.json").read_text())["verdicts"]}
    sec = json.loads((CT / "blindeval_20261205/out/fp_secret_strata.json").read_text())["secret_map"]

    ec_report = []
    for pid in sorted(pkts):
        p = pkts[pid]
        if p["engine"] != "EC":
            continue
        info = sec[pid]
        rev = info["rev"]
        rno = info["row_no"]
        arm_ranks = {}
        for aname in ("base", "A2_only", "A3_only", "A2_A3"):
            rq = json.loads((OUT / f"ranked_{rev}_{aname}.json").read_text())
            by_no = {x["no"]: x["rank"] for x in rq["ranked"]}
            supp = {x["no"]: x["noise_rule"] for x in rq.get("suppressed_noise", [])}
            arm_ranks[aname] = by_no.get(rno, f"SUPP:{supp.get(rno)}")
        ec_report.append({
            "packet_id": pid, "rev": rev, "orig_stratum": info["stratum"], "orig_verdict": ra[pid]["verdict"],
            "func": p["func"], "sig": p["sig"][:60], "arms": arm_ranks,
        })
    return ec_report


def main():
    g0 = run_g0_fixtures()
    print(f"=== G0 PASS={g0['all_pass']} ({g0['new_fixtures_count']} checks) ===")

    per_ver = run_ablation_6_versions()
    print("\n=== 6-VERSION 4-ARM ABLATION SUMMARY ===")
    for rev, v in per_ver.items():
        print(f"  {rev}: totals={v['arm_totals']} ec_top99={v['ec_in_top99_by_arm']} ed_by_rule={v['ec_domain_stats']['by_rule']} key_hits={v['key_hits_A2_A3']}")

    ec_rep = inspect_round3_ec_packets()
    print("\n=== ALL 13 ROUND-3 EC BLIND PACKETS ACROSS 4 ARMS ===")
    for r in ec_rep:
        print(f"  {r['packet_id']} [{r['orig_stratum']:8s} {r['orig_verdict']:6s}] {r['func']:18s} | base={str(r['arms']['base']):>4s} A2={str(r['arms']['A2_only']):>30s} A3={str(r['arms']['A3_only']):>4s} A2+A3={str(r['arms']['A2_A3']):>30s}")

    print("\n=== 07b4 TOP 35 DIFF (base vs A2+A3) ===")
    print("  exited :", len(per_ver["07b4377bdbe7"]["top35_diff"]["exited"]))
    print("  entered:", len(per_ver["07b4377bdbe7"]["top35_diff"]["entered"]))

    print("\n=== 07b4 TOP 99 EXITED (base vs A2+A3) ===")
    for x in per_ver["07b4377bdbe7"]["top99_diff"]["exited"]:
        print(" ", x)
    print("\n=== 07b4 TOP 99 ENTERED (base vs A2+A3) ===")
    for x in per_ver["07b4377bdbe7"]["top99_diff"]["entered"]:
        print(" ", x)

    (OUT / "ablation_diagnostic.json").write_text(
        json.dumps({"G0": g0, "per_version": per_ver, "round3_ec_packets": ec_rep}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
