"""Deterministic EC hardware physical-address domain & Linux MM contract verifier (Plan 20 Round 2: A2).

Evaluates `EC` candidates using archive metadata (`p_<rev>.json` + `beh_<build>.json`)
and kernel-header-documented architectural limits without function-name whitelists.

Rules (`mode="v1"`):
- E1 (`EC_PHYS_DOMAIN_NO_TRUNC`): Suppresses `EC-TR` (`|截断:pfn|` / `|截断:offset|`) ONLY
  when ALL affected builds satisfy `encoded_bits >= arch_max_physmem_bits - page_shift`
  (every hardware-legal PFN fits with zero bits lost). E.g. `riscv64_thp` (`44 >= 56-12`),
  `ppc44x` (`24 >= 36-12`); preserves `arm_lpae` (`24 < 40-12=28`, genuine 4-bit loss).
- E2 (`EC_PROTNONE_PRESENT_CONTRACT`): Suppresses `EC-BM`/`EC-BO` where `|false→true|` on
  `(pte|pmd|pud)_present` with `|PAGE_NONE|` input and `example_deviant == "const:1"`,
  because Linux MM contract (`mm/debug_vm_pgtable.c`) requires `PROT_NONE` entries to be
  `present == true`. Strictly preserves `true→false` violations (e.g. `riscv64_thp`
  `pud_leaf` 1GB PROT_NONE bug and `pmd_mkinvalid`).
- E3 (`EC_CLEARING_POSTCOND_SATISFIED`): Suppresses `EC-CK` (`|改变→保持|`) for exact
  self-clearing pairs (`*_wrprotect -> *_write`, `*_mkclean -> *_dirty`, `*_mkold -> *_young`)
  when `example_deviant == "const:0"` (clearing postcondition already holds unconditionally).

Non-suppressed `EC` rows receive a transparent `ec_tier` annotation for evidence-driven
ranking (A3):
- `evidenced_contract`: in-domain `EC-TR` or contract-violating `EC-BO`/`EC-BM` with
  common-layer consumer evidence (`len(evidence) > 0`).
- `evidenced_side_effect`: `EC-KC` with `const:0`/`const:1` and `len(evidence) > 0`.
- `arch_encoding_diff_only`: `EC-CK`/`EC-KC` with `const:other` and `repro == {}` (kept
  in low-priority tail, not deleted).
- `no_common_consumer`: `len(evidence) == 0` (kept in low-priority tail, not deleted).
"""
import copy
import json
import re
from collections import Counter
from pathlib import Path

# Kernel-header / ISA architectural maximum physical address bits per EC build target.
# Sources:
# - riscv64 / riscv64_thp: arch/riscv/include/asm/sparsemem.h:8 (MAX_PHYSMEM_BITS=56),
#   arch/riscv/include/asm/pgtable-64.h:72 (MAX_POSSIBLE_PHYSMEM_BITS=56)
# - ppc44x: Book-E 44x 36-bit ERPN physical addressing (PHYS_ADDR_T_64BIT on 32-bit Book-E)
# - arm_lpae: ARMv7 LPAE 40-bit physical addressing (40 - 12 = 28 PFN bits)
# - mips64: arch/mips/include/asm/sparsemem.h:15 (MAX_PHYSMEM_BITS=48)
# - mips32xpa: MIPS32 XPA ISA 40-bit physical addressing (conservative; 40 - 14 = 26 PFN bits)
# - x86_64 / arm64: 52-bit physical addressing
# - i386_pae: 36-bit PAE physical addressing
# - 32-bit non-PAE/non-LPAE targets: 32-bit physical addressing
ARCH_MAX_PHYSMEM_BITS = {
    "riscv64": 56,
    "riscv64_thp": 56,
    "rv32_abi": 34,
    "ppc44x": 36,
    "arm_lpae": 40,
    "arm": 32,
    "arm64": 52,
    "x86_64": 52,
    "i386": 32,
    "i386_pae": 36,
    "mips32": 32,
    "mips32xpa": 40,
    "mips64": 48,
    "loongarch": 48,
    "ppc32s": 32,
    "ppc8xx": 32,
    "ppc64le": 51,
    "ppc64le_hash": 51,
    "ppc64e": 46,
    "s390": 53,
    "hexagon": 32,
}

DEFAULT_PAGE_SHIFT = {
    "mips32xpa": 14,
    "ppc64le": 16,
    "ppc64le_hash": 16,
    "loongarch": 14,
}

SELF_CLEARING_PAIRS = {
    ("pte_wrprotect", "pte_write"),
    ("pmd_wrprotect", "pmd_write"),
    ("pud_wrprotect", "pud_write"),
    ("pte_mkclean", "pte_dirty"),
    ("pmd_mkclean", "pmd_dirty"),
    ("pud_mkclean", "pud_dirty"),
    ("pte_mkold", "pte_young"),
    ("pmd_mkold", "pmd_young"),
    ("pud_mkold", "pud_young"),
}

_IDLOW_RE = re.compile(r"^idlow:(?:pfn|offset):(\d+)$")


def _extract_page_shift_from_beh(beh_path: Path):
    try:
        d = json.loads(beh_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    k = d.get("K")
    if isinstance(k, dict):
        if "PAGE_SHIFT" in k and isinstance(k["PAGE_SHIFT"], int):
            return k["PAGE_SHIFT"]
        for v in k.values():
            if isinstance(v, dict) and isinstance(v.get("PAGE_SHIFT"), int):
                return v["PAGE_SHIFT"]
    return None


def load_ec_archive_index(ec_archive_dir: Path | str | None, *, rev: str | None = None):
    """Load EC `cands` indexed by `sig` plus per-build `page_shift` from `beh_*.json`.

    Accepts either:
    - a directory like `/root/work/ec_cache/r10/p_<rev12>` (or `.../df`), or
    - a direct path to `p_<rev12>.json` / `df2908090cda*.json`.
    """
    if ec_archive_dir is None:
        return {"by_sig": {}, "page_shift": {}, "archive_path": None}
    p = Path(ec_archive_dir)
    if not p.exists():
        return {"by_sig": {}, "page_shift": {}, "archive_path": None}

    json_path = None
    beh_dir = None
    if p.is_file():
        json_path = p
        cand_dir = p.parent / (rev or "df")
        if cand_dir.is_dir():
            beh_dir = cand_dir
    else:
        # Look for p_*.json or *.json in directory
        jfiles = sorted(p.glob("*.json"))
        if jfiles:
            json_path = jfiles[0]
        elif rev and (p.parent / f"{rev}*.json"):
            cands_j = sorted(p.parent.glob(f"{rev}*.json"))
            if cands_j:
                json_path = cands_j[0]
        # Look for subdir holding beh_*.json
        if any(p.glob("beh_*.json")):
            beh_dir = p
        else:
            for sub in sorted(p.iterdir()):
                if sub.is_dir() and any(sub.glob("beh_*.json")):
                    beh_dir = sub
                    break

    by_sig = {}
    if json_path and json_path.exists():
        data = json.loads(json_path.read_text(encoding="utf-8"))
        cands = data.get("cands") if isinstance(data, dict) else data
        if isinstance(cands, list):
            for c in cands:
                sig = c.get("sig")
                if sig:
                    by_sig[sig] = c

    page_shift = {}
    if beh_dir and beh_dir.exists():
        for bf in sorted(beh_dir.glob("beh_*.json")):
            bname = bf.stem[len("beh_"):]
            ps = _extract_page_shift_from_beh(bf)
            if ps is not None:
                page_shift[bname] = ps

    return {"by_sig": by_sig, "page_shift": page_shift, "archive_path": str(json_path) if json_path else None}


def _parse_sig_parts(sig: str):
    parts = sig.split("|")
    # EC|PT|func|change|observer|组合 N|构建 b1,b2...
    # EC|SW|func|截断:offset|组合 N|构建 b1,b2...
    family = parts[1] if len(parts) > 1 else ""
    func = parts[2] if len(parts) > 2 else ""
    change = parts[3] if len(parts) > 3 else ""
    observer = parts[4] if len(parts) > 4 and not parts[4].startswith("组合") else ""
    builds = []
    for pt in parts:
        if pt.startswith("构建 "):
            builds = [b.strip() for b in pt[len("构建 "):].split(",") if b.strip()]
    return {"family": family, "func": func, "change": change, "observer": observer, "builds": builds}


def evaluate_ec_row(row, *, ec_index=None, mode="v1"):
    """Evaluate a single `EC` row for A2 domain/contract suppression and evidence tiering.

    Returns None for non-EC rows or when `mode == "off"`.
    Otherwise returns dict with keys:
      - `suppressed`: bool
      - `rule_id`: str | None (E1/E2/E3 suppression rule if suppressed)
      - `reason`: str
      - `ec_tier`: str (`suppressed_domain` | `evidenced_contract` | `evidenced_side_effect` |
                        `arch_encoding_diff_only` | `no_common_consumer`)
      - `evidence_detail`: dict (exact numbers/inequality for auditability)
    """
    if mode == "off" or row.get("engine") != "EC":
        return None
    if mode != "v1":
        raise ValueError(f"Unsupported ec_domain mode: {mode!r}")

    sig = str(row.get("sig") or "")
    rule_id = row.get("rule_id")
    parsed = _parse_sig_parts(sig)
    cand = (ec_index or {}).get("by_sig", {}).get(sig) or {}
    ps_map = (ec_index or {}).get("page_shift", {})

    builds = cand.get("builds") or parsed["builds"]
    example = str(cand.get("example") or "")
    deviant = str(cand.get("example_deviant") or "")
    repro = cand.get("repro") or {}
    ev_count = len(row.get("evidence") or [])

    # ---- E1: EC-TR hardware physical-address domain check
    if rule_id == "EC-TR" and ("|截断:pfn|" in sig or "|截断:offset|" in sig):
        m = _IDLOW_RE.match(deviant)
        if m and builds:
            enc_bits = int(m.group(1))
            per_build = []
            all_covered = True
            for b in builds:
                phys_bits = ARCH_MAX_PHYSMEM_BITS.get(b)
                ps = ps_map.get(b, DEFAULT_PAGE_SHIFT.get(b, 12))
                if phys_bits is None:
                    all_covered = False
                    per_build.append({"build": b, "phys_bits": None, "page_shift": ps, "legal_pfn_bits": None, "covered": False})
                else:
                    legal_bits = phys_bits - ps
                    cov = enc_bits >= legal_bits
                    if not cov:
                        all_covered = False
                    per_build.append({
                        "build": b, "phys_bits": phys_bits, "page_shift": ps,
                        "legal_pfn_bits": legal_bits, "encoded_bits": enc_bits, "covered": cov,
                    })
            if all_covered and per_build:
                ineq = ", ".join(f"{x['build']}: {x['encoded_bits']}>={x['phys_bits']}-{x['page_shift']}={x['legal_pfn_bits']}" for x in per_build)
                return {
                    "suppressed": True,
                    "rule_id": "EC_PHYS_DOMAIN_NO_TRUNC",
                    "reason": f"硬件物理地址合法域内无截断（{ineq}），EC 退回 64 位 phys_addr_t 探针超硬件上限",
                    "ec_tier": "suppressed_domain",
                    "evidence_detail": {"per_build": per_build, "repro": repro},
                }

    # ---- E2: Linux MM PROT_NONE => present == true contract
    if (
        rule_id in ("EC-BM", "EC-BO")
        and parsed["change"] == "false→true"
        and parsed["observer"] in ("pte_present", "pmd_present", "pud_present")
        and "|PAGE_NONE|" in example
        and deviant == "const:1"
    ):
        return {
            "suppressed": True,
            "rule_id": "EC_PROTNONE_PRESENT_CONTRACT",
            "reason": f"Linux MM 契约规定 PAGE_NONE(PROT_NONE) 项满足 {parsed['observer']}==true；少数架构返回 const:1 符合契约",
            "ec_tier": "suppressed_domain",
            "evidence_detail": {"example": example, "deviant": deviant, "builds": builds},
        }

    # ---- E3: Clearing modifier postcondition already satisfied (const:0)
    if (
        rule_id == "EC-CK"
        and parsed["change"] == "改变→保持"
        and (parsed["func"], parsed["observer"]) in SELF_CLEARING_PAIRS
        and deviant == "const:0"
    ):
        return {
            "suppressed": True,
            "rule_id": "EC_CLEARING_POSTCOND_SATISFIED",
            "reason": f"清位修饰器 {parsed['func']} 后观察量 {parsed['observer']} 已恒为 const:0，满足清位后条件（仅因输入保护常量原本为 0 触发“改变→保持”）",
            "ec_tier": "suppressed_domain",
            "evidence_detail": {"example": example, "deviant": deviant, "builds": builds},
        }

    # ---- Non-suppressed EC evidence tiering (for A3 ranking; never deletes rows)
    if ev_count == 0:
        return {
            "suppressed": False,
            "rule_id": None,
            "reason": "全核未找到公共层调用点证据（len(evidence)==0），降档待查",
            "ec_tier": "no_common_consumer",
            "evidence_detail": {"ev_count": 0, "deviant": deviant, "repro": repro},
        }

    if rule_id in ("EC-CK", "EC-KC") and deviant == "const:other" and not repro:
        return {
            "suppressed": False,
            "rule_id": None,
            "reason": "仅观察到架构位编码差异（const:other 且无反例），缺少明确契约违反证据，降档待查",
            "ec_tier": "arch_encoding_diff_only",
            "evidence_detail": {"ev_count": ev_count, "example": example, "deviant": deviant, "repro": repro},
        }

    if rule_id in ("EC-TR", "EC-BO", "EC-BM"):
        return {
            "suppressed": False,
            "rule_id": None,
            "reason": "合法域内截断或明确契约方向违反（含公共消费者证据）",
            "ec_tier": "evidenced_contract",
            "evidence_detail": {"ev_count": ev_count, "example": example, "deviant": deviant, "repro": repro},
        }

    return {
        "suppressed": False,
        "rule_id": None,
        "reason": "有公共消费者证据的修改副作用（const:0/1）",
        "ec_tier": "evidenced_side_effect",
        "evidence_detail": {"ev_count": ev_count, "example": example, "deviant": deviant, "repro": repro},
    }


def annotate_ec_rows(rows, *, ec_index=None, mode="v1"):
    """Return `(annotated_rows, suppressed_entries, stats)` without mutating input rows.

    Suppressed entries are kept in `annotated_rows` with `row['ec_domain']` metadata
    (so `table.json` preserves exact row numbers), while `suppressed_entries` lists
    rows eligible to exit the active review queue.
    """
    if mode == "off":
        return list(rows), [], {"mode": "off", "ec_rows": 0, "suppressed": 0, "by_rule": {}, "by_tier": {}}

    out_rows = []
    suppressed = []
    by_rule = Counter()
    by_tier = Counter()
    ec_total = 0
    for r in rows:
        nr = copy.deepcopy(r)
        ev = evaluate_ec_row(nr, ec_index=ec_index, mode=mode)
        if ev is not None:
            ec_total += 1
            nr["ec_domain"] = ev
            by_tier[ev["ec_tier"]] += 1
            if ev["suppressed"]:
                by_rule[ev["rule_id"]] += 1
                suppressed.append({
                    "no": nr.get("no"),
                    "engine": "EC",
                    "check": nr.get("check"),
                    "rule_id": nr.get("rule_id"),
                    "file": nr.get("file"),
                    "line": nr.get("line"),
                    "func": nr.get("func"),
                    "sig": nr.get("sig"),
                    "noise_rule": ev["rule_id"],
                    "noise_reason": ev["reason"],
                })
        out_rows.append(nr)

    stats = {
        "mode": mode,
        "ec_rows": ec_total,
        "suppressed": len(suppressed),
        "by_rule": dict(sorted(by_rule.items())),
        "by_tier": dict(sorted(by_tier.items())),
    }
    return out_rows, suppressed, stats
