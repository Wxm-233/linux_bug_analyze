"""Non-destructive multi-tier review queue ranking incorporating Source 2 receiver premises.

Strictly enforces project red lines:
- Never vetoes or drops any row;
- Never modifies `path.outcome`, `n_need`, original `properties`, or original `priority_rows` (T1);
- Adds a transparent tiered review view (T1 / T2a / T2b / T3) across all 10 engines.
"""
from collections import Counter

from . import postproc as PP

STRONG_RECV_PREDS = frozenset({"谓词为真", "对齐", "范围内", "非空", "非错误指针"})


def recv_properties(row):
    return [
        p for p in (row.get("properties") or [])
        if any(s.get("kind") == "接收方用法" for s in (p.get("sources") or []))
    ]


def is_t1_row(row):
    return (
        row.get("engine") in ("P1", "XV")
        and (row.get("path") or {}).get("outcome") == "未找到保护"
        and (((row.get("properties") or [{}])[0].get("n_need")) or 0) > 0
    )


def _distinct_modes(row):
    return sorted({e.get("mode") or e.get("build") for e in (row.get("evidence") or []) if e.get("mode") or e.get("build")})


def classify_row_tier(row, *, ws_t3_mode="v2"):
    """Assign a transparent review tier and deterministic intra-tier sort key."""
    no = row["no"]
    eng = row.get("engine") or ""
    path_out = (row.get("path") or {}).get("outcome") or ""
    props = row.get("properties") or []
    n_need = (props[0].get("n_need") or 0) if props else 0
    rps = recv_properties(row)
    same_rps = [p for p in rps if p.get("same_arg_as_row") is True]
    strong_same = [p for p in same_rps if p.get("predicate") in STRONG_RECV_PREDS]
    strong_any = [p for p in rps if p.get("predicate") in STRONG_RECV_PREDS]
    modes = _distinct_modes(row)

    if is_t1_row(row):
        # Tier 1: exact original P1/XV priority_rows (unchanged membership)
        key = (0, -n_need, -len(rps), no)
        reasons = [f"T1 原优先清单（{eng}，未找到保护，n_need={n_need}）"]
        if rps:
            reasons.append(f"叠加接收方前提 {len(rps)} 条")
        return "T1", key, reasons

    if eng == "WS" and same_rps:
        # Tier 2a: WS truncation on the EXACT argument slot constrained by an accepted receiver premise
        strong_preds = sorted({p["predicate"] for p in strong_same})
        key = (1, -len(strong_preds), -len(modes), -len(same_rps), no)
        reasons = [
            f"T2a WS 同实参槽截断且接收方有 {len(same_rps)} 条已核对前提（{'/'.join(strong_preds) or '其他'}）",
            f"涉及 32 位模式：{','.join(modes) or '未知'}",
        ]
        return "T2a", key, reasons

    if rps:
        # Tier 2b: Non-T1, non-WS (or WS non-same-arg) with accepted receiver premises
        unprot = 1 if path_out == "未找到保护" else 0
        is_ec = 1 if eng == "EC" else 0
        strong_preds = sorted({p["predicate"] for p in strong_any})
        key = (2, -unprot, -is_ec, -len(strong_any), -len(rps), no)
        reasons = [
            f"T2b 叠加接收方前提 {len(rps)} 条（{eng}，路径={path_out or '无'}，状态={'、'.join(strong_preds) or '其他'}）",
        ]
        return "T2b", key, reasons

    # Tier 3: Remaining candidates (never vetoed or dropped)
    eng_prio = {"WS": 0, "EC": 1, "P1": 2, "XV": 3, "ORD": 4, "CTX": 5, "TLB": 6, "WK": 7, "XA": 8, "WT": 9}.get(eng, 10)
    if ws_t3_mode == "legacy":
        unprot = 0 if path_out == "未找到保护" else (1 if path_out == "未知" else 2)
        reasons = [f"T3 其余候选（{eng}，路径={path_out or '无'}，n_need={n_need}）"]
    else:
        ws_measured = eng == "WS" and (row.get("各架构的处理") or {}).get("状态") == "有"
        if path_out == "未找到保护" or ws_measured:
            unprot = 0
        elif path_out == "未知" or eng == "WS":
            unprot = 1
        else:
            unprot = 2
        if ws_measured:
            reasons = [f"T3 实测 WS 候选（{eng}，窄宽实测未找到保护，n_need={n_need}）"]
        elif eng == "WS":
            reasons = [f"T3 推断 WS 候选（{eng}，宽侧类型推断，n_need={n_need}）"]
        else:
            reasons = [f"T3 其余候选（{eng}，路径={path_out or '无'}，n_need={n_need}）"]
    key = (3, unprot, eng_prio, -n_need, no)
    return "T3", key, reasons


def rank_table(table_rows, *, known_bugs=None, ws_t3_mode="v2"):
    """Build a read-only multi-tier review queue from `table_rows` without mutating any row."""
    orig_priority = PP.priority_rows(table_rows)
    items = []
    for row in table_rows:
        tier, skey, reasons = classify_row_tier(row, ws_t3_mode=ws_t3_mode)
        rps = recv_properties(row)
        items.append({
            "_key": skey,
            "tier": tier,
            "no": row["no"],
            "engine": row.get("engine"),
            "check": row.get("check"),
            "file": row.get("file"),
            "line": row.get("line"),
            "func": row.get("func"),
            "sig": row.get("sig"),
            "path_outcome": (row.get("path") or {}).get("outcome"),
            "n_need": ((row.get("properties") or [{}])[0].get("n_need")) if row.get("properties") else None,
            "recv_premise_count": len(rps),
            "recv_same_arg_count": sum(1 for p in rps if p.get("same_arg_as_row") is True),
            "reasons": reasons,
        })
    items.sort(key=lambda x: x["_key"])
    ranked = []
    for rank, x in enumerate(items, 1):
        y = {k: v for k, v in x.items() if k != "_key"}
        y["rank"] = rank
        ranked.append(y)

    t1_nos = sorted(x["no"] for x in ranked if x["tier"] == "T1")
    t2a_nos = sorted(x["no"] for x in ranked if x["tier"] == "T2a")
    t2b_nos = sorted(x["no"] for x in ranked if x["tier"] == "T2b")
    t3_nos = sorted(x["no"] for x in ranked if x["tier"] == "T3")
    by_no = {x["no"]: x for x in ranked}

    bug_eval = None
    if known_bugs:
        rows_eval = []
        t1_hits = 0
        t12_hits = 0
        for no, label in sorted(known_bugs.items()):
            rec = by_no.get(no)
            if not rec:
                rows_eval.append({"no": no, "label": label, "present": False})
                continue
            in_t1 = rec["tier"] == "T1"
            in_t12 = rec["tier"] in ("T1", "T2a", "T2b")
            t1_hits += int(in_t1)
            t12_hits += int(in_t12)
            rows_eval.append({
                "no": no, "label": label, "present": True, "engine": rec["engine"],
                "tier": rec["tier"], "rank": rec["rank"], "in_T1": in_t1, "in_T1_or_T2": in_t12,
                "recv_premise_count": rec["recv_premise_count"],
            })
        present = sum(1 for r in rows_eval if r["present"])
        bug_eval = {
            "total_present": present,
            "t1_hits": t1_hits,
            "t1_or_t2_hits": t12_hits,
            "t1_hit_rate": round(t1_hits / present, 4) if present else None,
            "t1_or_t2_hit_rate": round(t12_hits / present, 4) if present else None,
            "rows": rows_eval,
        }

    return {
        "total_rows": len(ranked),
        "t1_matches_orig_priority_rows": t1_nos == orig_priority,
        "tier_counts": dict(Counter(x["tier"] for x in ranked)),
        "t1_nos": t1_nos,
        "t2a_nos": t2a_nos,
        "t2b_nos": t2b_nos,
        "t3_count": len(t3_nos),
        "known_bugs_eval": bug_eval,
        "ranked": ranked,
    }


BASELINE_ENG_ORDER = {
    "P1": 0, "XV": 1, "EC": 2, "WS": 3, "ORD": 4, "WT": 5, "CTX": 6, "TLB": 7, "WK": 8, "XA": 9,
}


def _prio_num(row):
    p = row.get("prio")
    if isinstance(p, int):
        return p
    if isinstance(p, str):
        for k, v in (("一", 1), ("二", 2), ("三", 3), ("1", 1), ("2", 2), ("3", 3)):
            if k in p:
                return v
    return 9


def rank_table_baseline_no_recv(table_rows):
    """Deterministic control baseline masking all Source 2 receiver premises.

    Preserves exact T1 membership (35 rows), and fixes T1-outside ordering purely by
    pre-committed mechanical fields `(prio_num, BASELINE_ENG_ORDER, -n_need, no)`.
    Never inspects any known-bug labels.
    """
    orig_priority = PP.priority_rows(table_rows)
    items = []
    for row in table_rows:
        no = row["no"]
        eng = row.get("engine") or ""
        props = row.get("properties") or []
        n_need = (props[0].get("n_need") or 0) if props else 0
        if is_t1_row(row):
            tier = "T1"
            skey = (0, -n_need, 0, 0, no)
        else:
            tier = "BASE_REST"
            skey = (1, _prio_num(row), BASELINE_ENG_ORDER.get(eng, 10), -n_need, no)
        items.append({
            "_key": skey,
            "tier": tier,
            "no": no,
            "engine": eng,
            "prio": row.get("prio"),
            "n_need": n_need,
        })
    items.sort(key=lambda x: x["_key"])
    ranked = []
    for rank, x in enumerate(items, 1):
        y = {k: v for k, v in x.items() if k != "_key"}
        y["rank"] = rank
        ranked.append(y)
    t1_nos = sorted(x["no"] for x in ranked if x["tier"] == "T1")
    return {
        "total_rows": len(ranked),
        "t1_matches_orig_priority_rows": t1_nos == orig_priority,
        "t1_nos": t1_nos,
        "ranked": ranked,
    }


def evaluate_equal_budget(ranked_queue, table_rows, bug_registry, *, budgets=(20, 35, 50, 89, 99)):
    """Compare new ranked queue vs Source-2-masked baseline under identical review budgets.

    Reports both hit row counts and distinct registered bug family counts, plus
    family-ablation curves (excluding B-2026-11-28-3, and excluding both B-2026-11-28-3
    and B-2026-11-22-2) to guard against single-family clustering inflation.
    """
    base_q = rank_table_baseline_no_recv(table_rows)
    new_pos = {x["no"]: (x["rank"], x["tier"]) for x in ranked_queue["ranked"]}
    base_pos = {x["no"]: (x["rank"], x["tier"]) for x in base_q["ranked"]}
    rows_by_no = {r["no"]: r for r in table_rows}

    mapping = []
    for no, meta in sorted(bug_registry.items()):
        nr, nt = new_pos.get(no, (None, None))
        br, bt = base_pos.get(no, (None, None))
        r = rows_by_no.get(no) or {}
        mapping.append({
            "no": no,
            "label": meta["label"],
            "family_id": meta["family_id"],
            "evidence_level": meta["evidence_level"],
            "engine": r.get("engine"),
            "file": r.get("file"),
            "func": r.get("func"),
            "new_rank": nr,
            "new_tier": nt,
            "baseline_rank": br,
            "baseline_tier": bt,
            "delta_rank": (br - nr) if (br is not None and nr is not None) else None,
        })

    def _curve(exclude_fams):
        excl = set(exclude_fams)
        sub = [m for m in mapping if m["family_id"] not in excl]
        all_fams = sorted({m["family_id"] for m in sub})
        pts = []
        for k in budgets:
            nh = [m for m in sub if m["new_rank"] is not None and m["new_rank"] <= k]
            bh = [m for m in sub if m["baseline_rank"] is not None and m["baseline_rank"] <= k]
            nf = sorted({m["family_id"] for m in nh})
            bf = sorted({m["family_id"] for m in bh})
            pts.append({
                "budget": k,
                "new_rows_hit": len(nh),
                "baseline_rows_hit": len(bh),
                "delta_rows": len(nh) - len(bh),
                "new_families_hit": len(nf),
                "baseline_families_hit": len(bf),
                "delta_families": len(nf) - len(bf),
                "new_family_ids": nf,
                "baseline_family_ids": bf,
            })
        return {
            "excluded_families": sorted(excl),
            "total_labeled_rows": len(sub),
            "total_distinct_families": len(all_fams),
            "all_family_ids": all_fams,
            "points": pts,
        }

    return {
        "budgets": list(budgets),
        "baseline_rule": "T1 unchanged (35 rows, -n_need, no); rest masked of Source 2 and fixed by (prio, eng_order, -n_need, no)",
        "baseline_t1_matches_orig": base_q["t1_matches_orig_priority_rows"],
        "row_family_mapping": mapping,
        "curves": {
            "all_17_rows_9_families": _curve(()),
            "exclude_B_2026_11_28_3": _curve(("B-2026-11-28-3",)),
            "exclude_B_2026_11_28_3_and_B_2026_11_22_2": _curve(("B-2026-11-28-3", "B-2026-11-22-2")),
        },
    }
