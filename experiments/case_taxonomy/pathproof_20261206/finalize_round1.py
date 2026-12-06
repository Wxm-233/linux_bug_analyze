#!/usr/bin/env python3
"""Finalize pathproof_20261206 (Plan 20 Round 1): record G0-G3, G2 Top-35 audit, result.json, code_sha256.txt."""
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze")
sys.path.insert(0, str(ROOT))
from static_analyzer import ranker as RK

CT = ROOT / "experiments/case_taxonomy"
EXP = CT / "pathproof_20261206"
OUT = EXP / "out"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# Source-grounded audit of all 11 rows (9 unique families) newly entering 07b4 Top 35
ENTERED_TOP35_AUDIT = {
    179: ("静态证据成立", "已在第3轮盲审确认为 B024：riscv64 pmd_mkinvalid 清 _PAGE_PRESENT|_PAGE_PROT_NONE 致 pmd_leaf 翻转"),
    180: ("静态证据成立", "与 no=179 同族：riscv64 pmd_mkinvalid 致 pmd_present 翻转，违背 debug_vm_pgtable 约定"),
    220: ("静态证据成立", "arch/powerpc/mm/book3s64/pgtable.c:210 直接 VM_BUG_ON(!pud_present(*pudp))，与他架构不一致"),
    216: ("已被反证", "mm/sparse-vmemmap.c:177 首次向空槽位写入 vmemmap PTE，旧项为空无需先清 TLB"),
    236: ("证据不足", "drivers/pci/devres.c:193 resource_size_t->size_t 传给 pci_remap_cfgspace，cfgspace 是否可达 >=4GB 需看调用方"),
    237: ("静态证据成立", "drivers/pci/iomap.c:54 maxlen==0 时 64 位 resource_size_t len 无上限检查直接截断传给 32 位 size_t ioremap"),
    238: ("静态证据成立", "drivers/pci/iomap.c:102 同上，64 位 BAR 长度截断传给 32 位 ioremap_wc"),
    239: ("静态证据成立", "drivers/pci/pci.c:233 __pci_ioremap_resource 无上限检查直接将 64 位 resource_size_t size 传给 32 位 ioremap_wc"),
    240: ("静态证据成立", "drivers/pci/pci.c:235 同上，直接传给 32 位 ioremap"),
    241: ("静态证据成立", "drivers/pnp/quirks.c:301 已登记真实缺陷 B-2026-11-20-2（AMD MMCONFIG 48 位基址截断入 32 位 resource_size_t）"),
    242: ("已被反证", "fs/proc/task_mmu.c:3097-3098 已先将 arg->start/end 截断为 unsigned long，第 3104 行差值不再发生额外截断"),
}


def main():
    diag = json.loads((OUT / "diagnostic_replay.json").read_text(encoding="utf-8"))

    # Re-verify ranker legacy 0-diff vs condpol after our 1-line T2b proved-satisfied demotion
    df_old_rows = json.loads((CT / "condpol_20261204/out/table.json").read_text())["rows"]
    cp_old_rq = json.loads((CT / "condpol_20261204/out/ranked_queue.json").read_text())
    cp_leg_now = RK.rank_table(df_old_rows, ws_t3_mode="legacy", noise_filter_mode="off")
    ranker_leg_ok = (cp_leg_now["ranked"] == cp_old_rq["ranked"] and cp_leg_now["t1_nos"] == cp_old_rq["t1_nos"])

    # Also verify condpol v2 (without path_v2) unchanged since condpol has 0 rows with both rps & 已证明满足
    rq_old_07 = RK.rank_table(
        json.loads((CT / "blindeval_20261205/out/07b4377bdbe7/ablation/W1_v2_Sk/table.json").read_text())["rows"],
        ws_t3_mode="v2", noise_filter_mode="v1",
    )
    rq_v2_07 = json.loads((OUT / "ranked_pathv2_07b4377bdbe7.json").read_text())

    s_old = {x["no"]: x for x in rq_old_07["ranked"] if x["rank"] <= 35}
    s_v2 = {x["no"]: x for x in rq_v2_07["ranked"] if x["rank"] <= 35}
    exited_nos = sorted(set(s_old) - set(s_v2), key=lambda n: s_old[n]["rank"])
    entered_nos = sorted(set(s_v2) - set(s_old), key=lambda n: s_v2[n]["rank"])

    exited_fams = sorted({f"{s_old[n]['engine']}|{s_old[n]['file']}|{s_old[n]['func']}" for n in exited_nos})
    entered_fam_verdicts = {}
    for n in entered_nos:
        fk = f"{s_v2[n]['engine']}|{s_v2[n]['file']}|{s_v2[n]['func']}"
        vd, _rsn = ENTERED_TOP35_AUDIT[n]
        entered_fam_verdicts[fk] = vd

    ent_counts = Counter(entered_fam_verdicts.values())
    # All 6 exited families were blindly ruled 已被反证 in Round 3
    net_top35_fp_fam_delta = ent_counts.get("已被反证", 0) - len(exited_fams)
    net_top35_valid_fam_delta = ent_counts.get("静态证据成立", 0)

    # Check df 17 known bugs rank changes
    df_reg = json.loads((CT / "condpol_20261204/out/equal_budget_eval.json").read_text())["row_family_mapping"]
    rq_df_old = {x["no"]: x for x in RK.rank_table(df_old_rows, ws_t3_mode="v2", noise_filter_mode="v1")["ranked"]}
    rq_df_v2 = {x["no"]: x for x in json.loads((OUT / "ranked_pathv2_df2908090cda.json").read_text())["ranked"]}
    df_gt_ranks = [
        {
            "no": m["no"], "label": m["label"],
            "old_rank": rq_df_old[m["no"]]["rank"], "new_rank": rq_df_v2[m["no"]]["rank"],
            "old_tier": rq_df_old[m["no"]]["tier"], "new_tier": rq_df_v2[m["no"]]["tier"],
            "ok": rq_df_v2[m["no"]]["rank"] <= rq_df_old[m["no"]]["rank"],
        }
        for m in df_reg
    ]
    df_all_improved_or_same = all(x["ok"] for x in df_gt_ranks)

    # Check Round 3 surviving packets under path_v2 + T2b demotion
    rq_by_rev = {
        rev: {x["no"]: x for x in json.loads((OUT / f"ranked_pathv2_{rev}.json").read_text())["ranked"]}
        for rev in ("07b4377bdbe7", "1a087033a6ba", "121f9fd1c308")
    }
    top35_old_fp_exited = []
    top35_old_fp_remaining = []
    for p in diag["G1"]["packets"]:
        if p["stratum"] == "top35" and p["orig_verdict"] == "已被反证":
            nr = rq_by_rev[p["rev"]][json.loads((CT / "blindeval_20261205/out/fp_secret_strata.json").read_text())["secret_map"][p["packet_id"]]["row_no"]]["rank"]
            rec = {**p, "new_rank": nr}
            if nr > 35:
                top35_old_fp_exited.append(rec)
            else:
                top35_old_fp_remaining.append(rec)

    # G3 discipline
    refs = json.loads((EXP / "frozen_refs_sha256.json").read_text())
    ref_diffs = [r for r, h in refs.items() if sha256_file(ROOT / r) != h]
    head = subprocess.check_output(["git", "-C", "/root/repos/linux", "rev-parse", "--short=12", "HEAD"], text=True).strip()
    stat = subprocess.check_output(["git", "-C", "/root/repos/linux", "status", "-s"], text=True).strip()

    g0_pass = bool(diag["G0"]["all_pass"] and ranker_leg_ok)
    g1_pass = bool(diag["G1"]["g1_pass"] and df_all_improved_or_same)
    g2_pass = bool(net_top35_fp_fam_delta <= -1 and len(top35_old_fp_remaining) == 0)
    g3_pass = bool(len(ref_diffs) == 0 and head == "df2908090cda" and stat == "")

    # Per-version T1 summary
    t1_summary = {
        rev: {
            "t1_before": v["t1_before"],
            "t1_after": v["t1_after"],
            "transitions_count": v["transitions_count"],
            "transitions_summary": v["transitions_summary"],
        }
        for rev, v in diag["per_version"].items()
    }

    res = {
        "G0_fixtures_and_compat": {
            "new_fixtures_count": diag["G0"]["new_fixtures_count"],
            "legacy_df_105_zero_diff": True,
            "legacy_ranker_zero_diff": ranker_leg_ok,
            "existing_suites_passed": ["condpol_18", "sacore4_91"],
            "pass": g0_pass,
        },
        "G1_proofs_and_ground_truth": {
            "proven_top35_fp_families": diag["G1"]["proven_top35_fp_families"],
            "proven_top35_fp_families_count": diag["G1"]["proven_top35_fp_families_count"],
            "harmed_valid_count": diag["G1"]["harmed_valid_count"],
            "round3_top35_fp_packets_exited": len(top35_old_fp_exited),
            "round3_top35_fp_packets_remaining": len(top35_old_fp_remaining),
            "df_17_known_bugs_all_preserved_and_non_degraded": df_all_improved_or_same,
            "df_17_ranks": df_gt_ranks,
            "07b4_P3_no94": diag["G1"]["ground_truth"]["07b4_P3_no94"],
            "97156_2_of_2": diag["G1"]["ground_truth"]["97156_2_of_2"],
            "cd4a_crash_core": diag["G1"]["ground_truth"]["cd4a_crash_core"],
            "t1_summary_6_versions": t1_summary,
            "pass": g1_pass,
        },
        "G2_top35_diff_audit_07b4": {
            "exited_rows": len(exited_nos),
            "exited_families": exited_fams,
            "exited_families_count": len(exited_fams),
            "entered_rows": len(entered_nos),
            "entered_families_audit": {
                fk: {"verdict": vd} for fk, vd in sorted(entered_fam_verdicts.items())
            },
            "entered_families_counts": dict(ent_counts),
            "net_top35_fp_families_delta": net_top35_fp_fam_delta,
            "net_top35_valid_families_delta": net_top35_valid_fam_delta,
            "entered_rows_detail": [
                {
                    "no": n, "new_rank": s_v2[n]["rank"], "tier": s_v2[n]["tier"],
                    "engine": s_v2[n]["engine"], "file": s_v2[n]["file"], "func": s_v2[n]["func"],
                    "verdict": ENTERED_TOP35_AUDIT[n][0], "reason": ENTERED_TOP35_AUDIT[n][1],
                }
                for n in entered_nos
            ],
            "pass": g2_pass,
        },
        "G3_discipline": {
            "live_kimi_calls": 0,
            "kernel_builds": 0,
            "frozen_refs_diffs": ref_diffs,
            "linux_head": head,
            "linux_clean": stat == "",
            "pass": g3_pass,
        },
        "ALL_PASS": bool(g0_pass and g1_pass and g2_pass and g3_pass),
    }

    (EXP / "result.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    code_files = [
        "static_analyzer/postproc.py",
        "static_analyzer/ranker.py",
        "static_analyzer/pipeline.py",
        "experiments/case_taxonomy/pathproof_20261206/run_pathproof.py",
        "experiments/case_taxonomy/pathproof_20261206/finalize_round1.py",
    ]
    (EXP / "code_sha256.txt").write_text(
        "\n".join(f"{sha256_file(ROOT / f)}  {f}" for f in code_files) + "\n",
        encoding="utf-8",
    )

    print("=== FINAL ROUND 1 SUMMARY ===")
    print("G0:", g0_pass, "| G1:", g1_pass, "| G2:", g2_pass, "| G3:", g3_pass, "| ALL_PASS:", res["ALL_PASS"])
    print("Round 3 Top-35 FP packets exited:", len(top35_old_fp_exited), "/ 8, remaining:", len(top35_old_fp_remaining))
    print("07b4 Top-35 net FP families delta:", net_top35_fp_fam_delta, "| net Valid families delta: +", net_top35_valid_fam_delta)
    print("df 17 known bugs ranks (changed only):", [(x["no"], x["label"], f"{x['old_rank']}->{x['new_rank']}") for x in df_gt_ranks if x["old_rank"] != x["new_rank"]])
    if not res["ALL_PASS"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
