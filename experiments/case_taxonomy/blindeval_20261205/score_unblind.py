#!/usr/bin/env python3
"""Plan 19 Round 3: One-shot unblinding & dual-denominator scoring (blindeval_20261205).

Verifies ALL 144 frozen output SHA256s + scoring_key.json SHA256 BEFORE scoring.
Reports:
  - Pre-registered denominator (3 families) and scorable denominator (compiled in matrix)
  - Per-family loc hit & strict hit across all 12 (WS x S2) combos x 3 rankers
  - Full-table, Top-35, Top-99, first correct rank, 3-way path.outcome breakdown
  - Read-only root-cause diagnostic for any missed target (zero mutation of outputs)
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO = EXP_DIR.parents[2]
PREP_DIR = CT / "blindprep_20261205"
ANYVER_ROOT = Path("/root/work/anyver")
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from static_analyzer import textutil as TU  # noqa: E402


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_frozen() -> dict:
    sk_expected = (PREP_DIR / "scoring_key_sha256.txt").read_text(encoding="utf-8").splitlines()[0].split()[0]
    sk_actual = sha256_file(PREP_DIR / "scoring_key.json")
    assert sk_actual == sk_expected, f"scoring_key SHA mismatch: {sk_actual} != {sk_expected}"

    fo = TU.jload(EXP_DIR / "out/frozen_outputs_sha256.json")
    bad = []
    for rel, exp_sha in fo["files"].items():
        if sha256_file(REPO / rel) != exp_sha:
            bad.append(rel)
    assert not bad, f"Frozen outputs mutated before unblinding: {bad[:5]}"
    return {"scoring_key_sha256": sk_actual, "frozen_files_checked": len(fo["files"]), "mismatches": 0}


def check_target_compiled(r12: str, fix_files: list[str]) -> dict:
    """Check which builds in the 5-build matrix compiled each target .c file (from /root/work/anyver)."""
    res = {}
    base = ANYVER_ROOT / r12
    for arch in ("riscv", "x86_64", "arm64", "arm", "powerpc"):
        ccp = base / f"cc_{arch}.json"
        if not ccp.exists():
            res[arch] = None
            continue
        arr = json.loads(ccp.read_text(encoding="utf-8"))
        files_set = {
            (e.get("file", "").split("/src/", 1)[1] if "/src/" in e.get("file", "") else e.get("file", "").lstrip("./"))
            for e in arr
        }
        res[arch] = {f: (f in files_set) for f in fix_files}
    return res


def row_matches_target(row: dict, entry: dict) -> tuple[bool, bool, str]:
    """Return (loc_hit, strict_hit, reason) for one candidate row against a pre-registered target entry."""
    rfile = (row.get("file") or "").strip()
    rfunc = (row.get("func") or "").strip()
    if rfile not in set(entry["fix_files"]) or rfunc not in set(entry["fix_funcs"]):
        return False, False, ""

    eng = row.get("engine") or ""
    sig = row.get("sig") or ""
    res_txt = row.get("resource") or ""
    prop_txt = row.get("prop") or ""
    blob = f"{sig} {res_txt} {prop_txt}"

    slot = entry["slot_id"]
    if slot == "P1_W_trace":
        strict = (eng in ("WS", "WT")) and (
            "nr_context_switches" in blob or "cnt" in blob or "u64" in blob or "unsigned long long" in blob
        )
        return True, strict, f"eng={eng} sig={sig}"
    if slot == "P2_W_dmacma":
        strict = (eng in ("WS", "WT")) and (
            "memparse" in blob or "cma" in blob or "phys_addr_t" in blob or "size" in blob
        )
        return True, strict, f"eng={eng} sig={sig}"
    if slot == "P3_S_migrate_device":
        strict = (eng in ("P1", "XV", "XA")) and (
            "pte_pfn" in blob or "pte_dirty" in blob or "present" in blob
        )
        return True, strict, f"eng={eng} sig={sig}"
    return True, False, f"eng={eng} sig={sig}"


def diagnose_target_in_archive(r12: str, entry: dict) -> dict:
    """Read-only diagnostic of how the target file/func appeared in boundary records, tasks, and WS scans."""
    fix_files = set(entry["fix_files"])
    fix_funcs = set(entry["fix_funcs"])
    diag = {
        "compiled_in_5builds": check_target_compiled(r12, entry["fix_files"]),
        "boundary_records_in_target_func": {},
        "ws_v2_arm_tasks_in_target_func": [],
        "ws_v2_i386_tasks_in_target_func": [],
        "anyver_cls3_tasks_in_target_func": [],
    }
    # Check boundary records in /root/work/anyver/<r12>/rec_<arch>.json.gz
    for arch in ("riscv", "x86_64", "arm64", "arm", "powerpc"):
        rp = ANYVER_ROOT / r12 / f"rec_{arch}.json.gz"
        if not rp.exists():
            continue
        cnt = 0
        ifaces = Counter()
        with gzip.open(rp, "rt", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        recs = data["records"] if isinstance(data, dict) and "records" in data else (data if isinstance(data, list) else [])
        for r in recs:
            if not isinstance(r, dict):
                continue
            fl = r.get("file") or r.get("caller_file") or ""
            fn = r.get("func") or r.get("caller") or r.get("F") or ""
            if fl in fix_files and fn in fix_funcs:
                cnt += 1
                ifaces[r.get("callee") or r.get("iface") or r.get("target") or "?"] += 1
        diag["boundary_records_in_target_func"][arch] = {"count": cnt, "top_callees": dict(ifaces.most_common(10))}

    # Check WS v2 arm & i386 tasks
    for mode, key in (("arm", "ws_v2_arm_tasks_in_target_func"), ("i386", "ws_v2_i386_tasks_in_target_func")):
        tp = EXP_DIR / "out" / r12 / "ws_v2" / mode / "tasks.json.gz"
        if tp.exists():
            tasks = json.loads(gzip.open(tp, "rt", encoding="utf-8").read())
            for t in tasks:
                fl = t.get("file") or t.get("unit") or ""
                fn = t.get("func") or (t.get("F", "").split(":")[-1] if ":" in str(t.get("F", "")) else "")
                if fl in fix_files or any(ff in str(t.get("F", "")) for ff in fix_files):
                    if fn in fix_funcs or any(fn2 in str(t.get("F", "")) for fn2 in fix_funcs):
                        diag[key].append({
                            "F": t.get("F"),
                            "line": t.get("line"),
                            "mode": t.get("mode"),
                            "state": t.get("state"),
                            "verdict": t.get("verdict"),
                            "why": t.get("why"),
                        })
    # Check base cls3wire / evid tasks (if present)
    base_tbl = TU.jload(EXP_DIR / "out" / r12 / "table.json")
    same_file_rows = [
        {"no": r["no"], "engine": r["engine"], "file": r["file"], "line": r["line"], "func": r["func"], "sig": r["sig"]}
        for r in base_tbl["rows"]
        if r.get("file") in fix_files
    ]
    diag["base_table_rows_in_target_file"] = same_file_rows

    # Also check cls3wire/evid/replay/t3 and task4 task files for target func
    for sub in ("cls3wire/evid/replay/t3/out/cands.json", "cls3wire/evid/replay/out/cands.json"):
        cp = EXP_DIR / "out" / r12 / sub
        if cp.exists():
            obj = TU.jload(cp)
            if isinstance(obj, dict):
                for eng, lst in obj.items():
                    if not isinstance(lst, list):
                        continue
                    for x in lst:
                        if isinstance(x, dict) and (x.get("file") in fix_files or x.get("func") in fix_funcs):
                            if x.get("func") in fix_funcs:
                                diag["anyver_cls3_tasks_in_target_func"].append(
                                    {"src": sub, "engine": eng, "file": x.get("file"), "line": x.get("line"), "func": x.get("func"), "sig": x.get("sig"), "verdict": x.get("verdict")}
                                )
    return diag


def main() -> int:
    verif = verify_frozen()
    sk = TU.jload(PREP_DIR / "scoring_key.json")
    prim_entries = [e for e in sk["entries"] if e["role"] == "primary"]
    ab_sum = TU.jload(EXP_DIR / "out/ablation_summary.json")

    unblind = {
        "verification": verif,
        "preregistered_denominator": len(prim_entries),
        "versions": {},
        "matrix_totals": {},
    }

    # Aggregate across all 3 primary versions for each (combo, ranker)
    agg: dict[tuple[str, str], dict] = {}
    scorable_count = 0

    for entry in prim_entries:
        r12 = entry["parent_rev12"]
        slot = entry["slot_id"]
        diag = diagnose_target_in_archive(r12, entry)
        compiled_any = any(
            any(v.values()) for v in diag["compiled_in_5builds"].values() if isinstance(v, dict)
        )
        if compiled_any:
            scorable_count += 1

        ver_res = {
            "slot_id": slot,
            "family_id": entry["family_id"],
            "fix_rev12": entry["fix_rev12"],
            "parent_rev12": r12,
            "broad_category": entry["broad_category"],
            "subsystem": entry["subsystem"],
            "fix_files": entry["fix_files"],
            "fix_funcs": entry["fix_funcs"],
            "compiled_in_standard_matrix": compiled_any,
            "diagnostic": diag,
            "combos": {},
        }

        ab_ver = ab_sum["versions"][r12]
        for cname in sorted(ab_ver["combos"].keys()):
            cdir = EXP_DIR / "out" / r12 / "ablation" / cname
            tbl = TU.jload(cdir / "table.json")
            rows_by_no = {r["no"]: r for r in tbl["rows"]}

            loc_nos = []
            strict_nos = []
            hit_details = []
            for r in tbl["rows"]:
                lh, sh, why = row_matches_target(r, entry)
                if lh:
                    loc_nos.append(r["no"])
                if sh:
                    strict_nos.append(r["no"])
                if lh or sh:
                    hit_details.append({"no": r["no"], "loc": lh, "strict": sh, "detail": why, "path_outcome": (r.get("path") or {}).get("outcome")})

            rank_evals = {}
            for rname in ("R_legacy", "R_v2", "R_no_recv_hist"):
                rq = TU.jload(cdir / f"ranked_queue_{rname}.json")
                rank_of_no = {x["no"]: x["rank"] for x in rq["ranked"]}
                loc_ranks = sorted(rank_of_no[n] for n in loc_nos if n in rank_of_no)
                strict_ranks = sorted(rank_of_no[n] for n in strict_nos if n in rank_of_no)
                re_obj = {
                    "loc_hit_full": len(loc_nos) > 0,
                    "strict_hit_full": len(strict_nos) > 0,
                    "first_loc_rank": loc_ranks[0] if loc_ranks else None,
                    "first_strict_rank": strict_ranks[0] if strict_ranks else None,
                    "strict_top35": bool(strict_ranks and strict_ranks[0] <= 35),
                    "strict_top99": bool(strict_ranks and strict_ranks[0] <= 99),
                    "loc_top35": bool(loc_ranks and loc_ranks[0] <= 35),
                    "loc_top99": bool(loc_ranks and loc_ranks[0] <= 99),
                    "all_strict_ranks": strict_ranks,
                }
                rank_evals[rname] = re_obj

                ak = (cname, rname)
                if ak not in agg:
                    agg[ak] = {
                        "combo": cname,
                        "ranker": rname,
                        "strict_full_families": 0,
                        "strict_top35_families": 0,
                        "strict_top99_families": 0,
                        "loc_full_families": 0,
                        "loc_top35_families": 0,
                        "loc_top99_families": 0,
                        "by_cat_strict_top99": Counter(),
                        "by_cat_strict_full": Counter(),
                    }
                if re_obj["strict_hit_full"]:
                    agg[ak]["strict_full_families"] += 1
                    agg[ak]["by_cat_strict_full"][entry["broad_category"]] += 1
                if re_obj["strict_top35"]:
                    agg[ak]["strict_top35_families"] += 1
                if re_obj["strict_top99"]:
                    agg[ak]["strict_top99_families"] += 1
                    agg[ak]["by_cat_strict_top99"][entry["broad_category"]] += 1
                if re_obj["loc_hit_full"]:
                    agg[ak]["loc_full_families"] += 1
                if re_obj["loc_top35"]:
                    agg[ak]["loc_top35_families"] += 1
                if re_obj["loc_top99"]:
                    agg[ak]["loc_top99_families"] += 1

            ver_res["combos"][cname] = {
                "rows_total": len(tbl["rows"]),
                "path_breakdown": ab_ver["combos"][cname]["path_breakdown"],
                "hit_details": hit_details,
                "rankers": rank_evals,
            }
        unblind["versions"][r12] = ver_res

    unblind["scorable_denominator"] = scorable_count
    unblind["matrix_totals"] = {
        f"{c}__{r}": {
            **v,
            "by_cat_strict_top99": dict(v["by_cat_strict_top99"]),
            "by_cat_strict_full": dict(v["by_cat_strict_full"]),
        }
        for (c, r), v in sorted(agg.items())
    }
    TU.jdump(unblind, EXP_DIR / "out/unblinded_scores.json", indent=2)

    print("=== ONE-SHOT UNBLINDED SUMMARY ===")
    print(f"Pre-registered denominator: {unblind['preregistered_denominator']}, Scorable denominator: {scorable_count}")
    for r12, vr in unblind["versions"].items():
        c_v2 = vr["combos"]["W1_v2_Sk"]
        r_v2 = c_v2["rankers"]["R_v2"]
        c_base = vr["combos"]["W0_S0"]
        r_base = c_base["rankers"]["R_legacy"]
        print(
            f"  {vr['slot_id']:20s} ({r12}) compiled={vr['compiled_in_standard_matrix']} | "
            f"Base(W0_S0/R_leg): strict={r_base['strict_hit_full']} rank={r_base['first_strict_rank']} | "
            f"Full(W1_v2_Sk/R_v2): strict={r_v2['strict_hit_full']} rank={r_v2['first_strict_rank']} hits={c_v2['hit_details']}"
        )
        print(f"    diag boundary={vr['diagnostic']['boundary_records_in_target_func']}")
        print(f"    diag target_file_rows={len(vr['diagnostic']['base_table_rows_in_target_file'])} ws_arm={len(vr['diagnostic']['ws_v2_arm_tasks_in_target_func'])} ws_i386={len(vr['diagnostic']['ws_v2_i386_tasks_in_target_func'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
