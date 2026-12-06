"""Deterministic Go resource-state checker generator for dynamic/differential analysis.

Post-pipeline exporter (v2 contract, Plan 19 Round 1):
Reads a finished `table.json` and generates a self-contained, gofmt-compliant Go package
(`go.mod`, `types.go`, `checkers_gen.go`, `checkers_gen_test.go`, `manifest.json`, `README.md`)
with strict 4-state verdict semantics:
  - VerdictSatisfied     ("satisfied"):      applicable, all required inputs present, all hard checks pass
  - VerdictViolated      ("violated"):       applicable, all required inputs present, >=1 hard check fails
  - VerdictMissingInput  ("missing_input"):  required input / config constant / arch / slot absent
  - VerdictNotApplicable ("not_applicable"): arch/config outside checker applicability scope

Key v2 guarantees:
  1. Missing inputs NEVER silently pass as true or fall back to hardcoded defaults (e.g., FlagFalse on
     missing key, ORD max_pagecache_order=11, align_mask=0xfff).
  2. Explicit 0 / false (`HasVal: true`, `HasSigned: true`, explicit Aux[k]=0, Flags[k]=false) are
     strictly distinguished from absent values.
  3. Operands are bound per argument slot (`Slots[s]` / `Aux[name]`), never conflating primary `Val`
     with a different argument slot (e.g., WS slot-1 `size` vs slot-0 `phys_addr` in `ioremap#1`).
  4. Soft advisories (`告警期望`) are recorded in `CheckResult.SoftAdvisories` and never flip `Verdict`.
  5. Backward-compatible `CheckRowXXXXX(obs) bool` and `CheckByRow(rowNo, obs) (bool, bool)` return
     `true` strictly iff `Verdict == VerdictSatisfied`.

Zero LLM calls, zero modifications to upstream static analysis stages.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from . import ec_domain as ED
from . import noise_filter as NF
from . import textutil as TU

SIGNED_TYPE_RE = re.compile(
    r"\b(?:signed|s8|s16|s32|s64|int|short|long|ssize_t|ptrdiff_t|loff_t|off_t)\b"
)
UNSIGNED_TYPE_RE = re.compile(
    r"\b(?:unsigned|u8|u16|u32|u64|__u8|__u16|__u32|__u64|size_t|phys_addr_t|"
    r"resource_size_t|dma_addr_t|sector_t|acpi_physical_address|ulong|uintptr_t)\b"
)
IDENT_SAFE_RE = re.compile(r"[^A-Za-z0-9_]+")
SIG_SLOT_RE = re.compile(r"#(\d+)\|")

# Canonical architecture family + default pointer width (0 = ambiguous/family-level)
_ARCH_CANON: dict[str, tuple[str, int]] = {
    "i386": ("i386", 32),
    "i386am": ("i386", 32),
    "x86_32": ("i386", 32),
    "x86_64": ("x86_64", 64),
    "amd64": ("x86_64", 64),
    "x86": ("x86", 0),
    "arm": ("arm", 32),
    "arm32": ("arm", 32),
    "arm_lpae": ("arm", 32),
    "arm64": ("arm64", 64),
    "aarch64": ("arm64", 64),
    "mips32": ("mips", 32),
    "mips64": ("mips", 64),
    "mips": ("mips", 0),
    "ppc32": ("powerpc", 32),
    "ppc64": ("powerpc", 64),
    "ppc64le": ("powerpc", 64),
    "powerpc64": ("powerpc", 64),
    "powerpc": ("powerpc", 0),
    "ppc": ("powerpc", 0),
    "rv32": ("riscv", 32),
    "riscv32": ("riscv", 32),
    "riscv64": ("riscv", 64),
    "riscv": ("riscv", 0),
    "loongarch": ("loongarch", 64),
    "loongarch64": ("loongarch", 64),
    "loongarch32": ("loongarch", 32),
    "hexagon": ("hexagon", 32),
    "sh": ("sh", 32),
    "sparc64": ("sparc", 64),
    "sparc": ("sparc", 32),
}

# Concrete valid sample arch string for each canonical family (with 32-bit variant when PointerBits==32)
_SAMPLE_ARCH_BY_FAMILY: dict[tuple[str, int], str] = {
    ("i386", 32): "i386",
    ("i386", 0): "i386",
    ("arm", 32): "arm",
    ("arm", 0): "arm",
    ("mips", 32): "mips32",
    ("mips", 0): "mips",
    ("powerpc", 32): "ppc32",
    ("powerpc", 0): "powerpc",
    ("riscv", 32): "rv32",
    ("riscv", 0): "riscv",
    ("x86", 0): "x86_64",
    ("x86_64", 0): "x86_64",
    ("arm64", 0): "arm64",
    ("loongarch", 0): "loongarch64",
    ("hexagon", 0): "hexagon",
    ("hexagon", 32): "hexagon",
    ("sh", 0): "sh",
    ("sh", 32): "sh",
}


def _go_str(s: str) -> str:
    esc = (
        (s or "")
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{esc}"'


def _go_comment_line(s: str, max_len: int = 120) -> str:
    clean = re.sub(r"\s+", " ", (s or "")).strip().replace("``", "<expr>")
    if len(clean) > max_len:
        clean = clean[: max_len - 3] + "..."
    return clean


def _slug_key(name: str, fallback: str = "pred_ok") -> str:
    s = IDENT_SAFE_RE.sub("_", (name or "").strip()).strip("_").lower()
    return s or fallback


def _go_var(prefix: str, key: str) -> str:
    slug = _slug_key(key, "v")
    parts = [p for p in slug.split("_") if p]
    camel = "".join(p[:1].upper() + p[1:] for p in parts)
    return f"{prefix}{camel}"


def _canonical_arch_py(arch: str) -> tuple[str, int]:
    low = (arch or "").strip().lower()
    if low in _ARCH_CANON:
        return _ARCH_CANON[low]
    return (low, 0)


def _row_primary_slot(row: dict) -> int | None:
    """Return 0-based argument slot when the row's primary operand is a call argument."""
    eng = row.get("engine") or ""
    sig = row.get("sig") or ""
    if eng in ("WS", "WT"):
        m = SIG_SLOT_RE.search(sig)
        if m:
            return int(m.group(1))
    return None


def _build_applicability(row: dict, rev: str) -> dict:
    """Extract deterministic applicability metadata (rev, stable row_key, target archs, pointer bits)."""
    eng = row.get("engine") or ""
    sig = row.get("sig") or ""
    file_s = row.get("file") or ""
    line_i = int(row.get("line") or 0)
    func_s = row.get("func") or ""
    row_key = f"{rev}|{eng}|{file_s}:{line_i}|{func_s}|{sig}"

    raw_arch = (row.get("arch") or "").strip()
    tokens = [t.strip() for t in raw_arch.split(",") if t.strip()]
    fams: list[str] = []
    for tok in tokens:
        fam, _ = _canonical_arch_py(tok)
        if fam and fam not in fams:
            fams.append(fam)
    fams.sort()

    ptr_bits = 32 if eng in ("WS", "WT") else 0
    note_parts = []
    if raw_arch:
        note_parts.append(f"arch={raw_arch}")
    if ptr_bits == 32:
        note_parts.append("32-bit target width")
    if eng == "EC" and "构建 " in sig:
        note_parts.append(sig.split("构建 ", 1)[1].strip())
    if eng in ("P1", "XV") and isinstance(row.get("per_build"), list):
        p0 = (row.get("properties") or [{}])[0]
        if p0.get("need_archs"):
            note_parts.append("need_archs=" + ",".join(p0["need_archs"]))

    # Choose canonical passing & inapplicable sample architectures for tests
    if fams:
        sample_arch = _SAMPLE_ARCH_BY_FAMILY.get((fams[0], ptr_bits), fams[0])
        if ptr_bits == 32:
            inapp_arch = "x86_64"
        else:
            inapp_arch = "sparc64" if "sparc" not in fams else "s390"
    elif ptr_bits == 32:
        sample_arch = "arm"
        inapp_arch = "x86_64"
    else:
        sample_arch = "arm64"
        inapp_arch = ""

    return {
        "rev": rev,
        "row_key": row_key,
        "archs": fams,
        "pointer_bits": ptr_bits,
        "build_note": "; ".join(note_parts) if note_parts else "all architectures",
        "sample_arch": sample_arch,
        "inapplicable_arch": inapp_arch,
    }


def _parse_dst_width(row: dict) -> tuple[int, bool]:
    """Infer target bit width and signedness for WS/WT rows on 32-bit targets."""
    ev0 = (row.get("evidence") or [{}])[0]
    dst_type = (ev0.get("dst_type") or "").strip()
    sig = row.get("sig") or ""
    if not dst_type and "->" in sig:
        dst_type = sig.rsplit("->", 1)[-1].strip()

    if UNSIGNED_TYPE_RE.search(dst_type):
        is_signed = False
    elif SIGNED_TYPE_RE.search(dst_type):
        is_signed = True
    else:
        res = (row.get("resource") or "") + " " + sig
        is_signed = ("tlimit" in res) or ("ssize_t" in res)

    if re.search(r"\b(?:u8|s8|__u8|char)\b", dst_type):
        bits = 8
    elif re.search(r"\b(?:u16|s16|__u16|short)\b", dst_type):
        bits = 16
    else:
        bits = 32
    return bits, is_signed


def _input_key_label(inp: dict) -> str:
    """Canonical missing-input identifier reported in CheckResult.MissingInputs."""
    f = inp["field"]
    k = inp.get("key") or ""
    s = inp.get("slot", -1)
    if f == "Arch":
        return "Arch"
    if f == "Val":
        return "Val"
    if f == "Signed":
        return "Signed"
    if f == "Slot":
        return f"Slot[{s}]/Aux:{k}" if k else f"Slot[{s}]"
    return f"{f}:{k}"


def _build_primary_check(row: dict, app: dict) -> dict:
    """Translate the row's primary static predicate into a strict binding + check fragment."""
    eng = row.get("engine") or ""
    sig = row.get("sig") or ""
    res = row.get("resource") or ""
    props = row.get("properties") or []
    pred0 = (props[0].get("predicate") if props else "") or ""
    row_slot = _row_primary_slot(row)
    sample_arch = app["sample_arch"]

    if eng in ("WS", "WT") or pred0 == "fits_width":
        bits, is_signed = _parse_dst_width(row)
        moment = "before_call" if row_slot is not None else "at_write"
        param_hint = f"arg{row_slot}" if row_slot is not None else "value"
        if eng == "WS" and row_slot == 0 and "ioremap" in sig:
            param_hint = "phys_addr"
        elif eng == "WS" and row_slot == 1 and "ioremap" in sig:
            param_hint = "size"
        elif eng == "WS" and row_slot == 1 and "arch_phys_wc_add" in sig:
            param_hint = "size"

        if is_signed:
            max_v = (1 << (bits - 1)) - 1
            return {
                "id": f"primary:fits_signed_{bits}",
                "kind": f"fits_signed_{bits}",
                "mode": "pure_value",
                "uses_val": False,
                "uses_signed": True,
                "bindings": [
                    {
                        "var": "signedVal",
                        "field": "Signed",
                        "key": "",
                        "slot": row_slot if row_slot is not None else -1,
                        "param": param_hint,
                        "moment": moment,
                        "type": "int64",
                        "desc": f"64 位有符号原值（目标为有符号 {bits} 位，显式设置 HasSigned=true）",
                    }
                ],
                "expr": f"FitsSignedBits(signedVal, {bits})",
                "comment": f"跨层位宽不截断（有符号 {bits} 位目标）：{res}",
                "pass_obs": {"arch": sample_arch, "has_signed": True, "signed": 1024},
                "fail_obs": {"arch": sample_arch, "has_signed": True, "signed": max_v + 1},
            }
        max_u = (1 << bits) - 1
        return {
            "id": f"primary:fits_unsigned_{bits}",
            "kind": f"fits_unsigned_{bits}",
            "mode": "pure_value",
            "uses_val": True,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "val",
                    "field": "Val",
                    "key": "",
                    "slot": row_slot if row_slot is not None else -1,
                    "param": param_hint,
                    "moment": moment,
                    "type": "uint64",
                    "desc": f"64 位无符号原值（目标为无符号 {bits} 位，上限 0x{max_u:x}，显式设置 HasVal=true）",
                }
            ],
            "expr": f"FitsUnsignedBits(val, {bits})",
            "comment": f"跨层位宽不截断（无符号 {bits} 位目标）：{res}",
            "pass_obs": {"arch": sample_arch, "has_val": True, "val": 0x2000},
            "fail_obs": {"arch": sample_arch, "has_val": True, "val": max_u + 1},
        }

    if eng == "ORD" or pred0 == "order_le_pagecache_max":
        return {
            "id": "primary:order_le_pagecache_max",
            "kind": "order_le_pagecache_max",
            "mode": "pure_value",
            "uses_val": True,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "val",
                    "field": "Val",
                    "key": "",
                    "slot": -1,
                    "param": "order",
                    "moment": "at_use",
                    "type": "uint64",
                    "desc": f"实际分配/请求的阶数（如 {sig}，显式设置 HasVal=true，允许合法 0）",
                },
                {
                    "var": "auxMaxPagecacheOrder",
                    "field": "Aux",
                    "key": "max_pagecache_order",
                    "slot": -1,
                    "param": "MAX_PAGECACHE_ORDER",
                    "moment": "build_config",
                    "type": "uint64",
                    "desc": "当前内核构建配置的 MAX_PAGECACHE_ORDER（必须显式提供，禁止静默回退默认值）",
                },
            ],
            "expr": "val <= auxMaxPagecacheOrder",
            "comment": f"阶数不超过当前构建的 MAX_PAGECACHE_ORDER：{sig}",
            "pass_obs": {
                "arch": sample_arch,
                "has_val": True,
                "val": 9,
                "aux": {"max_pagecache_order": 11},
            },
            "fail_obs": {
                "arch": sample_arch,
                "has_val": True,
                "val": 13,
                "aux": {"max_pagecache_order": 11},
            },
        }

    if pred0 == "swap_entry":
        return {
            "id": "primary:swap_entry",
            "kind": "swap_entry",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagPresent",
                    "field": "Flags",
                    "key": "present",
                    "slot": -1,
                    "param": "pte_or_pmd",
                    "moment": "before_call",
                    "type": "bool",
                    "desc": "pte_present/pmd_present 显式观测结果（要求显式为 false）",
                },
                {
                    "var": "flagNone",
                    "field": "Flags",
                    "key": "none",
                    "slot": -1,
                    "param": "pte_or_pmd",
                    "moment": "before_call",
                    "type": "bool",
                    "desc": "pte_none/pmd_none 显式观测结果（要求显式为 false）",
                },
            ],
            "expr": "!flagPresent && !flagNone",
            "comment": f"页表项须显式观测为非 present 且非空的交换格式项：{res}",
            "pass_obs": {"arch": sample_arch, "flags": {"present": False, "none": False}},
            "fail_obs": {"arch": sample_arch, "flags": {"present": True, "none": False}},
        }

    if eng in ("P1", "XV", "XA") or pred0 in ("present", "arch_assumption_holds"):
        return {
            "id": "primary:present",
            "kind": "present",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagPresent",
                    "field": "Flags",
                    "key": "present",
                    "slot": -1,
                    "param": "pte_or_pmd_or_pud",
                    "moment": "before_call",
                    "type": "bool",
                    "desc": "pte_present/pmd_present/pud_present 显式观测结果（要求显式为 true）",
                }
            ],
            "expr": "flagPresent",
            "comment": f"页表项在调用时须为 present 项：{res}",
            "pass_obs": {"arch": sample_arch, "flags": {"present": True}},
            "fail_obs": {"arch": sample_arch, "flags": {"present": False}},
        }

    if eng == "EC" or pred0 == "majority_consistent":
        parts = sig.split("|")
        diff_kind = parts[3] if len(parts) > 3 else ""
        obs_fn = parts[4] if len(parts) > 4 else "obs"
        if diff_kind.startswith("截断:"):
            what = diff_kind.split(":", 1)[1]
            return {
                "id": "primary:ec_roundtrip",
                "kind": "ec_roundtrip",
                "mode": "pure_value",
                "uses_val": True,
                "uses_signed": False,
                "bindings": [
                    {
                        "var": "val",
                        "field": "Val",
                        "key": "",
                        "slot": -1,
                        "param": what,
                        "moment": "before_call",
                        "type": "uint64",
                        "desc": f"编码前输入的合法 {what}（显式设置 HasVal=true）",
                    },
                    {
                        "var": "auxDecodedVal",
                        "field": "Aux",
                        "key": "decoded_val",
                        "slot": -1,
                        "param": f"decoded_{what}",
                        "moment": "after_call",
                        "type": "uint64",
                        "desc": f"经架构编码再解码后读回的 {what}",
                    },
                ],
                "expr": "auxDecodedVal == val",
                "comment": f"编码-解码往返保持 {what} 不截断：{sig}",
                "pass_obs": {
                    "arch": sample_arch,
                    "has_val": True,
                    "val": 0x1000A00,
                    "aux": {"decoded_val": 0x1000A00},
                },
                "fail_obs": {
                    "arch": sample_arch,
                    "has_val": True,
                    "val": 0x1000A00,
                    "aux": {"decoded_val": 0xA00},
                },
            }
        if diff_kind == "true→false":
            fkey = _slug_key(obs_fn, "obs_val")
            vname = _go_var("flag", fkey)
            return {
                "id": f"primary:ec_expect_true:{fkey}",
                "kind": "ec_expect_true",
                "mode": "needs_probe_flag",
                "uses_val": False,
                "uses_signed": False,
                "bindings": [
                    {
                        "var": vname,
                        "field": "Flags",
                        "key": fkey,
                        "slot": -1,
                        "param": obs_fn,
                        "moment": "after_call",
                        "type": "bool",
                        "desc": f"操作后 {obs_fn}() 实测布尔值（多数架构为 true）",
                    }
                ],
                "expr": vname,
                "comment": f"编码一致性（多数架构 {obs_fn}() 为 true）：{sig}",
                "pass_obs": {"arch": sample_arch, "flags": {fkey: True}},
                "fail_obs": {"arch": sample_arch, "flags": {fkey: False}},
            }
        if diff_kind == "false→true":
            fkey = _slug_key(obs_fn, "obs_val")
            vname = _go_var("flag", fkey)
            return {
                "id": f"primary:ec_expect_false:{fkey}",
                "kind": "ec_expect_false",
                "mode": "needs_probe_flag",
                "uses_val": False,
                "uses_signed": False,
                "bindings": [
                    {
                        "var": vname,
                        "field": "Flags",
                        "key": fkey,
                        "slot": -1,
                        "param": obs_fn,
                        "moment": "after_call",
                        "type": "bool",
                        "desc": f"操作后 {obs_fn}() 实测布尔值（多数架构为 false）",
                    }
                ],
                "expr": f"!{vname}",
                "comment": f"编码一致性（多数架构 {obs_fn}() 为 false）：{sig}",
                "pass_obs": {"arch": sample_arch, "flags": {fkey: False}},
                "fail_obs": {"arch": sample_arch, "flags": {fkey: True}},
            }
        if diff_kind in ("保持→改变", "改变→保持"):
            bk = f"before_{_slug_key(obs_fn, 'obs')}"
            ak = f"after_{_slug_key(obs_fn, 'obs')}"
            bv, av = _go_var("flag", bk), _go_var("flag", ak)
            preserve = diff_kind == "保持→改变"
            return {
                "id": f"primary:{'ec_preserve_flag' if preserve else 'ec_change_flag'}:{_slug_key(obs_fn, 'obs')}",
                "kind": "ec_preserve_flag" if preserve else "ec_change_flag",
                "mode": "needs_probe_flag",
                "uses_val": False,
                "uses_signed": False,
                "bindings": [
                    {
                        "var": bv,
                        "field": "Flags",
                        "key": bk,
                        "slot": -1,
                        "param": obs_fn,
                        "moment": "before_call",
                        "type": "bool",
                        "desc": f"修改前 {obs_fn}() 值",
                    },
                    {
                        "var": av,
                        "field": "Flags",
                        "key": ak,
                        "slot": -1,
                        "param": obs_fn,
                        "moment": "after_call",
                        "type": "bool",
                        "desc": f"修改后 {obs_fn}() 值（要求与修改前{'一致' if preserve else '不同'}）",
                    },
                ],
                "expr": f"{bv} == {av}" if preserve else f"{bv} != {av}",
                "comment": (
                    f"修改保持性（多数架构保持 {obs_fn}() 不变）：{sig}"
                    if preserve
                    else f"修改生效性（多数架构改变 {obs_fn}()）：{sig}"
                ),
                "pass_obs": {"arch": sample_arch, "flags": {bk: True, ak: True if preserve else False}},
                "fail_obs": {"arch": sample_arch, "flags": {bk: True, ak: False if preserve else True}},
            }
        return {
            "id": "primary:ec_generic",
            "kind": "ec_generic",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagActualObs",
                    "field": "Flags",
                    "key": "actual_obs",
                    "slot": -1,
                    "param": "actual_obs",
                    "moment": "after_call",
                    "type": "bool",
                    "desc": "当前架构观察结果",
                },
                {
                    "var": "flagExpectedMajority",
                    "field": "Flags",
                    "key": "expected_majority",
                    "slot": -1,
                    "param": "expected_majority",
                    "moment": "after_call",
                    "type": "bool",
                    "desc": "多数架构基准结果",
                },
            ],
            "expr": "flagActualObs == flagExpectedMajority",
            "comment": f"与多数架构编码观察一致：{sig}",
            "pass_obs": {"arch": sample_arch, "flags": {"actual_obs": True, "expected_majority": True}},
            "fail_obs": {"arch": sample_arch, "flags": {"actual_obs": False, "expected_majority": True}},
        }

    if eng == "TLB" or pred0 == "flushed_after_change":
        return {
            "id": "primary:tlb_flushed",
            "kind": "tlb_flushed",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagFlushedAfterChange",
                    "field": "Flags",
                    "key": "flushed_after_change",
                    "slot": -1,
                    "param": "tlb_state",
                    "moment": "after_call",
                    "type": "bool",
                    "desc": "改动后调用链上是否观察到 TLB/cache 刷新",
                }
            ],
            "expr": "flagFlushedAfterChange",
            "comment": f"内核页表改动后须执行 TLB/缓存刷新：{sig}",
            "pass_obs": {"arch": sample_arch, "flags": {"flushed_after_change": True}},
            "fail_obs": {"arch": sample_arch, "flags": {"flushed_after_change": False}},
        }

    if eng == "WK" or pred0 == "default_effect_all_paths":
        return {
            "id": "primary:weak_effect_executed",
            "kind": "weak_effect_executed",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagEffectExecuted",
                    "field": "Flags",
                    "key": "effect_executed",
                    "slot": -1,
                    "param": "override_effect",
                    "moment": "after_call",
                    "type": "bool",
                    "desc": "架构覆盖路径是否完成与弱默认实现等价的效果",
                }
            ],
            "expr": "flagEffectExecuted",
            "comment": f"架构覆盖实现在全路径上须完成默认实现效果：{sig}",
            "pass_obs": {"arch": sample_arch, "flags": {"effect_executed": True}},
            "fail_obs": {"arch": sample_arch, "flags": {"effect_executed": False}},
        }

    if eng == "CTX" or pred0 == "no_ipi_wait_in_context":
        return {
            "id": "primary:ctx_safe",
            "kind": "ctx_safe",
            "mode": "needs_probe_flag",
            "uses_val": False,
            "uses_signed": False,
            "bindings": [
                {
                    "var": "flagInAtomicOrIrqDisabled",
                    "field": "Flags",
                    "key": "in_atomic_or_irq_disabled",
                    "slot": -1,
                    "param": "exec_context",
                    "moment": "before_call",
                    "type": "bool",
                    "desc": "调用点是否处于 in_atomic()/irqs_disabled()",
                },
                {
                    "var": "flagMaySleepOrIpiWait",
                    "field": "Flags",
                    "key": "may_sleep_or_ipi_wait",
                    "slot": -1,
                    "param": "arch_hook",
                    "moment": "during_call",
                    "type": "bool",
                    "desc": "架构钩子是否触发睡眠或同步 IPI 等待",
                },
            ],
            "expr": "!(flagInAtomicOrIrqDisabled && flagMaySleepOrIpiWait)",
            "comment": f"原子/关中断上下文中不得睡眠或发 IPI 等待：{sig}",
            "pass_obs": {
                "arch": sample_arch,
                "flags": {"in_atomic_or_irq_disabled": True, "may_sleep_or_ipi_wait": False},
            },
            "fail_obs": {
                "arch": sample_arch,
                "flags": {"in_atomic_or_irq_disabled": True, "may_sleep_or_ipi_wait": True},
            },
        }

    return {
        "id": "primary:generic_flag",
        "kind": "generic_flag",
        "mode": "needs_probe_flag",
        "uses_val": False,
        "uses_signed": False,
        "bindings": [
            {
                "var": "flagStateOk",
                "field": "Flags",
                "key": "state_ok",
                "slot": -1,
                "param": "resource",
                "moment": "at_use",
                "type": "bool",
                "desc": "资源目标状态是否满足",
            }
        ],
        "expr": "flagStateOk",
        "comment": f"资源状态检查：{res}",
        "pass_obs": {"arch": sample_arch, "flags": {"state_ok": True}},
        "fail_obs": {"arch": sample_arch, "flags": {"state_ok": False}},
    }


def _translate_recv_prop(row: dict, prim: dict, prop: dict) -> dict:
    """Translate a normalized Source-2 receiver property with strict per-slot operand binding."""
    eng = row.get("engine") or ""
    row_slot = _row_primary_slot(row)
    pred = (prop.get("predicate") or "").strip()
    arg = (prop.get("arg") or "").strip()
    req = (prop.get("required_cond") or "").strip()
    rref = prop.get("resource_ref") if isinstance(prop.get("resource_ref"), dict) else {}
    recv_slot = rref.get("slot") if isinstance(rref.get("slot"), int) else None
    recv_param = (rref.get("param") or "").strip()
    moment = "before_call"
    if rref.get("value_version") and "后" in str(rref.get("value_version")):
        moment = "after_call"

    # Can this operand share primary obs.Val? ONLY if primary uses Val AND row_slot == recv_slot!
    same_primary_val = bool(
        prim.get("uses_val") and row_slot is not None and recv_slot is not None and row_slot == recv_slot
    )

    if pred == "范围内" and "last_addr" in req and "size" in req:
        # ioremap(slot 0 = phys_addr, slot 1 = size), last_addr = phys_addr + size - 1
        if eng == "WS" and row_slot == 0:
            # Primary Val IS slot 0 (phys_addr)
            return {
                "id": "recv:ioremap_range_slot0",
                "kind": "ioremap_range_slot0",
                "mode": "pure_value",
                "undetermined": False,
                "bindings": [
                    {
                        "var": "val",
                        "field": "Val",
                        "key": "",
                        "slot": 0,
                        "param": "phys_addr",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "槽 0 物理起始地址 phys_addr（与主检查同槽）",
                    },
                    {
                        "var": "slotSize",
                        "field": "Slot",
                        "key": "size",
                        "slot": 1,
                        "param": "size",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "槽 1 映射长度 size（需非 0；从 Slots[1] 或 Aux[\"size\"] 读取）",
                    },
                    {
                        "var": "auxLastAddr",
                        "field": "Aux",
                        "key": "last_addr",
                        "slot": -1,
                        "param": "last_addr",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "结束地址 phys_addr + size - 1（需 >= phys_addr）",
                    },
                ],
                "expr": "slotSize != 0 && auxLastAddr >= val",
                "comment": f"接收方前提（槽 0 phys_addr + 槽 1 size 范围不溢出且非零）：{req}",
                "pass_patch": {"slots": {1: 0x1000}, "aux": {"last_addr": 0x2FFF}},
                "fail_patch": {"slots": {1: 0x1000}, "aux": {"last_addr": 0x1FFF}},
            }
        if eng == "WS" and row_slot == 1:
            # Primary Val IS slot 1 (size); phys_addr MUST be read separately from slot 0!
            return {
                "id": "recv:ioremap_range_slot1",
                "kind": "ioremap_range_slot1",
                "mode": "pure_value",
                "undetermined": False,
                "bindings": [
                    {
                        "var": "val",
                        "field": "Val",
                        "key": "",
                        "slot": 1,
                        "param": "size",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "槽 1 映射长度 size（与主检查同槽，需非 0）",
                    },
                    {
                        "var": "slotPhysAddr",
                        "field": "Slot",
                        "key": "phys_addr",
                        "slot": 0,
                        "param": "phys_addr",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "槽 0 物理起始地址 phys_addr（独立于主操作数 size，从 Slots[0] 或 Aux[\"phys_addr\"] 读取）",
                    },
                    {
                        "var": "auxLastAddr",
                        "field": "Aux",
                        "key": "last_addr",
                        "slot": -1,
                        "param": "last_addr",
                        "moment": moment,
                        "type": "uint64",
                        "desc": "结束地址 phys_addr + size - 1（需 >= 槽 0 phys_addr）",
                    },
                ],
                "expr": "val != 0 && auxLastAddr >= slotPhysAddr",
                "comment": f"接收方前提（槽 1 size 与槽 0 phys_addr 分离绑定，范围不溢出且非零）：{req}",
                # Notice: pass_obs has val=0x2000 (slot 1 size), slot 0 phys_addr=0x4000, last_addr=0x5fff.
                # fail_patch sets slot 0 phys_addr=0x4000 and last_addr=0x3fff:
                #   last_addr (0x3fff) >= val (0x2000) would be TRUE if slot 0 were conflated with val,
                #   but last_addr (0x3fff) >= phys_addr (0x4000) is FALSE!
                "pass_patch": {"slots": {0: 0x4000}, "aux": {"last_addr": 0x5FFF}},
                "fail_patch": {"slots": {0: 0x4000}, "aux": {"last_addr": 0x3FFF}},
            }
        # Any other row: bind both slot 0 and slot 1 explicitly, never touch obs.Val
        return {
            "id": "recv:ioremap_range_slots",
            "kind": "ioremap_range_slots",
            "mode": "pure_value",
            "undetermined": False,
            "bindings": [
                {
                    "var": "slotPhysAddr",
                    "field": "Slot",
                    "key": "phys_addr",
                    "slot": 0,
                    "param": "phys_addr",
                    "moment": moment,
                    "type": "uint64",
                    "desc": "槽 0 物理起始地址 phys_addr（从 Slots[0] 或 Aux[\"phys_addr\"] 读取）",
                },
                {
                    "var": "slotSize",
                    "field": "Slot",
                    "key": "size",
                    "slot": 1,
                    "param": "size",
                    "moment": moment,
                    "type": "uint64",
                    "desc": "槽 1 映射长度 size（从 Slots[1] 或 Aux[\"size\"] 读取）",
                },
                {
                    "var": "auxLastAddr",
                    "field": "Aux",
                    "key": "last_addr",
                    "slot": -1,
                    "param": "last_addr",
                    "moment": moment,
                    "type": "uint64",
                    "desc": "结束地址 phys_addr + size - 1",
                },
            ],
            "expr": "slotSize != 0 && auxLastAddr >= slotPhysAddr",
            "comment": f"接收方前提（独立绑定槽 0/1 范围不溢出且非零）：{req}",
            "pass_patch": {"slots": {0: 0x4000, 1: 0x1000}, "aux": {"last_addr": 0x4FFF}},
            "fail_patch": {"slots": {0: 0x4000, 1: 0x1000}, "aux": {"last_addr": 0x3FFF}},
        }

    if pred == "对齐":
        mask_key = "align_mask"
        sample_mask = 0x1FFFFF if "PMD" in req else 0xFFF
        if same_primary_val:
            addr_var = "val"
            addr_binding = {
                "var": "val",
                "field": "Val",
                "key": "",
                "slot": recv_slot,
                "param": recv_param or "addr",
                "moment": moment,
                "type": "uint64",
                "desc": f"待检查对齐的地址/偏移（槽 {recv_slot}，与主操作数同槽）",
            }
            pass_p = {"has_val": True, "val": 0x200000, "aux": {mask_key: sample_mask}}
            fail_p = {"has_val": True, "val": 0x200001, "aux": {mask_key: sample_mask}}
            cid = f"recv:aligned_slot{recv_slot}"
        elif recv_slot is not None:
            akey = _slug_key(recv_param, f"arg{recv_slot}")
            addr_var = _go_var(f"slot{recv_slot}", akey)
            addr_binding = {
                "var": addr_var,
                "field": "Slot",
                "key": akey,
                "slot": recv_slot,
                "param": recv_param or akey,
                "moment": moment,
                "type": "uint64",
                "desc": f"槽 {recv_slot} 参数 {recv_param or akey}（独立于主资源，从 Slots[{recv_slot}] 或 Aux[{_go_str(akey)}] 读取）",
            }
            pass_p = {"slots": {recv_slot: 0x200000}, "aux": {mask_key: sample_mask}}
            fail_p = {"slots": {recv_slot: 0x200001}, "aux": {mask_key: sample_mask}}
            cid = f"recv:aligned_slot{recv_slot}_{akey}"
        else:
            return {
                "id": "recv:aligned_undetermined",
                "kind": "aligned_undetermined",
                "mode": "undetermined",
                "undetermined": True,
                "undetermined_reason": f"对齐前提 {req} 缺少可区分的实参槽绑定，不强行复用 obs.Val",
                "bindings": [],
                "expr": "",
                "comment": f"未定前提（缺少槽绑定）：{req}",
                "pass_patch": {},
                "fail_patch": {},
            }
        return {
            "id": cid,
            "kind": "aligned",
            "mode": "pure_value",
            "undetermined": False,
            "bindings": [
                addr_binding,
                {
                    "var": "auxAlignMask",
                    "field": "Aux",
                    "key": mask_key,
                    "slot": -1,
                    "param": "align_mask",
                    "moment": "build_config",
                    "type": "uint64",
                    "desc": f"当前构建配置对应的低位对齐掩码（必须显式提供，对应 {req}，禁止静默默认值）",
                },
            ],
            "expr": f"IsAligned({addr_var}, auxAlignMask)",
            "comment": f"接收方前提（槽 {recv_slot} 对齐，显式掩码）：{req}",
            "pass_patch": pass_p,
            "fail_patch": fail_p,
        }

    if pred in ("非空", "非错误指针"):
        is_err = pred == "非错误指针"
        fn_expr = "IsValidKernelPtr({v})" if is_err else "{v} != 0"
        pass_val = 0xFFFF888000001000 if is_err else 0x1000
        fail_val = 0xFFFFFFFFFFFFFFF4 if is_err else 0
        if same_primary_val:
            return {
                "id": f"recv:{'not_err_ptr' if is_err else 'non_null'}_slot{recv_slot}",
                "kind": "not_err_ptr" if is_err else "non_null",
                "mode": "pure_value",
                "undetermined": False,
                "bindings": [
                    {
                        "var": "val",
                        "field": "Val",
                        "key": "",
                        "slot": recv_slot,
                        "param": recv_param or "ptr",
                        "moment": moment,
                        "type": "uint64",
                        "desc": f"槽 {recv_slot} 指针值（与主操作数同槽）",
                    }
                ],
                "expr": fn_expr.format(v="val"),
                "comment": f"接收方前提（{pred}）：{req}",
                "pass_patch": {"has_val": True, "val": pass_val},
                "fail_patch": {"has_val": True, "val": fail_val},
            }
        if recv_slot is not None:
            akey = _slug_key(recv_param, f"arg{recv_slot}")
            vname = _go_var(f"slot{recv_slot}", akey)
            return {
                "id": f"recv:{'not_err_ptr' if is_err else 'non_null'}_slot{recv_slot}_{akey}",
                "kind": "not_err_ptr" if is_err else "non_null",
                "mode": "pure_value",
                "undetermined": False,
                "bindings": [
                    {
                        "var": vname,
                        "field": "Slot",
                        "key": akey,
                        "slot": recv_slot,
                        "param": recv_param or akey,
                        "moment": moment,
                        "type": "uint64",
                        "desc": f"槽 {recv_slot} 指针参数 {recv_param or akey}（独立绑定）",
                    }
                ],
                "expr": fn_expr.format(v=vname),
                "comment": f"接收方前提（槽 {recv_slot} {pred}）：{req}",
                "pass_patch": {"slots": {recv_slot: pass_val}},
                "fail_patch": {"slots": {recv_slot: fail_val}},
            }
        return {
            "id": f"recv:{'not_err_ptr' if is_err else 'non_null'}_undetermined",
            "kind": "undetermined",
            "mode": "undetermined",
            "undetermined": True,
            "undetermined_reason": f"{pred}前提 {req} 缺少明确实参槽，不强行复用 obs.Val",
            "bindings": [],
            "expr": "",
            "comment": f"未定前提（缺少槽绑定）：{req}",
            "pass_patch": {},
            "fail_patch": {},
        }

    if pred == "范围内":
        fkey = "range_ok"
        vname = _go_var("flag", fkey)
        return {
            "id": f"recv:range_flag:{fkey}",
            "kind": "range_flag",
            "mode": "needs_probe_flag",
            "undetermined": False,
            "bindings": [
                {
                    "var": vname,
                    "field": "Flags",
                    "key": fkey,
                    "slot": recv_slot if recv_slot is not None else -1,
                    "param": recv_param or "range",
                    "moment": moment,
                    "type": "bool",
                    "desc": f"范围条件显式探针结果（要求为 true）：{req}",
                }
            ],
            "expr": vname,
            "comment": f"接收方前提（范围内）：{req}",
            "pass_patch": {"flags": {fkey: True}},
            "fail_patch": {"flags": {fkey: False}},
        }

    if pred == "谓词为真":
        pname = _slug_key(arg or req, "pred_ok")
        vname = _go_var("flag", pname)
        negated = req.startswith("!")
        slot_note = f"（关联槽 {recv_slot} {recv_param}）" if recv_slot is not None else ""
        if negated:
            return {
                "id": f"recv:pred_false:{pname}",
                "kind": "pred_false",
                "mode": "needs_probe_flag",
                "undetermined": False,
                "bindings": [
                    {
                        "var": vname,
                        "field": "Flags",
                        "key": pname,
                        "slot": recv_slot if recv_slot is not None else -1,
                        "param": recv_param or pname,
                        "moment": moment,
                        "type": "bool",
                        "desc": f"内核谓词 {arg or pname}() 显式返回值{slot_note}（要求显式为 false）",
                    }
                ],
                "expr": f"!{vname}",
                "comment": f"接收方前提（谓词为假）：{req}",
                "pass_patch": {"flags": {pname: False}},
                "fail_patch": {"flags": {pname: True}},
            }
        return {
            "id": f"recv:pred_true:{pname}",
            "kind": "pred_true",
            "mode": "needs_probe_flag",
            "undetermined": False,
            "bindings": [
                {
                    "var": vname,
                    "field": "Flags",
                    "key": pname,
                    "slot": recv_slot if recv_slot is not None else -1,
                    "param": recv_param or pname,
                    "moment": moment,
                    "type": "bool",
                    "desc": f"内核谓词 {arg or pname}() 显式返回值{slot_note}（要求显式为 true）",
                }
            ],
            "expr": vname,
            "comment": f"接收方前提（谓词为真）：{req}",
            "pass_patch": {"flags": {pname: True}},
            "fail_patch": {"flags": {pname: False}},
        }

    # Generic "其他"
    m_ne = re.fullmatch(r"([A-Za-z_]\w*)\s*!=\s*(\d+)", req)
    if m_ne:
        vname_key, vlit = m_ne.group(1), int(m_ne.group(2))
        vvar = _go_var("aux", vname_key)
        return {
            "id": f"recv:aux_ne:{vname_key}",
            "kind": "aux_ne",
            "mode": "pure_value",
            "undetermined": False,
            "bindings": [
                {
                    "var": vvar,
                    "field": "Aux",
                    "key": vname_key,
                    "slot": recv_slot if recv_slot is not None else -1,
                    "param": vname_key,
                    "moment": moment,
                    "type": "uint64",
                    "desc": f"辅助参数 {vname_key}（要求显式提供且 != {vlit}）",
                }
            ],
            "expr": f"{vvar} != {vlit}",
            "comment": f"接收方前提：{req}",
            "pass_patch": {"aux": {vname_key: vlit + 1}},
            "fail_patch": {"aux": {vname_key: vlit}},
        }

    fkey = _slug_key(req, "recv_cond_ok")[:40]
    vvar = _go_var("flag", fkey)
    return {
        "id": f"recv:flag:{fkey}",
        "kind": "recv_flag",
        "mode": "needs_probe_flag",
        "undetermined": False,
        "bindings": [
            {
                "var": vvar,
                "field": "Flags",
                "key": fkey,
                "slot": recv_slot if recv_slot is not None else -1,
                "param": recv_param or fkey,
                "moment": moment,
                "type": "bool",
                "desc": f"接收方条件显式探针结果（要求为 true）：{req}",
            }
        ],
        "expr": vvar,
        "comment": f"接收方前提：{req}",
        "pass_patch": {"flags": {fkey: True}},
        "fail_patch": {"flags": {fkey: False}},
    }


def _extract_recv_checks(row: dict, prim: dict) -> tuple[list[dict], list[dict], list[dict]]:
    """Extract (executable_hard_checks, undetermined_hard_checks, soft_advisories)."""
    hard_exec = []
    hard_undet = []
    soft_checks = []
    seen_keys = set()
    for p in row.get("properties") or []:
        if not any(s.get("kind") == "接收方用法" for s in (p.get("sources") or [])):
            continue
        pol = p.get("polarity_status") or ""
        req = (p.get("required_cond") or "").strip()
        pred = (p.get("predicate") or "").strip()
        arg = (p.get("arg") or "").strip()
        rref = p.get("resource_ref") if isinstance(p.get("resource_ref"), dict) else {}
        ck_dedup = (pred, arg, req, pol, rref.get("slot"), rref.get("param"))
        if ck_dedup in seen_keys:
            continue
        seen_keys.add(ck_dedup)

        item = _translate_recv_prop(row, prim, p)
        item["polarity_status"] = pol
        item["required_cond"] = req
        item["anchor"] = p.get("anchor") or ""
        item["resource_ref"] = rref
        if pol == "已定向":
            if item.get("undetermined"):
                hard_undet.append(item)
            else:
                hard_exec.append(item)
        else:
            soft_checks.append(item)
    return hard_exec, hard_undet, soft_checks


def _merge_obs(base: dict, patch: dict) -> dict:
    out = {
        "arch": base.get("arch", ""),
        "build_config": base.get("build_config", ""),
        "has_val": bool(base.get("has_val", False)),
        "val": int(base.get("val", 0)),
        "has_signed": bool(base.get("has_signed", False)),
        "signed": int(base.get("signed", 0)),
        "slots": dict(base.get("slots") or {}),
        "aux": dict(base.get("aux") or {}),
        "flags": dict(base.get("flags") or {}),
    }
    if "arch" in patch:
        out["arch"] = patch["arch"]
    if "build_config" in patch:
        out["build_config"] = patch["build_config"]
    if "has_val" in patch:
        out["has_val"] = bool(patch["has_val"])
    if "val" in patch:
        out["val"] = int(patch["val"])
        if "has_val" not in patch:
            out["has_val"] = True
    if "has_signed" in patch:
        out["has_signed"] = bool(patch["has_signed"])
    if "signed" in patch:
        out["signed"] = int(patch["signed"])
        if "has_signed" not in patch:
            out["has_signed"] = True
    if "slots" in patch:
        out["slots"].update(patch["slots"])
    if "aux" in patch:
        out["aux"].update(patch["aux"])
    if "flags" in patch:
        out["flags"].update(patch["flags"])
    return out


def _delete_input_from_obs(obs: dict, inp: dict) -> dict:
    """Return a copy of obs with exactly ONE required input removed."""
    out = _merge_obs(obs, {})
    f = inp["field"]
    k = inp.get("key") or ""
    s = inp.get("slot", -1)
    if f == "Arch":
        out["arch"] = ""
    elif f == "Val":
        out["has_val"] = False
        out["val"] = 0
    elif f == "Signed":
        out["has_signed"] = False
        out["signed"] = 0
    elif f == "Slot":
        out["slots"].pop(s, None)
        if k:
            out["aux"].pop(k, None)
    elif f == "Aux":
        out["aux"].pop(k, None)
    elif f == "Flags":
        out["flags"].pop(k, None)
    return out


def _go_obs_literal(obs: dict) -> str:
    parts = []
    if obs.get("arch"):
        parts.append(f"Arch: {_go_str(obs['arch'])}")
    if obs.get("build_config"):
        parts.append(f"BuildConfig: {_go_str(obs['build_config'])}")
    if obs.get("has_val"):
        parts.append("HasVal: true")
        parts.append(f"Val: 0x{int(obs.get('val', 0)):x}")
    if obs.get("has_signed"):
        parts.append("HasSigned: true")
        parts.append(f"Signed: {int(obs.get('signed', 0))}")
    slots = obs.get("slots") or {}
    if slots:
        kvs = ", ".join(f"{int(s)}: 0x{int(v):x}" for s, v in sorted(slots.items()))
        parts.append(f"Slots: map[int]uint64{{{kvs}}}")
    aux = obs.get("aux") or {}
    if aux:
        kvs = ", ".join(f"{_go_str(k)}: 0x{int(v):x}" for k, v in sorted(aux.items()))
        parts.append(f"Aux: map[string]uint64{{{kvs}}}")
    flags = obs.get("flags") or {}
    if flags:
        kvs = ", ".join(f"{_go_str(k)}: {'true' if v else 'false'}" for k, v in sorted(flags.items()))
        parts.append(f"Flags: map[string]bool{{{kvs}}}")
    return "ResourceObs{" + ", ".join(parts) + "}"


def _eval_spec_py(spec: dict, obs: dict) -> tuple[str, list[str], list[str]]:
    """Deterministic Python mirror of Go EvalRowXXXXX (returns verdict, missing, failed_checks)."""
    app = spec["applicability"]
    archs = app["archs"]
    ptr_bits = app["pointer_bits"]
    if archs or ptr_bits > 0:
        if not obs.get("arch"):
            return ("missing_input", ["Arch"], [])
        fam, bits = _canonical_arch_py(obs["arch"])
        if ptr_bits == 32:
            if bits == 64:
                return ("not_applicable", [], [])
            if archs and fam not in archs:
                return ("not_applicable", [], [])
            if bits == 0:
                return ("missing_input", ["Arch(pointer_bits_ambiguous)"], [])
        if archs:
            matched = (fam in archs) or (
                ptr_bits == 0 and "x86" in archs and fam in ("x86", "x86_64", "i386")
            )
            if not matched:
                return ("not_applicable", [], [])

    env: dict = {
        "__builtins__": {},
        "FitsUnsignedBits": lambda v, b: v <= ((1 << b) - 1) if b < 64 else True,
        "FitsSignedBits": lambda v, b: (-(1 << (b - 1)) <= v <= (1 << (b - 1)) - 1) if b < 64 else True,
        "IsAligned": lambda a, m: (a & m) == 0,
        "IsValidKernelPtr": lambda p: p != 0 and p < 0xFFFFFFFFFFFFF001,
    }
    missing: list[str] = []
    for b in spec["_bindings"]:
        f = b["field"]
        k = b.get("key") or ""
        s = b.get("slot", -1)
        lbl = _input_key_label(b)
        if f == "Val":
            if not obs.get("has_val"):
                missing.append(lbl)
            else:
                env[b["var"]] = int(obs.get("val", 0))
        elif f == "Signed":
            if not obs.get("has_signed"):
                missing.append(lbl)
            else:
                env[b["var"]] = int(obs.get("signed", 0))
        elif f == "Slot":
            slots = obs.get("slots") or {}
            aux = obs.get("aux") or {}
            if s in slots:
                env[b["var"]] = int(slots[s])
            elif k and k in aux:
                env[b["var"]] = int(aux[k])
            else:
                missing.append(lbl)
        elif f == "Aux":
            aux = obs.get("aux") or {}
            if k not in aux:
                missing.append(lbl)
            else:
                env[b["var"]] = int(aux[k])
        elif f == "Flags":
            flags = obs.get("flags") or {}
            if k not in flags:
                missing.append(lbl)
            else:
                env[b["var"]] = bool(flags[k])
    if missing:
        return ("missing_input", missing, [])

    failed: list[str] = []
    for chk in spec["_checks"]:
        py_expr = chk["expr"].replace("&&", " and ").replace("||", " or ")
        py_expr = re.sub(r"!(?!=)", " not ", py_expr)
        ok = bool(eval(py_expr, env, {}))  # noqa: S307
        if not ok:
            failed.append(chk["id"])
    if failed:
        return ("violated", [], failed)
    return ("satisfied", [], [])


def build_checker_spec(row: dict, rev: str = "unknown") -> dict:
    """Build complete v2 Go checker spec, Go source, and exhaustive verification test vectors."""
    no = int(row["no"])
    eng = row.get("engine") or ""
    eval_name = f"EvalRow{no:05d}"
    check_name = f"CheckRow{no:05d}"

    app = _build_applicability(row, rev)
    prim = _build_primary_check(row, app)
    hard_exec, hard_undet, soft_recv = _extract_recv_checks(row, prim)

    # Deduplicate bindings by canonical input label while preserving deterministic order
    # Also ensure Go variable names match when multiple checks reference the same binding
    all_checks = [prim] + hard_exec
    bindings: list[dict] = []
    var_by_label: dict[str, str] = {}
    for chk in all_checks:
        new_expr = chk["expr"]
        for b in chk["bindings"]:
            lbl = _input_key_label(b)
            if lbl not in var_by_label:
                var_by_label[lbl] = b["var"]
                bindings.append(dict(b))
            else:
                existing_var = var_by_label[lbl]
                if b["var"] != existing_var:
                    new_expr = re.sub(rf"\b{re.escape(b['var'])}\b", existing_var, new_expr)
        chk["expr"] = new_expr

    # Build RequiredInputs metadata (including Arch when arch/width-scoped)
    required_inputs: list[dict] = []
    if app["archs"] or app["pointer_bits"] > 0:
        required_inputs.append(
            {
                "field": "Arch",
                "key": "",
                "slot": -1,
                "param": "arch",
                "moment": "build_config",
                "type": "string",
                "required": True,
                "desc": f"目标架构名称（适用范围：{app['build_note']}）",
            }
        )
    for b in bindings:
        required_inputs.append(
            {
                "field": b["field"],
                "key": b.get("key") or "",
                "slot": int(b.get("slot", -1)),
                "param": b.get("param") or "",
                "moment": b.get("moment") or "at_use",
                "type": b["type"],
                "required": True,
                "desc": b["desc"],
            }
        )

    modes = {prim["mode"]} | {c["mode"] for c in hard_exec}
    if modes == {"pure_value"}:
        mode = "pure_value"
    elif "pure_value" in modes and "needs_probe_flag" in modes:
        mode = "hybrid"
    else:
        mode = "needs_probe_flag"

    # Render EvalRowXXXXX + CheckRowXXXXX
    lines = [
        f"// {eval_name} evaluates row #{no} [{eng}] {row.get('file')}:{row.get('line')} {row.get('func')}",
        f"// Resource: {_go_comment_line(row.get('resource') or '')}",
        f"// Property: {_go_comment_line(row.get('prop') or '')}",
        f"func {eval_name}(obs ResourceObs) CheckResult {{",
        f"\tspec := Registry[{no}]",
        "\tres := newCheckResult(spec)",
        "\tif v, reason := CheckApplicable(spec.Applicability, obs); v != \"\" {",
        "\t\treturn finishInapplicable(res, v, reason)",
        "\t}",
        "\tvar missing []string",
    ]
    for b in bindings:
        f = b["field"]
        v = b["var"]
        okv = f"ok{v[:1].upper()}{v[1:]}"
        lbl = _input_key_label(b)
        if f == "Val":
            lines.append(f"\t{v}, {okv} := ReadVal(obs)")
        elif f == "Signed":
            lines.append(f"\t{v}, {okv} := ReadSigned(obs)")
        elif f == "Slot":
            lines.append(f"\t{v}, {okv} := ReadSlot(obs, {int(b['slot'])}, {_go_str(b.get('key') or '')})")
        elif f == "Aux":
            lines.append(f"\t{v}, {okv} := ReadAux(obs, {_go_str(b['key'])})")
        elif f == "Flags":
            lines.append(f"\t{v}, {okv} := ReadFlag(obs, {_go_str(b['key'])})")
        lines.append(f"\tif !{okv} {{")
        lines.append(f"\t\tmissing = append(missing, {_go_str(lbl)})")
        lines.append("\t}")
    lines += [
        "\tif len(missing) > 0 {",
        "\t\treturn finishMissing(res, missing)",
        "\t}",
    ]
    for sc in soft_recv:
        lines.append(f"\t// [Soft advisory / 告警期望，不改变 Verdict]: {_go_comment_line(sc['comment'])}")
    for uc in hard_undet:
        lines.append(f"\t// [Undetermined / 未定前提]: {_go_comment_line(uc['undetermined_reason'])}")
    for chk in all_checks:
        lines.append(f"\t// {_go_comment_line(chk['comment'])}")
        lines.append(f"\tif !({chk['expr']}) {{")
        lines.append(f"\t\tres.FailedChecks = append(res.FailedChecks, {_go_str(chk['id'])})")
        lines.append("\t}")
    lines += [
        "\treturn finishEval(res)",
        "}",
        "",
        f"// {check_name} returns true iff {eval_name}(obs).Verdict == VerdictSatisfied.",
        f"func {check_name}(obs ResourceObs) bool {{",
        f"\treturn {eval_name}(obs).OK",
        "}",
    ]
    go_code = "\n".join(lines)

    # Build positive obs, primary failure obs, and independent per-hard-premise failure obs
    pass_obs = _merge_obs(prim["pass_obs"], {})
    for hc in hard_exec:
        pass_obs = _merge_obs(pass_obs, hc["pass_patch"])

    fail_obs = _merge_obs(pass_obs, {})
    for k in ("has_val", "val", "has_signed", "signed", "slots", "aux", "flags"):
        if k in prim["fail_obs"]:
            if isinstance(prim["fail_obs"][k], dict):
                fail_obs[k].update(prim["fail_obs"][k])
            else:
                fail_obs[k] = prim["fail_obs"][k]

    hard_fail_cases = []
    for hc in hard_exec:
        hf_obs = _merge_obs(pass_obs, hc["fail_patch"])
        hard_fail_cases.append(
            {
                "check_id": hc["id"],
                "obs": hf_obs,
                "obs_go": _go_obs_literal(hf_obs),
            }
        )

    missing_cases = []
    for inp in required_inputs:
        m_obs = _delete_input_from_obs(pass_obs, inp)
        missing_cases.append(
            {
                "missing_key": _input_key_label(inp),
                "obs": m_obs,
                "obs_go": _go_obs_literal(m_obs),
            }
        )

    inapp_obs = None
    if app["inapplicable_arch"]:
        inapp_obs = _merge_obs(pass_obs, {"arch": app["inapplicable_arch"]})

    spec = {
        "row_no": no,
        "rev": rev,
        "row_key": app["row_key"],
        "eval_name": eval_name,
        "func_name": check_name,
        "engine": eng,
        "check": row.get("check") or "",
        "file": row.get("file") or "",
        "line": int(row.get("line") or 0),
        "func": row.get("func") or "",
        "sig": row.get("sig") or "",
        "mode": mode,
        "primary_kind": prim["kind"],
        "primary_id": prim["id"],
        "applicability": app,
        "hard_recv_count": len(hard_exec),
        "undetermined_count": len(hard_undet),
        "soft_recv_count": len(soft_recv),
        "required_inputs": required_inputs,
        "go_code": go_code,
        "test_pass_obs": pass_obs,
        "test_fail_obs": fail_obs,
        "test_pass_go": _go_obs_literal(pass_obs),
        "test_fail_go": _go_obs_literal(fail_obs),
        "test_hard_fail_cases": hard_fail_cases,
        "test_missing_cases": missing_cases,
        "test_inapp_obs": inapp_obs,
        "test_inapp_go": _go_obs_literal(inapp_obs) if inapp_obs else "",
        "undetermined_checks": [
            {"id": u["id"], "required_cond": u["required_cond"], "reason": u["undetermined_reason"], "anchor": u["anchor"]}
            for u in hard_undet
        ],
        "soft_advisories": [
            {"required_cond": s["required_cond"], "anchor": s["anchor"], "comment": s["comment"]}
            for s in soft_recv
        ],
        "_bindings": bindings,
        "_checks": all_checks,
    }

    # Strict Python mirror verification before emitting Go
    v_pass, m_pass, f_pass = _eval_spec_py(spec, pass_obs)
    if v_pass != "satisfied":
        raise RuntimeError(f"Row {no} pass_obs failed mirror check: {v_pass}, missing={m_pass}, failed={f_pass}")
    v_fail, _, f_fail = _eval_spec_py(spec, fail_obs)
    if v_fail != "violated" or prim["id"] not in f_fail:
        raise RuntimeError(f"Row {no} fail_obs failed mirror check: {v_fail}, failed={f_fail}")
    v_empty, m_empty, _ = _eval_spec_py(spec, {})
    if v_empty != "missing_input" or not m_empty:
        raise RuntimeError(f"Row {no} empty obs did not return missing_input: {v_empty}")
    for mc in missing_cases:
        vm, mm, _ = _eval_spec_py(spec, mc["obs"])
        if vm != "missing_input" or mc["missing_key"] not in mm:
            raise RuntimeError(
                f"Row {no} delete-input {mc['missing_key']} failed mirror check: {vm}, missing={mm}"
            )
    if inapp_obs is not None:
        vi, _, _ = _eval_spec_py(spec, inapp_obs)
        if vi != "not_applicable":
            raise RuntimeError(f"Row {no} inapplicable arch failed mirror check: {vi}")
    for hfc in hard_fail_cases:
        vh, _, fh = _eval_spec_py(spec, hfc["obs"])
        if vh != "violated" or hfc["check_id"] not in fh or prim["id"] in fh:
            raise RuntimeError(
                f"Row {no} hard-premise fail {hfc['check_id']} failed mirror check: {vh}, failed={fh}"
            )

    return spec


def _render_go_mod(module_path: str) -> str:
    return f"module {module_path}\n\ngo 1.22\n"


def _render_types_go(package_name: str) -> str:
    return f"""// Code generated by static_analyzer.go_checker (v2 contract). DO NOT EDIT.

package {package_name}

import "strings"

// Verdict distinguishes satisfied, violated, missing-input, and not-applicable outcomes.
type Verdict string

const (
\tVerdictSatisfied     Verdict = "satisfied"
\tVerdictViolated      Verdict = "violated"
\tVerdictMissingInput  Verdict = "missing_input"
\tVerdictNotApplicable Verdict = "not_applicable"
)

// InputField documents one runtime observation value required by a checker.
type InputField struct {{
\tField     string // "Arch", "Val", "Signed", "Slot", "Aux", or "Flags"
\tKey       string // map key when Field is "Aux"/"Flags", or named fallback key when Field is "Slot"
\tSlot      int    // 0-based call argument slot, or -1 if not bound to a call argument
\tParamName string // formal parameter or symbol name
\tMoment    string // observation moment: "before_call", "after_call", "during_call", "at_write", "at_use", "build_config"
\tType      string // "string", "uint64", "int64", or "bool"
\tRequired  bool   // true when absence yields VerdictMissingInput
\tDesc      string // human-readable instrumentation note
}}

// Applicability describes which kernel revision, architecture, and pointer width a checker applies to.
type Applicability struct {{
\tRev         string   // kernel commit rev12
\tRowKey      string   // stable row key: rev|engine|file:line|func|sig
\tArchs       []string // empty = all architectures; non-empty = canonical arch families
\tPointerBits int      // 0 = any pointer width; 32 = 32-bit target only (WS/WT)
\tBuildNote   string   // build/config context from static analysis
}}

// ResourceObs represents one runtime observation snapshot collected at a target kernel site.
// Zero values are ONLY treated as provided when HasVal/HasSigned is true or the map key exists.
type ResourceObs struct {{
\tArch        string            // e.g. "arm", "arm64", "riscv", "x86_64", "i386", "powerpc"
\tBuildConfig string            // optional build/config tag (e.g. "arm_lpae", "i386_defconfig")
\tVal         uint64            // primary unsigned scalar value (valid only when HasVal == true)
\tHasVal      bool              // explicitly distinguishes valid Val==0 from absent Val
\tSigned      int64             // primary signed scalar value (valid only when HasSigned == true)
\tHasSigned   bool              // explicitly distinguishes valid Signed==0 from absent Signed
\tSlots       map[int]uint64    // per-argument-slot unsigned values (0-based call argument index)
\tAux         map[string]uint64 // named numeric observations and build constants (key existence = provided)
\tFlags       map[string]bool   // named boolean probes (key existence = provided; absent != false)
}}

// CheckResult is the structured output of EvalRowXXXXX / EvalByRow / EvalByKey.
type CheckResult struct {{
\tRowNo          int
\tRowKey         string
\tVerdict        Verdict
\tOK             bool     // true strictly iff Verdict == VerdictSatisfied
\tMissingInputs  []string // populated when Verdict == VerdictMissingInput
\tFailedChecks   []string // populated when Verdict == VerdictViolated
\tSoftAdvisories []string // non-blocking advisory notes (never flip Verdict)
\tReason         string
}}

// EvalFunc evaluates a runtime snapshot and returns a structured 4-state CheckResult.
type EvalFunc func(obs ResourceObs) CheckResult

// CheckerFunc returns true strictly iff the snapshot is applicable, complete, and satisfies all hard checks.
type CheckerFunc func(obs ResourceObs) bool

// CheckerSpec binds one static-analyzer candidate row to its Go oracle and metadata.
type CheckerSpec struct {{
\tRowNo              int
\tRev                string
\tRowKey             string
\tEngine             string
\tCheckCategory      string
\tFile               string
\tLine               int
\tFunc               string
\tMode               string // "pure_value", "hybrid", or "needs_probe_flag"
\tApplicability      Applicability
\tRequiredInputs     []InputField
\tUndeterminedChecks []string
\tSoftAdvisories     []string
\tEval               EvalFunc
\tCheck              CheckerFunc
}}

// CanonicalArch normalizes an architecture/mode name to (canonicalFamily, pointerBits).
// pointerBits is 32, 64, or 0 when width is unspecified (e.g. bare "x86" or "riscv").
func CanonicalArch(arch string) (string, int) {{
\tswitch strings.ToLower(strings.TrimSpace(arch)) {{
\tcase "i386", "i386am", "x86_32":
\t\treturn "i386", 32
\tcase "x86_64", "amd64":
\t\treturn "x86_64", 64
\tcase "x86":
\t\treturn "x86", 0
\tcase "arm", "arm32", "arm_lpae":
\t\treturn "arm", 32
\tcase "arm64", "aarch64":
\t\treturn "arm64", 64
\tcase "mips32":
\t\treturn "mips", 32
\tcase "mips64":
\t\treturn "mips", 64
\tcase "mips":
\t\treturn "mips", 0
\tcase "ppc32":
\t\treturn "powerpc", 32
\tcase "ppc64", "ppc64le", "powerpc64":
\t\treturn "powerpc", 64
\tcase "powerpc", "ppc":
\t\treturn "powerpc", 0
\tcase "rv32", "riscv32":
\t\treturn "riscv", 32
\tcase "riscv64":
\t\treturn "riscv", 64
\tcase "riscv":
\t\treturn "riscv", 0
\tcase "loongarch", "loongarch64":
\t\treturn "loongarch", 64
\tcase "loongarch32":
\t\treturn "loongarch", 32
\tcase "hexagon":
\t\treturn "hexagon", 32
\tcase "sh":
\t\treturn "sh", 32
\tcase "sparc64":
\t\treturn "sparc", 64
\tcase "sparc":
\t\treturn "sparc", 32
\tdefault:
\t\treturn strings.ToLower(strings.TrimSpace(arch)), 0
\t}}
}}

// CheckApplicable verifies whether obs falls within app's architecture and pointer-width scope.
// Returns ("", "") when applicable, or (VerdictMissingInput|VerdictNotApplicable, reason).
func CheckApplicable(app Applicability, obs ResourceObs) (Verdict, string) {{
\tif len(app.Archs) == 0 && app.PointerBits == 0 {{
\t\treturn "", ""
\t}}
\tif strings.TrimSpace(obs.Arch) == "" {{
\t\treturn VerdictMissingInput, "Arch"
\t}}
\tfam, bits := CanonicalArch(obs.Arch)
\tif app.PointerBits == 32 {{
\t\tif bits == 64 {{
\t\t\treturn VerdictNotApplicable, "64-bit arch outside 32-bit scope"
\t\t}}
\t\tif len(app.Archs) > 0 && !archInList(fam, app.Archs, app.PointerBits) {{
\t\t\treturn VerdictNotApplicable, "arch outside checker target list"
\t\t}}
\t\tif bits == 0 {{
\t\t\treturn VerdictMissingInput, "Arch(pointer_bits_ambiguous)"
\t\t}}
\t}}
\tif len(app.Archs) > 0 && !archInList(fam, app.Archs, app.PointerBits) {{
\t\treturn VerdictNotApplicable, "arch outside checker target list"
\t}}
\treturn "", ""
}}

func archInList(fam string, allowed []string, ptrBits int) bool {{
\tfor _, a := range allowed {{
\t\tif fam == a {{
\t\t\treturn true
\t\t}}
\t\tif ptrBits == 0 && a == "x86" && (fam == "x86" || fam == "x86_64" || fam == "i386") {{
\t\t\treturn true
\t\t}}
\t}}
\treturn false
}}

func newCheckResult(spec CheckerSpec) CheckResult {{
\tvar soft []string
\tif len(spec.SoftAdvisories) > 0 {{
\t\tsoft = append([]string(nil), spec.SoftAdvisories...)
\t}}
\treturn CheckResult{{
\t\tRowNo:          spec.RowNo,
\t\tRowKey:         spec.RowKey,
\t\tSoftAdvisories: soft,
\t}}
}}

func finishInapplicable(res CheckResult, v Verdict, reason string) CheckResult {{
\tres.Verdict = v
\tres.OK = false
\tres.Reason = reason
\tif v == VerdictMissingInput {{
\t\tres.MissingInputs = []string{{reason}}
\t}}
\treturn res
}}

func finishMissing(res CheckResult, missing []string) CheckResult {{
\tres.Verdict = VerdictMissingInput
\tres.OK = false
\tres.MissingInputs = missing
\tres.Reason = "missing required inputs: " + strings.Join(missing, ", ")
\treturn res
}}

func finishEval(res CheckResult) CheckResult {{
\tif len(res.FailedChecks) > 0 {{
\t\tres.Verdict = VerdictViolated
\t\tres.OK = false
\t\tres.Reason = "failed checks: " + strings.Join(res.FailedChecks, ", ")
\t\treturn res
\t}}
\tres.Verdict = VerdictSatisfied
\tres.OK = true
\tres.Reason = "all required hard checks satisfied"
\treturn res
}}

// ReadVal returns (obs.Val, obs.HasVal). Explicit Val==0 with HasVal==true returns (0, true).
func ReadVal(obs ResourceObs) (uint64, bool) {{
\treturn obs.Val, obs.HasVal
}}

// ReadSigned returns (obs.Signed, obs.HasSigned). Explicit Signed==0 with HasSigned==true returns (0, true).
func ReadSigned(obs ResourceObs) (int64, bool) {{
\treturn obs.Signed, obs.HasSigned
}}

// ReadAux returns (obs.Aux[key], ok). Absence returns (0, false); explicit 0 returns (0, true).
func ReadAux(obs ResourceObs, key string) (uint64, bool) {{
\tif obs.Aux == nil {{
\t\treturn 0, false
\t}}
\tv, ok := obs.Aux[key]
\treturn v, ok
}}

// ReadFlag returns (obs.Flags[key], ok). Absence returns (false, false); explicit false returns (false, true).
func ReadFlag(obs ResourceObs, key string) (bool, bool) {{
\tif obs.Flags == nil {{
\t\treturn false, false
\t}}
\tv, ok := obs.Flags[key]
\treturn v, ok
}}

// ReadSlot reads a call-argument operand from obs.Slots[slot] first, falling back to obs.Aux[auxKey].
// Explicit 0 in either map returns (0, true); absence in both returns (0, false).
func ReadSlot(obs ResourceObs, slot int, auxKey string) (uint64, bool) {{
\tif obs.Slots != nil {{
\t\tif v, ok := obs.Slots[slot]; ok {{
\t\t\treturn v, true
\t\t}}
\t}}
\tif auxKey != "" && obs.Aux != nil {{
\t\tif v, ok := obs.Aux[auxKey]; ok {{
\t\t\treturn v, true
\t\t}}
\t}}
\treturn 0, false
}}

// FitsUnsignedBits reports whether val fits in an unsigned integer of width bits without truncation.
func FitsUnsignedBits(val uint64, bits uint) bool {{
\tif bits >= 64 {{
\t\treturn true
\t}}
\tmask := (uint64(1) << bits) - 1
\treturn val <= mask
}}

// FitsSignedBits reports whether val fits in a two's-complement signed integer of width bits.
func FitsSignedBits(val int64, bits uint) bool {{
\tif bits >= 64 {{
\t\treturn true
\t}}
\tminVal := -(int64(1) << (bits - 1))
\tmaxVal := (int64(1) << (bits - 1)) - 1
\treturn val >= minVal && val <= maxVal
}}

// IsAligned reports whether addr has all bits in mask cleared.
func IsAligned(addr, mask uint64) bool {{
\treturn (addr & mask) == 0
}}

// IsValidKernelPtr reports whether ptr is non-NULL and outside Linux's IS_ERR_VALUE range [-4095, -1].
func IsValidKernelPtr(ptr uint64) bool {{
\treturn ptr != 0 && ptr < 0xfffffffffffff001
}}

// EvalByRow dispatches obs to the registered checker for rowNo and returns (result, found).
func EvalByRow(rowNo int, obs ResourceObs) (CheckResult, bool) {{
\tspec, ok := Registry[rowNo]
\tif !ok || spec.Eval == nil {{
\t\treturn CheckResult{{RowNo: rowNo, Verdict: VerdictNotApplicable, Reason: "row not registered"}}, false
\t}}
\treturn spec.Eval(obs), true
}}

// EvalByKey dispatches obs using the stable cross-artifact RowKey and returns (result, found).
func EvalByKey(rowKey string, obs ResourceObs) (CheckResult, bool) {{
\trowNo, ok := RegistryByKey[rowKey]
\tif !ok {{
\t\treturn CheckResult{{RowKey: rowKey, Verdict: VerdictNotApplicable, Reason: "row key not registered"}}, false
\t}}
\treturn EvalByRow(rowNo, obs)
}}

// CheckByRow dispatches obs for rowNo and returns (satisfied, found).
// Returns satisfied=true strictly iff EvalByRow returns VerdictSatisfied.
func CheckByRow(rowNo int, obs ResourceObs) (bool, bool) {{
\tres, found := EvalByRow(rowNo, obs)
\tif !found {{
\t\treturn false, false
\t}}
\treturn res.OK, true
}}
"""


def _render_checkers_gen_go(package_name: str, rev: str, specs: list[dict]) -> str:
    parts = [
        f"// Code generated by static_analyzer.go_checker (v2 contract) for rev {rev}. DO NOT EDIT.",
        "",
        f"package {package_name}",
        "",
    ]
    for sp in specs:
        parts.append(sp["go_code"])
        parts.append("")

    parts.append("// Registry maps each candidate row number to its CheckerSpec.")
    parts.append("var Registry map[int]CheckerSpec")
    parts.append("")
    parts.append("// RegistryByKey maps each stable RowKey to its candidate row number.")
    parts.append("var RegistryByKey map[string]int")
    parts.append("")
    parts.append("func init() {")
    parts.append("\tRegistry = map[int]CheckerSpec{")
    for sp in specs:
        app = sp["applicability"]
        archs_lit = "[]string{" + ", ".join(_go_str(a) for a in app["archs"]) + "}" if app["archs"] else "nil"
        inps = []
        for inp in sp["required_inputs"]:
            inps.append(
                f"{{Field: {_go_str(inp['field'])}, Key: {_go_str(inp['key'])}, "
                f"Slot: {int(inp['slot'])}, ParamName: {_go_str(inp['param'])}, "
                f"Moment: {_go_str(inp['moment'])}, Type: {_go_str(inp['type'])}, "
                f"Required: {'true' if inp['required'] else 'false'}, Desc: {_go_str(inp['desc'])}}}"
            )
        inp_lit = "[]InputField{" + ", ".join(inps) + "}"
        undet_lit = (
            "[]string{" + ", ".join(_go_str(u["reason"]) for u in sp["undetermined_checks"]) + "}"
            if sp["undetermined_checks"]
            else "nil"
        )
        soft_lit = (
            "[]string{" + ", ".join(_go_str(s["required_cond"]) for s in sp["soft_advisories"]) + "}"
            if sp["soft_advisories"]
            else "nil"
        )
        parts.append(
            f"\t\t{sp['row_no']}: {{"
            f"RowNo: {sp['row_no']}, Rev: {_go_str(sp['rev'])}, RowKey: {_go_str(sp['row_key'])}, "
            f"Engine: {_go_str(sp['engine'])}, CheckCategory: {_go_str(sp['check'])}, "
            f"File: {_go_str(sp['file'])}, Line: {sp['line']}, Func: {_go_str(sp['func'])}, "
            f"Mode: {_go_str(sp['mode'])}, "
            f"Applicability: Applicability{{Rev: {_go_str(app['rev'])}, RowKey: {_go_str(app['row_key'])}, "
            f"Archs: {archs_lit}, PointerBits: {int(app['pointer_bits'])}, BuildNote: {_go_str(app['build_note'])}}}, "
            f"RequiredInputs: {inp_lit}, UndeterminedChecks: {undet_lit}, SoftAdvisories: {soft_lit}, "
            f"Eval: {sp['eval_name']}, Check: {sp['func_name']}}},"
        )
    parts.append("\t}")
    parts.append("\tRegistryByKey = map[string]int{")
    for sp in specs:
        parts.append(f"\t\t{_go_str(sp['row_key'])}: {sp['row_no']},")
    parts.append("\t}")
    parts.append("}")
    parts.append("")
    return "\n".join(parts)


def _render_checkers_test_go(package_name: str, rev: str, specs: list[dict]) -> str:
    parts = [
        f"// Code generated by static_analyzer.go_checker (v2 contract) for rev {rev}. DO NOT EDIT.",
        "",
        f"package {package_name}",
        "",
        'import "testing"',
        "",
        "func containsStr(ss []string, want string) bool {",
        "\tfor _, s := range ss {",
        "\t\tif s == want {",
        "\t\t\treturn true",
        "\t\t}",
        "\t}",
        "\treturn false",
        "}",
        "",
        "func TestAllGeneratedCheckers(t *testing.T) {",
        "\ttype missingCase struct {",
        "\t\tkey string",
        "\t\tobs ResourceObs",
        "\t}",
        "\ttype hardFailCase struct {",
        "\t\tcheckID string",
        "\t\tobs     ResourceObs",
        "\t}",
        "\tcases := []struct {",
        "\t\trowNo        int",
        "\t\trowKey       string",
        "\t\tname         string",
        "\t\tprimaryID    string",
        "\t\tpassObs      ResourceObs",
        "\t\tfailObs      ResourceObs",
        "\t\thasInapp     bool",
        "\t\tinappObs     ResourceObs",
        "\t\tmissingCases []missingCase",
        "\t\thardFails    []hardFailCase",
        "\t}{",
    ]
    for sp in specs:
        m_items = ", ".join(
            f"{{key: {_go_str(mc['missing_key'])}, obs: {mc['obs_go']}}}" for mc in sp["test_missing_cases"]
        )
        h_items = ", ".join(
            f"{{checkID: {_go_str(hc['check_id'])}, obs: {hc['obs_go']}}}" for hc in sp["test_hard_fail_cases"]
        )
        has_inapp = "true" if sp["test_inapp_go"] else "false"
        inapp_lit = sp["test_inapp_go"] if sp["test_inapp_go"] else "ResourceObs{}"
        parts.append(
            f"\t\t{{rowNo: {sp['row_no']}, rowKey: {_go_str(sp['row_key'])}, name: {_go_str(sp['eval_name'])}, "
            f"primaryID: {_go_str(sp['primary_id'])}, passObs: {sp['test_pass_go']}, failObs: {sp['test_fail_go']}, "
            f"hasInapp: {has_inapp}, inappObs: {inapp_lit}, "
            f"missingCases: []missingCase{{{m_items}}}, hardFails: []hardFailCase{{{h_items}}}}},"
        )
    parts += [
        "\t}",
        "\tif len(Registry) != len(cases) || len(RegistryByKey) != len(cases) {",
        '\t\tt.Fatalf("registry size (%d/%d) != test cases (%d)", len(Registry), len(RegistryByKey), len(cases))',
        "\t}",
        "\tfor _, tc := range cases {",
        "\t\t// 1. Complete applicable pass case",
        "\t\tres, found := EvalByRow(tc.rowNo, tc.passObs)",
        "\t\tif !found || res.Verdict != VerdictSatisfied || !res.OK {",
        '\t\t\tt.Errorf("%s (row %d) pass: got (%s, ok=%v, found=%v), want (satisfied, true, true)", tc.name, tc.rowNo, res.Verdict, res.OK, found)',
        "\t\t}",
        "\t\tresKey, foundKey := EvalByKey(tc.rowKey, tc.passObs)",
        "\t\tif !foundKey || resKey.Verdict != VerdictSatisfied {",
        '\t\t\tt.Errorf("%s EvalByKey failed: got (%s, found=%v)", tc.name, resKey.Verdict, foundKey)',
        "\t\t}",
        "\t\tokBool, foundBool := CheckByRow(tc.rowNo, tc.passObs)",
        "\t\tif !foundBool || !okBool {",
        '\t\t\tt.Errorf("%s CheckByRow pass: got (%v, %v)", tc.name, okBool, foundBool)',
        "\t\t}",
        "\t\t// 2. Primary failure case",
        "\t\tresFail, _ := EvalByRow(tc.rowNo, tc.failObs)",
        "\t\tif resFail.Verdict != VerdictViolated || resFail.OK || !containsStr(resFail.FailedChecks, tc.primaryID) {",
        '\t\t\tt.Errorf("%s (row %d) primary fail: got (%s, failed=%v), want violated with %s", tc.name, tc.rowNo, resFail.Verdict, resFail.FailedChecks, tc.primaryID)',
        "\t\t}",
        "\t\t// 3. Empty snapshot MUST return VerdictMissingInput (never satisfied/violated)",
        "\t\tresEmpty, _ := EvalByRow(tc.rowNo, ResourceObs{})",
        "\t\tif resEmpty.Verdict != VerdictMissingInput || resEmpty.OK {",
        '\t\t\tt.Errorf("%s (row %d) empty obs: got (%s, ok=%v), want missing_input", tc.name, tc.rowNo, resEmpty.Verdict, resEmpty.OK)',
        "\t\t}",
        "\t\t// 4. Deleting every single required input one-by-one MUST return VerdictMissingInput",
        "\t\tfor _, mc := range tc.missingCases {",
        "\t\t\trm, _ := EvalByRow(tc.rowNo, mc.obs)",
        "\t\t\tif rm.Verdict != VerdictMissingInput || rm.OK || !containsStr(rm.MissingInputs, mc.key) {",
        '\t\t\t\tt.Errorf("%s (row %d) delete %s: got (%s, missing=%v), want missing_input containing %s", tc.name, tc.rowNo, mc.key, rm.Verdict, rm.MissingInputs, mc.key)',
        "\t\t\t}",
        "\t\t}",
        "\t\t// 5. Inapplicable arch test",
        "\t\tif tc.hasInapp {",
        "\t\t\tri, _ := EvalByRow(tc.rowNo, tc.inappObs)",
        "\t\t\tif ri.Verdict != VerdictNotApplicable || ri.OK {",
        '\t\t\t\tt.Errorf("%s (row %d) inapplicable arch: got (%s, ok=%v), want not_applicable", tc.name, tc.rowNo, ri.Verdict, ri.OK)',
        "\t\t\t}",
        "\t\t}",
        "\t\t// 6. Independent failure test for every executable attached hard premise",
        "\t\tfor _, hf := range tc.hardFails {",
        "\t\t\trh, _ := EvalByRow(tc.rowNo, hf.obs)",
        "\t\t\tif rh.Verdict != VerdictViolated || rh.OK || !containsStr(rh.FailedChecks, hf.checkID) || containsStr(rh.FailedChecks, tc.primaryID) {",
        '\t\t\t\tt.Errorf("%s (row %d) hard premise %s: got (%s, failed=%v), want violated with ONLY %s (not %s)", tc.name, tc.rowNo, hf.checkID, rh.Verdict, rh.FailedChecks, hf.checkID, tc.primaryID)',
        "\t\t\t}",
        "\t\t}",
        "\t}",
        "}",
        "",
    ]
    return "\n".join(parts)


def _render_readme_md(rev: str, summary: dict) -> str:
    return f"""# 自动生成的 Go 动态检查器包（`resourcecheck` v2 契约，版本 `{rev}`）

本目录由 `static_analyzer/go_checker.py` 确定性生成，将静态分析器主表中的每一条待观察资源映射为独立、严格的 Go 检查函数与单测。

## 核心契约（v2）

1. **四态正式入口**：优先调用 `EvalByRow(rowNo, obs)` / `EvalByKey(rowKey, obs)` / `EvalRowXXXXX(obs)`，严格区分：
   - `VerdictSatisfied`（`"satisfied"`）：适用、必需输入齐备、所有硬检查通过；
   - `VerdictViolated`（`"violated"`）：适用、必需输入齐备、至少一项硬检查失败（见 `FailedChecks`）；
   - `VerdictMissingInput`（`"missing_input"`）：缺少必需输入或构建配置常量（见 `MissingInputs`）；
   - `VerdictNotApplicable`（`"not_applicable"`）：目标架构/位宽不在该行适用范围。
2. **显式零值与假值保义**：`HasVal: true` / `HasSigned: true`、`Aux[k] = 0`、`Flags[k] = false` 均按显式观测求值；缺键绝不静默返回 `true` 或回退默认常量。
3. **逐槽绑定**：不同实参槽通过 `Slots[slot]`（或具名 `Aux`）独立绑定，绝不与主操作数 `obs.Val` 串槽。
4. **布尔快捷入口**：`CheckByRow(rowNo, obs)` / `CheckRowXXXXX(obs)` 仅在 `Verdict == VerdictSatisfied` 时返回 `true`。

## 规模汇总

- 总检查函数数：**{summary['total_checkers']}**
- 按执行模式分布：`pure_value`（纯数值直算）= **{summary['by_mode'].get('pure_value', 0)}**，`hybrid`（数值 + 探针标志）= **{summary['by_mode'].get('hybrid', 0)}**，`needs_probe_flag`（探针布尔标志）= **{summary['by_mode'].get('needs_probe_flag', 0)}**
- 含来源二硬前提的行数：**{summary['rows_with_hard_recv']}**（独立硬前提单测数：**{summary['total_hard_fail_tests']}**），含软告警提示的行数：**{summary['rows_with_soft_recv']}**，未定前提数：**{summary['total_undetermined']}**
- 自动生成校验用例：正例 {summary['total_checkers']} + 主性质反例 {summary['total_checkers']} + 空快照 {summary['total_checkers']} + 逐键删除 {summary['total_missing_tests']} + 不适用架构 {summary['total_inapp_tests']} + 独立硬前提失败 {summary['total_hard_fail_tests']}

## 验证命令

```bash
gofmt -l .
go vet ./...
go test -v ./...
```
"""


def _verify_go_syntax_offline(go_sources: dict[str, str]) -> dict:
    """Offline structural check for Go files (balanced delimiters + expected declarations)."""
    issues = []
    for fname, src in go_sources.items():
        stack = []
        in_str = False
        in_line_comment = False
        esc = False
        pairs = {"(": ")", "{": "}", "[": "]"}
        closes = set(pairs.values())
        for ln_no, line in enumerate(src.splitlines(), 1):
            in_line_comment = False
            i = 0
            while i < len(line):
                ch = line[i]
                if in_line_comment:
                    break
                if in_str:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        in_str = False
                else:
                    if ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
                        in_line_comment = True
                        break
                    if ch == '"':
                        in_str = True
                    elif ch in pairs:
                        stack.append((pairs[ch], fname, ln_no))
                    elif ch in closes:
                        if not stack or stack[-1][0] != ch:
                            issues.append(f"{fname}:{ln_no}: unmatched closing '{ch}'")
                        else:
                            stack.pop()
                i += 1
            if in_str:
                issues.append(f"{fname}:{ln_no}: unterminated string literal")
                in_str = False
        if stack:
            issues.append(f"{fname}: unclosed delimiters: {stack[:3]}")
    return {"ok": len(issues) == 0, "issues": issues}


def generate_go_checkers(
    table_path: Path,
    out_dir: Path,
    *,
    rev: str = "unknown",
    package_name: str = "resourcecheck",
    module_path: str = "linux_bug_analyze/resourcecheck",
    table_obj: dict | None = None,
    noise_filter_mode: str = "off",
    ec_domain_mode: str = "off",
    ec_index: dict | None = None,
) -> dict:
    """Generate a complete v2 Go checker package from a static-analyzer table.json."""
    if table_obj is None:
        table_obj = TU.jload(table_path)
    rows = table_obj.get("rows") if isinstance(table_obj, dict) else table_obj
    if not isinstance(rows, list):
        raise ValueError(f"Invalid table format in {table_path}")

    suppressed_entries = []
    nf_stats = None
    ed_stats = None
    if noise_filter_mode != "off":
        rows, nf_supp, nf_stats = NF.filter_rows(rows, mode=noise_filter_mode, ec_index=ec_index)
        suppressed_entries.extend(nf_supp)
    if ec_domain_mode != "off":
        annotated, ed_supp, ed_stats = ED.annotate_ec_rows(rows, ec_index=ec_index, mode=ec_domain_mode)
        ed_supp_nos = {x["no"] for x in ed_supp}
        rows = [r for r in annotated if r.get("no") not in ed_supp_nos]
        suppressed_entries.extend(ed_supp)

    specs = [build_checker_spec(r, rev=rev) for r in rows]

    by_mode = Counter(sp["mode"] for sp in specs)
    by_engine = Counter(sp["engine"] for sp in specs)
    summary = {
        "contract_version": "v2",
        "rev": rev,
        "table_path": str(table_path),
        "out_dir": str(out_dir),
        "package_name": package_name,
        "module_path": module_path,
        "total_checkers": len(specs),
        "by_mode": dict(sorted(by_mode.items())),
        "by_engine": dict(sorted(by_engine.items())),
        "rows_with_hard_recv": sum(1 for sp in specs if sp["hard_recv_count"] > 0),
        "rows_with_soft_recv": sum(1 for sp in specs if sp["soft_recv_count"] > 0),
        "total_undetermined": sum(sp["undetermined_count"] for sp in specs),
        "total_missing_tests": sum(len(sp["test_missing_cases"]) for sp in specs),
        "total_inapp_tests": sum(1 for sp in specs if sp["test_inapp_go"]),
        "total_hard_fail_tests": sum(len(sp["test_hard_fail_cases"]) for sp in specs),
        "arch_scoped_rows": sum(1 for sp in specs if sp["applicability"]["archs"] or sp["applicability"]["pointer_bits"] > 0),
        "mirror_verified_rows": len(specs),
    }

    go_mod = _render_go_mod(module_path)
    types_go = _render_types_go(package_name)
    gen_go = _render_checkers_gen_go(package_name, rev, specs)
    test_go = _render_checkers_test_go(package_name, rev, specs)
    readme_md = _render_readme_md(rev, summary)

    syntax_check = _verify_go_syntax_offline(
        {"types.go": types_go, "checkers_gen.go": gen_go, "checkers_gen_test.go": test_go}
    )
    if not syntax_check["ok"]:
        raise RuntimeError(f"Offline Go syntax check failed: {syntax_check['issues'][:5]}")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "go.mod").write_text(go_mod, encoding="utf-8")
    (out_dir / "types.go").write_text(types_go, encoding="utf-8")
    (out_dir / "checkers_gen.go").write_text(gen_go, encoding="utf-8")
    (out_dir / "checkers_gen_test.go").write_text(test_go, encoding="utf-8")
    (out_dir / "README.md").write_text(readme_md, encoding="utf-8")

    gofmt_bin = shutil.which("gofmt")
    gofmt_applied = False
    if gofmt_bin:
        subprocess.run(
            [gofmt_bin, "-w", str(out_dir / "types.go"), str(out_dir / "checkers_gen.go"), str(out_dir / "checkers_gen_test.go")],
            check=True,
        )
        gofmt_applied = True

    manifest = {
        "summary": {
            **summary,
            "offline_syntax_check": syntax_check,
            "gofmt_applied": gofmt_applied,
            **({"noise_filter": nf_stats} if nf_stats is not None else {}),
            **({"ec_domain": ed_stats} if ed_stats is not None else {}),
        },
        "checkers": [
            {
                "row_no": sp["row_no"],
                "rev": sp["rev"],
                "row_key": sp["row_key"],
                "eval_name": sp["eval_name"],
                "func_name": sp["func_name"],
                "engine": sp["engine"],
                "check": sp["check"],
                "file": sp["file"],
                "line": sp["line"],
                "func": sp["func"],
                "sig": sp["sig"],
                "mode": sp["mode"],
                "primary_kind": sp["primary_kind"],
                "primary_id": sp["primary_id"],
                "applicability": {
                    "rev": sp["applicability"]["rev"],
                    "row_key": sp["applicability"]["row_key"],
                    "archs": sp["applicability"]["archs"],
                    "pointer_bits": sp["applicability"]["pointer_bits"],
                    "build_note": sp["applicability"]["build_note"],
                },
                "hard_recv_count": sp["hard_recv_count"],
                "undetermined_count": sp["undetermined_count"],
                "soft_recv_count": sp["soft_recv_count"],
                "required_inputs": sp["required_inputs"],
                "undetermined_checks": sp["undetermined_checks"],
                "soft_advisories": sp["soft_advisories"],
            }
            for sp in specs
        ],
        **({"suppressed_noise": suppressed_entries} if (nf_stats is not None or ed_stats is not None) else {}),
    }
    TU.jdump(manifest, out_dir / "manifest.json", indent=2)
    return manifest["summary"]


def generate_go_package(
    table_obj: dict | Path,
    out_dir: Path,
    *,
    rev: str | None = None,
    package_name: str = "resourcecheck",
    module_path: str = "linux_bug_analyze/resourcecheck",
    noise_filter_mode: str = "off",
    ec_domain_mode: str = "off",
    ec_index: dict | None = None,
) -> dict:
    """Compatibility wrapper used by static_analyzer.pipeline (--emit-go-checkers)."""
    if isinstance(table_obj, (str, Path)):
        tpath = Path(table_obj)
        loaded = TU.jload(tpath)
    else:
        tpath = Path("<in-memory>")
        loaded = table_obj
    resolved_rev = rev or (loaded.get("rev") if isinstance(loaded, dict) else None) or "unknown"
    summary = generate_go_checkers(
        tpath,
        Path(out_dir),
        rev=resolved_rev,
        package_name=package_name,
        module_path=module_path,
        table_obj=loaded,
        noise_filter_mode=noise_filter_mode,
        ec_domain_mode=ec_domain_mode,
        ec_index=ec_index,
    )
    return {"summary": summary, "out_dir": str(out_dir)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Export deterministic Go dynamic resource checkers (v2 contract) from static_analyzer table.json."
    )
    ap.add_argument("--table", required=True, type=Path, help="Input table.json path")
    ap.add_argument("--out", required=True, type=Path, help="Output directory for generated Go package")
    ap.add_argument("--rev", default="unknown", help="Kernel commit rev12 label")
    ap.add_argument("--package", default="resourcecheck", help="Go package name")
    ap.add_argument("--module", default="linux_bug_analyze/resourcecheck", help="Go module path")
    ap.add_argument("--noise-filter", choices=("off", "v1"), default="off", help="Optional deterministic noise filter")
    ap.add_argument("--ec-domain", choices=("off", "v1"), default="off", help="Optional EC valid-domain & MM contract filter")
    ap.add_argument("--ec-archive", type=Path, default=None, help="Optional EC archive JSON or cache dir for ec_domain / N2")
    args = ap.parse_args(argv)

    ec_index = ED.load_ec_archive_index(args.ec_archive, rev=args.rev) if args.ec_archive else None
    summary = generate_go_checkers(
        args.table,
        args.out,
        rev=args.rev,
        package_name=args.package,
        module_path=args.module,
        noise_filter_mode=args.noise_filter,
        ec_domain_mode=args.ec_domain,
        ec_index=ec_index,
    )
    print(
        f"[go_checker v2] rev={summary['rev']} checkers={summary['total_checkers']} "
        f"modes={summary['by_mode']} hard_recv_rows={summary['rows_with_hard_recv']} "
        f"hard_fail_tests={summary['total_hard_fail_tests']} missing_tests={summary['total_missing_tests']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
