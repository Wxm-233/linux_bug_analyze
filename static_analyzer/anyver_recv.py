"""Any-version entry for Source 2 (receiver-use premises) on top of anyverec3 outputs.

Can be invoked programmatically via `run_anyver_recv(...)` or via CLI:
    python3 -m static_analyzer.anyver_recv --rev <rev12> --src <src_root> \\
        --rec-dir <rec_dir> --table <table.json> --cards <cards_dir> \\
        --out <out_dir> --cache-dir <shared_cache> [--mode cached|live|off]
"""
import argparse
import shutil
import sys
from collections import Counter
from pathlib import Path

from . import recv_premise as RP
from . import req_extract as RE
from . import textutil as TU


def run_anyver_recv(
    *,
    rev,
    src_root,
    rec_dir,
    base_table_path,
    base_cards_dir,
    out_dir,
    cache_dir,
    extra_cache_dirs=(),
    norm_cache_dirs=(),
    funcs_path=None,
    reqs_path=None,
    git_rev=None,
    mode="cached",
    state_mode="v2",
    polarity_mode="legacy",
    include_pre_assign=False,
    ws_seed=True,
    filter_nommu=True,
    budget=320,
    key_file=None,
    transport=None,
    jobs=16,
    criteria_tag="sacore2",
    note_suffix=None,
):
    """Run Source 2 receiver-premise attachment on any version's table/cards."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base_table = TU.jload(base_table_path)

    if mode == "off":
        TU.jdump(base_table, out_dir / "table.json")
        cards_out = out_dir / "cards"
        if cards_out.exists():
            shutil.rmtree(cards_out)
        if base_cards_dir is not None and Path(base_cards_dir).exists():
            shutil.copytree(base_cards_dir, cards_out)
        stats = {
            "rev": rev, "mode": "off", "rows": len(base_table["rows"]),
            "rows_with_receiver_property": 0, "g2_pass": True,
        }
        TU.jdump(stats, out_dir / "recv_stats.json")
        return base_table, {"pass": True, "bad": [], "rows": len(base_table["rows"])}, stats

    # Load or extract funcs & reqs
    if funcs_path and reqs_path and Path(funcs_path).exists() and Path(reqs_path).exists():
        funcs = TU.jload(funcs_path)
        reqs = TU.jload(reqs_path)
        extract_meta = {"source": "precomputed", "funcs_path": str(funcs_path), "reqs_path": str(reqs_path)}
    else:
        req_cache = out_dir / "req_cache"
        fp, rp = req_cache / "funcs.json.gz", req_cache / "reqs.json.gz"
        if fp.exists() and rp.exists():
            funcs = TU.jload(fp)
            reqs = TU.jload(rp)
            extract_meta = {"source": "cached_extract", "funcs_path": str(fp), "reqs_path": str(rp)}
        else:
            funcs, reqs, _cross, meta = RE.extract_funcs_and_reqs(src_root, jobs=jobs)
            TU.jdump(funcs, fp)
            TU.jdump(reqs, rp)
            extract_meta = {"source": "fresh_extract", **meta}

    ctx = RP.VersionContext(rev, src_root, funcs, git_rev=git_rev)
    units_data = RP.extract_units(
        ctx,
        rec_dir,
        reqs,
        include_pre_assign=include_pre_assign,
        ws_seed_rows=(base_table["rows"] if ws_seed else None),
        filter_nommu=filter_nommu,
    )
    answers = RP.evaluate_units(
        ctx,
        units_data,
        cache_dir=cache_dir,
        out_dir=out_dir / "eval",
        budget=budget,
        transport=transport,
        key_file=key_file,
        extra_cache_dirs=extra_cache_dirs,
        norm_cache_dirs=norm_cache_dirs,
        mode=mode,
    )
    premises = RP.build_premises(units_data, answers, state_mode=state_mode, polarity_mode=polarity_mode)

    suffix = note_suffix
    if suffix is None:
        suffix = (
            f"；static_analyzer.anyver_recv（mode={mode}, state={state_mode}, polarity={polarity_mode}, "
            f"ws_seed={ws_seed}, filter_nommu={filter_nommu}）追加接收方用法候选性质"
        )
    table_new, g2_res, summ = RP.apply_to_table(
        base_table,
        base_cards_dir,
        premises,
        rec_dir,
        out_dir,
        arch_defs=ctx.arch_defs,
        filter_nommu=filter_nommu,
        polarity_mode=polarity_mode,
        criteria_tag=criteria_tag,
        note_suffix=suffix,
    )

    sent_ans = [a for a in answers if a.get("outcome") != "未送模型"]
    exact_hits = sum(
        1 for a in sent_ans
        if (a.get("first") or {}).get("cached") and not (a.get("first") or {}).get("norm_hit")
    )
    norm_hits = sum(
        1 for a in sent_ans
        if (a.get("first") or {}).get("cached") and (a.get("first") or {}).get("norm_hit")
    )
    cache_hits = exact_hits + norm_hits
    cache_misses = sum(1 for a in sent_ans if a.get("outcome") == "缓存未命中")
    live_calls = sum(
        1 for a in sent_ans
        if not (a.get("first") or {}).get("cached") and not (a.get("first") or {}).get("cache_miss")
    )
    missed_examples = [
        {"uid": p["uid"], "origin": p["origin"], "line": p["line"], "cond": p["cond"][:100]}
        for p in premises if p["outcome"] == "缓存未命中"
    ][:20]

    stats = {
        "rev": rev,
        "mode": mode,
        "state_mode": state_mode,
        "polarity_mode": polarity_mode,
        "include_pre_assign": include_pre_assign,
        "ws_seed": ws_seed,
        "filter_nommu": filter_nommu,
        "extract": extract_meta,
        "downstream_entries": units_data["downstream_entries"],
        "receivers": units_data["receivers"],
        "ws_seeded_slots": units_data["ws_seeded_slots"],
        "s1_dropped": units_data["s1_dropped"],
        "anchors": summ["anchors"],
        "sent": summ["sent"],
        "exact_hits": exact_hits,
        "norm_hits": norm_hits,
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "cache_hit_rate": round(cache_hits / summ["sent"], 4) if summ["sent"] else None,
        "live_calls": live_calls,
        "outcomes": summ["outcomes"],
        "accepted": summ["accepted"],
        "accepted_states": summ["accepted_states"],
        "rows_total": len(table_new["rows"]),
        "rows_with_receiver_property": summ["rows_with_receiver_property"],
        "rows_by_engine": summ["rows_by_engine"],
        "match_quality": summ["match_quality"],
        "g2_pass": g2_res["pass"],
        "missed_examples": missed_examples,
    }
    TU.jdump(stats, out_dir / "recv_stats.json")
    return table_new, g2_res, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Attach Source 2 receiver premises to any-version table")
    ap.add_argument("--rev", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--rec-dir", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--cards", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--extra-cache-dir", action="append", default=[])
    ap.add_argument("--norm-cache-dir", action="append", default=[])
    ap.add_argument("--funcs", default=None)
    ap.add_argument("--reqs", default=None)
    ap.add_argument("--git-rev", default=None)
    ap.add_argument("--mode", choices=("off", "cached", "live"), default="cached")
    ap.add_argument("--state-mode", choices=("v1", "v2"), default="v2")
    ap.add_argument("--polarity-mode", choices=("legacy", "v2"), default="v2")
    ap.add_argument("--include-pre-assign", action="store_true")
    ap.add_argument("--no-ws-seed", action="store_true")
    ap.add_argument("--no-filter-nommu", action="store_true")
    ap.add_argument("--budget", type=int, default=320)
    ap.add_argument("--key-file", default=None)
    ap.add_argument("--jobs", type=int, default=16)
    args = ap.parse_args(argv)
    sys.setrecursionlimit(20000)
    _tbl, g2, stats = run_anyver_recv(
        rev=args.rev,
        src_root=args.src,
        rec_dir=args.rec_dir,
        base_table_path=args.table,
        base_cards_dir=args.cards,
        out_dir=args.out,
        cache_dir=args.cache_dir,
        extra_cache_dirs=tuple(args.extra_cache_dir),
        norm_cache_dirs=tuple(args.norm_cache_dir),
        funcs_path=args.funcs,
        reqs_path=args.reqs,
        git_rev=args.git_rev,
        mode=args.mode,
        state_mode=args.state_mode,
        polarity_mode=args.polarity_mode,
        include_pre_assign=args.include_pre_assign,
        ws_seed=not args.no_ws_seed,
        filter_nommu=not args.no_filter_nommu,
        budget=args.budget,
        key_file=args.key_file,
        jobs=args.jobs,
    )
    print(f"[anyver_recv] rev={args.rev} mode={args.mode} anchors={stats.get('anchors')} "
          f"hit={stats.get('cache_hits')}/{stats.get('sent')} accepted={stats.get('accepted')} "
          f"rows={stats.get('rows_with_receiver_property')} g2={g2['pass']}")
    if not g2["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
