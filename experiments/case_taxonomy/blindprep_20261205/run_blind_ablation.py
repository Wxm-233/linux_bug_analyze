#!/usr/bin/env python3
"""Decoupled ablation & ranking harness (Plan 19 Round 2, blindprep_20261205).

Cleanly separates:
  - WS arm:      W0 | W1_old (depth=1) | W1_v2 (depth=3 + bitfield write)
  - Source-2:    S0 (off) | Sk (frozen Kimi cache, 0 live calls) | Sp_matched | Sp_all
  - Ranker arm:  R_legacy (ws_t3_mode=legacy) | R_v2 (ws_t3_mode=v2) | R_no_recv_hist (historical baseline only)

Eliminates the pareval_ws confounder where S0 switched rankers while Sk did not.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO_ROOT = EXP_DIR.parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from static_analyzer import pipeline as PL
from static_analyzer import ranker as RK
from static_analyzer import recv_premise as RP
from static_analyzer import req_extract as RE
from static_analyzer import textutil as TU
from static_analyzer import ws_merge as WM

LINUX_GIT = Path("/root/repos/linux")
ANYVER_ROOT = Path("/root/work/anyver")
CACHE_DIR = CT / "preassign_20261204" / "out" / "cache"
EXTRA_CACHES = (
    CT / "recvmain_20261203" / "out" / "cache",
    CT / "recvrole5_20261203" / "out" / "cache",
    CT / "recvrole4_20261203" / "out" / "cache",
    CT / "recvrole3_20261203" / "out" / "cache",
    CT / "recvrole2_20261203" / "out" / "cache",
)
NORM_CACHE_DIR = EXP_DIR / "out" / "_norm_cache"

PROXY2ROLE = {
    "前提": "使用前提",
    "失败处理": "前一步失败处理",
    "查询结果": "正常查询结果",
    "分派": "正常分派",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rev_full(rev: str) -> str:
    return subprocess.check_output(["git", "-C", str(LINUX_GIT), "rev-parse", rev], text=True).strip()


def build_norm_cache() -> dict:
    """Build 0-collision line-number-normalized cache pool via RP.build_norm_index."""
    meta_p = NORM_CACHE_DIR / "_meta.json"
    if meta_p.exists():
        return TU.jload(meta_p)
    df_rev = "df2908090cda"
    funcs = TU.jload(CT / "recvrole1_20261202" / "out" / df_rev / "funcs.json.gz")
    reqs = TU.jload(CT / "recvrole1_20261202" / "out" / df_rev / "reqs.json.gz")
    base_tbl = TU.jload(CT / "pathall_20261202" / "out" / "table.json")
    ctx = RP.VersionContext(df_rev, LINUX_GIT, funcs)
    units_pa = RP.extract_units(
        ctx, ANYVER_ROOT / df_rev, reqs,
        include_pre_assign=True, ws_seed_rows=base_tbl["rows"], filter_nommu=True,
    )
    units_nopa = RP.extract_units(
        ctx, ANYVER_ROOT / df_rev, reqs,
        include_pre_assign=False, ws_seed_rows=base_tbl["rows"], filter_nommu=True,
    )
    res = RP.build_norm_index(
        list(units_pa["units"]) + list(units_nopa["units"]),
        (CACHE_DIR, *EXTRA_CACHES),
        NORM_CACHE_DIR,
        ctx=ctx,
    )
    assert res.get("collision_count", 0) == 0, f"Norm cache collisions: {res}"
    TU.jdump(res, meta_p)
    return res


def ensure_req_cache(r12: str, full: str, cache_dir: Path) -> tuple[Path, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    funcs_p = cache_dir / "funcs.json.gz"
    reqs_p = cache_dir / "reqs.json.gz"
    if not (funcs_p.exists() and reqs_p.exists()):
        tmp_src = Path("/root/work/blind_eval") / r12 / "src_req_tmp"
        shutil.rmtree(tmp_src, ignore_errors=True)
        tmp_src.mkdir(parents=True, exist_ok=True)
        try:
            p1 = subprocess.Popen(["git", "-C", str(LINUX_GIT), "archive", "--format=tar", r12], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(tmp_src)], stdin=p1.stdout, check=True)
            p1.wait()
            funcs, reqs, _cross, _meta = RE.extract_funcs_and_reqs(tmp_src, jobs=16)
            TU.jdump(funcs, funcs_p)
            TU.jdump(reqs, reqs_p)
        finally:
            shutil.rmtree(tmp_src, ignore_errors=True)
    return funcs_p, reqs_p


def program_answer5(u: dict) -> dict:
    role = PROXY2ROLE[u["proxy"]]
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    return {"value": u["param"], "condition": cno, "role": role, "evidence": [cno]}


def evaluate_units_program(units_data: dict, allowed_uids: set[str] | None = None) -> list[dict]:
    """Pure deterministic program_answer5 + RP.check5 baseline (0 LLM calls)."""
    results = []
    for u in units_data["units"]:
        uid = u["uid"]
        if u.get("status") != "有使用证据":
            results.append({"uid": uid, "outcome": "未送模型", "why": [u.get("status", "无证据")]})
            continue
        if allowed_uids is not None and uid not in allowed_uids:
            results.append({"uid": uid, "outcome": "缓存未命中", "why": ["matched_to_kimi_cache_miss"]})
            continue
        ans = program_answer5(u)
        outcome, why = RP.check5(u, ans)
        results.append({
            "uid": uid,
            "first": {"cached": False, "program": True, "ok": True},
            "answer": ans,
            "outcome": outcome,
            "why": why,
        })
    return results


def compute_all_rankers(rows: list[dict]) -> dict[str, dict]:
    """Apply R_legacy, R_v2, and historical R_no_recv_hist to the EXACT SAME candidate table."""
    return {
        "R_legacy": RK.rank_table(rows, ws_t3_mode="legacy"),
        "R_v2": RK.rank_table(rows, ws_t3_mode="v2"),
        "R_no_recv_hist": RK.rank_table_baseline_no_recv(rows),
    }


def path_outcome_breakdown(rows: list[dict]) -> dict[str, int]:
    """Explicit 3-way breakdown avoiding denominator distortion from unanalyzed WS rows."""
    c = Counter()
    for r in rows:
        outc = (r.get("path") or {}).get("outcome")
        if r.get("engine") == "WS" or outc in (None, "", "不适用"):
            c["unanalyzed_or_na"] += 1
        elif outc == "未知":
            c["analyzed_unknown"] += 1
        else:
            c["analyzed_conclusive"] += 1
    return dict(c)


def run_single_combo(
    *,
    r12: str,
    full: str,
    base_table_path: Path,
    base_cards_dir: Path,
    ws_arm: str,        # "W0" | "W1_old" | "W1_v2"
    ws_dir: Path | None,
    s2_arm: str,        # "S0" | "Sk" | "Sp_matched" | "Sp_all"
    funcs_path: Path,
    reqs_path: Path,
    out_dir: Path,
    kimi_hit_uids: set[str] | None = None,
    reuse_existing: bool = False,
) -> dict:
    if reuse_existing and (out_dir / "table.json").exists() and (out_dir / "ranked_queue_R_v2.json").exists():
        tbl = TU.jload(out_dir / "table.json")
        recv_stats = TU.jload(out_dir / "recv_stats.json")
        rankers = {
            rname: TU.jload(out_dir / f"ranked_queue_{rname}.json")
            for rname in ("R_legacy", "R_v2", "R_no_recv_hist")
        }
        rank_hashes = {
            rname: sha256_file(out_dir / f"ranked_queue_{rname}.json")
            for rname in ("R_legacy", "R_v2", "R_no_recv_hist")
        }
        hit_uids = None
        if s2_arm == "Sk" and (out_dir / "receiver_premises.json").exists():
            rp_data = TU.jload(out_dir / "receiver_premises.json")
            hit_uids = {
                p["uid"]
                for p in rp_data["premises"]
                if p.get("status") == "有使用证据" and p.get("outcome") != "缓存未命中"
            }
        elif s2_arm == "Sp_matched":
            hit_uids = kimi_hit_uids
        return {
            "ws_arm": ws_arm,
            "s2_arm": s2_arm,
            "combo": f"{ws_arm}_{s2_arm}",
            "rows_total": len(tbl["rows"]),
            "by_engine": dict(sorted(Counter(r["engine"] for r in tbl["rows"]).items())),
            "path_breakdown": path_outcome_breakdown(tbl["rows"]),
            "table_sha256": sha256_file(out_dir / "table.json"),
            "ranker_sha256": rank_hashes,
            "recv_stats": recv_stats,
            "program_path_used": bool(recv_stats.get("program_path")),
            "hit_uids": hit_uids,
            "rankers": rankers,
            "rows": tbl["rows"],
        }
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rec_dir = ANYVER_ROOT / r12
    ws_profile = "none" if ws_arm == "W0" else "lite"

    if s2_arm in ("S0", "Sk"):
        recv_mode = "off" if s2_arm == "S0" else "cached"
        tbl, _ = PL.run_pipeline(
            rev=r12,
            src_root=LINUX_GIT,
            git_rev=full,
            rec_dir=rec_dir,
            base_table_path=base_table_path,
            base_cards_dir=base_cards_dir,
            out_dir=out_dir,
            ws_profile=ws_profile,
            ws_dir=ws_dir,
            run_postproc=False,
            recv_mode=recv_mode,
            state_mode="v2",
            polarity_mode="v2",
            include_pre_assign=True,
            ws_seed=True,
            filter_nommu=True,
            cache_dir=CACHE_DIR,
            extra_cache_dirs=EXTRA_CACHES,
            norm_cache_dirs=(NORM_CACHE_DIR,),
            funcs_path=funcs_path,
            reqs_path=reqs_path,
            emit_sidecar_candidates=False,
            ws_t3_mode="v2",
        )
        recv_stats = TU.jload(out_dir / "recv_stats.json")
        hit_uids = None
        if s2_arm == "Sk":
            rp_data = TU.jload(out_dir / "receiver_premises.json")
            hit_uids = {
                p["uid"]
                for p in rp_data["premises"]
                if p.get("status") == "有使用证据" and p.get("outcome") != "缓存未命中"
            }
            assert recv_stats.get("live_calls", 0) == 0, f"LIVE KIMI CALL DETECTED in {r12}/{ws_arm}_{s2_arm}!"
        program_path_used = False
    else:
        base_table = TU.jload(base_table_path)
        base_cards = PL._load_cards_dir(base_cards_dir)
        tbl_ws, cards_ws, ws_status = WM.merge_ws_into_table(
            base_table,
            base_cards,
            ws_profile=ws_profile,
            ws_dir=ws_dir,
            src_root=LINUX_GIT,
            git_rev=full,
            rev=base_table.get("rev") or r12,
        )
        TU.jdump(ws_status, out_dir / "ws_status.json")
        pre_recv_dir = out_dir / "_pre_recv"
        TU.jdump(tbl_ws, pre_recv_dir / "table.json")
        PL._write_cards_dir(cards_ws, pre_recv_dir / "cards")

        funcs = TU.jload(funcs_path)
        reqs = TU.jload(reqs_path)
        ctx = RP.VersionContext(r12, LINUX_GIT, funcs, git_rev=full)
        units_data = RP.extract_units(
            ctx,
            rec_dir,
            reqs,
            include_pre_assign=True,
            ws_seed_rows=tbl_ws["rows"],
            filter_nommu=True,
        )
        allowed = kimi_hit_uids if s2_arm == "Sp_matched" else None
        answers = evaluate_units_program(units_data, allowed_uids=allowed)
        premises = RP.build_premises(units_data, answers, state_mode="v2", polarity_mode="v2")
        tbl, g2_res, summ = RP.apply_to_table(
            tbl_ws,
            pre_recv_dir / "cards",
            premises,
            rec_dir,
            out_dir,
            arch_defs=ctx.arch_defs,
            filter_nommu=True,
            polarity_mode="v2",
            criteria_tag=f"blind_{s2_arm}",
            note_suffix=f"；program_answer5（{s2_arm}）对照追加接收方用法候选性质",
        )
        recv_stats = {
            "rev": r12,
            "mode": s2_arm,
            "program_path": True,
            "anchors": summ["anchors"],
            "sent": summ["sent"],
            "evaluated": sum(1 for a in answers if a.get("outcome") not in ("未送模型", "缓存未命中")),
            "live_calls": 0,
            "accepted": summ["accepted"],
            "rows_total": len(tbl["rows"]),
            "rows_with_receiver_property": summ["rows_with_receiver_property"],
            "g2_pass": g2_res["pass"],
        }
        TU.jdump(recv_stats, out_dir / "recv_stats.json")
        hit_uids = allowed
        program_path_used = True

    # Decoupled ranking: ALWAYS run ALL 3 rankers on the EXACT SAME table!
    rankers = compute_all_rankers(tbl["rows"])
    rank_hashes = {}
    for rname, rq in rankers.items():
        rp = out_dir / f"ranked_queue_{rname}.json"
        TU.jdump(rq, rp)
        rank_hashes[rname] = sha256_file(rp)

    tbl_sha = sha256_file(out_dir / "table.json")
    return {
        "ws_arm": ws_arm,
        "s2_arm": s2_arm,
        "combo": f"{ws_arm}_{s2_arm}",
        "rows_total": len(tbl["rows"]),
        "by_engine": dict(sorted(Counter(r["engine"] for r in tbl["rows"]).items())),
        "path_breakdown": path_outcome_breakdown(tbl["rows"]),
        "table_sha256": tbl_sha,
        "ranker_sha256": rank_hashes,
        "recv_stats": recv_stats,
        "program_path_used": program_path_used,
        "hit_uids": hit_uids,
        "rankers": rankers,
        "rows": tbl["rows"],
    }


def run_version_matrix(
    *,
    r12: str,
    base_table_path: Path,
    base_cards_dir: Path,
    ws_legacy_dir: Path | None,
    ws_v2_dir: Path | None,
    req_cache_dir: Path,
    out_root: Path,
    ws_arms: tuple[str, ...] = ("W0", "W1_old", "W1_v2"),
    s2_arms: tuple[str, ...] = ("S0", "Sk", "Sp_matched", "Sp_all"),
    reuse_existing: bool = False,
) -> dict:
    full = rev_full(r12)
    funcs_p, reqs_p = ensure_req_cache(r12, full, req_cache_dir)
    combos = {}
    for ws_arm in ws_arms:
        wdir = None if ws_arm == "W0" else (ws_legacy_dir if ws_arm == "W1_old" else ws_v2_dir)
        if ws_arm != "W0" and (wdir is None or not wdir.exists()):
            continue
        kimi_hits = None
        # Ensure Sk runs before Sp_matched so Sp_matched uses Sk's exact hit_uids
        ordered_s2 = list(s2_arms)
        if "Sk" in ordered_s2 and "Sp_matched" in ordered_s2 and ordered_s2.index("Sk") > ordered_s2.index("Sp_matched"):
            ordered_s2.remove("Sk")
            ordered_s2.insert(ordered_s2.index("Sp_matched"), "Sk")
        for s2_arm in ordered_s2:
            res = run_single_combo(
                r12=r12,
                full=full,
                base_table_path=base_table_path,
                base_cards_dir=base_cards_dir,
                ws_arm=ws_arm,
                ws_dir=wdir,
                s2_arm=s2_arm,
                funcs_path=funcs_p,
                reqs_path=reqs_p,
                out_dir=out_root / r12 / "ablation" / f"{ws_arm}_{s2_arm}",
                kimi_hit_uids=kimi_hits if s2_arm == "Sp_matched" else None,
                reuse_existing=reuse_existing,
            )
            if s2_arm == "Sk":
                kimi_hits = res["hit_uids"]
            combos[res["combo"]] = res
    return combos


def find_rank(rq: dict, pred) -> tuple[int | None, str | None, int | None]:
    for item in rq["ranked"]:
        if pred(item):
            return item["rank"], item["tier"], item["no"]
    return None, None, None


def cmd_replay_archives() -> dict:
    """0-build archive replay gate (G0) verifying cd4a, 97156, and df2908090cda."""
    nc = build_norm_cache()
    replay_root = EXP_DIR / "out" / "replay"

    # 1. cd4a3ced4d1c: W0, W1_old (pareval_ws), W1_v2 (wdepth_rank)
    cd4a_combos = run_version_matrix(
        r12="cd4a3ced4d1c",
        base_table_path=CT / "pareval_ws_20261204/out/cd4a3ced4d1c/table.json",
        base_cards_dir=CT / "pareval_ws_20261204/out/cd4a3ced4d1c/cards",
        ws_legacy_dir=CT / "pareval_ws_20261204/out/cd4a3ced4d1c/ws",
        ws_v2_dir=CT / "wdepth_rank_20261205/out/cd4a3ced4d1c/ws",
        req_cache_dir=CT / "pareval_ws_20261204/out/cd4a3ced4d1c/req_cache",
        out_root=replay_root,
        ws_arms=("W0", "W1_old", "W1_v2"),
        s2_arms=("S0", "Sk", "Sp_matched", "Sp_all"),
        reuse_existing=True,
    )
    c_v2_sk = cd4a_combos["W1_v2_Sk"]
    cd4a_its_rank, cd4a_its_tier, _ = find_rank(
        c_v2_sk["rankers"]["R_v2"],
        lambda x: x.get("file") == "drivers/irqchip/irq-gic-v3-its.c" and x.get("engine") == "WS",
    )
    cd4a_crash_rank, cd4a_crash_tier, _ = find_rank(
        c_v2_sk["rankers"]["R_v2"],
        lambda x: x.get("file") == "kernel/crash_core.c" and x.get("engine") == "WS",
    )

    # 2. 97156a6c355c: W0, W1_old (pareval_ws)
    n97_combos = run_version_matrix(
        r12="97156a6c355c",
        base_table_path=CT / "pareval_ws_20261204/out/97156a6c355c/table.json",
        base_cards_dir=CT / "pareval_ws_20261204/out/97156a6c355c/cards",
        ws_legacy_dir=CT / "pareval_ws_20261204/out/97156a6c355c/ws",
        ws_v2_dir=None,
        req_cache_dir=CT / "pareval_ws_20261204/out/97156a6c355c/req_cache",
        out_root=replay_root,
        ws_arms=("W0", "W1_old"),
        s2_arms=("S0", "Sk", "Sp_matched", "Sp_all"),
        reuse_existing=True,
    )
    n97_sk = n97_combos["W1_old_Sk"]
    n97_crash_rank, _, n97_crash_no = find_rank(
        n97_sk["rankers"]["R_v2"],
        lambda x: x.get("file") == "kernel/crash_core.c" and x.get("engine") == "WS",
    )
    n97_rmap_rank, _, _ = find_rank(
        n97_sk["rankers"]["R_v2"],
        lambda x: x.get("file") == "mm/rmap.c" and x.get("func") == "folio_referenced_one" and x.get("engine") == "XV",
    )
    # Verify decoupled S0 vs Sk under the SAME ranker (R_v2): S0 ranker is NOT R_no_recv_hist!
    n97_s0_rv2_crash, _, _ = find_rank(
        n97_combos["W1_old_S0"]["rankers"]["R_v2"],
        lambda x: x.get("no") == n97_crash_no,
    )
    n97_s0_hist_crash, _, _ = find_rank(
        n97_combos["W1_old_S0"]["rankers"]["R_no_recv_hist"],
        lambda x: x.get("no") == n97_crash_no,
    )

    # 3. df2908090cda: legacy vs v2 labeled queues + RowKey links to cards & Go Checker v2
    df_tbl = TU.jload(CT / "condpol_20261204/out/table.json")
    df_old_q = TU.jload(CT / "condpol_20261204/out/ranked_queue.json")
    df_q_leg = RK.rank_table(df_tbl["rows"], ws_t3_mode="legacy")
    df_q_v2 = RK.rank_table(df_tbl["rows"], ws_t3_mode="v2")
    df_legacy_exact = [(x["rank"], x["tier"], x["no"]) for x in df_old_q["ranked"]] == [
        (x["rank"], x["tier"], x["no"]) for x in df_q_leg["ranked"]
    ]
    df_kexec_v2, _, _ = find_rank(df_q_v2, lambda x: x["no"] == 300)
    df_amd_v2, _, _ = find_rank(df_q_v2, lambda x: x["no"] == 271)

    go_man = TU.jload(CT / "gocheck2_20261205/out/df2908090cda/go_checkers/manifest.json")
    go_by_key = {c["row_key"]: c for c in go_man["checkers"]}
    v2_by_no = {x["no"]: x for x in df_q_v2["ranked"]}
    leg_by_no = {x["no"]: x for x in df_q_leg["ranked"]}
    links = []
    missing_links = 0
    for r in df_tbl["rows"]:
        rk = f"df2908090cda|{r['engine']}|{r['file']}:{int(r['line'])}|{r['func']}|{r['sig']}"
        gc = go_by_key.get(rk)
        if not gc:
            missing_links += 1
        links.append({
            "row_no": r["no"],
            "row_key": rk,
            "legacy_rank": leg_by_no[r["no"]]["rank"],
            "legacy_tier": leg_by_no[r["no"]]["tier"],
            "v2_rank": v2_by_no[r["no"]]["rank"],
            "v2_tier": v2_by_no[r["no"]]["tier"],
            "card_path": f"experiments/case_taxonomy/condpol_20261204/out/cards/{r['no']:05d}.json",
            "go_eval_func": gc["eval_name"] if gc else None,
            "go_mode": gc["mode"] if gc else None,
        })
    TU.jdump({"rev": "df2908090cda", "total_rows": len(links), "missing_go_links": missing_links, "links": links}, EXP_DIR / "out/df_artifact_links.json")
    TU.jdump({"rev": "df2908090cda", "ranker_mode": "legacy", **df_q_leg}, EXP_DIR / "out/df_ranked_queue_legacy.json")
    TU.jdump({"rev": "df2908090cda", "ranker_mode": "v2", **df_q_v2}, EXP_DIR / "out/df_ranked_queue_v2.json")

    # Verify Sp_all truly walks program_answer5 path
    sp_all_ok = (
        cd4a_combos["W1_v2_Sp_all"]["program_path_used"]
        and cd4a_combos["W1_v2_Sp_all"]["recv_stats"].get("evaluated", 0) > 100
        and n97_combos["W1_old_Sp_all"]["program_path_used"]
        and n97_combos["W1_old_Sp_all"]["recv_stats"].get("evaluated", 0) > 100
    )

    g0 = {
        "norm_cache": nc,
        "cd4a_W1_v2_Sk_rows": c_v2_sk["rows_total"],
        "cd4a_its_rank_v2": cd4a_its_rank,
        "cd4a_crash_rank_v2": cd4a_crash_rank,
        "n97_W1_old_Sk_rows": n97_sk["rows_total"],
        "n97_crash_rank_v2": n97_crash_rank,
        "n97_rmap_rank_v2": n97_rmap_rank,
        "n97_S0_R_v2_crash": n97_s0_rv2_crash,
        "n97_S0_R_no_recv_hist_crash": n97_s0_hist_crash,
        "df_legacy_0diff": df_legacy_exact,
        "df_kexec_rank_v2": df_kexec_v2,
        "df_amd_rank_v2": df_amd_v2,
        "df_rowkey_links_total": len(links),
        "df_rowkey_missing_go_links": missing_links,
        "sp_all_program_path_verified": sp_all_ok,
        "decoupled_rankers_verified": n97_s0_rv2_crash != n97_s0_hist_crash,
        "pass": (
            c_v2_sk["rows_total"] == 261
            and cd4a_its_rank == 44
            and cd4a_crash_rank == 69
            and n97_sk["rows_total"] == 245
            and n97_crash_rank == 58
            and n97_rmap_rank == 27
            and df_legacy_exact
            and df_kexec_v2 == 111
            and df_amd_v2 == 107
            and missing_links == 0
            and sp_all_ok
        ),
    }
    TU.jdump(g0, EXP_DIR / "out/g0_replay.json", indent=2)
    print("G0_REPLAY:", json.dumps(g0, ensure_ascii=False, indent=2))
    return g0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay-archives", action="store_true")
    args = ap.parse_args()
    if args.replay_archives:
        g0 = cmd_replay_archives()
        return 0 if g0["pass"] else 1
    ap.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
