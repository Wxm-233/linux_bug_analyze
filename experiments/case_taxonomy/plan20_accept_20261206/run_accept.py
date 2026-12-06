#!/usr/bin/env python3
"""Plan 20 Round 4 (plan20_accept_20261206):
8-version 5-arm decoupled replay (B0_orig -> B1_nf -> B2_A1 -> B3_A2 -> B4_full_A), 0 builds, 0 LLM calls.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path("/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze")
CT = ROOT / "experiments" / "case_taxonomy"
EXP = CT / "plan20_accept_20261206"
OUT = EXP / "out"
EC_DIR = Path("/root/work/ec_cache/r10")

sys.path.insert(0, str(ROOT))
from static_analyzer import ec_domain as ED
from static_analyzer import postproc as PP
from static_analyzer import ranker as RK

# All 8 archived versions (+ cd4a_ws_v2 for irq-gic-v3-its WS v2 verification)
VERSIONS = [
    ("df2908090cda", "df2908090cda", CT / "condpol_20261204/out/table.json", CT / "pathproof_20261206/out/table_pathv2_df2908090cda.json", EC_DIR / "df2908090cda368b01ff43709f51890076c56157.json"),
    ("6617da8fb565", "6617da8fb565", CT / "pareval_ws_20261204/out/6617da8fb565/ablation/W0_Sk/table.json", OUT / "table_pathv2_6617da8fb565.json", EC_DIR / "p_6617da8fb565/p_6617da8fb565.json"),
    ("5c7388bcd59d", "5c7388bcd59d", CT / "pareval_ws_20261204/out/5c7388bcd59d/ablation/W0_Sk/table.json", OUT / "table_pathv2_5c7388bcd59d.json", EC_DIR / "p_5c7388bcd59d/p_5c7388bcd59d.json"),
    ("97156a6c355c", "97156a6c355c", CT / "pareval_ws_20261204/out/97156a6c355c/ablation/W1_Sk/table.json", CT / "pathproof_20261206/out/table_pathv2_97156a6c355c.json", EC_DIR / "p_97156a6c355c/p_97156a6c355c.json"),
    ("cd4a3ced4d1c", "cd4a3ced4d1c", CT / "pareval_ws_20261204/out/cd4a3ced4d1c/ablation/W1_Sk/table.json", CT / "pathproof_20261206/out/table_pathv2_cd4a3ced4d1c.json", EC_DIR / "p_cd4a3ced4d1c/p_cd4a3ced4d1c.json"),
    ("cd4a3ced4d1c_ws_v2", "cd4a3ced4d1c", CT / "wdepth_rank_20261205/out/cd4a3ced4d1c/pipeline_W1_Sk/table.json", None, EC_DIR / "p_cd4a3ced4d1c/p_cd4a3ced4d1c.json"),
    ("1a087033a6ba", "1a087033a6ba", CT / "blindeval_20261205/out/1a087033a6ba/ablation/W1_v2_Sk/table.json", CT / "pathproof_20261206/out/table_pathv2_1a087033a6ba.json", EC_DIR / "p_1a087033a6ba/p_1a087033a6ba.json"),
    ("121f9fd1c308", "121f9fd1c308", CT / "blindeval_20261205/out/121f9fd1c308/ablation/W1_v2_Sk/table.json", CT / "pathproof_20261206/out/table_pathv2_121f9fd1c308.json", EC_DIR / "p_121f9fd1c308/p_121f9fd1c308.json"),
    ("07b4377bdbe7", "07b4377bdbe7", CT / "blindeval_20261205/out/07b4377bdbe7/ablation/W1_v2_Sk/table.json", CT / "pathproof_20261206/out/table_pathv2_07b4377bdbe7.json", EC_DIR / "p_07b4377bdbe7/p_07b4377bdbe7.json"),
]


def load_table(p: Path) -> dict:
    raw = json.loads(p.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {"rows": raw}


def apply_path_v2(tbl: dict, rev: str) -> dict:
    """Re-run deterministic path_mode='v2' in-memory on P1/XV rows using git archive (0 builds, 0 LLM)."""
    rows = copy.deepcopy(tbl["rows"])
    with tempfile.TemporaryDirectory(prefix=f"acc_src_{rev}_") as td:
        src_dir = Path(td)
        p1 = subprocess.Popen(
            ["git", "-C", "/root/repos/linux", "archive", "--format=tar", rev, "mm", "include", "fs", "kernel"],
            stdout=subprocess.PIPE,
        )
        subprocess.run(["tar", "-x", "-C", str(src_dir)], stdin=p1.stdout, check=True)
        p1.wait()
        rows_v2, _, _ = PP.pathall_apply(rows, {}, src_dir, path_mode="v2")
    out = dict(tbl)
    out["rows"] = rows_v2
    return out


def family_key(r: dict) -> str:
    return f"{r['engine']}|{r['file']}|{r['func']}"


def find_hits(label: str, rows: list[dict]) -> dict:
    def ranks(pred):
        return sorted(r["rank"] for r in rows if pred(r))

    if label == "df2908090cda":
        r1 = json.loads((CT / "pathproof_20261206/result.json").read_text())
        df17 = r1["G1_proofs_and_ground_truth"]["df_17_ranks"]
        rmap = {r["no"]: r["rank"] for r in rows}
        per = {it["label"]: rmap.get(it["no"]) for it in df17}
        return {
            "df17_in_top35": sum(1 for rk in per.values() if rk is not None and rk <= 35),
            "df17_in_top99": sum(1 for rk in per.values() if rk is not None and rk <= 99),
            "df17_total_found": sum(1 for rk in per.values() if rk is not None),
            "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
            "riscv_pud_leaf": ranks(lambda r: r["engine"] == "EC" and "pud_leaf" in r["sig"] and "riscv64_thp" in r["sig"]),
            "per_bug": per,
        }
    if label == "6617da8fb565":
        # Known pareval hits on 6617 (mm/huge_memory.c pmdp_invalidate / zap_huge_pmd / collapse)
        return {
            "change_huge_pmd_or_zap": ranks(lambda r: r["file"] == "mm/huge_memory.c" and r["func"] in ("change_huge_pmd", "zap_huge_pmd", "madvise_free_huge_pmd", "__split_huge_pmd_locked")),
            "mm_huge_memory_total": len(ranks(lambda r: r["file"] == "mm/huge_memory.c")),
            "no_206_207": [r["rank"] for r in rows if r["no"] in (206, 207)],
            "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
        }
    if label == "5c7388bcd59d":
        return {
            "mm_memory_or_mprotect": len(ranks(lambda r: r["file"] in ("mm/memory.c", "mm/mprotect.c", "mm/huge_memory.c"))),
            "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
        }
    if label == "97156a6c355c":
        return {
            "B2_rmap_try_to_migrate": ranks(lambda r: r["file"] == "mm/rmap.c" and "try_to_migrate" in r["func"]),
            "B1_crash_core": ranks(lambda r: "crash_core" in r["file"]),
            "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
            "riscv_pud_leaf": ranks(lambda r: r["engine"] == "EC" and "pud_leaf" in r["sig"] and "riscv64_thp" in r["sig"]),
        }
    if label in ("cd4a3ced4d1c", "cd4a3ced4d1c_ws_v2"):
        return {
            "irq_gic_v3_its": ranks(lambda r: "irq-gic-v3-its" in r["file"]),
            "crash_core": ranks(lambda r: "crash_core" in r["file"]),
            "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
            "riscv_pud_leaf": ranks(lambda r: r["engine"] == "EC" and "pud_leaf" in r["sig"] and "riscv64_thp" in r["sig"]),
        }
    # 2026 unseen versions
    d = {
        "arm_lpae_swp_entry": ranks(lambda r: r["engine"] == "EC" and "__swp_entry" in r["sig"] and "arm_lpae" in r["sig"]),
        "riscv_pud_leaf": ranks(lambda r: r["engine"] == "EC" and "pud_leaf" in r["sig"] and "riscv64_thp" in r["sig"]),
        "riscv_pmd_mkinvalid": ranks(lambda r: r["engine"] == "EC" and "pmd_mkinvalid" in r["sig"] and "riscv64" in r["sig"]),
        "smaps_pmd_entry": ranks(lambda r: r["file"] == "fs/proc/task_mmu.c" and r["func"] == "smaps_pmd_entry"),
    }
    if label == "07b4377bdbe7":
        d["P3_S_migrate_device_L425"] = ranks(lambda r: r["file"] == "mm/migrate_device.c" and r["line"] == 425)
        d["P3_sibling_L404"] = ranks(lambda r: r["file"] == "mm/migrate_device.c" and r["line"] == 404)
    return d


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}

    for label, rev, orig_path, v2_path, ec_path in VERSIONS:
        print(f"=== Processing {label} (rev={rev}) ===")
        tbl_orig = load_table(orig_path)
        if v2_path is not None and v2_path.exists():
            tbl_v2 = load_table(v2_path)
        else:
            tbl_v2 = apply_path_v2(tbl_orig, rev)
            (OUT / f"table_pathv2_{label}.json").write_text(
                json.dumps(tbl_v2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"  computed offline path_v2 for {label} ({len(tbl_v2['rows'])} rows)")

        ec_idx = ED.load_ec_archive_index(ec_path) if ec_path.exists() else None
        rows_orig = tbl_orig["rows"]
        rows_v2 = tbl_v2["rows"]

        arms = {
            "B0_orig": RK.rank_table(rows_orig, ws_t3_mode="v2", noise_filter_mode="off", ec_domain_mode="off", rank_mode="v2"),
            "B1_nf": RK.rank_table(rows_orig, ws_t3_mode="v2", noise_filter_mode="v1", ec_domain_mode="off", ec_index=ec_idx, rank_mode="v2"),
            "B2_A1": RK.rank_table(rows_v2, ws_t3_mode="v2", noise_filter_mode="v1", ec_domain_mode="off", ec_index=ec_idx, rank_mode="v2"),
            "B3_A2": RK.rank_table(rows_v2, ws_t3_mode="v2", noise_filter_mode="v1", ec_domain_mode="v1", ec_index=ec_idx, rank_mode="v2"),
            "B4_full_A": RK.rank_table(rows_v2, ws_t3_mode="v2", noise_filter_mode="v1", ec_domain_mode="v1", ec_index=ec_idx, rank_mode="v3"),
        }

        ver_sum = {}
        for aname, res in arms.items():
            rk = res["ranked"]
            t35_fams = sorted({family_key(r) for r in rk if r["rank"] <= 35})
            t99_fams = sorted({family_key(r) for r in rk if r["rank"] <= 99})
            ver_sum[aname] = {
                "total_rows": len(rk),
                "suppressed_rows": len(res.get("suppressed_noise") or []),
                "tier_counts": res["tier_counts"],
                "top35_unique_families": len(t35_fams),
                "top99_unique_families": len(t99_fams),
                "hits": find_hits(label, rk),
            }
            if label in ("07b4377bdbe7", "1a087033a6ba", "121f9fd1c308", "df2908090cda") and aname in ("B0_orig", "B4_full_A"):
                (OUT / f"ranked_{label}_{aname}.json").write_text(
                    json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
        summary[label] = ver_sum
        b0, b4 = ver_sum["B0_orig"], ver_sum["B4_full_A"]
        print(f"  {label}: total {b0['total_rows']}->{b4['total_rows']} (-{b0['total_rows']-b4['total_rows']}), "
              f"top35_fam {b0['top35_unique_families']}->{b4['top35_unique_families']}, "
              f"top99_fam {b0['top99_unique_families']}->{b4['top99_unique_families']}")
        print(f"    B0 hits: { {k:v for k,v in b0['hits'].items() if k != 'per_bug'} }")
        print(f"    B4 hits: { {k:v for k,v in b4['hits'].items() if k != 'per_bug'} }")

    (OUT / "eight_version_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("\nSaved out/eight_version_summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
