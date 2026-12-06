#!/usr/bin/env python3
"""Thin runtime wrapper around blindprep_20261205/run_blind_ver.py (Amendment 1).

Fixes ONLY the Python `None < str` TypeError crash in read-only cls3wire_20261128/wire.py:306
when a newer 2026 kernel yields unmapped EC rows (`rule_id=None`, `check='未映射'`).
Zero edits to any old experiment directory or frozen reference files.
"""
from __future__ import annotations

import sys
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
PREP_DIR = CT / "blindprep_20261205"
sys.path.insert(0, str(PREP_DIR))
sys.path.insert(0, str(CT / "cls3wire_20261128"))

import run_blind_ver as RBV  # noqa: E402


def _install_wire_none_guard() -> None:
    import wire as WM  # noqa: E402

    orig_classify = WM.classify
    if getattr(orig_classify, "_unmapped_guarded", False):
        return

    def safe_classify(r, rev):
        out = orig_classify(r, rev)
        if out.get("rule_id") is None:
            out["rule_id"] = "UNMAPPED"
        return out

    safe_classify._unmapped_guarded = True  # type: ignore[attr-defined]
    WM.classify = safe_classify


def _install_ws_meta_guard() -> None:
    from static_analyzer import ws_consumer as WC  # noqa: E402

    orig_install = WC.install_ws_consumer
    if getattr(orig_install, "_json_safe_guarded", False):
        return

    def _json_clean(obj):
        if callable(obj):
            return None
        if isinstance(obj, set):
            return sorted(_json_clean(x) for x in obj)
        if isinstance(obj, dict):
            return {str(k): _json_clean(v) for k, v in obj.items() if not callable(v)}
        if isinstance(obj, (list, tuple)):
            return [_json_clean(x) for x in obj if not callable(x)]
        return obj

    def safe_install(*args, **kwargs):
        meta = orig_install(*args, **kwargs)
        return _json_clean(meta)

    safe_install._json_safe_guarded = True  # type: ignore[attr-defined]
    WC.install_ws_consumer = safe_install


def main() -> None:
    if "wire" in sys.argv:
        _install_wire_none_guard()
    if "ws_scan" in sys.argv:
        _install_ws_meta_guard()
    RBV.main()


if __name__ == "__main__":
    main()
