"""Deterministic Go resource-state checker generator for dynamic/differential analysis.

Post-pipeline exporter: reads a finished `table.json` and generates a self-contained,
gofmt-compliant Go package (`go.mod`, `types.go`, `checkers_gen.go`, `checkers_gen_test.go`,
`manifest.json`, `README.md`) where every row has a `CheckRowXXXXX(obs ResourceObs) bool`
predicate (`true` = required state satisfied, `false` = mismatch detected).

Zero LLM calls, zero modifications to upstream static analysis stages.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from . import textutil as TU

SIGNED_TYPE_RE = re.compile(r"\b(?:signed|s8|s16|s32|s64|int|short|long|ssize_t|ptrdiff_t|loff_t|off_t)\b")
UNSIGNED_TYPE_RE = re.compile(r"\b(?:unsigned|u8|u16|u32|u64|__u8|__u16|__u32|__u64|size_t|phys_addr_t|resource_size_t|dma_addr_t|sector_t|acpi_physical_address|ulong|uintptr_t)\b")
IDENT_SAFE_RE = re.compile(r"[^A-Za-z0-9_]+")


def _go_str(s: str) -> str:
    """Return a double-quoted Go string literal."""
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


def _parse_dst_width(row: dict) -> tuple[int, bool]:
    """Infer target bit width and signedness for WS/WT rows on 32-bit targets."""
    ev0 = (row.get("evidence") or [{}])[0]
    dst_type = (ev0.get("dst_type") or "").strip()
    sig = row.get("sig") or ""
    if not dst_type and "->" in sig:
        dst_type = sig.rsplit("->", 1)[-1].strip()

    # Check explicit signed vs unsigned hints
    if UNSIGNED_TYPE_RE.search(dst_type):
        is_signed = False
    elif SIGNED_TYPE_RE.search(dst_type):
        is_signed = True
    else:
        # WT special known signed cases (e.g. long tlimit in rcu_do_batch)
        res = (row.get("resource") or "") + " " + sig
        if "tlimit" in res or "ssize_t" in res:
            is_signed = True
        else:
            is_signed = False

    # Width in bits on 32-bit target builds
    if re.search(r"\b(?:u8|s8|__u8|char)\b", dst_type):
        bits = 8
    elif re.search(r"\b(?:u16|s16|__u16|short)\b", dst_type):
        bits = 16
    else:
        bits = 32
    return bits, is_signed


def _extract_recv_checks(row: dict) -> tuple[list[dict], list[dict]]:
    """Extract hard (`已定向`) and soft (`告警期望`) Source-2 receiver checks from a row."""
    hard_checks = []
    soft_checks = []
    seen_keys = set()
    for p in row.get("properties") or []:
        if not any(s.get("kind") == "接收方用法" for s in (p.get("sources") or [])):
            continue
        pol = p.get("polarity_status") or ""
        req = (p.get("required_cond") or "").strip()
        pred = (p.get("predicate") or "").strip()
        arg = (p.get("arg") or "").strip()
        ck_dedup = (pred, arg, req, pol)
        if ck_dedup in seen_keys:
            continue
        seen_keys.add(ck_dedup)

        item = _translate_recv_prop(pred, arg, req)
        item["polarity_status"] = pol
        item["required_cond"] = req
        item["anchor"] = p.get("anchor") or ""
        if pol == "已定向":
            hard_checks.append(item)
        else:
            soft_checks.append(item)
    return hard_checks, soft_checks


def _translate_recv_prop(pred: str, arg: str, req: str) -> dict:
    """Translate a normalized Source-2 receiver property into a Go check fragment."""
    if pred == "非空":
        return {
            "kind": "non_null",
            "mode": "pure_value",
            "expr": "obs.Val != 0",
            "comment": f"接收方前提（非空）：{req or 'val != 0'}",
            "inputs": [{"field": "Val", "key": "", "type": "uint64", "desc": "被检查指针值（非 NULL）"}],
            "pass_patch": {"val": 4096},
            "fail_patch": {"val": 0},
        }
    if pred == "非错误指针":
        return {
            "kind": "not_err_ptr",
            "mode": "pure_value",
            "expr": "IsValidKernelPtr(obs.Val)",
            "comment": f"接收方前提（非错误指针）：{req or '!IS_ERR(ptr)'}",
            "inputs": [{"field": "Val", "key": "", "type": "uint64", "desc": "被检查指针值（非 NULL 且非 ERR_PTR）"}],
            "pass_patch": {"val": 0xffff888000001000},
            "fail_patch": {"val": 0xfffffffffffffff4},  # -ENOMEM
        }
    if pred == "对齐":
        mask_key = "align_mask"
        default_mask = "0x1fffff" if "PMD" in req else "0xfff"
        return {
            "kind": "aligned",
            "mode": "pure_value",
            "expr": f"IsAligned(obs.Val, AuxOrDefault(obs, {_go_str(mask_key)}, {default_mask}))",
            "comment": f"接收方前提（对齐）：{req}",
            "inputs": [
                {"field": "Val", "key": "", "type": "uint64", "desc": "待检查对齐的地址/偏移"},
                {"field": "Aux", "key": mask_key, "type": "uint64", "desc": f"低位对齐掩码（默认 {default_mask}，对应 {req}）"},
            ],
            "pass_patch": {"val": 0x200000, "aux": {mask_key: int(default_mask, 16)}},
            "fail_patch": {"val": 0x200001, "aux": {mask_key: int(default_mask, 16)}},
        }
    if pred == "范围内":
        if "last_addr" in req and "size" in req:
            return {
                "kind": "ioremap_range",
                "mode": "pure_value",
                "expr": 'obs.Aux["size"] != 0 && obs.Aux["last_addr"] >= obs.Val',
                "comment": f"接收方前提（范围不溢出且非零）：{req}",
                "inputs": [
                    {"field": "Aux", "key": "size", "type": "uint64", "desc": "映射长度 size（需非 0）"},
                    {"field": "Aux", "key": "last_addr", "type": "uint64", "desc": "结束地址 phys_addr + size - 1（需 >= phys_addr）"},
                ],
                "pass_patch": {"aux": {"size": 4096, "last_addr": 0x2fff}},
                "fail_patch": {"aux": {"size": 0, "last_addr": 0}},
            }
        fkey = "range_ok"
        return {
            "kind": "range_flag",
            "mode": "needs_probe_flag",
            "expr": f'FlagTrue(obs, {_go_str(fkey)})',
            "comment": f"接收方前提（范围内）：{req}",
            "inputs": [{"field": "Flags", "key": fkey, "type": "bool", "desc": f"范围条件是否满足：{req}"}],
            "pass_patch": {"flags": {fkey: True}},
            "fail_patch": {"flags": {fkey: False}},
        }
    if pred == "谓词为真":
        pname = _slug_key(arg or req, "pred_ok")
        negated = req.startswith("!")
        if negated:
            return {
                "kind": "pred_false",
                "mode": "needs_probe_flag",
                "expr": f'FlagFalse(obs, {_go_str(pname)})',
                "comment": f"接收方前提（谓词为假）：{req}",
                "inputs": [{"field": "Flags", "key": pname, "type": "bool", "desc": f"内核谓词 {arg or pname}() 返回值（要求为 false）"}],
                "pass_patch": {"flags": {pname: False}},
                "fail_patch": {"flags": {pname: True}},
            }
        return {
            "kind": "pred_true",
            "mode": "needs_probe_flag",
            "expr": f'FlagTrue(obs, {_go_str(pname)})',
            "comment": f"接收方前提（谓词为真）：{req}",
            "inputs": [{"field": "Flags", "key": pname, "type": "bool", "desc": f"内核谓词 {arg or pname}() 返回值（要求为 true）"}],
            "pass_patch": {"flags": {pname: True}},
            "fail_patch": {"flags": {pname: False}},
        }
    # Generic "其他"
    m_ne = re.fullmatch(r"([A-Za-z_]\w*)\s*!=\s*(\d+)", req)
    if m_ne:
        vname, vlit = m_ne.group(1), int(m_ne.group(2))
        return {
            "kind": "aux_ne",
            "mode": "pure_value",
            "expr": f'obs.Aux[{_go_str(vname)}] != {vlit}',
            "comment": f"接收方前提：{req}",
            "inputs": [{"field": "Aux", "key": vname, "type": "uint64", "desc": f"辅助参数 {vname}（要求 != {vlit}）"}],
            "pass_patch": {"aux": {vname: vlit + 1}},
            "fail_patch": {"aux": {vname: vlit}},
        }
    fkey = _slug_key(req, "recv_cond_ok")[:40]
    return {
        "kind": "recv_flag",
        "mode": "needs_probe_flag",
        "expr": f'FlagTrue(obs, {_go_str(fkey)})',
        "comment": f"接收方前提：{req}",
        "inputs": [{"field": "Flags", "key": fkey, "type": "bool", "desc": f"接收方条件是否成立：{req}"}],
        "pass_patch": {"flags": {fkey: True}},
        "fail_patch": {"flags": {fkey: False}},
    }


def _build_primary_check(row: dict) -> dict:
    """Translate the row's primary static predicate into a Go check fragment."""
    eng = row.get("engine") or ""
    sig = row.get("sig") or ""
    res = row.get("resource") or ""
    props = row.get("properties") or []
    pred0 = (props[0].get("predicate") if props else "") or ""

    if eng in ("WS", "WT") or pred0 == "fits_width":
        bits, is_signed = _parse_dst_width(row)
        if is_signed:
            max_v = (1 << (bits - 1)) - 1
            return {
                "kind": f"fits_signed_{bits}",
                "mode": "pure_value",
                "expr": f"FitsSignedBits(obs.Signed, {bits})",
                "comment": f"跨层位宽不截断（有符号 {bits} 位目标）：{res}",
                "inputs": [{"field": "Signed", "key": "", "type": "int64", "desc": f"64 位有符号原值（目标为有符号 {bits} 位）"}],
                "pass_obs": {"arch": "arm", "signed": 1024},
                "fail_obs": {"arch": "arm", "signed": max_v + 1},
            }
        max_u = (1 << bits) - 1
        return {
            "kind": f"fits_unsigned_{bits}",
            "mode": "pure_value",
            "expr": f"FitsUnsignedBits(obs.Val, {bits})",
            "comment": f"跨层位宽不截断（无符号 {bits} 位目标）：{res}",
            "inputs": [{"field": "Val", "key": "", "type": "uint64", "desc": f"64 位无符号原值（目标为无符号 {bits} 位，上限 0x{max_u:x}）"}],
            "pass_obs": {"arch": "arm", "val": 0x2000},
            "fail_obs": {"arch": "arm", "val": max_u + 1},
        }

    if eng == "ORD" or pred0 == "order_le_pagecache_max":
        return {
            "kind": "order_le_pagecache_max",
            "mode": "pure_value",
            "expr": 'obs.Val <= AuxOrDefault(obs, "max_pagecache_order", 11)',
            "comment": f"阶数不超过页缓存上限 MAX_PAGECACHE_ORDER：{sig}",
            "inputs": [
                {"field": "Val", "key": "", "type": "uint64", "desc": f"实际分配/请求的阶数（如 {sig}）"},
                {"field": "Aux", "key": "max_pagecache_order", "type": "uint64", "desc": "当前内核 MAX_PAGECACHE_ORDER（默认 11）"},
            ],
            "pass_obs": {"arch": "arm64", "val": 9, "aux": {"max_pagecache_order": 11}},
            "fail_obs": {"arch": "arm64", "val": 13, "aux": {"max_pagecache_order": 11}},
        }

    if pred0 == "swap_entry":
        return {
            "kind": "swap_entry",
            "mode": "needs_probe_flag",
            "expr": 'FlagFalse(obs, "present") && FlagFalse(obs, "none")',
            "comment": f"页表项须为非 present 且非空的交换格式项：{res}",
            "inputs": [
                {"field": "Flags", "key": "present", "type": "bool", "desc": "pte_present/pmd_present 结果（要求 false）"},
                {"field": "Flags", "key": "none", "type": "bool", "desc": "pte_none/pmd_none 结果（要求 false）"},
            ],
            "pass_obs": {"arch": "arm64", "flags": {"present": False, "none": False}},
            "fail_obs": {"arch": "arm64", "flags": {"present": True, "none": False}},
        }

    if eng in ("P1", "XV", "XA") or pred0 in ("present", "arch_assumption_holds"):
        return {
            "kind": "present",
            "mode": "needs_probe_flag",
            "expr": 'FlagTrue(obs, "present")',
            "comment": f"页表项在调用时须为 present 项：{res}",
            "inputs": [{"field": "Flags", "key": "present", "type": "bool", "desc": "pte_present/pmd_present/pud_present 结果（要求 true）"}],
            "pass_obs": {"arch": "arm64", "flags": {"present": True}},
            "fail_obs": {"arch": "arm64", "flags": {"present": False}},
        }

    if eng == "EC" or pred0 == "majority_consistent":
        parts = sig.split("|")
        diff_kind = parts[3] if len(parts) > 3 else ""
        obs_fn = parts[4] if len(parts) > 4 else "obs"
        if diff_kind.startswith("截断:"):
            what = diff_kind.split(":", 1)[1]
            return {
                "kind": "ec_roundtrip",
                "mode": "pure_value",
                "expr": 'obs.Aux["decoded_val"] == obs.Val',
                "comment": f"编码-解码往返保持 {what} 不截断：{sig}",
                "inputs": [
                    {"field": "Val", "key": "", "type": "uint64", "desc": f"编码前输入的合法 {what}"},
                    {"field": "Aux", "key": "decoded_val", "type": "uint64", "desc": f"经架构编码再解码后读回的 {what}"},
                ],
                "pass_obs": {"arch": "arm", "val": 0x1000a00, "aux": {"decoded_val": 0x1000a00}},
                "fail_obs": {"arch": "arm", "val": 0x1000a00, "aux": {"decoded_val": 0xa00}},
            }
        if diff_kind == "true→false":
            fkey = _slug_key(obs_fn, "obs_val")
            return {
                "kind": "ec_expect_true",
                "mode": "needs_probe_flag",
                "expr": f'FlagTrue(obs, {_go_str(fkey)})',
                "comment": f"编码一致性（多数架构 {obs_fn}() 为 true）：{sig}",
                "inputs": [{"field": "Flags", "key": fkey, "type": "bool", "desc": f"操作后 {obs_fn}() 实测布尔值（多数架构为 true）"}],
                "pass_obs": {"arch": "arm", "flags": {fkey: True}},
                "fail_obs": {"arch": "arm", "flags": {fkey: False}},
            }
        if diff_kind == "false→true":
            fkey = _slug_key(obs_fn, "obs_val")
            return {
                "kind": "ec_expect_false",
                "mode": "needs_probe_flag",
                "expr": f'FlagFalse(obs, {_go_str(fkey)})',
                "comment": f"编码一致性（多数架构 {obs_fn}() 为 false）：{sig}",
                "inputs": [{"field": "Flags", "key": fkey, "type": "bool", "desc": f"操作后 {obs_fn}() 实测布尔值（多数架构为 false）"}],
                "pass_obs": {"arch": "arm", "flags": {fkey: False}},
                "fail_obs": {"arch": "arm", "flags": {fkey: True}},
            }
        if diff_kind == "保持→改变":
            bk, ak = f"before_{_slug_key(obs_fn, 'obs')}", f"after_{_slug_key(obs_fn, 'obs')}"
            return {
                "kind": "ec_preserve_flag",
                "mode": "needs_probe_flag",
                "expr": f'obs.Flags[{_go_str(bk)}] == obs.Flags[{_go_str(ak)}]',
                "comment": f"修改保持性（多数架构保持 {obs_fn}() 不变）：{sig}",
                "inputs": [
                    {"field": "Flags", "key": bk, "type": "bool", "desc": f"修改前 {obs_fn}() 值"},
                    {"field": "Flags", "key": ak, "type": "bool", "desc": f"修改后 {obs_fn}() 值（要求与修改前一致）"},
                ],
                "pass_obs": {"arch": "arm", "flags": {bk: True, ak: True}},
                "fail_obs": {"arch": "arm", "flags": {bk: True, ak: False}},
            }
        if diff_kind == "改变→保持":
            bk, ak = f"before_{_slug_key(obs_fn, 'obs')}", f"after_{_slug_key(obs_fn, 'obs')}"
            return {
                "kind": "ec_change_flag",
                "mode": "needs_probe_flag",
                "expr": f'obs.Flags[{_go_str(bk)}] != obs.Flags[{_go_str(ak)}]',
                "comment": f"修改生效性（多数架构改变 {obs_fn}()）：{sig}",
                "inputs": [
                    {"field": "Flags", "key": bk, "type": "bool", "desc": f"修改前 {obs_fn}() 值"},
                    {"field": "Flags", "key": ak, "type": "bool", "desc": f"修改后 {obs_fn}() 值（要求与修改前不同）"},
                ],
                "pass_obs": {"arch": "arm", "flags": {bk: True, ak: False}},
                "fail_obs": {"arch": "arm", "flags": {bk: True, ak: True}},
            }
        return {
            "kind": "ec_generic",
            "mode": "needs_probe_flag",
            "expr": 'obs.Flags["actual_obs"] == obs.Flags["expected_majority"]',
            "comment": f"与多数架构编码观察一致：{sig}",
            "inputs": [
                {"field": "Flags", "key": "actual_obs", "type": "bool", "desc": "当前架构观察结果"},
                {"field": "Flags", "key": "expected_majority", "type": "bool", "desc": "多数架构基准结果"},
            ],
            "pass_obs": {"arch": "arm", "flags": {"actual_obs": True, "expected_majority": True}},
            "fail_obs": {"arch": "arm", "flags": {"actual_obs": False, "expected_majority": True}},
        }

    if eng == "TLB" or pred0 == "flushed_after_change":
        return {
            "kind": "tlb_flushed",
            "mode": "needs_probe_flag",
            "expr": 'FlagTrue(obs, "flushed_after_change")',
            "comment": f"内核页表改动后须执行 TLB/缓存刷新：{sig}",
            "inputs": [{"field": "Flags", "key": "flushed_after_change", "type": "bool", "desc": "改动后调用链上是否观察到 TLB/cache 刷新"}],
            "pass_obs": {"arch": "riscv", "flags": {"flushed_after_change": True}},
            "fail_obs": {"arch": "riscv", "flags": {"flushed_after_change": False}},
        }

    if eng == "WK" or pred0 == "default_effect_all_paths":
        return {
            "kind": "weak_effect_executed",
            "mode": "needs_probe_flag",
            "expr": 'FlagTrue(obs, "effect_executed")',
            "comment": f"架构覆盖实现在全路径上须完成默认实现效果：{sig}",
            "inputs": [{"field": "Flags", "key": "effect_executed", "type": "bool", "desc": "架构覆盖路径是否完成与弱默认实现等价的效果"}],
            "pass_obs": {"arch": "arm", "flags": {"effect_executed": True}},
            "fail_obs": {"arch": "arm", "flags": {"effect_executed": False}},
        }

    if eng == "CTX" or pred0 == "no_ipi_wait_in_context":
        return {
            "kind": "ctx_safe",
            "mode": "needs_probe_flag",
            "expr": '!(FlagTrue(obs, "in_atomic_or_irq_disabled") && FlagTrue(obs, "may_sleep_or_ipi_wait"))',
            "comment": f"原子/关中断上下文中不得睡眠或发 IPI 等待：{sig}",
            "inputs": [
                {"field": "Flags", "key": "in_atomic_or_irq_disabled", "type": "bool", "desc": "调用点是否处于 in_atomic()/irqs_disabled()"},
                {"field": "Flags", "key": "may_sleep_or_ipi_wait", "type": "bool", "desc": "架构钩子是否触发睡眠或同步 IPI 等待"},
            ],
            "pass_obs": {"arch": "riscv", "flags": {"in_atomic_or_irq_disabled": True, "may_sleep_or_ipi_wait": False}},
            "fail_obs": {"arch": "riscv", "flags": {"in_atomic_or_irq_disabled": True, "may_sleep_or_ipi_wait": True}},
        }

    return {
        "kind": "generic_flag",
        "mode": "needs_probe_flag",
        "expr": 'FlagTrue(obs, "state_ok")',
        "comment": f"资源状态检查：{res}",
        "inputs": [{"field": "Flags", "key": "state_ok", "type": "bool", "desc": "资源目标状态是否满足"}],
        "pass_obs": {"arch": "generic", "flags": {"state_ok": True}},
        "fail_obs": {"arch": "generic", "flags": {"state_ok": False}},
    }


def _merge_obs(base: dict, patch: dict) -> dict:
    out = {
        "arch": base.get("arch", "generic"),
        "val": base.get("val", 0),
        "signed": base.get("signed", 0),
        "aux": dict(base.get("aux") or {}),
        "flags": dict(base.get("flags") or {}),
    }
    if "val" in patch:
        out["val"] = patch["val"]
    if "signed" in patch:
        out["signed"] = patch["signed"]
    if "aux" in patch:
        out["aux"].update(patch["aux"])
    if "flags" in patch:
        out["flags"].update(patch["flags"])
    return out


def _go_obs_literal(obs: dict) -> str:
    parts = [f"Arch: {_go_str(obs.get('arch', 'generic'))}"]
    if obs.get("val", 0) != 0:
        parts.append(f"Val: 0x{obs['val']:x}")
    if obs.get("signed", 0) != 0:
        parts.append(f"Signed: {obs['signed']}")
    aux = obs.get("aux") or {}
    if aux:
        kvs = ", ".join(f"{_go_str(k)}: 0x{v:x}" for k, v in sorted(aux.items()))
        parts.append(f"Aux: map[string]uint64{{{kvs}}}")
    flags = obs.get("flags") or {}
    if flags:
        kvs = ", ".join(f"{_go_str(k)}: {'true' if v else 'false'}" for k, v in sorted(flags.items()))
        parts.append(f"Flags: map[string]bool{{{kvs}}}")
    return "ResourceObs{" + ", ".join(parts) + "}"


def _eval_expr_py(expr: str, obs: dict) -> bool:
    """Deterministic Python mirror evaluator for generated Go expressions (used for offline verification)."""
    val = int(obs.get("val", 0))
    signed = int(obs.get("signed", 0))
    aux = obs.get("aux") or {}
    flags = obs.get("flags") or {}

    def FitsUnsignedBits(v, bits):
        return v <= ((1 << bits) - 1)

    def FitsSignedBits(v, bits):
        lo, hi = -(1 << (bits - 1)), (1 << (bits - 1)) - 1
        return lo <= v <= hi

    def IsAligned(a, m):
        return (a & m) == 0

    def IsValidKernelPtr(p):
        return p != 0 and p < 0xFFFFFFFFFFFFF001

    def FlagTrue(_o, k):
        return bool(flags.get(k, False))

    def FlagFalse(_o, k):
        return not bool(flags.get(k, False))

    def AuxOrDefault(_o, k, d):
        v = aux.get(k, 0)
        return v if v != 0 else d

    class _ObsObj:
        Val = val
        Signed = signed
        Aux = aux
        Flags = flags

    # Translate Go boolean ops `&&`, `||`, `!` to Python safely for our controlled template grammar
    py_expr = expr.replace("&&", " and ").replace("||", " or ")
    py_expr = re.sub(r"!(?!=)", " not ", py_expr)
    env = {
        "__builtins__": {},
        "obs": _ObsObj(),
        "FitsUnsignedBits": FitsUnsignedBits,
        "FitsSignedBits": FitsSignedBits,
        "IsAligned": IsAligned,
        "IsValidKernelPtr": IsValidKernelPtr,
        "FlagTrue": FlagTrue,
        "FlagFalse": FlagFalse,
        "AuxOrDefault": AuxOrDefault,
    }
    return bool(eval(py_expr, env, {}))  # noqa: S307


def build_checker_spec(row: dict) -> dict:
    """Build a complete Go checker specification + source snippet + test vectors for one table row."""
    no = int(row["no"])
    eng = row.get("engine") or ""
    fname = f"CheckRow{no:05d}"

    prim = _build_primary_check(row)
    hard_recv, soft_recv = _extract_recv_checks(row)

    # Combine inputs (deduplicated by (field, key))
    inputs = []
    seen_in = set()
    for src in [prim] + hard_recv:
        for inp in src["inputs"]:
            ik = (inp["field"], inp["key"])
            if ik not in seen_in:
                seen_in.add(ik)
                inputs.append(inp)

    # Overall mode
    modes = {prim["mode"]} | {c["mode"] for c in hard_recv}
    if modes == {"pure_value"}:
        mode = "pure_value"
    elif "pure_value" in modes and "needs_probe_flag" in modes:
        mode = "hybrid"
    else:
        mode = "needs_probe_flag"

    # Build Go function body
    lines = [
        f"// {fname} checks row #{no} [{eng}] {row.get('file')}:{row.get('line')} {row.get('func')}",
        f"// Resource: {_go_comment_line(row.get('resource') or '')}",
        f"// Property: {_go_comment_line(row.get('prop') or '')}",
        f"func {fname}(obs ResourceObs) bool {{",
    ]
    if soft_recv:
        for sc in soft_recv:
            lines.append(f"\t// [Soft advisory / 告警期望，不强制判 false]: {_go_comment_line(sc['comment'])}")
    all_checks = [prim] + hard_recv
    if len(all_checks) == 1:
        lines.append(f"\t// {_go_comment_line(prim['comment'])}")
        lines.append(f"\treturn {prim['expr']}")
    else:
        for idx, chk in enumerate(all_checks):
            lines.append(f"\t// {_go_comment_line(chk['comment'])}")
            if idx < len(all_checks) - 1:
                lines.append(f"\tif !({chk['expr']}) {{")
                lines.append("\t\treturn false")
                lines.append("\t}")
            else:
                lines.append(f"\treturn {chk['expr']}")
    lines.append("}")
    go_code = "\n".join(lines)

    # Build guaranteed-valid positive & negative test vectors
    pass_obs = _merge_obs(prim["pass_obs"], {})
    for hc in hard_recv:
        # Preserve primary pass Val/Signed unless hard_recv specifically needs Val (like alignment/non_null)
        patch = dict(hc["pass_patch"])
        if prim["kind"].startswith("fits_") and "val" in patch:
            # Ensure val still fits primary width
            pass_obs = _merge_obs(pass_obs, patch)
        else:
            pass_obs = _merge_obs(pass_obs, patch)

    fail_obs = _merge_obs(pass_obs, {})
    # Apply primary failure overrides on top of pass_obs so primary check definitely fails
    for k in ("val", "signed", "aux", "flags"):
        if k in prim["fail_obs"]:
            if isinstance(prim["fail_obs"][k], dict):
                fail_obs[k].update(prim["fail_obs"][k])
            else:
                fail_obs[k] = prim["fail_obs"][k]

    # Mirror-verify test vectors
    pass_ok = all(_eval_expr_py(c["expr"], pass_obs) for c in all_checks)
    fail_ok = not all(_eval_expr_py(c["expr"], fail_obs) for c in all_checks)
    if not (pass_ok and fail_ok):
        raise RuntimeError(f"Generated Go test vector mismatch on row {no}: pass_ok={pass_ok}, fail_ok={fail_ok}")

    return {
        "row_no": no,
        "func_name": fname,
        "engine": eng,
        "check": row.get("check") or "",
        "file": row.get("file") or "",
        "line": int(row.get("line") or 0),
        "func": row.get("func") or "",
        "sig": row.get("sig") or "",
        "mode": mode,
        "primary_kind": prim["kind"],
        "hard_recv_count": len(hard_recv),
        "soft_recv_count": len(soft_recv),
        "required_inputs": inputs,
        "go_code": go_code,
        "test_pass_obs": pass_obs,
        "test_fail_obs": fail_obs,
        "test_pass_go": _go_obs_literal(pass_obs),
        "test_fail_go": _go_obs_literal(fail_obs),
        "soft_advisories": [
            {"required_cond": s["required_cond"], "expr": s["expr"], "anchor": s["anchor"]}
            for s in soft_recv
        ],
    }


def _render_go_mod(module_path: str) -> str:
    return f"module {module_path}\n\ngo 1.22\n"


def _render_types_go(package_name: str) -> str:
    return f"""// Code generated by static_analyzer.go_checker. DO NOT EDIT.

package {package_name}

// InputField documents one runtime observation value required by a checker.
type InputField struct {{
\tField string // "Val", "Signed", "Aux", or "Flags"
\tKey   string // map key when Field is "Aux" or "Flags"
\tType  string // "uint64", "int64", or "bool"
\tDesc  string // human-readable instrumentation note
}}

// ResourceObs represents one runtime observation snapshot collected at a target kernel site.
type ResourceObs struct {{
\tArch   string            // e.g. "arm", "arm64", "riscv", "x86_64", "i386", "powerpc"
\tVal    uint64            // primary unsigned scalar value (address, length, order, pointer, raw PTE)
\tSigned int64             // primary signed scalar value (when target type is signed)
\tAux    map[string]uint64 // auxiliary numeric values (e.g. "size", "last_addr", "align_mask", "decoded_val")
\tFlags  map[string]bool   // boolean kernel state probes (e.g. "present", "none", "in_atomic_or_irq_disabled")
}}

// CheckerFunc returns true when the resource satisfies its required state,
// and false when a semantic mismatch is detected.
type CheckerFunc func(obs ResourceObs) bool

// CheckerSpec binds one static-analyzer candidate row to its Go oracle function.
type CheckerSpec struct {{
\tRowNo          int
\tEngine         string
\tCheckCategory  string
\tFile           string
\tLine           int
\tFunc           string
\tMode           string // "pure_value", "hybrid", or "needs_probe_flag"
\tRequiredInputs []InputField
\tCheck          CheckerFunc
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

// FlagTrue reports whether obs.Flags[key] is explicitly true.
func FlagTrue(obs ResourceObs, key string) bool {{
\tif obs.Flags == nil {{
\t\treturn false
\t}}
\treturn obs.Flags[key]
}}

// FlagFalse reports whether obs.Flags[key] is false (or absent).
func FlagFalse(obs ResourceObs, key string) bool {{
\tif obs.Flags == nil {{
\t\treturn true
\t}}
\treturn !obs.Flags[key]
}}

// AuxOrDefault returns obs.Aux[key] when present and non-zero, otherwise def.
func AuxOrDefault(obs ResourceObs, key string, def uint64) uint64 {{
\tif obs.Aux != nil {{
\t\tif v, ok := obs.Aux[key]; ok && v != 0 {{
\t\t\treturn v
\t\t}}
\t}}
\treturn def
}}

// CheckByRow dispatches a runtime observation to the registered checker for rowNo.
// Returns (satisfied, found).
func CheckByRow(rowNo int, obs ResourceObs) (bool, bool) {{
\tspec, ok := Registry[rowNo]
\tif !ok || spec.Check == nil {{
\t\treturn false, false
\t}}
\treturn spec.Check(obs), true
}}
"""


def _render_checkers_gen_go(package_name: str, rev: str, specs: list[dict]) -> str:
    parts = [
        f"// Code generated by static_analyzer.go_checker for rev {rev}. DO NOT EDIT.",
        "",
        f"package {package_name}",
        "",
    ]
    for sp in specs:
        parts.append(sp["go_code"])
        parts.append("")

    parts.append("// Registry maps each candidate row number to its CheckerSpec.")
    parts.append("var Registry = map[int]CheckerSpec{")
    for sp in specs:
        inps = []
        for inp in sp["required_inputs"]:
            inps.append(
                f"{{Field: {_go_str(inp['field'])}, Key: {_go_str(inp['key'])}, "
                f"Type: {_go_str(inp['type'])}, Desc: {_go_str(inp['desc'])}}}"
            )
        inp_lit = "[]InputField{" + ", ".join(inps) + "}"
        parts.append(
            f"\t{sp['row_no']}: {{"
            f"RowNo: {sp['row_no']}, Engine: {_go_str(sp['engine'])}, "
            f"CheckCategory: {_go_str(sp['check'])}, File: {_go_str(sp['file'])}, "
            f"Line: {sp['line']}, Func: {_go_str(sp['func'])}, "
            f"Mode: {_go_str(sp['mode'])}, RequiredInputs: {inp_lit}, "
            f"Check: {sp['func_name']}}},"
        )
    parts.append("}")
    parts.append("")
    return "\n".join(parts)


def _render_checkers_test_go(package_name: str, rev: str, specs: list[dict]) -> str:
    parts = [
        f"// Code generated by static_analyzer.go_checker for rev {rev}. DO NOT EDIT.",
        "",
        f"package {package_name}",
        "",
        'import "testing"',
        "",
        "func TestAllGeneratedCheckers(t *testing.T) {",
        "\tcases := []struct {",
        "\t\trowNo   int",
        "\t\tname    string",
        "\t\tpassObs ResourceObs",
        "\t\tfailObs ResourceObs",
        "\t}{",
    ]
    for sp in specs:
        parts.append(
            f"\t\t{{rowNo: {sp['row_no']}, name: {_go_str(sp['func_name'])}, "
            f"passObs: {sp['test_pass_go']}, failObs: {sp['test_fail_go']}}},"
        )
    parts += [
        "\t}",
        "\tif len(Registry) != len(cases) {",
        '\t\tt.Fatalf("registry size %d != test cases %d", len(Registry), len(cases))',
        "\t}",
        "\tfor _, tc := range cases {",
        "\t\tok, found := CheckByRow(tc.rowNo, tc.passObs)",
        "\t\tif !found || !ok {",
        '\t\t\tt.Errorf("%s (row %d) pass case: got (ok=%v, found=%v), want (true, true)", tc.name, tc.rowNo, ok, found)',
        "\t\t}",
        "\t\tok, found = CheckByRow(tc.rowNo, tc.failObs)",
        "\t\tif !found || ok {",
        '\t\t\tt.Errorf("%s (row %d) fail case: got (ok=%v, found=%v), want (false, true)", tc.name, tc.rowNo, ok, found)',
        "\t\t}",
        "\t}",
        "}",
        "",
    ]
    return "\n".join(parts)


def _render_readme_md(rev: str, summary: dict) -> str:
    return f"""# 自动生成的 Go 动态检查器包（`resourcecheck`，版本 `{rev}`）

本目录由静态分析器末端导出模块 `static_analyzer/go_checker.py` 自动生成（0 模型调用、纯确定性翻译）。
每个候选行对应一个独立的 Go 判定函数 `CheckRowXXXXX(obs ResourceObs) bool`：
- 返回 `true`：该跨层资源在本次动态观测中**满足所需状态**（正常）；
- 返回 `false`：该跨层资源**违背所需状态**（触发疑似语义失配）。

## 一、生成汇总

- 覆盖主表总行数：**{summary['total_rows']}**（注册表 `Registry` 完整 1:1 映射）
- 按执行模式分布：
  - `pure_value`（纯数值，Go 直接算）：**{summary['by_mode'].get('pure_value', 0)}** 行
  - `hybrid`（数值 + 内核探针标志混合）：**{summary['by_mode'].get('hybrid', 0)}** 行
  - `needs_probe_flag`（需动态插桩上报状态标志）：**{summary['by_mode'].get('needs_probe_flag', 0)}** 行
- 按引擎分布：{summary['by_engine']}
- 配套自动化单测：`checkers_gen_test.go`（共 **{summary['total_rows'] * 2}** 个正/反例校验）

## 二、快速对接方式（Go / Syzkaller）

```go
obs := resourcecheck.ResourceObs{{
    Arch: "arm",
    Val:  0x100001000, // 例如在 kernel/crash_core.c:469 抓到的 ram_res->end
}}
if ok, found := resourcecheck.CheckByRow(300, obs); found && !ok {{
    // 触发语义失配告警！
}}
```

在带 Go 1.22+ 的机器上直接验证编译与全部 {summary['total_rows'] * 2} 个成对正反例：

```bash
go test -v ./...
```

## 三、文件清单

- `go.mod`：独立 Go 模块声明
- `types.go`：`ResourceObs`、`CheckerSpec` 及位宽/对齐/指针/标志位辅助函数
- `checkers_gen.go`：全部 {summary['total_rows']} 个 `CheckRowXXXXX` 函数与 `Registry`
- `checkers_gen_test.go`：全部 {summary['total_rows']} 行的成对正/反例单元测试
- `manifest.json`：机器可读总清单（含每行 `required_inputs` 与独立函数源码字符串）
"""


def verify_go_syntax_offline(go_files: dict[str, str], expected_rows: list[int]) -> dict:
    """Offline lexical & structural verification of generated Go source files."""
    problems = []
    defined_funcs = []
    for fname, src in go_files.items():
        if not fname.endswith(".go"):
            continue
        # Strip line comments and double-quoted strings, verify balanced braces/parens/brackets
        stack = []
        pairs = {")": "(", "}": "{", "]": "["}
        in_str = False
        esc = False
        in_line_comment = False
        for i, ch in enumerate(src):
            if in_line_comment:
                if ch == "\n":
                    in_line_comment = False
                continue
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == "/" and i + 1 < len(src) and src[i + 1] == "/":
                in_line_comment = True
                continue
            if ch == '"':
                in_str = True
                continue
            if ch in "({[":
                stack.append(ch)
            elif ch in ")}]":
                if not stack or stack[-1] != pairs[ch]:
                    problems.append(f"{fname}: unbalanced closing '{ch}' near offset {i}")
                    break
                stack.pop()
        if in_str:
            problems.append(f"{fname}: unterminated string literal")
        if stack:
            problems.append(f"{fname}: unclosed delimiters {stack}")
        if fname == "checkers_gen.go":
            defined_funcs = re.findall(r"^func (CheckRow\d{5})\(obs ResourceObs\) bool \{", src, re.M)

    expected_names = [f"CheckRow{no:05d}" for no in expected_rows]
    if len(defined_funcs) != len(set(defined_funcs)):
        problems.append("duplicate CheckRow function definitions")
    if set(defined_funcs) != set(expected_names):
        problems.append(f"defined funcs ({len(defined_funcs)}) != expected rows ({len(expected_names)})")

    return {
        "files_checked": sorted(go_files.keys()),
        "defined_checker_funcs": len(defined_funcs),
        "expected_rows": len(expected_rows),
        "problems": problems,
        "pass": len(problems) == 0,
    }


def generate_go_package(
    table: dict,
    out_dir: Path,
    *,
    package_name: str = "resourcecheck",
    module_path: str = "linux_bug_analyze/resourcecheck",
) -> dict:
    """Generate the complete Go checker package + manifest from a finished `table.json` dict."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rev = str(table.get("rev") or "unknown")[:12]
    rows = table.get("rows") or []

    specs = [build_checker_spec(r) for r in rows]
    summary = {
        "rev": rev,
        "package_name": package_name,
        "module_path": module_path,
        "total_rows": len(specs),
        "by_mode": dict(sorted(Counter(s["mode"] for s in specs).items())),
        "by_engine": dict(sorted(Counter(s["engine"] for s in specs).items())),
        "by_primary_kind": dict(sorted(Counter(s["primary_kind"] for s in specs).items())),
        "rows_with_hard_recv_checks": sum(1 for s in specs if s["hard_recv_count"] > 0),
        "rows_with_soft_recv_advisories": sum(1 for s in specs if s["soft_recv_count"] > 0),
        "mirror_test_cases_passed": len(specs) * 2,
    }

    go_files = {
        "go.mod": _render_go_mod(module_path),
        "types.go": _render_types_go(package_name),
        "checkers_gen.go": _render_checkers_gen_go(package_name, rev, specs),
        "checkers_gen_test.go": _render_checkers_test_go(package_name, rev, specs),
        "README.md": _render_readme_md(rev, summary),
    }
    syntax_check = verify_go_syntax_offline(go_files, [s["row_no"] for s in specs])
    if not syntax_check["pass"]:
        raise RuntimeError(f"Offline Go syntax verification failed: {syntax_check['problems']}")

    for name, content in go_files.items():
        (out_dir / name).write_text(content, encoding="utf-8")

    if shutil.which("gofmt"):
        go_paths = [str(out_dir / n) for n in sorted(go_files) if n.endswith(".go")]
        subprocess.run(["gofmt", "-w", *go_paths], check=True)

    manifest = {
        "summary": summary,
        "offline_syntax_check": syntax_check,
        "checkers": [
            {k: v for k, v in s.items() if k not in ("test_pass_go", "test_fail_go")}
            for s in specs
        ],
    }
    TU.jdump(manifest, out_dir / "manifest.json")
    return {
        "out_dir": str(out_dir),
        "summary": summary,
        "offline_syntax_check": syntax_check,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate Go resource-state checkers from a static_analyzer table.json")
    ap.add_argument("--table", required=True, help="Path to finished table.json")
    ap.add_argument("--out", required=True, help="Output directory for Go package")
    ap.add_argument("--package", default="resourcecheck", help="Go package name (default: resourcecheck)")
    args = ap.parse_args(argv)
    tbl = TU.jload(args.table)
    res = generate_go_package(tbl, Path(args.out), package_name=args.package)
    s = res["summary"]
    print(
        f"[go_checker] rev={s['rev']} rows={s['total_rows']} modes={s['by_mode']} "
        f"mirror_tests={s['mirror_test_cases_passed']} syntax_pass={res['offline_syntax_check']['pass']}"
    )


if __name__ == "__main__":
    main()
