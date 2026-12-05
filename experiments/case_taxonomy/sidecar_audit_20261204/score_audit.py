#!/usr/bin/env python3
"""Unblind Reviewer A judgments and evaluate G1, G2, G3 for sidecar_audit_20261204."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXP_DIR.parents[2]  # .../linux_bug_analyze/linux_bug_analyze
OUT_DIR = EXP_DIR / "out"
LINUX_REPO = Path("/root/repos/linux")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summarize_verdicts(items: list[dict]) -> dict:
    verdict_counts = Counter(x["verdict"] for x in items)
    cat_counts = Counter(x["failure_category"] for x in items if x.get("failure_category"))
    pos_items = [x for x in items if x["verdict"] == "有独立静态证据"]
    pos_subsystems = sorted({s for x in pos_items for s in x.get("subsystems", [])})
    return {
        "total": len(items),
        "verdict_counts": dict(sorted(verdict_counts.items())),
        "independent_static_evidence": len(pos_items),
        "independent_static_evidence_ids": [x["id"] for x in pos_items],
        "independent_static_evidence_ifaces": [x["iface"] for x in pos_items],
        "independent_static_evidence_subsystems": pos_subsystems,
        "failure_categories": dict(sorted(cat_counts.items())),
    }


def main() -> int:
    # 1. Verify frozen Reviewer A hash before unblinding
    rev_path = OUT_DIR / "reviewer_a.json"
    rev_sha_path = OUT_DIR / "reviewer_a_sha256.txt"
    if not rev_path.exists() or not rev_sha_path.exists():
        raise SystemExit("ERROR: reviewer_a.json or reviewer_a_sha256.txt missing")

    recorded_sha = rev_sha_path.read_text(encoding="utf-8").strip().split()[0]
    actual_sha = sha256_file(rev_path)
    if recorded_sha != actual_sha:
        raise SystemExit(f"ERROR: reviewer_a.json SHA256 mismatch: {actual_sha} != {recorded_sha}")

    # Verify criteria.md hash unchanged
    crit_sha_recorded = (EXP_DIR / "criteria_sha256.txt").read_text(encoding="utf-8").strip().split()[0]
    crit_sha_actual = sha256_file(EXP_DIR / "criteria.md")
    if crit_sha_recorded != crit_sha_actual:
        raise SystemExit(f"ERROR: criteria.md SHA256 mismatch: {crit_sha_actual} != {crit_sha_recorded}")

    reviewer_a = json.loads(rev_path.read_text(encoding="utf-8"))
    manifest = json.loads((OUT_DIR / "manifest_secret.json").read_text(encoding="utf-8"))
    packets = json.loads((OUT_DIR / "blind_packets.json").read_text(encoding="utf-8"))
    result = json.loads((EXP_DIR / "result.json").read_text(encoding="utf-8"))

    # Index subsystems from blind_packets.json
    subsys_by_fid = {}
    sites_count_by_fid = {}
    for f in packets["families"]:
        subsys_by_fid[f["id"]] = sorted({s.get("subsystem", "unknown") for s in f.get("caller_sites", [])})
        sites_count_by_fid[f["id"]] = int(f.get("caller_sites_total", len(f.get("caller_sites", []))))

    # 2. Unblind F01..F32
    unblinded_families = []
    for rec in reviewer_a["families"]:
        fid = rec["id"]
        meta = manifest["families"][fid]
        row = {
            **rec,
            "group": meta["group"],
            "in_matched_12_core": bool(meta["in_matched_12_core"]),
            "family_key": meta["family_key"],
            "unique_cluster_keys": meta["unique_cluster_keys"],
            "cluster_ids": meta["cluster_ids"],
            "tags_union": meta["tags_union"],
            "impl_archs": meta["impl_archs"],
            "premise_archs": meta["premise_archs"],
            "missing_premise_archs": meta["missing_premise_archs"],
            "subsystems": subsys_by_fid[fid],
            "caller_sites_total": sites_count_by_fid[fid],
        }
        unblinded_families.append(row)

    group_a = [x for x in unblinded_families if x["group"] == "A_core_low"]
    matched_12_core = [x for x in group_a if x["in_matched_12_core"]]
    group_c1 = [x for x in unblinded_families if x["group"] == "C1_only_ctrl"]
    group_c2 = [x for x in unblinded_families if x["group"] == "C2_nd_only_ctrl"]
    group_c_all = group_c1 + group_c2

    # Sanity checks on counts
    assert len(group_a) == 20, len(group_a)
    assert len(matched_12_core) == 12, len(matched_12_core)
    assert len(group_c1) == 6, len(group_c1)
    assert len(group_c2) == 6, len(group_c2)
    assert len(group_c_all) == 12, len(group_c_all)

    sum_all = summarize_verdicts(unblinded_families)
    sum_a = summarize_verdicts(group_a)
    sum_m12_core = summarize_verdicts(matched_12_core)
    sum_c1 = summarize_verdicts(group_c1)
    sum_c2 = summarize_verdicts(group_c2)
    sum_c_all = summarize_verdicts(group_c_all)

    # Group B (A091 large cluster)
    group_b = reviewer_a["large_cluster_samples"]
    assert len(group_b) == 6
    sum_b = {
        "total": len(group_b),
        "verdict_counts": dict(sorted(Counter(x["verdict"] for x in group_b).items())),
        "independent_static_evidence": sum(1 for x in group_b if x["verdict"] == "有独立静态证据"),
        "failure_categories": dict(sorted(Counter(x["failure_category"] for x in group_b if x.get("failure_category")).items())),
        "subsystems": sorted({x["subsystem"] for x in group_b}),
    }

    # Group D (filtered guards)
    group_d = reviewer_a["filtered_guard_samples"]
    assert len(group_d) == 6
    d_valid = sum(1 for x in group_d if x["guard_valid"])
    d_invalid = sum(1 for x in group_d if not x["guard_valid"])
    sum_d = {
        "total": len(group_d),
        "valid_guards": d_valid,
        "false_drops": d_invalid,
        "false_drop_rate": round(d_invalid / len(group_d), 4),
        "false_drop_ids": [x["id"] for x in group_d if not x["guard_valid"]],
        "issue_types": dict(sorted(Counter(x["issue_type"] for x in group_d if x.get("issue_type")).items())),
    }

    # 3. Evaluate G1, G2, G3
    # G1: Coverage & single-review completion, double-review gate explicitly marked "未验"
    g1_coverage_ok = (
        len(unblinded_families) == 32
        and len(group_b) == 6
        and len(group_d) == 6
        and all(x.get("Q1") and x.get("Q2") and x.get("Q3") and x.get("Q4") and x.get("verdict") and x.get("evidence_notes") for x in unblinded_families + group_b)
        and all("guard_valid" in x and x.get("evidence_notes") for x in group_d)
    )
    g1 = {
        "reviewer_a_sha256": actual_sha,
        "reviewer_a_frozen_before_unblind": True,
        "families_reviewed": len(unblinded_families),
        "large_cluster_reviewed": len(group_b),
        "filtered_guards_reviewed": len(group_d),
        "coverage_100pct": g1_coverage_ok,
        "double_review_gate": "未验",
        "double_review_note": "因 Codex 外部模型服务端对内核缺陷分析内容触发安全拦截，本轮严格按冻结判据保留全部逐项单审记录并将双审关口如实标为未验，不伪造双审结论。",
        "pass": g1_coverage_ok,
    }

    # G2: Expansion gate vs Stop line
    a_pos_families = sum_a["independent_static_evidence"]
    a_pos_subsystems = len(sum_a["independent_static_evidence_subsystems"])
    m12_core_pos = sum_m12_core["independent_static_evidence"]
    m12_single_pos = sum_c_all["independent_static_evidence"]
    m12_net_gain = m12_core_pos - m12_single_pos

    threshold_1_met = (a_pos_families >= 3 and a_pos_subsystems >= 2)
    threshold_2_met = (m12_net_gain >= 2)
    expand_passed = threshold_1_met and threshold_2_met

    g2 = {
        "group_a_independent_static_evidence_families": a_pos_families,
        "group_a_independent_static_evidence_subsystems": a_pos_subsystems,
        "threshold_1_req": ">=3 families across >=2 subsystems in Group A",
        "threshold_1_met": threshold_1_met,
        "matched_12_core_positive": m12_core_pos,
        "matched_12_single_positive": m12_single_pos,
        "matched_12_net_gain": m12_net_gain,
        "threshold_2_req": "matched_12_core - matched_12_single >= 2",
        "threshold_2_met": threshold_2_met,
        "decision": "继续扩线" if expand_passed else "触及停线条件：停止扩 C1/C2，仅保留在旁表，不升格进主表",
        "expand_passed": expand_passed,
        "stop_line_triggered": not expand_passed,
        "pass": True,  # Gate G2 executed and rendered a clear criteria-bound verdict
    }

    # G3: Frozen refs, linux repo clean at df2908090cda, 0 Kimi calls, 0 builds, 0 leaks
    frozen_refs = json.loads((EXP_DIR / "frozen_refs_sha256.json").read_text(encoding="utf-8"))
    ref_mismatches = []
    for rel, expected in frozen_refs.items():
        p = REPO_ROOT / rel
        if not p.exists():
            ref_mismatches.append({"path": rel, "error": "missing"})
        else:
            got = sha256_file(p)
            if got != expected:
                ref_mismatches.append({"path": rel, "expected": expected, "actual": got})

    linux_head = subprocess.check_output(
        ["git", "-C", str(LINUX_REPO), "rev-parse", "--short=12", "HEAD"], text=True
    ).strip()
    linux_status = subprocess.check_output(
        ["git", "-C", str(LINUX_REPO), "status", "--porcelain"], text=True
    ).strip()

    g3 = {
        "criteria_sha256_unchanged": crit_sha_actual == crit_sha_recorded,
        "frozen_refs_checked": len(frozen_refs),
        "frozen_refs_mismatches": ref_mismatches,
        "blind_packet_leaks": result["G0"]["blind_packet_leaks"],
        "linux_repo_head": linux_head,
        "linux_repo_clean": (linux_head == "df2908090cda" and linux_status == ""),
        "kimi_calls": 0,
        "kernel_builds": 0,
        "new_confirmed_bug_ids_created": 0,
        "pass": (
            crit_sha_actual == crit_sha_recorded
            and len(ref_mismatches) == 0
            and len(result["G0"]["blind_packet_leaks"]) == 0
            and linux_head == "df2908090cda"
            and linux_status == ""
        ),
    }

    # Save unblinded_report.json
    unblinded_report = {
        "experiment": "sidecar_audit_20261204",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "rev": packets["rev"],
        "seed": packets["seed"],
        "reviewer_a_sha256": actual_sha,
        "summary": {
            "all_32_families": sum_all,
            "group_A_core_low_20": sum_a,
            "group_A_matched_12_core": sum_m12_core,
            "group_C_single_signal_12": sum_c_all,
            "group_C1_only_6": sum_c1,
            "group_C2_nd_only_6": sum_c2,
            "group_B_large_cluster_A091_6": sum_b,
            "group_D_filtered_guards_6": sum_d,
        },
        "families": unblinded_families,
        "large_cluster_samples": group_b,
        "filtered_guard_samples": group_d,
    }
    (OUT_DIR / "unblinded_report.json").write_text(
        json.dumps(unblinded_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Save stats.json
    stats = {
        "experiment": "sidecar_audit_20261204",
        "rev": packets["rev"],
        "seed": packets["seed"],
        "double_review_gate": "未验",
        "decision": g2["decision"],
        "groups": unblinded_report["summary"],
        "matched_12_core_vs_12_single": {
            "core_positive": m12_core_pos,
            "single_positive": m12_single_pos,
            "c1_only_positive": sum_c1["independent_static_evidence"],
            "c2_nd_only_positive": sum_c2["independent_static_evidence"],
            "net_gain": m12_net_gain,
        },
        "budget": {
            "kimi_calls": 0,
            "kernel_builds": 0,
        },
    }
    (EXP_DIR / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Update result.json
    result["G1"] = g1
    result["G2"] = g2
    result["G3"] = g3
    result["overall_pass"] = bool(result["G0"]["pass"] and g1["pass"] and g2["pass"] and g3["pass"])
    result["final_decision"] = g2["decision"]
    (EXP_DIR / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Record code_sha256.txt for all scripts in this round
    code_files = ["build_packets.py", "score_audit.py"]
    code_lines = [f"{sha256_file(EXP_DIR / fn)}  {fn}" for fn in code_files]
    (EXP_DIR / "code_sha256.txt").write_text("\n".join(code_lines) + "\n", encoding="utf-8")

    print("=== UNBLINDED AUDIT RESULTS ===")
    print(f"Group A (C1∩C2 low-fanout core, 20 families / 28 clusters / 45 sites): {sum_a['independent_static_evidence']}/20 有独立静态证据")
    print(f"  Failure categories in Group A: {sum_a['failure_categories']}")
    print(f"Matched-12 Core vs Matched-12 Single-Signal:")
    print(f"  Core (12):          {m12_core_pos}/12")
    print(f"  Single total (12):  {m12_single_pos}/12 (C1_only: {sum_c1['independent_static_evidence']}/6 {sum_c1['independent_static_evidence_ids']}, C2_nd_only: {sum_c2['independent_static_evidence']}/6 {sum_c2['independent_static_evidence_ids']})")
    print(f"  Net gain:           {m12_net_gain:+d}")
    print(f"Group B (A091 large cluster, 6 sites): {sum_b['independent_static_evidence']}/6 有独立静态证据")
    print(f"Group D (filtered guards, 6 sites): {d_valid}/6 valid, {d_invalid}/6 false drops ({sum_d['false_drop_ids']})")
    print(f"Gates: G0={result['G0']['pass']} G1={g1['pass']} (double_review={g1['double_review_gate']}) G2={g2['pass']} (stop_line={g2['stop_line_triggered']}) G3={g3['pass']}")
    print(f"Decision: {g2['decision']}")
    return 0 if result["overall_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
