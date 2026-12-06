"""Deterministic, auditable noise filter for `static_analyzer`.

Suppresses only high-certainty, root-cause-verified false-positive classes while
preserving a complete audit trail (`suppressed_noise`) and keeping `mode="off"`
100% bit-for-bit compatible with historical runs.

Implemented rules (`mode="v1"`):
- N1 (`ORD_NON_ORDER_SWAP_CLUSTER`):
  `ORD` rows whose macro signature consists solely of `SWAPFILE_CLUSTER`.
  `SWAPFILE_CLUSTER` (`mm/swap.h`) is a swap-disk cluster slot count (`HPAGE_PMD_NR`
  under `CONFIG_THP_SWAP`, `256` otherwise), never a page-cache/xarray folio order.
  Combo signatures that also include a real order macro (e.g.
  `SWAPFILE_CLUSTER|SWAP_NR_ORDERS`) are strictly preserved.
- N2 (`EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM`):
  `EC` rows that are unmapped in `cls3` (`check == "未映射"` or
  `rule_id in (None, "", "UNMAPPED")`) AND report the benign low-bit alignment
  shape `|id:pfn→transform|` (e.g. RISC-V `pmd_pfn`/`pud_pfn` masking with
  `& PMD_MASK` / `& PUD_MASK` on unaligned synthetic symbolic PFNs, `repro={}`).
  All 5 mapped `EC` rule classes (`EC-TR`/`EC-BO`/`EC-BM`/`EC-CK`/`EC-KC`) are
  strictly preserved.
"""
from collections import Counter

NON_ORDER_CLUSTER_MACROS = frozenset({"SWAPFILE_CLUSTER"})
EC_BENIGN_UNMAPPED_SHAPES = ("|id:pfn→transform|",)
EC_HUGE_PFN_OBSERVERS = frozenset({"pmd_pfn", "pud_pfn"})
VALID_MODES = ("off", "v1")


def classify_noise(row, *, mode="v1", ec_index=None):
    """Return noise metadata dict if `row` matches a deterministic noise rule, else None."""
    if mode == "off":
        return None
    if mode != "v1":
        raise ValueError(f"Unsupported noise_filter mode: {mode!r} (expected one of {VALID_MODES})")

    eng = row.get("engine") or ""
    sig = str(row.get("sig") or "")

    # Rule N1: pure non-order swap cluster slot count in ORD
    if eng == "ORD":
        tokens = [t.strip() for t in sig.split("|") if t.strip()]
        if tokens and all(t in NON_ORDER_CLUSTER_MACROS for t in tokens):
            return {
                "noise_rule": "ORD_NON_ORDER_SWAP_CLUSTER",
                "noise_reason": (
                    "SWAPFILE_CLUSTER 为 swap 磁盘簇槽位数量常量（非页缓存/xarray folio 阶数），"
                    "不适用 ORD 页缓存阶数上限检查"
                ),
            }

    # Rule N2 (tightened Plan 20 R2): unmapped EC benign huge-page PFN alignment transform
    # Requires: unmapped + `|id:pfn→transform|` + observer in {pmd_pfn, pud_pfn} (contract requires
    # low alignment bits to be zero) + empty `repro` counterexamples when archive is available.
    if eng == "EC":
        is_unmapped = (row.get("check") == "未映射") or (row.get("rule_id") in (None, "", "UNMAPPED"))
        if is_unmapped and any(shape in sig for shape in EC_BENIGN_UNMAPPED_SHAPES):
            parts = sig.split("|")
            observer = parts[4] if len(parts) > 4 else ""
            cand = (ec_index or {}).get("by_sig", {}).get(sig)
            has_counterexample = bool(cand and cand.get("repro"))
            if observer in EC_HUGE_PFN_OBSERVERS and not has_counterexample:
                return {
                    "noise_rule": "EC_UNMAPPED_PFN_ALIGNMENT_TRANSFORM",
                    "noise_reason": (
                        f"EC 未映射的 id:pfn→transform 形态仅涉及大页提取器 {observer} 的低位对齐掩码"
                        "（大页 PFN 契约要求低对齐位恒为 0，且无相反合法输入反例），属未对齐合成探针噪声"
                    ),
                }

    return None


def filter_rows(rows, *, mode="v1", ec_index=None):
    """Partition `rows` into `(kept_rows, suppressed_entries, stats)` without mutating input rows."""
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported noise_filter mode: {mode!r} (expected one of {VALID_MODES})")
    if mode == "off":
        return list(rows), [], {
            "mode": "off",
            "input_rows": len(rows),
            "kept_rows": len(rows),
            "suppressed_rows": 0,
            "by_rule": {},
            "by_engine": {},
        }

    kept = []
    suppressed = []
    by_rule = Counter()
    by_engine = Counter()
    for row in rows:
        hit = classify_noise(row, mode=mode, ec_index=ec_index)
        if hit is None:
            kept.append(row)
        else:
            by_rule[hit["noise_rule"]] += 1
            by_engine[row.get("engine") or ""] += 1
            suppressed.append({
                "no": row.get("no"),
                "engine": row.get("engine"),
                "check": row.get("check"),
                "rule_id": row.get("rule_id"),
                "file": row.get("file"),
                "line": row.get("line"),
                "func": row.get("func"),
                "sig": row.get("sig"),
                "noise_rule": hit["noise_rule"],
                "noise_reason": hit["noise_reason"],
            })

    stats = {
        "mode": mode,
        "input_rows": len(rows),
        "kept_rows": len(kept),
        "suppressed_rows": len(suppressed),
        "by_rule": dict(sorted(by_rule.items())),
        "by_engine": dict(sorted(by_engine.items())),
    }
    return kept, suppressed, stats
