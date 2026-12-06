#!/usr/bin/env python3
"""Pre-registered deterministic candidate sampler (Plan 19 Round 2, blindprep_20261205).

Implements the exact frozen rules in criteria.md:
- Window: v6.12..df2908090cda (--no-merges, single parent, contains 'Fixes:')
- Blacklist: ALL rev12s and file paths previously seen in experiments (excluding sealed*)
- Compiled-matrix filter: Pool W in standard arm cc_arm.json; Pool S in union of 5-build cc_*.json
- Fixed RNG seed: 20261205
"""
from __future__ import annotations

import json
import random
import re
import subprocess
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
REPO = EXP_DIR.parents[2]
LINUX = Path("/root/repos/linux")
SEED = 20261205

W_GREP = r"phys_addr_t|dma_addr_t|resource_size_t|truncat.*32|32-bit.*truncat|LPAE|PAE|unsigned long.*u64|u64.*unsigned long"
S_GREP = r"pte_present|pmd_present|pud_present|swap_entry|is_swap_pte|pte_none|pmd_none|MAX_PAGECACHE_ORDER|flush_tlb_kernel|pmd_mkold|pte_mkdirty|pmd_dirty|non-present"


def build_blacklist() -> tuple[set[str], set[str]]:
    seen_revs: set[str] = set()
    seen_files: set[str] = set()
    for p in [REPO / "experiments/confirmed_bugs.md", REPO / "experiments/README.md"]:
        txt = p.read_text(errors="replace")
        seen_revs.update(re.findall(r"\b[0-9a-f]{12}\b", txt))
        seen_files.update(
            re.findall(r"\b(?:drivers|mm|kernel|fs|net|block|lib|include)/[A-Za-z0-9_./-]+\.[ch]\b", txt)
        )
    for p in (REPO / "experiments/case_taxonomy").glob("*/README.md"):
        if "sealed" in str(p).lower():
            continue
        txt = p.read_text(errors="replace")
        seen_revs.update(re.findall(r"\b[0-9a-f]{12}\b", txt))
    for extra in [
        REPO / "experiments/case_taxonomy/pareval_ws_20261204/README.md",
        REPO / "experiments/case_taxonomy/wdepth_rank_20261205/README.md",
        REPO / "experiments/case_taxonomy/boundary_taxonomy_20261106/README.md",
        REPO / "experiments/case_taxonomy/sidecar_audit_20261204/README.md",
    ]:
        if extra.exists():
            seen_files.update(
                re.findall(
                    r"\b(?:drivers|mm|kernel|fs|net|block|lib|include)/[A-Za-z0-9_./-]+\.[ch]\b",
                    extra.read_text(errors="replace"),
                )
            )
    return seen_revs, seen_files


def load_compiled_units() -> tuple[set[str], set[str]]:
    compiled_arm: set[str] = set()
    compiled_any: set[str] = set()
    base = Path("/root/work/anyver/97156a6c355c")
    for fn in ("cc_arm.json", "cc_arm64.json", "cc_x86_64.json", "cc_riscv.json", "cc_powerpc.json"):
        arr = json.loads((base / fn).read_text(encoding="utf-8"))
        for item in arr:
            f = item.get("file", "")
            rel = f.split("/src/", 1)[1] if "/src/" in f else f.lstrip("./")
            compiled_any.add(rel)
            if fn == "cc_arm.json":
                compiled_arm.add(rel)
    return compiled_arm, compiled_any


def extract_pool(
    grep_regex: str,
    compiled_set: set[str],
    allowed_subsys: set[str] | None,
    seen_revs: set[str],
    seen_files: set[str],
) -> list[dict]:
    fmt = "===COMMIT===%n%H%n%P%n%cs%n%s%n%b===FILES==="
    out = subprocess.check_output(
        [
            "git", "-C", str(LINUX), "log", "v6.12..df2908090cda", "--no-merges",
            "-E", f"--grep={grep_regex}", "-i", f"--format={fmt}", "--name-only",
        ],
        text=True,
        errors="replace",
    )
    items = []
    for blk in out.split("===COMMIT===\n")[1:]:
        if "===FILES===" not in blk:
            continue
        head, fpart = blk.split("===FILES===", 1)
        lines = head.splitlines()
        if len(lines) < 4:
            continue
        h = lines[0].strip()
        ps = lines[1].strip().split()
        if len(ps) != 1:
            continue
        cdate = lines[2].strip()
        subj = lines[3].strip()
        body = "\n".join(lines[4:])
        if "Fixes:" not in body and "Fixes:" not in subj:
            continue
        if h[:12] in seen_revs or ps[0][:12] in seen_revs:
            continue
        files = [x.strip() for x in fpart.splitlines() if x.strip()]
        if not files or len(files) > 3:
            continue
        if any(f.startswith("arch/") for f in files):
            continue
        if any(f in seen_files for f in files):
            continue
        c_files = [f for f in files if f.endswith(".c")]
        if not c_files or not any(f in compiled_set for f in c_files):
            continue
        subsys = c_files[0].split("/")[0]
        if allowed_subsys and subsys not in allowed_subsys:
            continue
        # Extract modified function names from git show hunk headers (@@ ... @@ func)
        diff_txt = subprocess.check_output(
            ["git", "-C", str(LINUX), "show", "--format=", "--unified=2", h],
            text=True,
            errors="replace",
        )
        funcs = []
        for dl in diff_txt.splitlines():
            if dl.startswith("@@ "):
                m = re.search(r"@@\s+[^@]+\s+@@\s*(.*)", dl)
                if m:
                    ctx = m.group(1).strip()
                    fm = re.search(r"([A-Za-z_]\w*)\s*\(", ctx)
                    if fm and fm.group(1) not in funcs:
                        funcs.append(fm.group(1))
        items.append({
            "fix_rev": h,
            "fix_rev12": h[:12],
            "parent_rev": ps[0],
            "parent_rev12": ps[0][:12],
            "commit_date": cdate,
            "subsystem": subsys,
            "files": files,
            "hunk_funcs": funcs,
            "subject": subj,
            "body": body.strip(),
            "diff": diff_txt[:4000],
        })
    # Sort canonically by fix_rev before fixed-seed shuffle for 100% determinism
    items.sort(key=lambda x: x["fix_rev"])
    rng = random.Random(SEED)
    rng.shuffle(items)
    for idx, it in enumerate(items):
        it["shuffle_idx"] = idx
    return items


def main() -> int:
    seen_revs, seen_files = build_blacklist()
    compiled_arm, compiled_any = load_compiled_units()
    pool_w = extract_pool(W_GREP, compiled_arm, None, seen_revs, seen_files)
    pool_s = extract_pool(S_GREP, compiled_any, {"mm", "kernel", "fs"}, seen_revs, seen_files)

    out_p = EXP_DIR / "out" / "shuffled_pools.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(
        json.dumps(
            {
                "seed": SEED,
                "blacklist_revs": len(seen_revs),
                "blacklist_files": len(seen_files),
                "pool_w_count": len(pool_w),
                "pool_s_count": len(pool_s),
                "pool_w": pool_w,
                "pool_s": pool_s,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {out_p}: pool_w={len(pool_w)}, pool_s={len(pool_s)}")
    for name, pool in (("POOL_W", pool_w), ("POOL_S", pool_s)):
        print(f"\n=== {name} (seed={SEED}, sequential order) ===")
        for it in pool:
            print(f"  [{it['shuffle_idx']:2d}] {it['fix_rev12']} (par {it['parent_rev12']}) {it['commit_date']} [{it['subsystem']}] {it['files']} | {it['subject']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
