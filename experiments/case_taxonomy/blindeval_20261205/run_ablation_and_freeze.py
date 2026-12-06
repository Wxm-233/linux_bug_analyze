#!/usr/bin/env python3
"""Plan 19 Round 3 decoupled ablation + hash freezing (BEFORE unblinding).

Runs all 12 (WS x Source-2) combos x 3 rankers on every primary version from
blindprep_20261205/heldout_manifest.json that completed build/scan verification,
verifies live_calls == 0 everywhere, and freezes ALL output SHA256 hashes into
out/frozen_outputs_sha256.json BEFORE any unblinding against scoring_key.json.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO_ROOT = EXP_DIR.parents[2]
PREP_DIR = CT / "blindprep_20261205"

for p in (str(REPO_ROOT), str(PREP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_blind_ablation as RBA  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    hm = TU.jload(PREP_DIR / "heldout_manifest.json")
    prim_vers = [x for x in hm["versions"] if x["role"] == "primary"]
    out_root = EXP_DIR / "out"

    nc = RBA.build_norm_cache()
    print("[norm_cache]", json.dumps(nc, ensure_ascii=False), flush=True)

    summary = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "norm_cache": nc, "versions": {}}
    frozen_hashes = {}

    for v in prim_vers:
        r12 = v["parent_rev12"]
        ver_dir = out_root / r12
        man_p = ver_dir / "run_manifest.json"
        if not man_p.exists() or not TU.jload(man_p).get("pass"):
            summary["versions"][r12] = {"status": "build_or_scan_incomplete", "slot_id": v["slot_id"]}
            print(f"[{r12}] SKIPPED (run_manifest missing or failed)", flush=True)
            continue

        t0 = time.time()
        combos = RBA.run_version_matrix(
            r12=r12,
            base_table_path=ver_dir / "table.json",
            base_cards_dir=ver_dir / "cards",
            ws_legacy_dir=ver_dir / "ws_legacy",
            ws_v2_dir=ver_dir / "ws_v2",
            req_cache_dir=ver_dir / "req_cache",
            out_root=out_root,
            ws_arms=("W0", "W1_old", "W1_v2"),
            s2_arms=("S0", "Sk", "Sp_matched", "Sp_all"),
            reuse_existing=True,
        )
        ver_sum = {"status": "ok", "slot_id": v["slot_id"], "seconds": round(time.time() - t0, 1), "combos": {}}
        for cname, cres in sorted(combos.items()):
            assert cres["recv_stats"].get("live_calls", 0) == 0, f"LIVE CALL in {r12}/{cname}!"
            cdir = ver_dir / "ablation" / cname
            rel_tbl = str((cdir / "table.json").relative_to(REPO_ROOT))
            frozen_hashes[rel_tbl] = cres["table_sha256"]
            for rname, rsha in sorted(cres["ranker_sha256"].items()):
                rel_rq = str((cdir / f"ranked_queue_{rname}.json").relative_to(REPO_ROOT))
                frozen_hashes[rel_rq] = rsha
            ver_sum["combos"][cname] = {
                "rows_total": cres["rows_total"],
                "by_engine": cres["by_engine"],
                "path_breakdown": cres["path_breakdown"],
                "table_sha256": cres["table_sha256"],
                "ranker_sha256": cres["ranker_sha256"],
                "recv_anchors": cres["recv_stats"].get("anchors"),
                "recv_accepted": cres["recv_stats"].get("accepted"),
                "recv_rows_mounted": cres["recv_stats"].get("rows_with_receiver_property"),
                "live_calls": cres["recv_stats"].get("live_calls", 0),
                "program_path_used": cres["program_path_used"],
            }
        summary["versions"][r12] = ver_sum
        print(
            f"[{r12}] ablation ok in {ver_sum['seconds']}s: "
            f"W0={ver_sum['combos']['W0_S0']['rows_total']}, "
            f"W1_old={ver_sum['combos']['W1_old_S0']['rows_total']}, "
            f"W1_v2={ver_sum['combos']['W1_v2_S0']['rows_total']}",
            flush=True,
        )

    TU.jdump(summary, out_root / "ablation_summary.json", indent=2)
    TU.jdump(
        {
            "frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "file_count": len(frozen_hashes),
            "files": frozen_hashes,
        },
        out_root / "frozen_outputs_sha256.json",
        indent=2,
    )
    print(f"FROZEN {len(frozen_hashes)} output files into out/frozen_outputs_sha256.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
