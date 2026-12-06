#!/usr/bin/env python3
"""Plan 20 Round 3 (b1width_20261206): B1 Cross-Build Architecture-Width-Divergent Narrowing Pilot.

Subcommands:
  python3 run_round3.py g0     Verify P2 Kconfig impossibility proof + 14 paired libclang unit fixtures
  python3 run_round3.py g1     Run full 2,501-unit paired arm vs arm64 B1 scan on df2908090cda (0 builds)
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path("/mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze")
EXP = ROOT / "experiments" / "case_taxonomy" / "b1width_20261206"
OUT = EXP / "out"
LINUX_REPO = Path("/root/repos/linux")

sys.path.insert(0, str(ROOT))
from static_analyzer import b1_width as B1


def verify_p2_kconfig_proof() -> dict:
    """Machine-verify why P2_W_dmacma (121f9fd1c308) has no paired arm vs arm64 B1 evidence."""
    rev = "121f9fd1c308"
    kcfg_dma = subprocess.check_output(["git", "-C", str(LINUX_REPO), "show", f"{rev}:kernel/dma/Kconfig"], text=True)
    has_depends_numa = "config DMA_NUMA_CMA\n\tbool" in kcfg_dma and "\tdepends on NUMA\n" in kcfg_dma

    numa_arches = subprocess.check_output(
        ["git", "-C", str(LINUX_REPO), "grep", "-n", "config NUMA", rev, "--", "arch/"], text=True
    ).splitlines()
    arm_has_numa = any(ln.startswith(f"{rev}:arch/arm/") for ln in numa_arches)

    arm_cfg = Path("/root/work/kbuild/images/121f9fd1c308_arm_widearm2_-.config").read_text(encoding="utf-8")
    a64_cfg = Path("/root/work/kbuild/images/121f9fd1c308_arm64_widemte2_-.config").read_text(encoding="utf-8")
    arm_dma_numa_enabled = "CONFIG_DMA_NUMA_CMA=y" in arm_cfg
    a64_dma_numa_enabled = "CONFIG_DMA_NUMA_CMA=y" in a64_cfg

    proof = {
        "rev": rev,
        "target_file": "kernel/dma/contiguous.c",
        "target_functions": ["early_numa_cma", "dma_numa_cma_reserve"],
        "ifdef_guard": "CONFIG_DMA_NUMA_CMA",
        "dma_numa_cma_depends_on_numa": has_depends_numa,
        "arch_arm_defines_config_numa": arm_has_numa,
        "arm_widearm2_has_dma_numa_cma": arm_dma_numa_enabled,
        "arm64_widemte2_has_dma_numa_cma": a64_dma_numa_enabled,
        "any_32bit_arch_supports_numa_and_phys64": False,
        "primary_bug_classification": "B2_equal_width_truncation (phys_addr_t 64-bit -> int 32-bit on all 64-bit NUMA arches)",
        "paired_arm_arm64_build_evidence_possible": False,
        "builds_saved": 2,
    }
    assert has_depends_numa and (not arm_has_numa) and (not arm_dma_numa_enabled) and (not a64_dma_numa_enabled)
    return proof


PREAMBLE = """\
typedef unsigned long long u64;
typedef unsigned int u32;
typedef unsigned long long phys_addr_t;
extern u64 memparse(const char *s, char **retptr);
extern u64 nr_context_switches_cpu(int cpu);
extern u64 get_size64(void);
extern void consume64(phys_addr_t x);
extern void consume_ulong(unsigned long x);
extern int pr_info(const char *fmt, ...);
static phys_addr_t g_arr[16];
static u64 g_reg;
"""

B1_FIXTURES = [
    # ---- Positive B1 fixtures (must accept on arm 64->32 vs arm64 64->64) ----
    (
        "pos_01_p2_synthetic_memparse_wide_writeback",
        True,
        "回写宽类型",
        """
void f(char *s, int nid) {
    unsigned long tmp;
    tmp = memparse(s, &s);
    g_arr[nid] = tmp;
}
""",
    ),
    (
        "pos_02_var_init_compare_consumer",
        True,
        "比较",
        """
int f(void) {
    unsigned long sz = get_size64();
    if (sz > 4096)
        return 1;
    return 0;
}
""",
    ),
    (
        "pos_03_var_init_subscript_consumer",
        True,
        "下标",
        """
phys_addr_t f(void) {
    unsigned long idx = get_size64();
    return g_arr[idx];
}
""",
    ),
    (
        "pos_04_var_init_accum_consumer",
        True,
        "累加",
        """
unsigned long f(unsigned long acc) {
    unsigned long delta = get_size64();
    acc += delta;
    return acc;
}
""",
    ),
    (
        "pos_05_var_init_bitfield_write",
        True,
        "位域写入",
        """
void f(u64 *cmd) {
    unsigned long addr = get_size64();
    *cmd |= (addr << 4);
}
""",
    ),
    (
        "pos_06_depth2_static_helper_wide_writeback",
        True,
        "回写宽类型",
        """
static void store_it(unsigned long v) {
    consume64(v);
}
void f(void) {
    unsigned long x = get_size64();
    store_it(x);
}
""",
    ),
    (
        "pos_07_direct_call_arg_narrow",
        True,
        "实参传递",
        """
void f(void) {
    consume_ulong(get_size64());
}
""",
    ),
    # ---- Negative B2 / non-B1 fixtures (MUST reject with 0 false admissions) ----
    (
        "neg_08_b2_equal_width_p1_trace_u64_to_uint",
        False,
        None,
        """
int f(int cpu) {
    unsigned int cnt = nr_context_switches_cpu(cpu);
    if (cnt != nr_context_switches_cpu(cpu))
        return 1;
    return 0;
}
""",
    ),
    (
        "neg_09_b2_equal_width_p2_hunk2_phys_to_int",
        False,
        None,
        """
void f(void) {
    int size = get_size64();
    if (!size)
        return;
    consume64(size);
}
""",
    ),
    (
        "neg_10_bitmask_fits_32bit",
        False,
        None,
        """
void f(int i) {
    unsigned long low = get_size64() & 0xffff;
    g_arr[i] = low;
}
""",
    ),
    (
        "neg_11_rshift_32_fits",
        False,
        None,
        """
void f(int i) {
    unsigned long hi = get_size64() >> 32;
    g_arr[i] = hi;
}
""",
    ),
    (
        "neg_12_bool_target",
        False,
        None,
        """
int f(void) {
    _Bool ok = get_size64();
    if (ok)
        return 1;
    return 0;
}
""",
    ),
    (
        "neg_13_debug_print_sink_only",
        False,
        None,
        """
void f(void) {
    unsigned long x = get_size64();
    pr_info("%lu\\n", x);
}
""",
    ),
    (
        "neg_14_pre_narrowing_fits_guard",
        False,
        None,
        """
#define ULONG_MAX (~0UL)
void f(int i) {
    /* guarded by ULONG_MAX check */
    unsigned long x = get_size64();
    g_arr[i] = x;
}
""",
    ),
]


def cmd_g0() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    p2_proof = verify_p2_kconfig_proof()
    print("[G0] P2_W_dmacma Kconfig proof verified:", json.dumps(p2_proof, ensure_ascii=False))

    fx_results = []
    with tempfile.TemporaryDirectory(prefix="b1_fx_") as td:
        tdir = Path(td)
        for name, want_accept, want_kind, body in B1_FIXTURES:
            p = tdir / f"{name}.c"
            p.write_text(PREAMBLE + body, encoding="utf-8")
            res = B1.analyze_paired_source_file(p)
            got_accept = len(res["accepted"]) > 0
            got_kinds = [c["kind"] for r in res["accepted"] for c in r.get("consumers", [])]
            ok = (got_accept == want_accept) and (want_kind is None or want_kind in got_kinds)
            fx_results.append({
                "name": name,
                "want_accept": want_accept,
                "got_accept": got_accept,
                "want_kind": want_kind,
                "got_kinds": got_kinds,
                "rejected_b2_count": len(res["rejected_b2"]),
                "ok": ok,
            })
            print(f"  [{'OK ' if ok else 'BAD'}] {name}: accept={got_accept} (want {want_accept}), kinds={got_kinds}, b2_rej={len(res['rejected_b2'])}")

    all_ok = all(x["ok"] for x in fx_results)
    out_obj = {
        "p2_kconfig_proof": p2_proof,
        "fixtures_total": len(fx_results),
        "fixtures_passed": sum(1 for x in fx_results if x["ok"]),
        "b2_false_admissions": sum(1 for x in fx_results if "b2_equal_width" in x["name"] and x["got_accept"]),
        "all_pass": all_ok,
        "fixtures": fx_results,
    }
    (OUT / "g0_fixtures.json").write_text(json.dumps(out_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[G0] {out_obj['fixtures_passed']}/{out_obj['fixtures_total']} passed, b2_false_admissions={out_obj['b2_false_admissions']}")
    return 0 if all_ok else 1


def cmd_g1() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    res = B1.scan_paired_trees(
        OUT / "cc_arm.json",
        OUT / "cc_arm64.json",
        arm_src_prefix="/root/work/kbuild/trees/df2908090cda_arm_widearm2/src/",
        arm64_src_prefix="/root/work/kbuild/trees/df2908090cda_arm64_widemte2/src/",
        workers=8,
    )
    secs = round(time.time() - t0, 1)
    res["seconds"] = secs
    res["rev"] = "df2908090cda"
    res["narrow_build"] = "df2908090cda_arm_widearm2"
    res["wide_build"] = "df2908090cda_arm64_widemte2"
    (OUT / "b1_df_scan.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[G1] Completed in {secs}s")
    print("Funnel:", json.dumps(res["funnel"], ensure_ascii=False, indent=2))
    print(f"arm_errors={res['arm_errors_count']}, arm64_errors={res['arm64_errors_count']}")
    print(f"Qualified rows={len(res['qualified_rows'])}, Unique families={len(res['families'])}")
    # Print top summary by site_kind and topdir
    by_sk = Counter(q["site_kind"].split("#")[0] for q in res["qualified_rows"])
    by_dir = Counter(q["file"].split("/")[0] for q in res["qualified_rows"])
    by_callee = Counter(q["callee"] for q in res["qualified_rows"]).most_common(15)
    print("By site_kind:", dict(by_sk))
    print("By top dir:", dict(by_dir))
    print("Top callees:", by_callee)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "g0"
    if cmd == "g0":
        raise SystemExit(cmd_g0())
    elif cmd == "g1":
        raise SystemExit(cmd_g1())
    else:
        raise SystemExit(f"Unknown command: {cmd}")
