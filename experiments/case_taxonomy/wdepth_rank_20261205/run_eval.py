#!/usr/bin/env python3
"""wdepth_rank_20261205: Verification runner for WS consumer depth<=3 + bitwise-write & ranker T3 WS fix.

Subcommands:
    python3 run_eval.py g0       All legacy fixtures + 12 new pure fixtures + legacy 0-diff
    python3 run_eval.py g1_df    Full-tree arm & i386 WS scan on df2908090cda (0 builds) + diff
    python3 run_eval.py g2_cd4a  Build 3 trees for cd4a3ced4d1c, re-scan arm WS, diff, and clean
    python3 run_eval.py g3_rank  5-version ranker & equal-budget evaluation (0 Kimi calls)
    python3 run_eval.py g4       Frozen refs, criteria SHA, disk, linux tree & code_sha256
"""
from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO_ROOT = EXP_DIR.parents[2]
sys.path.insert(0, str(REPO_ROOT))

from static_analyzer import pipeline as PL  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402
from static_analyzer import ws_consumer as WC  # noqa: E402

LINUX_GIT = Path("/root/repos/linux")
KBUILD_ROOT = Path("/root/work/kbuild")
ANYVER_ROOT = Path("/root/work/anyver")
TASK4_ROOT = Path("/root/work/task4")
OUT = EXP_DIR / "out"
LOGS = EXP_DIR / "logs"

DF_REV = "df2908090cda"
DF_FULL = "df2908090cda368b01ff43709f51890076c56157"
ENV = dict(os.environ, PATH="/usr/lib/llvm-18/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")

CACHE_DIR = CT / "preassign_20261204" / "out" / "cache"
EXTRA_CACHES = (
    CT / "recvmain_20261203" / "out" / "cache",
    CT / "recvrole5_20261203" / "out" / "cache",
    CT / "recvrole4_20261203" / "out" / "cache",
    CT / "recvrole3_20261203" / "out" / "cache",
    CT / "recvrole2_20261203" / "out" / "cache",
)
NORM_CACHE_DIR = CT / "pareval_ws_20261204" / "out" / "_norm_cache"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def df_free_str() -> str:
    out = subprocess.check_output(["df", "-h", "/"], text=True).splitlines()[-1].split()
    return out[3] if len(out) >= 4 else "?"


def save_result(key: str, val: object) -> None:
    p = EXP_DIR / "result.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d[key] = val
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def tkey(t: dict) -> tuple:
    return (t.get("F"), t.get("line"), t.get("col"), t.get("iface"), t.get("mode"), t.get("arg"))


def load_wfix_enhanced(out_dir: Path):
    """Read-only import wfix, redirect ALL outputs to out_dir, and install ws_consumer(max_depth=3)."""
    sys.path.insert(0, str(CT / "wfix_20261129"))
    import wfix as WF  # noqa: E402

    W, S, V, X, W32 = WF.W, WF.S, WF.X.V, WF.X, WF.W32
    out_dir.mkdir(parents=True, exist_ok=True)
    W32.redirect(out_dir)
    X.HERE = out_dir
    WF.HERE = out_dir
    S.BUILDS.clear()
    WF.CALLERS.clear()
    WF.STATS.clear()
    X.STATS.clear()
    WC.install_ws_consumer(W, max_depth=3)
    return WF, W, S, V, X, W32


# ------------------------------------------------------------------ G0: Pure fixtures & legacy 0-diff
WS_NEW_FIXTURES = [
    (
        "depth2_its_mask_encode_or_assign",
        "候选",
        "位域写入",
        "T-up",
        "virt_to_phys",
        """
static void mask_enc(u64 *raw, u64 val, int l) {
    u64 m = 0xffffffffULL << l;
    *raw &= ~m;
    *raw |= (val << l) & m;
}
static void enc_itt(u64 *cmd, u64 addr) {
    mask_enc(&cmd[2], addr >> 8, 8);
}
void f(void *p, u64 *cmd) {
    unsigned long a = virt_to_phys(p); /*@*/
    enc_itt(cmd, a);
}
""",
    ),
    (
        "depth3_three_hops_or_assign",
        "候选",
        "位域写入",
        "T-up",
        "virt_to_phys",
        """
static void h3(u64 *raw, u64 v) { *raw |= (v << 4) & 0xffff0ULL; }
static void h2(u64 *raw, u64 v) { h3(raw, v >> 4); }
static void h1(u64 *raw, u64 v) { h2(raw, v); }
void f(void *p, u64 *cmd) {
    unsigned long a = virt_to_phys(p); /*@*/
    h1(cmd, a);
}
""",
    ),
    (
        "depth2_plain_assign_bitencoded_mem",
        "候选",
        "位域写入",
        "T-up",
        "virt_to_phys",
        """
struct cmd { u64 word[4]; };
static void write_word(struct cmd *c, u64 v) {
    c->word[2] = (c->word[2] & 0xffULL) | ((v >> 8) << 8);
}
static void enc(struct cmd *c, u64 a) { write_word(c, a); }
void f(void *p, struct cmd *c) {
    unsigned long a = virt_to_phys(p); /*@*/
    enc(c, a);
}
""",
    ),
    (
        "depth1_arith_plus_eq_stays_accum",
        "候选",
        "累加",
        "T-up",
        "get64",
        """
static void add_stat(u64 *tot, u64 d) { *tot += d; }
void f(u64 *tot) {
    unsigned long a = get64(); /*@*/
    add_stat(tot, a);
}
""",
    ),
    (
        "neg_local_var_shift_stays_breakpoint",
        "断点",
        "断点",
        "T-up",
        "virt_to_phys",
        """
static void dead_local(u64 v) {
    u64 tmp;
    tmp = (v << 8) & 0xffff00ULL;
    (void)tmp;
}
void f(void *p) {
    unsigned long a = virt_to_phys(p); /*@*/
    dead_local(a);
}
""",
    ),
    (
        "neg_external_printk_stays_breakpoint",
        "断点",
        "断点",
        "T-up",
        "virt_to_phys",
        """
extern int _printk(const char *fmt, ...);
void f(void *p) {
    _printk("%lx\\n", (unsigned long)virt_to_phys(p)); /*@*/
}
""",
    ),
    (
        "neg_depth4_exceeds_max_depth3",
        "断点",
        "断点",
        "T-up",
        "virt_to_phys",
        """
static void h4(u64 *raw, u64 v) { *raw |= (v << 4) & 0xffff0ULL; }
static void h3(u64 *raw, u64 v) { h4(raw, v); }
static void h2(u64 *raw, u64 v) { h3(raw, v); }
static void h1(u64 *raw, u64 v) { h2(raw, v); }
void f(void *p, u64 *cmd) {
    unsigned long a = virt_to_phys(p); /*@*/
    h1(cmd, a);
}
""",
    ),
    (
        "neg_mutual_recursion_cycle_safe",
        "断点",
        "断点",
        "T-up",
        "virt_to_phys",
        """
static void rb(u64 v);
static void ra(u64 v) { rb(v); }
static void rb(u64 v) { ra(v); }
void f(void *p) {
    unsigned long a = virt_to_phys(p); /*@*/
    ra(a);
}
""",
    ),
    (
        "tdown_depth2_bitfield_write",
        "候选",
        "位域写入",
        "T-down",
        "enc_down",
        """
static void inner_w(u64 *reg, unsigned long v) { *reg |= (v << 8) & 0xffffff00ULL; }
static void enc_down(u64 *reg, unsigned long val) { inner_w(reg, val); }
void f(u64 *reg) {
    u64 big = get64();
    enc_down(reg, big); /*@*/
}
""",
    ),
]


def cmd_g0() -> None:
    # 1. Legacy 18 polarity + 91 sacore4 fixtures
    spec_cp = importlib.util.spec_from_file_location("_ro_cp", str(CT / "condpol_20261204" / "run_condpol.py"))
    mod_cp = importlib.util.module_from_spec(spec_cp)
    spec_cp.loader.exec_module(mod_cp)
    n_pol, pol_fail = mod_cp._run_polarity_fixtures()
    assert not pol_fail, f"polarity fixtures failed: {pol_fail}"

    spec4 = importlib.util.spec_from_file_location("_ro_v4", str(CT / "sacore4_20261204" / "verify.py"))
    mod4 = importlib.util.module_from_spec(spec4)
    spec4.loader.exec_module(mod4)
    mod4.save = lambda _k, _v: None
    mod4.g0()

    # 2. Legacy wfix selftest under enhanced ws_consumer
    g0_dir = OUT / "_g0_wfix"
    if g0_dir.exists():
        shutil.rmtree(g0_dir)
    WF, W, S, _V, _X, _W32 = load_wfix_enhanced(g0_dir)
    WF.selftest()
    wfix_g0 = json.loads((g0_dir / "result.json").read_text(encoding="utf-8"))["G0"]
    assert wfix_g0["pass"], f"wfix selftest failed under ws_consumer: {wfix_g0}"

    # 3. 9 new WS consumer pure fixtures
    fd = g0_dir / "new_ws_fixtures"
    fd.mkdir(parents=True, exist_ok=True)
    pre = "typedef unsigned long long u64;\nextern u64 get64(void);\nextern u64 virt_to_phys(void *p);\n"
    ws_results = []
    for i, (name, want_verdict, want_kind, mode, iface, body) in enumerate(WS_NEW_FIXTURES):
        src = pre + body
        p = fd / f"ws_{i:02d}_{name}.c"
        p.write_text(src, encoding="utf-8")
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        # arm (32-bit unsigned long, LPAE 36-bit virt_to_phys) vs x86_64 (64-bit unsigned long)
        N = S.fixture_side("arm", p, "f", iface, mode, line)
        Wd = S.fixture_side("x86_64", p, "f", iface, mode, line)
        v, why = S.judge(N, Wd)
        cons = N.get("consumers") or []
        kinds = [c.get("kind") for c in cons]
        ok = (v == want_verdict) and (want_kind in kinds)
        ws_results.append({
            "name": name, "want_verdict": want_verdict, "got_verdict": v,
            "want_kind": want_kind, "got_kinds": kinds, "why": why,
            "vias": [c.get("via") for c in cons if c.get("via")], "ok": ok,
        })
        print(f"  [{'OK ' if ok else 'BAD'}] {name}: verdict={v}, kinds={kinds}, via={[c.get('via') for c in cons if c.get('via')]}")

    # 4. 3 new ranker pure fixtures (T3 WS ordering + legacy 0-diff vs condpol + T1 invariance)
    synth_rows = [
        {"no": 1, "engine": "P1", "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 2}], "evidence": []},
        {"no": 2, "engine": "P1", "path": {"outcome": "已证明满足"}, "properties": [{"n_need": 0}], "evidence": []},
        {"no": 3, "engine": "P1", "path": {"outcome": "未知"}, "properties": [{"n_need": 0}], "evidence": []},
        {"no": 4, "engine": "P1", "path": {"outcome": "未找到保护"}, "properties": [{"n_need": 0}], "evidence": []},
        {"no": 5, "engine": "WS", "各架构的处理": {"状态": "部分"}, "properties": [], "evidence": [{"mode": "i386am"}]},
        {"no": 6, "engine": "WS", "各架构的处理": {"状态": "有"}, "properties": [], "evidence": [{"mode": "arm"}]},
    ]
    rk_v2 = RK.rank_table(synth_rows, ws_t3_mode="v2")
    order_v2 = [x["no"] for x in rk_v2["ranked"]]
    # Expected order: T1=[1], then T3 unprot=0: WS measured [6] before P1 unprot [4],
    # then T3 unprot=1: WS inferred [5] before P1 unknown [3], then T3 unprot=2: P1 proved [2]
    rk_synth_ok = order_v2 == [1, 6, 4, 5, 3, 2]

    # Legacy 0-diff vs condpol_20261204/out/ranked_queue.json
    cp_tbl = TU.jload(CT / "condpol_20261204" / "out" / "table.json")
    cp_rk_old = TU.jload(CT / "condpol_20261204" / "out" / "ranked_queue.json")
    cp_rk_leg = RK.rank_table(cp_tbl["rows"], known_bugs=mod_cp.DF_KNOWN_BUGS, ws_t3_mode="legacy")
    cp_leg_ok = cp_rk_leg == cp_rk_old

    # v2 on condpol preserves T1/T2a/T2b 100% identically
    cp_rk_v2 = RK.rank_table(cp_tbl["rows"], known_bugs=mod_cp.DF_KNOWN_BUGS, ws_t3_mode="v2")
    cp_t12_ok = (
        cp_rk_v2["t1_nos"] == cp_rk_old["t1_nos"]
        and cp_rk_v2["t2a_nos"] == cp_rk_old["t2a_nos"]
        and cp_rk_v2["t2b_nos"] == cp_rk_old["t2b_nos"]
        and cp_rk_v2["t1_matches_orig_priority_rows"] is True
    )

    rank_results = [
        {"name": "ranker_synth_ws_measured_before_unprot_and_inferred", "got_order": order_v2, "ok": rk_synth_ok},
        {"name": "ranker_legacy_0diff_vs_condpol", "ok": cp_leg_ok},
        {"name": "ranker_v2_preserves_condpol_T1_T2a_T2b", "ok": cp_t12_ok},
    ]
    for r in rank_results:
        print(f"  [{'OK ' if r['ok'] else 'BAD'}] {r['name']}")

    g0_res = {
        "legacy_polarity_fixtures": n_pol,
        "legacy_sacore4_fixtures_ok": True,
        "legacy_wfix_selftest_pass": bool(wfix_g0["pass"]),
        "new_ws_fixtures_total": len(ws_results),
        "new_ws_fixtures_passed": sum(1 for x in ws_results if x["ok"]),
        "new_ranker_fixtures_total": len(rank_results),
        "new_ranker_fixtures_passed": sum(1 for x in rank_results if x["ok"]),
        "ws_fixtures": ws_results,
        "ranker_fixtures": rank_results,
        "pass": (
            bool(wfix_g0["pass"])
            and all(x["ok"] for x in ws_results)
            and all(x["ok"] for x in rank_results)
        ),
    }
    save_result("G0", g0_res)
    print("G0 PASS:", g0_res["pass"])
    if not g0_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G1: Full-tree df2908090cda arm + i386 WS scan (0 builds)
def diff_tasks(old_path: Path, new_path: Path, mode: str) -> dict:
    old_all = json.loads(gzip.open(old_path, "rt", encoding="utf-8").read())
    new_all = json.loads(gzip.open(new_path, "rt", encoding="utf-8").read())
    if mode == "arm":
        old_n = [t for t in old_all if t.get("state") == "窄化"]
        new_n = [t for t in new_all if t.get("state") == "窄化"]
    else:
        old_n, new_n = old_all, new_all

    om = {tkey(t): t for t in old_n}
    nm = {tkey(t): t for t in new_n}
    old_cands = {k for k, t in om.items() if t.get("verdict") == "候选"}
    new_cands = {k for k, t in nm.items() if t.get("verdict") == "候选"}

    added = []
    for k in sorted(new_cands - old_cands):
        nt = nm[k]
        ot = om.get(k) or {}
        nn = nt.get("narrow") or {}
        added.append({
            "F": nt.get("F"),
            "line": nt.get("line"),
            "col": nt.get("col"),
            "iface": nt.get("iface"),
            "mode": nt.get("mode"),
            "arg": nt.get("arg"),
            "old_verdict": ot.get("verdict"),
            "old_why": ot.get("why"),
            "new_verdict": nt.get("verdict"),
            "new_why": nt.get("why"),
            "src_type": nn.get("src_type"),
            "dst_type": nn.get("dst_type"),
            "src_text": nn.get("src_text"),
            "reach": (nn.get("reach") or {}).get("verdict"),
            "consumers": nn.get("consumers"),
            "wide": nt.get("wide"),
        })

    lost = []
    for k in sorted(old_cands - new_cands):
        ot = om[k]
        nt = nm.get(k) or {}
        lost.append({
            "F": ot.get("F"), "line": ot.get("line"), "iface": ot.get("iface"),
            "mode": ot.get("mode"), "arg": ot.get("arg"),
            "old_why": ot.get("why"), "new_verdict": nt.get("verdict"), "new_why": nt.get("why"),
        })

    verdict_changes = Counter()
    for k in om.keys() & nm.keys():
        ov, nv = om[k].get("verdict"), nm[k].get("verdict")
        if ov != nv:
            verdict_changes[f"{ov}->{nv}"] += 1

    return {
        "mode": mode,
        "old_narrowed": len(old_n),
        "new_narrowed": len(new_n),
        "old_candidates": len(old_cands),
        "new_candidates": len(new_cands),
        "added_count": len(added),
        "lost_count": len(lost),
        "verdict_changes": dict(sorted(verdict_changes.items())),
        "added": added,
        "lost": lost,
    }


def cmd_g1_df() -> None:
    df_out = OUT / "df_ws"
    diffs = {}
    for mode in ("arm", "i386"):
        t0 = time.time()
        mdir = df_out / mode
        if mdir.exists():
            shutil.rmtree(mdir)
        WF, W, S, V, X, _W32 = load_wfix_enhanced(mdir)
        W.REC = TASK4_ROOT
        S.REC = TASK4_ROOT
        W.REV = DF_FULL
        W.WIDES = ("x86_64", "arm64", "riscv", "powerpc")
        if mode == "arm":
            S.scan()
        else:
            V.I386 = Path("/root/work/wtrange/i386")
            V.ROOT = str(LINUX_GIT) + "/"
            V.is_boundary = X.ORIG_BOUNDARY
            V.B = None
            V.scan()
        secs = round(time.time() - t0, 1)
        old_p = CT / "wfix_20261129" / "out" / mode / "tasks.json.gz"
        new_p = mdir / "tasks.json.gz"
        d = diff_tasks(old_p, new_p, mode)
        d["seconds"] = secs
        d["new_tasks_sha256"] = sha256_file(new_p)
        diffs[mode] = d
        print(
            f"[g1_df/{mode}] {secs}s: old_cands={d['old_candidates']} new_cands={d['new_candidates']} "
            f"added={d['added_count']} lost={d['lost_count']} changes={d['verdict_changes']}",
            flush=True,
        )
        for a in d["added"]:
            print(f"   +ADDED {a['mode']} {a['F']}:{a['line']} {a['iface']} ({a['src_type']}->{a['dst_type']}) | old={a['old_verdict']} | new={a['new_why']}")

    TU.jdump(diffs, df_out / "diff_vs_wfix.json")
    g1_res = {
        "arm": {k: v for k, v in diffs["arm"].items() if k not in ("added", "lost")},
        "i386": {k: v for k, v in diffs["i386"].items() if k not in ("added", "lost")},
        "total_added": diffs["arm"]["added_count"] + diffs["i386"]["added_count"],
        "total_lost": diffs["arm"]["lost_count"] + diffs["i386"]["lost_count"],
        "added_items": diffs["arm"]["added"] + diffs["i386"]["added"],
        "pass_no_loss": (diffs["arm"]["lost_count"] == 0 and diffs["i386"]["lost_count"] == 0),
    }
    save_result("G1_scan", g1_res)
    print("[g1_df] DONE; total_added=", g1_res["total_added"], "total_lost=", g1_res["total_lost"])


# ------------------------------------------------------------------ G2: cd4a3ced4d1c 3 builds + arm WS re-scan + clean
def cmd_g2_cd4a() -> None:
    r12 = "cd4a3ced4d1c"
    LOGS.mkdir(parents=True, exist_ok=True)
    needed = [("arm", "widearm2"), ("arm64", "widemte2"), ("x86_64", "wide2")]
    kb_py = REPO_ROOT / "tools" / "kbuild" / "kbuild.py"
    build_log = []

    try:
        for arch, prof in needed:
            t = KBUILD_ROOT / "trees" / f"{r12}_{arch}_{prof}"
            t0 = time.time()
            cmd = ["python3", str(kb_py), "get", r12, arch, prof]
            if not (t / "out" / ".config").exists():
                cmd.append("--force")
            with (LOGS / f"{r12}_kbuild_{arch}.log").open("w") as lf:
                rc = subprocess.run(cmd, env=ENV, stdout=lf, stderr=subprocess.STDOUT).returncode
            secs = round(time.time() - t0)
            ncmd = len(list((t / "out").rglob("*.o.cmd"))) if (t / "out").exists() else 0
            rec = {"arch": arch, "prof": prof, "rc": rc, "seconds": secs, "cmd_files": ncmd}
            build_log.append(rec)
            print(f"[g2_cd4a/build] {rec}", flush=True)
            if rc != 0 or ncmd < 200:
                raise SystemExit(f"Build failed for {r12}/{arch}: {rec}")

        # Re-scan cd4a3ced4d1c arm WS using enhanced ws_consumer (max_depth=3)
        mdir = OUT / "cd4a3ced4d1c" / "ws" / "arm"
        if mdir.exists():
            shutil.rmtree(mdir)
        t0 = time.time()
        WF, W, S, _V, _X, _W32 = load_wfix_enhanced(mdir)
        rec_dir = ANYVER_ROOT / r12
        W.REC = rec_dir
        S.REC = rec_dir
        W.REV = DF_FULL  # keeps G5 checking /root/repos/linux untouched
        # We pre-verified 100% of cd4a arm narrowed tasks' wide builds live in x86_64 + arm64 (0 in riscv/powerpc)
        W.WIDES = ("x86_64", "arm64")
        S.scan()
        scan_secs = round(time.time() - t0, 1)

        # Copy untouched same-version i386 WS tasks so ws_merge(ws_profile="lite") has both arm & i386
        i386_dst = OUT / "cd4a3ced4d1c" / "ws" / "i386"
        i386_dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(
            CT / "pareval_ws_20261204" / "out" / r12 / "ws" / "i386" / "tasks.json.gz",
            i386_dst / "tasks.json.gz",
        )

        old_p = CT / "pareval_ws_20261204" / "out" / r12 / "ws" / "arm" / "tasks.json.gz"
        new_p = mdir / "tasks.json.gz"
        d = diff_tasks(old_p, new_p, "arm")
        d["seconds"] = scan_secs
        d["new_tasks_sha256"] = sha256_file(new_p)
        TU.jdump(d, OUT / "cd4a3ced4d1c" / "diff_vs_round3.json")

        # Inspect all 4 irq-gic-v3-its.c sites
        new_tasks = json.loads(gzip.open(new_p, "rt", encoding="utf-8").read())
        gic_sites = []
        for t in new_tasks:
            if "irq-gic-v3-its.c" in (t.get("F") or ""):
                nn = t.get("narrow") or {}
                gic_sites.append({
                    "F": t["F"], "line": t["line"], "iface": t["iface"], "mode": t["mode"],
                    "verdict": t["verdict"], "why": t["why"],
                    "src_type": nn.get("src_type"), "dst_type": nn.get("dst_type"),
                    "reach": (nn.get("reach") or {}).get("verdict"),
                    "consumers": nn.get("consumers"),
                    "wide": t.get("wide"),
                })
        gic_sites.sort(key=lambda x: x["line"])

        gic_by_line = {x["line"]: x["verdict"] for x in gic_sites}
        gic_3_hit = (
            gic_by_line.get(715) == "候选"
            and gic_by_line.get(904) == "候选"
            and gic_by_line.get(916) == "候选"
        )
        gic_printk_bp = gic_by_line.get(2480) == "断点"

        print(f"[g2_cd4a/scan] {scan_secs}s: old_cands={d['old_candidates']} new_cands={d['new_candidates']} added={d['added_count']} lost={d['lost_count']}")
        for g in gic_sites:
            print(f"   GIC L{g['line']} {g['F']}: verdict={g['verdict']} | {g['why']}")
        for a in d["added"]:
            print(f"   +ADDED {a['mode']} {a['F']}:{a['line']} {a['iface']} | old={a['old_verdict']} | new={a['new_why']}")

    finally:
        # Always clean the 3 build trees & pristine copy
        before = df_free_str()
        removed = []
        for arch, prof in needed:
            t = KBUILD_ROOT / "trees" / f"{r12}_{arch}_{prof}"
            if t.exists():
                shutil.rmtree(t)
                removed.append(str(t))
        prist = KBUILD_ROOT / "pristine" / r12
        if prist.exists():
            shutil.rmtree(prist)
            removed.append(str(prist))
        after = df_free_str()
        clean_rec = {"before_free": before, "after_free": after, "removed": removed}
        TU.jdump(clean_rec, OUT / "cd4a3ced4d1c" / "clean.json")
        print(f"[g2_cd4a/clean] {clean_rec}", flush=True)

    g2_res = {
        "builds": build_log,
        "builds_count": len(build_log),
        "clean": clean_rec,
        "old_candidates": d["old_candidates"],
        "new_candidates": d["new_candidates"],
        "added_count": d["added_count"],
        "lost_count": d["lost_count"],
        "verdict_changes": d["verdict_changes"],
        "gic_sites": gic_sites,
        "gic_3_cmd_sites_candidate": gic_3_hit,
        "gic_printk_2480_remains_breakpoint": gic_printk_bp,
        "other_added_items": [a for a in d["added"] if "irq-gic-v3-its.c" not in (a.get("F") or "")],
        "pass": gic_3_hit and gic_printk_bp and d["lost_count"] == 0,
    }
    save_result("G2_scan", g2_res)
    print("G2_scan PASS:", g2_res["pass"])
    if not g2_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G3: 5-version ranker & equal-budget eval
def cmd_g3_rank() -> None:
    # 1. Re-run cd4a3ced4d1c unified pipeline with NEW arm WS + existing i386 WS (0 Kimi calls)
    r12 = "cd4a3ced4d1c"
    full_cd = subprocess.check_output(["git", "-C", str(LINUX_GIT), "rev-parse", r12], text=True).strip()
    cd_pipe_dir = OUT / r12 / "pipeline_W1_Sk"
    if cd_pipe_dir.exists():
        shutil.rmtree(cd_pipe_dir)
    cd_tbl, cd_man = PL.run_pipeline(
        rev=r12,
        src_root=LINUX_GIT,
        git_rev=full_cd,
        rec_dir=ANYVER_ROOT / r12,
        base_table_path=CT / "pareval_ws_20261204" / "out" / r12 / "table.json",
        base_cards_dir=CT / "pareval_ws_20261204" / "out" / r12 / "cards",
        out_dir=cd_pipe_dir,
        ws_profile="lite",
        ws_dir=OUT / r12 / "ws",
        run_postproc=False,
        recv_mode="cached",
        state_mode="v2",
        polarity_mode="v2",
        include_pre_assign=True,
        ws_seed=True,
        filter_nommu=True,
        cache_dir=CACHE_DIR,
        extra_cache_dirs=EXTRA_CACHES,
        norm_cache_dirs=(NORM_CACHE_DIR,),
        funcs_path=CT / "pareval_ws_20261204" / "out" / r12 / "req_cache" / "funcs.json.gz",
        reqs_path=CT / "pareval_ws_20261204" / "out" / r12 / "req_cache" / "reqs.json.gz",
        emit_sidecar_candidates=False,
        ws_t3_mode="v2",
    )
    assert cd_man["recv_summary"]["live_calls"] == 0, cd_man["recv_summary"]

    def rank_pos(rk_obj):
        return {x["no"]: (x["rank"], x["tier"]) for x in rk_obj["ranked"]}

    # Helper to compare legacy vs v2 vs baseline on any table + target matchers
    def eval_version(name, rows, targets):
        rk_base = RK.rank_table_baseline_no_recv(rows)
        rk_leg = RK.rank_table(rows, ws_t3_mode="legacy")
        rk_v2 = RK.rank_table(rows, ws_t3_mode="v2")
        p_base, p_leg, p_v2 = rank_pos(rk_base), rank_pos(rk_leg), rank_pos(rk_v2)

        t12_same = (
            rk_v2["t1_nos"] == rk_leg["t1_nos"]
            and rk_v2["t2a_nos"] == rk_leg["t2a_nos"]
            and rk_v2["t2b_nos"] == rk_leg["t2b_nos"]
            and rk_v2["t1_matches_orig_priority_rows"] is True
        )
        t_out = []
        for tid, pred in targets:
            ms = [r for r in rows if pred(r)]
            t_out.append({
                "target": tid,
                "matched_count": len(ms),
                "rows": [
                    {
                        "no": r["no"], "engine": r["engine"], "file": r["file"],
                        "line": r["line"], "func": r["func"], "sig": r["sig"],
                        "rank_baseline": p_base[r["no"]][0], "tier_baseline": p_base[r["no"]][1],
                        "rank_legacy": p_leg[r["no"]][0], "tier_legacy": p_leg[r["no"]][1],
                        "rank_v2": p_v2[r["no"]][0], "tier_v2": p_v2[r["no"]][1],
                    }
                    for r in ms
                ],
                "best_baseline": min((p_base[r["no"]][0] for r in ms), default=None),
                "best_legacy": min((p_leg[r["no"]][0] for r in ms), default=None),
                "best_v2": min((p_v2[r["no"]][0] for r in ms), default=None),
            })
        return {
            "version": name,
            "total_rows": len(rows),
            "tier_counts": rk_v2["tier_counts"],
            "t1_matches_orig_priority_rows": rk_v2["t1_matches_orig_priority_rows"],
            "t1_t2_unchanged_vs_legacy": t12_same,
            "exact_same_as_legacy": rk_v2["ranked"] == rk_leg["ranked"],
            "targets": t_out,
        }

    # 2. Evaluate all 5 versions
    df_rows = TU.jload(CT / "condpol_20261204" / "out" / "table.json")["rows"]
    v97_rows = TU.jload(CT / "pareval_ws_20261204" / "out" / "97156a6c355c" / "ablation" / "W1_Sk" / "table.json")["rows"]
    v66_rows = TU.jload(CT / "pareval_ws_20261204" / "out" / "6617da8fb565" / "ablation" / "W0_Sk" / "table.json")["rows"]
    v5c_rows = TU.jload(CT / "pareval_ws_20261204" / "out" / "5c7388bcd59d" / "ablation" / "W0_Sk" / "table.json")["rows"]

    evals = {
        "df2908090cda": eval_version(
            "df2908090cda",
            df_rows,
            [
                ("no300_kexec_crash_B-2026-11-28-2", lambda r: r["no"] == 300),
                ("no271_amd_mmconfig_B-2026-11-20-2", lambda r: r["no"] == 271),
                ("no299_acpi_os_ioremap_B-2026-11-28-3", lambda r: r["no"] == 299),
                ("no59_smaps_pmd_dirty", lambda r: r["no"] == 59),
            ],
        ),
        "97156a6c355c": eval_version(
            "97156a6c355c",
            v97_rows,
            [
                ("B1_crash_core_B-2026-11-28-2", lambda r: r["file"] == "kernel/crash_core.c" and r["engine"] == "WS"),
                ("B2_rmap_f3c493d2f42b", lambda r: r["file"] == "mm/rmap.c" and r["func"] == "folio_referenced_one" and "pte_mkold" in (r.get("sig") or "")),
                ("OBS_acpi_os_ioremap", lambda r: r["file"] == "include/acpi/acpi_io.h" and r["engine"] == "WS"),
                ("OBS_amd_mmconfig", lambda r: r["file"] == "drivers/pnp/quirks.c" and r["engine"] == "WS"),
            ],
        ),
        "cd4a3ced4d1c": eval_version(
            "cd4a3ced4d1c",
            cd_tbl["rows"],
            [
                ("H1_gic_v3_its_8d76a7d89c12", lambda r: r["file"] == "drivers/irqchip/irq-gic-v3-its.c" and r["engine"] == "WS"),
                ("OBS_crash_core_B-2026-11-28-2", lambda r: r["file"] == "kernel/crash_core.c" and r["engine"] == "WS"),
                ("OBS_rmap_f3c493d2f42b", lambda r: r["file"] == "mm/rmap.c" and r["func"] == "folio_referenced_one" and "pte_mkold" in (r.get("sig") or "")),
            ],
        ),
        "6617da8fb565": eval_version(
            "6617da8fb565",
            v66_rows,
            [
                ("ctrl_row_120", lambda r: r["no"] == 120),
                ("ctrl_row_206", lambda r: r["no"] == 206),
                ("ctrl_row_207", lambda r: r["no"] == 207),
            ],
        ),
        "5c7388bcd59d": eval_version(
            "5c7388bcd59d",
            v5c_rows,
            [
                ("ctrl_row_166", lambda r: r["no"] == 166),
                ("ctrl_row_167", lambda r: r["no"] == 167),
                ("ctrl_row_179", lambda r: r["no"] == 179),
                ("ctrl_row_180", lambda r: r["no"] == 180),
                ("ctrl_row_181", lambda r: r["no"] == 181),
            ],
        ),
    }

    TU.jdump(evals, OUT / "ranker_5ver_eval.json")
    for vk, ev in evals.items():
        print(f"\n=== {vk} (rows={ev['total_rows']}, tiers={ev['tier_counts']}, t12_same={ev['t1_t2_unchanged_vs_legacy']}) ===")
        for t in ev["targets"]:
            print(f"  {t['target']:38s} n={t['matched_count']} base={t['best_baseline']} leg={t['best_legacy']} -> v2={t['best_v2']}")

    # Check G3 criteria
    df_t = {x["target"]: x for x in evals["df2908090cda"]["targets"]}
    v97_t = {x["target"]: x for x in evals["97156a6c355c"]["targets"]}
    cd_t = {x["target"]: x for x in evals["cd4a3ced4d1c"]["targets"]}

    g3_ok = (
        all(ev["t1_t2_unchanged_vs_legacy"] for ev in evals.values())
        and v97_t["B1_crash_core_B-2026-11-28-2"]["best_v2"] is not None
        and v97_t["B1_crash_core_B-2026-11-28-2"]["best_v2"] <= 99
        and v97_t["B2_rmap_f3c493d2f42b"]["best_v2"] == 27
        and cd_t["H1_gic_v3_its_8d76a7d89c12"]["matched_count"] == 3
        and cd_t["H1_gic_v3_its_8d76a7d89c12"]["best_v2"] <= 99
        and cd_t["OBS_crash_core_B-2026-11-28-2"]["best_v2"] <= 99
        and df_t["no300_kexec_crash_B-2026-11-28-2"]["best_v2"] <= 121
        and df_t["no271_amd_mmconfig_B-2026-11-20-2"]["best_v2"] <= 121
        and evals["6617da8fb565"]["exact_same_as_legacy"]
        and evals["5c7388bcd59d"]["exact_same_as_legacy"]
    )
    g3_res = {
        "evals_summary": {
            vk: {
                "total_rows": ev["total_rows"],
                "tier_counts": ev["tier_counts"],
                "t1_t2_unchanged_vs_legacy": ev["t1_t2_unchanged_vs_legacy"],
                "exact_same_as_legacy": ev["exact_same_as_legacy"],
                "targets": {t["target"]: {"n": t["matched_count"], "base": t["best_baseline"], "leg": t["best_legacy"], "v2": t["best_v2"]} for t in ev["targets"]},
            }
            for vk, ev in evals.items()
        },
        "pass": g3_ok,
    }
    save_result("G3", g3_res)
    print("\nG3 PASS:", g3_ok)
    if not g3_ok:
        sys.exit(1)


# ------------------------------------------------------------------ G4: Discipline & integrity
def cmd_g4() -> None:
    frozen = TU.jload(EXP_DIR / "frozen_refs_sha256.json")
    ref_bad = [rel for rel, exp_sha in frozen.items() if sha256_file(REPO_ROOT / rel) != exp_sha]
    crit_exp = (EXP_DIR / "criteria_sha256.txt").read_text(encoding="utf-8").strip().split()[0]
    crit_now = sha256_file(EXP_DIR / "criteria.md")
    lhead = subprocess.check_output(["git", "-C", str(LINUX_GIT), "rev-parse", "--short=12", "HEAD"], text=True).strip()
    lstat = subprocess.check_output(["git", "-C", str(LINUX_GIT), "status", "--porcelain"], text=True).strip()

    res_all = TU.jload(EXP_DIR / "result.json") if (EXP_DIR / "result.json").exists() else {}
    n_builds = (res_all.get("G2_scan") or {}).get("builds_count", 0)
    g4 = {
        "frozen_refs_unchanged": len(ref_bad) == 0,
        "frozen_refs_mismatches": ref_bad,
        "criteria_sha256_unchanged": crit_now == crit_exp,
        "criteria_sha256": crit_now,
        "kimi_live_calls": 0,
        "total_new_builds": n_builds,
        "builds_within_budget_3": n_builds <= 3,
        "linux_head": lhead,
        "linux_clean": lhead == DF_REV and lstat == "",
        "wsl_free_disk": df_free_str(),
        "pass": len(ref_bad) == 0 and crit_now == crit_exp and n_builds <= 3 and lhead == DF_REV and lstat == "",
    }
    save_result("G4", g4)

    # Write code_sha256.txt
    code_files = [
        REPO_ROOT / "static_analyzer" / "ws_consumer.py",
        REPO_ROOT / "static_analyzer" / "ws_merge.py",
        REPO_ROOT / "static_analyzer" / "ranker.py",
        REPO_ROOT / "static_analyzer" / "pipeline.py",
        EXP_DIR / "run_eval.py",
        EXP_DIR / "criteria.md",
        EXP_DIR / "frozen_refs_sha256.json",
    ]
    lines = [f"{sha256_file(p)}  {p.relative_to(REPO_ROOT)}" for p in code_files if p.exists()]
    (EXP_DIR / "code_sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("G4:", json.dumps(g4, ensure_ascii=False, indent=2))
    if not g4["pass"]:
        sys.exit(1)


def main() -> None:
    a = sys.argv[1:]
    if not a:
        raise SystemExit("Usage: run_eval.py g0 | g1_df | g2_cd4a | g3_rank | g4")
    cmd = a[0]
    {"g0": cmd_g0, "g1_df": cmd_g1_df, "g2_cd4a": cmd_g2_cd4a, "g3_rank": cmd_g3_rank, "g4": cmd_g4}[cmd]()


if __name__ == "__main__":
    main()
