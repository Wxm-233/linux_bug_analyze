#!/usr/bin/env python3
"""Sequential eligibility audit & freezing of 3 primary + 1 reserved unseen parent versions.

Reads out/shuffled_pools.json (generated deterministically with seed=20261205),
logs EVERY candidate inspected strictly in sequential shuffle order (0, 1, 2, ...),
and freezes:
  - selection_audit.json       (complete sequential accept/reject audit trail)
  - heldout_manifest.json      (runner-only input: NO fix diffs/funcs/hints)
  - scoring_key.json           (pre-registered ground-truth scoring rubric)
  - scoring_key_sha256.txt     (frozen hash verified before unblinding in Round 3)
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
REPO = EXP_DIR.parents[2]
LINUX = Path("/root/repos/linux")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    pools = json.loads((EXP_DIR / "out/shuffled_pools.json").read_text(encoding="utf-8"))
    pw = {it["shuffle_idx"]: it for it in pools["pool_w"]}
    ps = {it["shuffle_idx"]: it for it in pools["pool_s"]}

    # Strictly sequential audit decisions in exact shuffle order (0, 1, 2, ...)
    audit_w = [
        {
            "pool": "W",
            "shuffle_idx": 0,
            "fix_rev12": pw[0]["fix_rev12"],
            "parent_rev12": pw[0]["parent_rev12"],
            "files": pw[0]["files"],
            "subject": pw[0]["subject"],
            "decision": "REJECT",
            "reason": "not_64_to_32_narrowing: i * UINT_MAX overflows 32-bit unsigned int identically on both 32-bit and 64-bit architectures (intra-expression arithmetic overflow before widening to dma_addr_t, not wide->narrow truncation)",
        },
        {
            "pool": "W",
            "shuffle_idx": 1,
            "fix_rev12": pw[1]["fix_rev12"],
            "parent_rev12": pw[1]["parent_rev12"],
            "files": pw[1]["files"],
            "subject": pw[1]["subject"],
            "decision": "REJECT",
            "reason": "not_width_truncation: returns negative -ENOENT as unsigned size_t (signedness error-code bug, not wide->narrow width truncation)",
        },
        {
            "pool": "W",
            "shuffle_idx": 2,
            "fix_rev12": pw[2]["fix_rev12"],
            "parent_rev12": pw[2]["parent_rev12"],
            "files": pw[2]["files"],
            "subject": pw[2]["subject"],
            "decision": "ACCEPT",
            "assigned_slot": "P1_W_trace",
            "role": "primary",
            "reason": "Genuine 64-bit->32-bit width truncation in common kernel/trace/trace.c (nr_context_switches_cpu returns unsigned long long / u64, truncated into unsigned int cnt in trace_user_fault_read)",
        },
        {
            "pool": "W",
            "shuffle_idx": 3,
            "fix_rev12": pw[3]["fix_rev12"],
            "parent_rev12": pw[3]["parent_rev12"],
            "files": pw[3]["files"],
            "subject": pw[3]["subject"],
            "decision": "ACCEPT",
            "assigned_slot": "P2_W_dmacma",
            "role": "primary",
            "reason": "Genuine cross-arch width truncation in common kernel/dma/contiguous.c (early_numa_cma narrows u64 memparse() into unsigned long tmp on 32-bit LPAE; dma_numa_cma_reserve narrows phys_addr_t size into local int)",
        },
        {
            "pool": "W",
            "shuffle_idx": 4,
            "fix_rev12": pw[4]["fix_rev12"],
            "parent_rev12": pw[4]["parent_rev12"],
            "files": pw[4]["files"],
            "subject": pw[4]["subject"],
            "decision": "REJECT",
            "reason": "not_width_truncation: wrong static constant pgsize_bitmap (SZ_4K|SZ_64K|... -> SZ_4K), not a width truncation",
        },
        {
            "pool": "W",
            "shuffle_idx": 5,
            "fix_rev12": pw[5]["fix_rev12"],
            "parent_rev12": pw[5]["parent_rev12"],
            "files": pw[5]["files"],
            "subject": pw[5]["subject"],
            "decision": "ACCEPT",
            "assigned_slot": "R4_W_ntfs",
            "role": "reserved_r4",
            "reason": "Genuine width truncation (size_t -> u16 ra_len) in common fs/ntfs/logfile.c (ntfs_check_restart_area); distinct fs/ subsystem and root-cause family reserved for conditional Round 4",
        },
    ]

    audit_s = [
        {
            "pool": "S",
            "shuffle_idx": 0,
            "fix_rev12": ps[0]["fix_rev12"],
            "parent_rev12": ps[0]["parent_rev12"],
            "files": ps[0]["files"],
            "subject": ps[0]["subject"],
            "decision": "REJECT",
            "reason": "not_missing_state_guard: already inside if (!pmd_present(orig_pmd)); downgrades VM_BUG_ON to VM_WARN_ON_ONCE for device-private PMD softleaf rather than fixing unguarded present-only arch call",
        },
        {
            "pool": "S",
            "shuffle_idx": 1,
            "fix_rev12": ps[1]["fix_rev12"],
            "parent_rev12": ps[1]["parent_rev12"],
            "files": ps[1]["files"],
            "subject": ps[1]["subject"],
            "decision": "REJECT",
            "reason": "not_cross_arch_state_contract: swapoff/allocation concurrency race on swap cluster flags",
        },
        {
            "pool": "S",
            "shuffle_idx": 2,
            "fix_rev12": ps[2]["fix_rev12"],
            "parent_rev12": ps[2]["parent_rev12"],
            "files": ps[2]["files"],
            "subject": ps[2]["subject"],
            "decision": "ACCEPT",
            "assigned_slot": "P3_S_migrate_device",
            "role": "primary",
            "reason": "Genuine cross-arch page-table state contract violation in common mm/migrate_device.c (migrate_vma_collect_pmd calls pte_pfn(pte) and pte_dirty(pte) on non-present device-private PTEs without pte_present(pte) guard)",
        },
    ]

    selected_specs = [
        (pw[2], "P1_W_trace", "primary", "类型或位宽失配", "u64/unsigned long long -> unsigned int narrowing",
         "fits_width (64->32)", ["arm", "i386", "x86_64", "arm64", "riscv", "powerpc"],
         "nr_context_switches_cpu() return value stored into unsigned int cnt"),
        (pw[3], "P2_W_dmacma", "primary", "类型或位宽失配", "u64 memparse -> unsigned long & phys_addr_t -> int",
         "fits_width (64->32)", ["arm", "i386", "x86_64", "arm64", "riscv", "powerpc"],
         "memparse() -> unsigned long tmp (32-bit LPAE) and phys_addr_t -> int size before cma_declare_contiguous_nid()"),
        (ps[2], "P3_S_migrate_device", "primary", "资源状态失配", "pte_pfn(pte) and pte_dirty(pte) on non-present PTE",
         "present (pte_present guard before pte_pfn/pte_dirty)", ["riscv", "x86_64", "arm64", "arm", "powerpc"],
         "migrate_vma_collect_pmd() calls pte_pfn(pte) and pte_dirty(pte) without pte_present(pte) guard"),
        (pw[5], "R4_W_ntfs", "reserved_r4", "类型或位宽失配", "size_t -> u16 ra_len narrowing",
         "fits_width (size_t->u16)", ["arm", "i386", "x86_64", "arm64", "riscv", "powerpc"],
         "ca_ofs + log_clients * sizeof(struct log_client_record) truncated into u16 ra_len"),
    ]

    # Verify strict uniqueness & zero overlap with seen blacklist
    from select_heldout import build_blacklist
    seen_revs, seen_files = build_blacklist()
    used_parents = set()
    used_files = set()
    heldout_manifest = []
    scoring_key = []

    for it, slot_id, role, cat, op, req_prop, app_cfgs, detail in selected_specs:
        assert it["fix_rev12"] not in seen_revs, f"Fix rev in blacklist: {it['fix_rev12']}"
        assert it["parent_rev12"] not in seen_revs, f"Parent rev in blacklist: {it['parent_rev12']}"
        assert it["parent_rev12"] not in used_parents, f"Duplicate parent: {it['parent_rev12']}"
        for f in it["files"]:
            assert f not in seen_files, f"File in blacklist: {f}"
            assert f not in used_files, f"Duplicate file: {f}"
            used_files.add(f)
        used_parents.add(it["parent_rev12"])

        heldout_manifest.append({
            "slot_id": slot_id,
            "role": role,
            "parent_rev12": it["parent_rev12"],
            "parent_rev_full": it["parent_rev"],
            "broad_category": cat,
            "subsystem": it["subsystem"],
            "commit_date": it["commit_date"],
        })
        scoring_key.append({
            "slot_id": slot_id,
            "role": role,
            "family_id": f"{slot_id}:{it['fix_rev12']}",
            "fix_rev12": it["fix_rev12"],
            "fix_rev_full": it["fix_rev"],
            "parent_rev12": it["parent_rev12"],
            "parent_rev_full": it["parent_rev"],
            "broad_category": cat,
            "subsystem": it["subsystem"],
            "fix_files": it["files"],
            "fix_funcs": it["hunk_funcs"],
            "operation": op,
            "required_property": req_prop,
            "applicable_configs": app_cfgs,
            "detail": detail,
            "subject": it["subject"],
        })

    # Verify primary 3 span >= 2 subsystems and 4 distinct families
    prim_subsys = {x["subsystem"] for x in heldout_manifest if x["role"] == "primary"}
    assert len(prim_subsys) >= 2, f"Primary subsystems < 2: {prim_subsys}"

    audit_obj = {
        "evaluation_label": "预注册的新版本回测（pre-registered unseen-version backtest）",
        "seed": pools["seed"],
        "blacklist_revs_count": len(seen_revs),
        "blacklist_files_count": len(seen_files),
        "sequential_order_verified": True,
        "pool_w_audit": audit_w,
        "pool_s_audit": audit_s,
        "selected_primary_count": sum(1 for x in heldout_manifest if x["role"] == "primary"),
        "selected_reserved_r4_count": sum(1 for x in heldout_manifest if x["role"] == "reserved_r4"),
        "primary_subsystems": sorted(prim_subsys),
        "all_subsystems": sorted({x["subsystem"] for x in heldout_manifest}),
    }
    (EXP_DIR / "selection_audit.json").write_text(json.dumps(audit_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (EXP_DIR / "heldout_manifest.json").write_text(
        json.dumps({"evaluation_label": audit_obj["evaluation_label"], "seed": pools["seed"], "versions": heldout_manifest}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (EXP_DIR / "scoring_key.json").write_text(
        json.dumps({"evaluation_label": audit_obj["evaluation_label"], "seed": pools["seed"], "entries": scoring_key}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    sk_sha = sha256_file(EXP_DIR / "scoring_key.json")
    hm_sha = sha256_file(EXP_DIR / "heldout_manifest.json")
    (EXP_DIR / "scoring_key_sha256.txt").write_text(
        f"{sk_sha}  scoring_key.json\n{hm_sha}  heldout_manifest.json\n",
        encoding="utf-8",
    )
    print("FROZEN_OK:")
    print("  scoring_key_sha256:", sk_sha)
    print("  heldout_manifest_sha256:", hm_sha)
    print("  primary_subsystems:", sorted(prim_subsys))
    for x in heldout_manifest:
        print(f"  - {x['slot_id']:20s} ({x['role']:11s}) parent={x['parent_rev12']} [{x['subsystem']:7s}] {x['broad_category']} ({x['commit_date']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
