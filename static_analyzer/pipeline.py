"""Unified standalone end-to-end post-boundary pipeline for `static_analyzer`.

Chains all converged stages with explicit parameters and zero cross-round imports:
    1. ws_merge       (--ws none|lite|full)
    2. postproc       (outfix -> perbuild -> pathall; skippable if base table is already post-processed)
    3. anyver_recv    (Source 2 receiver premises: --recv off|cached|live, state_v1|v2, ws_seed, norm_cache)
    4. ranker         (non-destructive 4-tier queue T1/T2a/T2b/T3 preserving T1 == original priority_rows)
    5. recv_candidates (optional C1/C2 sidecar new-candidate exploration)
"""
import argparse
import shutil
import sys
from pathlib import Path

from . import anyver_recv as AR
from . import b1_width as B1
from . import ec_domain as ED
from . import go_checker as GC
from . import llm_b1_triage as BT
from . import noise_filter as NF
from . import postproc as PP
from . import ranker as RK
from . import recv_candidates as RC
from . import recv_premise as RP
from . import textutil as TU
from . import ws_merge as WM


def _load_cards_dir(cards_dir):
    cards = {}
    if cards_dir is None:
        return cards
    p = Path(cards_dir)
    if not p.exists():
        return cards
    for f in sorted(p.glob("*.json")):
        c = TU.jload(f)
        if "no" in c:
            cards[c["no"]] = c
    return cards


def _write_cards_dir(cards, out_dir):
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for no, card in sorted(cards.items()):
        TU.jdump(card, out / f"{no:05d}.json")


def run_pipeline(
    *,
    rev,
    src_root,
    rec_dir,
    base_table_path,
    base_cards_dir,
    out_dir,
    git_rev=None,
    ws_profile="none",
    ws_dir=None,
    run_postproc=False,
    encoding_path=None,
    proof_rows=(116, 117),
    recv_mode="cached",
    state_mode="v2",
    polarity_mode="legacy",
    include_pre_assign=False,
    ws_seed=True,
    filter_nommu=True,
    cache_dir=None,
    extra_cache_dirs=(),
    norm_cache_dirs=(),
    funcs_path=None,
    reqs_path=None,
    budget=320,
    key_file=None,
    emit_sidecar_candidates=False,
    emit_go_checkers=False,
    known_bugs=None,
    jobs=16,
    compat_notes=False,
    ws_t3_mode="v2",
    noise_filter_mode="off",
    path_mode="legacy",
    ec_domain_mode="off",
    ec_archive_dir=None,
    rank_mode="v2",
    b1_triage_mode="off",
    b1_scan_json=None,
    b1_arm_db=None,
    b1_arm64_db=None,
    b1_cache_dir=None,
    b1_budget=120,
    b1_max_workers=2,
    b1_transport=None,
):
    """Run the unified static_analyzer post-boundary pipeline end-to-end."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_table = TU.jload(base_table_path)
    base_cards = _load_cards_dir(base_cards_dir)

    # ---- Step 1: ws_merge
    ws_note = (
        "；wsmain_20261201 在后面追加第十个检查 WS（截断扫描 wfix_20261129 的 7 种 32 位构建，候选按位置合并，优先级二）"
        if compat_notes else None
    )
    tbl_ws, cards_ws, ws_status = WM.merge_ws_into_table(
        base_table,
        base_cards,
        ws_profile=ws_profile,
        ws_dir=ws_dir,
        src_root=src_root,
        git_rev=git_rev,
        rev=base_table.get("rev") or rev,
        note_suffix=ws_note,
    )
    TU.jdump(ws_status, out_dir / "ws_status.json")

    # ---- Step 2: optional postproc (outfix -> perbuild -> pathall)
    if run_postproc:
        if encoding_path is None:
            raise ValueError("encoding_path is required when run_postproc=True")
        enc_data = TU.jload(encoding_path)
        enc = enc_data["enc"] if "enc" in enc_data else enc_data
        r_of, c_of, _ch, _dl = PP.outfix_apply(tbl_ws["rows"], cards_ws, src_root, proof_rows=proof_rows)
        r_pb, c_pb = PP.perbuild_apply(r_of, c_of, enc)
        r_pa, c_pa, _vd = PP.pathall_apply(r_pb, c_pb, src_root, path_mode=path_mode)
        tbl_pp = dict(tbl_ws, rows=r_pa)
        cards_pp = c_pa
    else:
        tbl_pp = tbl_ws
        cards_pp = cards_ws

    pre_recv_dir = out_dir / "_pre_recv"
    TU.jdump(tbl_pp, pre_recv_dir / "table.json")
    _write_cards_dir(cards_pp, pre_recv_dir / "cards")

    # ---- Step 3: Source 2 (anyver_recv)
    cache_dir_eff = Path(cache_dir) if cache_dir else (out_dir / "_cache")
    cache_dir_eff.mkdir(parents=True, exist_ok=True)
    recv_note = (
        "；recvmain_20261203 给接收方有获准使用前提的行追加候选性质（来源：接收方用法，大模型判角色 + 程序复核，门槛 85%）"
        if compat_notes else None
    )
    tbl_final, g2_res, recv_stats = AR.run_anyver_recv(
        rev=rev,
        src_root=src_root,
        git_rev=git_rev,
        rec_dir=rec_dir,
        base_table_path=pre_recv_dir / "table.json",
        base_cards_dir=pre_recv_dir / "cards",
        out_dir=out_dir,
        cache_dir=cache_dir_eff,
        extra_cache_dirs=extra_cache_dirs,
        norm_cache_dirs=norm_cache_dirs,
        funcs_path=funcs_path,
        reqs_path=reqs_path,
        mode=recv_mode,
        state_mode=state_mode,
        polarity_mode=polarity_mode,
        include_pre_assign=include_pre_assign,
        ws_seed=ws_seed,
        filter_nommu=filter_nommu,
        budget=budget,
        key_file=key_file,
        jobs=jobs,
        criteria_tag=("6b021b8b" if compat_notes else f"pipeline_{rev}"),
        note_suffix=recv_note,
    )

    # ---- Step 4: Non-destructive 4-tier ranker (with optional auditable noise & EC domain filter)
    ec_index = ED.load_ec_archive_index(ec_archive_dir, rev=rev) if ec_archive_dir else None
    ranked = RK.rank_table(
        tbl_final["rows"],
        known_bugs=known_bugs,
        ws_t3_mode=ws_t3_mode,
        noise_filter_mode=noise_filter_mode,
        ec_domain_mode=ec_domain_mode,
        ec_index=ec_index,
        rank_mode=rank_mode,
    )
    TU.jdump(ranked, out_dir / "ranked_queue.json")
    noise_filter_summary = None
    if noise_filter_mode != "off" or ec_domain_mode != "off":
        noise_filter_summary = {
            "noise_filter": ranked.get("noise_filter"),
            "ec_domain": ranked.get("ec_domain"),
            "total_suppressed": len(ranked.get("suppressed_noise", [])),
        }
        TU.jdump(
            {
                "summary": noise_filter_summary,
                "suppressed_noise": ranked.get("suppressed_noise", []),
            },
            out_dir / "suppressed_noise.json",
        )

    # ---- Step 5: Optional C1/C2 sidecar new candidates
    sidecar_summary = None
    if emit_sidecar_candidates and recv_mode != "off" and (out_dir / "receiver_premises.json").exists():
        # Reuse loaded funcs & reqs
        ext = recv_stats.get("extract") or {}
        f_used = ext.get("funcs_path") or funcs_path
        r_used = ext.get("reqs_path") or reqs_path
        if f_used and r_used and Path(f_used).exists() and Path(r_used).exists():
            funcs = TU.jload(f_used)
            reqs = TU.jload(r_used)
            ctx = RP.VersionContext(rev, src_root, funcs, git_rev=git_rev)
            prems = TU.jload(out_dir / "receiver_premises.json")["premises"]
            cands = RC.generate_candidates(
                prems, reqs, rec_dir, ctx.arch_defs, tbl_final["rows"], filter_nommu=filter_nommu,
            )
            TU.jdump(cands, out_dir / "new_candidates.json")
            sidecar_summary = {
                k: cands[k] for k in (
                    "accepted_premises_input", "clusters_total", "c1_clusters", "c2_clusters",
                    "c2_non_debug_clusters", "c1_and_c2_clusters", "c1_and_c2_non_debug_clusters",
                    "distinct_new_caller_sites", "skipped_guarded_calls", "skipped_clusters_all_in_table",
                )
            }

    # ---- Step 6: Optional Go dynamic checker exporter (post-pipeline, zero impact on table)
    go_checkers_summary = None
    if emit_go_checkers:
        gc_res = GC.generate_go_package(
            tbl_final,
            out_dir / "go_checkers",
            noise_filter_mode=noise_filter_mode,
            ec_domain_mode=ec_domain_mode,
            ec_index=ec_index,
        )
        go_checkers_summary = gc_res["summary"]

    # ---- Step 7: Optional B1 cross-build width-narrowing Kimi-K3.1-Pro triage sidecar
    b1_triage_summary = None
    if b1_triage_mode != "off":
        b1_rows = None
        b1_source = None
        if b1_scan_json and Path(b1_scan_json).exists():
            scan_data = TU.jload(b1_scan_json)
            b1_rows = scan_data.get("qualified_rows", scan_data.get("rows", []))
            b1_source = str(b1_scan_json)
        elif b1_arm_db and b1_arm64_db and Path(b1_arm_db).exists() and Path(b1_arm64_db).exists():
            src_pfx = str(Path(src_root).resolve()).rstrip("/") + "/"
            scan_data = B1.scan_paired_trees(
                Path(b1_arm_db), Path(b1_arm64_db),
                arm_src_prefix=src_pfx, arm64_src_prefix=src_pfx, workers=jobs,
            )
            TU.jdump(scan_data, out_dir / "b1_raw_scan.json")
            b1_rows = scan_data.get("qualified_rows", [])
            b1_source = "live_scan_paired_trees"

        if b1_rows is None:
            b1_triage_summary = {
                "mode": b1_triage_mode,
                "skipped": True,
                "reason": "missing_b1_input",
            }
        else:
            b1_cdir = Path(b1_cache_dir) if b1_cache_dir else (out_dir / "_b1_cache")
            b1_ann, b1_rep = BT.triage_b1_rows(
                b1_rows,
                src_root,
                git_rev or rev,
                cache_dir=b1_cdir,
                out_dir=out_dir / "_b1_eval",
                key_file=key_file,
                transport=b1_transport,
                mode=b1_triage_mode,
                max_workers=b1_max_workers,
                budget=b1_budget,
            )
            high_risk_rows = [
                r for r in b1_ann
                if (r.get("llm_b1_triage") or {}).get("status") == "llm_suspicious_truncation"
            ]
            high_risk_fams = sorted({
                f"{r['file']}|{r['func']}|{(r.get('site_kind') or '').split('#')[0]}"
                for r in high_risk_rows
            })
            TU.jdump({"source": b1_source, "report": b1_rep, "rows": b1_ann}, out_dir / "b1_triage_full.json")
            hq_payload = {
                "rev": rev,
                "mode": b1_triage_mode,
                "model": b1_rep.get("model"),
                "prompt_sha": b1_rep.get("prompt_sha"),
                "source": b1_source,
                "raw_rows": b1_rep["total_rows"],
                "raw_families": b1_rep["total_families"],
                "benign_downgraded_rows": b1_rep["benign_rows"],
                "high_risk_rows": len(high_risk_rows),
                "high_risk_families": len(high_risk_fams),
                "le20_ceiling_pass": len(high_risk_fams) <= 20,
                "high_risk_family_list": high_risk_fams,
                "rows": high_risk_rows,
            }
            TU.jdump(hq_payload, out_dir / "b1_high_risk_queue.json")
            b1_triage_summary = {
                "mode": b1_triage_mode,
                "skipped": False,
                "model": b1_rep.get("model"),
                "raw_rows": b1_rep["total_rows"],
                "raw_families": b1_rep["total_families"],
                "benign_downgraded_rows": b1_rep["benign_rows"],
                "surviving_rows": b1_rep["surviving_rows"],
                "surviving_families": b1_rep["surviving_families"],
                "high_risk_rows": len(high_risk_rows),
                "high_risk_families": len(high_risk_fams),
                "le20_ceiling_pass": len(high_risk_fams) <= 20,
                "cache_hits": b1_rep["cache_hits"],
                "live_calls": b1_rep["live_calls"],
            }

    manifest = {
        "rev": rev,
        "ws_profile": ws_profile,
        "run_postproc": run_postproc,
        "recv_mode": recv_mode,
        "state_mode": state_mode,
        "polarity_mode": polarity_mode,
        "ws_seed": ws_seed,
        "filter_nommu": filter_nommu,
        "include_pre_assign": include_pre_assign,
        "total_rows": len(tbl_final["rows"]),
        "priority_rows_n": len(ranked["t1_nos"]),
        "t1_matches_orig_priority_rows": ranked["t1_matches_orig_priority_rows"],
        "tier_counts": ranked["tier_counts"],
        "g2_append_only_pass": g2_res["pass"],
        "ws_status": ws_status,
        "recv_summary": {
            k: recv_stats.get(k) for k in (
                "mode", "anchors", "sent", "exact_hits", "norm_hits", "cache_hits", "cache_misses",
                "cache_hit_rate", "live_calls", "accepted", "rows_with_receiver_property", "rows_by_engine",
            )
        },
        "sidecar_summary": sidecar_summary,
        "go_checkers_summary": go_checkers_summary,
        "noise_filter_mode": noise_filter_mode,
        "noise_filter_summary": noise_filter_summary,
        "path_mode": path_mode,
        "ec_domain_mode": ec_domain_mode,
        "rank_mode": rank_mode,
    }
    if b1_triage_mode != "off":
        manifest["b1_triage_summary"] = b1_triage_summary
    TU.jdump(manifest, out_dir / "pipeline_manifest.json")
    return tbl_final, manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description="Unified static_analyzer post-boundary pipeline")
    ap.add_argument("--rev", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--git-rev", default=None)
    ap.add_argument("--rec-dir", required=True)
    ap.add_argument("--table", "--base-table", dest="table", required=True)
    ap.add_argument("--cards", default=None)
    ap.add_argument("--out", "--out-dir", dest="out", required=True)
    ap.add_argument("--ws", choices=("none", "lite", "full"), default="none")
    ap.add_argument("--ws-dir", default=None)
    ap.add_argument("--run-postproc", action="store_true")
    ap.add_argument("--encoding", default=None)
    ap.add_argument("--recv", choices=("off", "cached", "live"), default="cached")
    ap.add_argument("--state-mode", choices=("v1", "v2"), default="v2")
    ap.add_argument("--polarity-mode", choices=("legacy", "v2"), default="v2")
    ap.add_argument("--include-pre-assign", action="store_true")
    ap.add_argument("--no-ws-seed", action="store_true")
    ap.add_argument("--no-filter-nommu", action="store_true")
    ap.add_argument("--cache-dir", default=None)
    ap.add_argument("--extra-cache-dir", action="append", default=[])
    ap.add_argument("--norm-cache-dir", action="append", default=[])
    ap.add_argument("--funcs", default=None)
    ap.add_argument("--reqs", default=None)
    ap.add_argument("--budget", type=int, default=320)
    ap.add_argument("--key-file", default=None)
    ap.add_argument("--emit-sidecar-candidates", action="store_true")
    ap.add_argument("--emit-go-checkers", action="store_true")
    ap.add_argument("--ws-t3-mode", choices=("v2", "legacy"), default="v2")
    ap.add_argument("--noise-filter", choices=("off", "v1"), default="v1")
    ap.add_argument("--path-mode", choices=("legacy", "v2"), default="v2")
    ap.add_argument("--ec-domain", choices=("off", "v1"), default="v1")
    ap.add_argument("--ec-archive-dir", default=None)
    ap.add_argument("--rank-mode", choices=("v2", "v3"), default="v3")
    ap.add_argument("--b1-triage", choices=("off", "cached", "live"), default="off")
    ap.add_argument("--b1-scan-json", default=None)
    ap.add_argument("--b1-arm-db", default=None)
    ap.add_argument("--b1-arm64-db", default=None)
    ap.add_argument("--b1-cache-dir", default=None)
    ap.add_argument("--b1-budget", type=int, default=120)
    ap.add_argument("--jobs", type=int, default=16)
    args = ap.parse_args(argv)
    sys.setrecursionlimit(20000)
    _tbl, man = run_pipeline(
        rev=args.rev,
        src_root=args.src,
        git_rev=args.git_rev,
        rec_dir=args.rec_dir,
        base_table_path=args.table,
        base_cards_dir=args.cards,
        out_dir=args.out,
        ws_profile=args.ws,
        ws_dir=args.ws_dir,
        run_postproc=args.run_postproc,
        encoding_path=args.encoding,
        recv_mode=args.recv,
        state_mode=args.state_mode,
        polarity_mode=args.polarity_mode,
        include_pre_assign=args.include_pre_assign,
        ws_seed=not args.no_ws_seed,
        filter_nommu=not args.no_filter_nommu,
        cache_dir=args.cache_dir,
        extra_cache_dirs=tuple(args.extra_cache_dir),
        norm_cache_dirs=tuple(args.norm_cache_dir),
        funcs_path=args.funcs,
        reqs_path=args.reqs,
        budget=args.budget,
        key_file=args.key_file,
        emit_sidecar_candidates=args.emit_sidecar_candidates,
        emit_go_checkers=args.emit_go_checkers,
        ws_t3_mode=args.ws_t3_mode,
        noise_filter_mode=args.noise_filter,
        path_mode=args.path_mode,
        ec_domain_mode=args.ec_domain,
        ec_archive_dir=args.ec_archive_dir,
        rank_mode=args.rank_mode,
        b1_triage_mode=args.b1_triage,
        b1_scan_json=args.b1_scan_json,
        b1_arm_db=args.b1_arm_db,
        b1_arm64_db=args.b1_arm64_db,
        b1_cache_dir=args.b1_cache_dir,
        b1_budget=args.b1_budget,
        jobs=args.jobs,
    )
    print(
        f"[pipeline] rev={args.rev} ws={args.ws}(+{man['ws_status']['new_ws_rows']}) "
        f"rows={man['total_rows']} recv={args.recv}(+{man['recv_summary']['rows_with_receiver_property']}) "
        f"tiers={man['tier_counts']} g2={man['g2_append_only_pass']}"
    )
    if not man["g2_append_only_pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
