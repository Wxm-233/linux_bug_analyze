#!/usr/bin/env python3
"""Build blinded stratified FP-burden audit packets (Plan 19 Round 3, blindeval_20261205).

For each of the 3 primary versions (final arm W1_v2_Sk + R_v2):
- Partition distinct candidate families (engine, file, func) into 3 strata:
    Top 35 (rank 1..35), Mid 36..99 (rank 36..99), Tail 100+ (rank >= 100)
- Draw up to 6 distinct families per stratum with fixed seed=20261205
- Emit:
    out/fp_blind_packets.json   (stripped of rank, tier, stratum, and scheme name)
    out/fp_secret_strata.json   (exact stratum sizes N_h, sample sizes n_h, weights N_h/n_h)
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO = EXP_DIR.parents[2]
PREP_DIR = CT / "blindprep_20261205"
LINUX = Path("/root/repos/linux")
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from static_analyzer import textutil as TU  # noqa: E402

SEED = 20261205
PER_STRATUM = 6


def git_snippet(rev: str, rel_file: str, line: int, radius: int = 18) -> str:
    cp = subprocess.run(["git", "-C", str(LINUX), "show", f"{rev}:{rel_file}"], capture_output=True, text=True, errors="replace")
    if cp.returncode != 0:
        return f"<unable to load {rev}:{rel_file}>"
    lines = cp.stdout.splitlines()
    lo = max(1, line - radius)
    hi = min(len(lines), line + radius)
    return "\n".join(f"{i:5d}: {lines[i-1]}" for i in range(lo, hi + 1))


def main() -> int:
    hm = TU.jload(PREP_DIR / "heldout_manifest.json")
    prim_vers = [x for x in hm["versions"] if x["role"] == "primary"]

    rng = random.Random(SEED)
    blind_items = []
    secret_map = {}
    strata_meta = {}

    for v in prim_vers:
        r12 = v["parent_rev12"]
        cdir = EXP_DIR / "out" / r12 / "ablation" / "W1_v2_Sk"
        tbl = TU.jload(cdir / "table.json")
        rq = TU.jload(cdir / "ranked_queue_R_v2.json")
        rows_by_no = {r["no"]: r for r in tbl["rows"]}

        # Group into distinct candidate families by (engine, file, func), keeping highest-ranked representative
        fams_by_stratum = {"top35": [], "mid36_99": [], "tail100p": []}
        seen_fams = set()
        for item in rq["ranked"]:
            fk = (item["engine"], item["file"], item["func"])
            if fk in seen_fams:
                continue
            seen_fams.add(fk)
            rk = item["rank"]
            st = "top35" if rk <= 35 else ("mid36_99" if rk <= 99 else "tail100p")
            fams_by_stratum[st].append((rk, item["tier"], rows_by_no[item["no"]]))

        strata_meta[r12] = {}
        for st in ("top35", "mid36_99", "tail100p"):
            pop = fams_by_stratum[st]
            n_pop = len(pop)
            n_draw = min(PER_STRATUM, n_pop)
            picked = rng.sample(pop, n_draw)
            strata_meta[r12][st] = {
                "N_families": n_pop,
                "n_sampled": n_draw,
                "weight": round(n_pop / n_draw, 4) if n_draw else 0.0,
            }
            for rk, tier, row in picked:
                pid = f"FP_{len(blind_items)+1:03d}"
                blind_items.append({
                    "packet_id": pid,
                    "rev": r12,
                    "engine": row["engine"],
                    "check": row.get("check"),
                    "file": row["file"],
                    "line": row["line"],
                    "func": row["func"],
                    "arch": row.get("arch"),
                    "sig": row.get("sig"),
                    "resource": row.get("resource"),
                    "prop": row.get("prop"),
                    "path_outcome": (row.get("path") or {}).get("outcome"),
                    "per_build_summary": [
                        {"build": b["build"], "verdict": b["verdict"], "bad": b.get("bad")}
                        for b in (row.get("per_build") or [])
                    ],
                    "snippet": git_snippet(r12, row["file"], int(row["line"] or 1)),
                })
                secret_map[pid] = {
                    "rev": r12,
                    "stratum": st,
                    "rank": rk,
                    "tier": tier,
                    "row_no": row["no"],
                    "family_key": f"{row['engine']}|{row['file']}|{row['func']}",
                }

    # Shuffle blind packet order so reviewer cannot guess stratum from packet_id order!
    rng.shuffle(blind_items)
    for i, it in enumerate(blind_items, 1):
        old_id = it["packet_id"]
        new_id = f"B{i:03d}"
        it["packet_id"] = new_id
        secret_map[new_id] = secret_map.pop(old_id)

    # Deduplicate note: count how many unique (engine, file, func, sig) appear across the 54 blinded slots
    uniq_sigs = {(it["engine"], it["file"], it["func"], it["sig"]) for it in blind_items}

    TU.jdump(
        {"seed": SEED, "total_packets": len(blind_items), "unique_candidates": len(uniq_sigs), "packets": blind_items},
        EXP_DIR / "out/fp_blind_packets.json",
        indent=2,
    )
    TU.jdump(
        {"seed": SEED, "strata_meta": strata_meta, "secret_map": secret_map},
        EXP_DIR / "out/fp_secret_strata.json",
        indent=2,
    )
    print(f"Generated {len(blind_items)} blinded FP packets ({len(uniq_sigs)} unique engine|file|func|sig)")
    for r12, sm in strata_meta.items():
        print(f"  {r12}: {sm}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
