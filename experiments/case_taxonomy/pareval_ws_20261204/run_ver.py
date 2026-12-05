#!/usr/bin/env python3
"""Round 3 (pareval_ws_20261204) isolated parent-version runner.

Read-only imports anyverec3_20261202 and wfix_20261129; redirects ALL output to
pareval_ws_20261204/out/<rev12>/ and /root/work/pareval_ws/<rev12>/.
Zero writes to any old experiment directory.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent
CT = EXP_DIR.parent
REPO_ROOT = EXP_DIR.parents[2]
LINUX_REPO = Path("/root/repos/linux")
WORK_ROOT = Path("/root/work/pareval_ws")
ANYVER_ROOT = Path("/root/work/anyver")
KBUILD_ROOT = Path("/root/work/kbuild")
BUILDS5 = ("riscv", "x86_64", "arm64", "arm", "powerpc")
PROF = {"riscv": "wide2", "x86_64": "wide2", "arm64": "widemte2", "arm": "widearm2", "powerpc": "wide2"}

ENV = dict(os.environ, PATH="/usr/lib/llvm-18/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rev_full(rev: str) -> str:
    return subprocess.check_output(["git", "-C", str(LINUX_REPO), "rev-parse", rev], text=True).strip()


def rev12(rev: str) -> str:
    return rev_full(rev)[:12]


def save_result(key: str, val: object) -> None:
    p = EXP_DIR / "result.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d[key] = val
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def df_free_str() -> str:
    out = subprocess.check_output(["df", "-h", "/"], text=True).splitlines()[-1].split()
    return out[3] if len(out) >= 4 else "?"


# ------------------------------------------------------------------ G0 selftest
def cmd_g0() -> None:
    g0_dir = EXP_DIR / "out" / "_g0_wfix"
    g0_dir.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(CT / "wfix_20261129"))
    import wfix as WF  # noqa: E402

    WF.W32.redirect(g0_dir)
    WF.X.HERE = g0_dir
    WF.HERE = g0_dir
    WF.selftest()
    wfix_g0 = json.loads((g0_dir / "result.json").read_text(encoding="utf-8"))["G0"]

    head = subprocess.check_output(["git", "-C", str(LINUX_REPO), "rev-parse", "--short=12", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(LINUX_REPO), "status", "--porcelain"], text=True).strip()

    # Verify frozen refs unchanged after G0
    frozen = json.loads((EXP_DIR / "frozen_refs_sha256.json").read_text(encoding="utf-8"))
    ref_bad = [rel for rel, exp_sha in frozen.items() if sha256_file(REPO_ROOT / rel) != exp_sha]

    res = {
        "wfix_selftest_pass": bool(wfix_g0.get("pass")),
        "wfix_new_cases": [(x["case"], x["ok"]) for x in wfix_g0.get("new", [])],
        "linux_head": head,
        "linux_clean": head == "df2908090cda" and status == "",
        "frozen_refs_unchanged": len(ref_bad) == 0,
        "frozen_refs_mismatches": ref_bad,
        "wsl_free_disk": df_free_str(),
        "pass": bool(wfix_g0.get("pass")) and head == "df2908090cda" and status == "" and len(ref_bad) == 0,
    }
    save_result("G0", res)
    print("G0:", json.dumps(res, ensure_ascii=False, indent=2))
    if not res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ anyverec3 base step (isolated)
def cmd_base(rev: str, step: str) -> None:
    sys.setrecursionlimit(20000)
    sys.path.insert(0, str(CT / "anyverec3_20261202"))
    import anyverec3 as AR3  # noqa: E402

    # Redirect ALL output paths to EXP_DIR and WORK_ROOT (zero writes to anyverec3_20261202)
    AR3.HERE = EXP_DIR
    AR3.AE.HERE = EXP_DIR
    AR3.AV.HERE = EXP_DIR
    AR3.A3.HERE = EXP_DIR
    AR3.AR2.HERE = EXP_DIR
    AR3.PROBE_ROOT = WORK_ROOT / "perbuild_any"

    r12 = rev12(rev)
    v = AR3.AV.Ver(r12)
    AR3.AV.CURRENT[0] = v
    t0 = time.time()
    if step in AR3.STEP:
        AR3.STEP[step](AR3.ctx(r12))
    elif step == "bres":
        AR3.AV.bres(v, 12)
    else:
        fn = {
            "caches": AR3.AR2.caches,
            "oldtable": AR3.A2.oldtable,
            "segA": AR3.A2.segA,
            "t3": AR3.AV.t3,
            "task4": AR3.AV.task4,
            "wire": AR3.A2.wire,
            "prove": AR3.A2.prove,
            "official": AR3.A2.official,
            "ecscore": AR3.AE.ecscore,
            "g2": AR3.A2.g2,
        }[step]
        fn(v)
    AR3.AV.log_time(v, step, t0)
    print(f"[base] {r12} {step} ok ({round(time.time() - t0, 1)}s)", flush=True)


# ------------------------------------------------------------------ i386_defconfig build for <rev12>
def cmd_build_i386(rev: str) -> None:
    r12 = rev12(rev)
    t0 = time.time()
    pristine = KBUILD_ROOT / "pristine" / r12
    if not (pristine / ".complete").exists():
        shutil.rmtree(pristine, ignore_errors=True)
        pristine.mkdir(parents=True)
        p1 = subprocess.Popen(["git", "-C", str(LINUX_REPO), "archive", "--format=tar", r12], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", str(pristine)], stdin=p1.stdout, check=True)
        p1.wait()
        (pristine / ".complete").write_text(r12, encoding="utf-8")

    base = WORK_ROOT / r12 / "i386"
    src, out = base / "src", base / "out"
    if not (src / "Makefile").exists():
        shutil.rmtree(base, ignore_errors=True)
        base.mkdir(parents=True)
        subprocess.run(["cp", "-al", str(pristine), str(src)], check=True)
    out.mkdir(parents=True, exist_ok=True)

    log_dir = EXP_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    cfg_log = log_dir / f"{r12}_i386_cfg.log"
    bld_log = log_dir / f"{r12}_i386_build.log"
    cc_log = log_dir / f"{r12}_i386_cc.log"

    if not (out / ".config").exists():
        with cfg_log.open("w") as f:
            rc = subprocess.run(
                ["make", "-C", str(src), f"O={out}", "ARCH=i386", "LLVM=1", "i386_defconfig"],
                env=ENV, stdout=f, stderr=subprocess.STDOUT,
            ).returncode
        if rc != 0:
            raise SystemExit(f"i386_defconfig failed (rc={rc}), see {cfg_log}")

    # Verify non-PAE 32-bit
    cfg_txt = (out / ".config").read_text(errors="replace")
    is_64 = bool(re.search(r"^CONFIG_64BIT=y", cfg_txt, re.M))
    is_phys64 = bool(re.search(r"^CONFIG_PHYS_ADDR_T_64BIT=y", cfg_txt, re.M))
    if is_64 or is_phys64:
        raise SystemExit(f"Unexpected i386 config: 64BIT={is_64}, PHYS_ADDR_T_64BIT={is_phys64}")

    if not (out / "compile_commands.json").exists():
        with bld_log.open("w") as f:
            rc_b = subprocess.run(
                ["make", "-C", str(src), f"O={out}", "ARCH=i386", "LLVM=1", "-j20", "-k"],
                env=ENV, stdout=f, stderr=subprocess.STDOUT,
            ).returncode
        with cc_log.open("w") as f:
            rc_cc = subprocess.run(
                ["python3", str(src / "scripts/clang-tools/gen_compile_commands.py"),
                 "-d", str(out), "-o", str(out / "compile_commands.json")],
                env=ENV, stdout=f, stderr=subprocess.STDOUT,
            ).returncode
        if rc_cc != 0 or not (out / "compile_commands.json").exists():
            raise SystemExit(f"i386 gen_compile_commands failed (rc_b={rc_b}, rc_cc={rc_cc})")
    else:
        rc_b = 0

    cc = json.loads((out / "compile_commands.json").read_text(encoding="utf-8"))
    info = {
        "rev": r12,
        "build_rc": rc_b,
        "seconds": round(time.time() - t0),
        "cc_units": len(cc),
        "config_64bit": is_64,
        "config_phys_addr_t_64bit": is_phys64,
        "wsl_free_disk": df_free_str(),
    }
    out_meta = EXP_DIR / "out" / r12 / "ws"
    out_meta.mkdir(parents=True, exist_ok=True)
    (out_meta / "i386_build.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print("[build_i386]", json.dumps(info), flush=True)


# ------------------------------------------------------------------ Real WS scan (arm / i386) using frozen wfix rules
def cmd_ws_scan(rev: str, mode: str) -> None:
    assert mode in ("arm", "i386"), f"Unsupported WS mode: {mode}"
    r12 = rev12(rev)
    full = rev_full(rev)
    t0 = time.time()

    sys.path.insert(0, str(CT / "wfix_20261129"))
    import wfix as WF  # noqa: E402

    W, S, V, X, W32 = WF.W, WF.S, WF.X.V, WF.X, WF.W32
    out_dir = EXP_DIR / "out" / r12 / "ws" / mode
    out_dir.mkdir(parents=True, exist_ok=True)

    # Redirect ALL globals to this version's anyver/build directories & this round's out_dir
    rec_dir = ANYVER_ROOT / r12
    assert (rec_dir / "cc_arm.json").exists() and (rec_dir / "cc_x86_64.json").exists(), f"Missing anyver caches in {rec_dir}"
    W.REC = rec_dir
    S.REC = rec_dir
    # Keep W.REV at df2908090cda... so G5 verifies /root/repos/linux stays untouched
    W32.redirect(out_dir)
    X.HERE = out_dir
    WF.HERE = out_dir
    S.BUILDS.clear()
    WF.CALLERS.clear()
    WF.STATS.clear()
    X.STATS.clear()

    if mode == "arm":
        assert (rec_dir / "rec_arm.json.gz").exists(), f"Missing {rec_dir}/rec_arm.json.gz"
        S.scan()
    else:
        i386_base = WORK_ROOT / r12 / "i386"
        i386_src = i386_base / "src"
        i386_out = i386_base / "out"
        assert (i386_out / "compile_commands.json").exists(), f"Missing {i386_out}/compile_commands.json"
        V.I386 = i386_out
        V.ROOT = str(i386_src) + "/"
        V.is_boundary = X.ORIG_BOUNDARY
        V.B = None
        V.scan()

    stats = {
        "rev": r12,
        "full_rev": full,
        "mode": mode,
        "seconds": round(time.time() - t0),
        "stats_main": dict(WF.STATS),
    }
    (out_dir / "wfix_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[ws_scan]", json.dumps(stats, ensure_ascii=False), flush=True)


# ------------------------------------------------------------------ Verify base + WS provenance before cleanup
EXPECTED_UNITS = {
    "cd4a3ced4d1c": {
        "arm": ["drivers/irqchip/irq-gic-v3-its.c", "kernel/crash_core.c"],
        "i386": ["drivers/acpi/osl.c", "arch/x86/kernel/amd_nb.c"],
    },
    "97156a6c355c": {
        "arm": ["kernel/crash_core.c", "mm/rmap.c"],
        "i386": ["drivers/acpi/osl.c", "arch/x86/kernel/amd_nb.c", "mm/rmap.c"],
    },
}


def parse_cfg_flags(cfg_path: Path) -> dict[str, bool]:
    txt = cfg_path.read_text(errors="replace")
    keys = (
        "64BIT", "32BIT", "ARM_LPAE", "PHYS_ADDR_T_64BIT", "ARCH_DMA_ADDR_T_64BIT",
        "KEXEC", "CRASH_DUMP", "ARM_GIC_V3_ITS", "ACPI", "PCI", "LRU_GEN", "DEVICE_PRIVATE",
    )
    return {k: bool(re.search(rf"^CONFIG_{k}=y", txt, re.M)) for k in keys}


def summarize_ws_tasks(tasks_path: Path, mode: str) -> dict:
    tasks = json.loads(gzip.open(tasks_path, "rt", encoding="utf-8").read())
    narrowed = [t for t in tasks if (t.get("state") == "窄化" if mode == "arm" else True)]
    verdicts = Counter(t.get("verdict") for t in narrowed)
    cands = [t for t in narrowed if t.get("verdict") == "候选"]
    wide_tiers = Counter()
    narrow_tiers = Counter()
    for t in cands:
        w = t.get("wide") or {}
        if w.get("located") and not w.get("inferred"):
            wide_tiers["实测"] += 1
        elif w.get("inferred"):
            wide_tiers["类型推断"] += 1
        else:
            wide_tiers["未定位"] += 1
        r = (t.get("narrow") or {}).get("reach") or {}
        narrow_tiers[r.get("verdict") or "未知"] += 1
    return {
        "tasks_sha256": sha256_file(tasks_path),
        "raw_records": len(tasks),
        "narrowed_tasks": len(narrowed),
        "verdicts": dict(sorted(verdicts.items())),
        "candidate_count": len(cands),
        "candidate_narrow_tiers": dict(sorted(narrow_tiers.items())),
        "candidate_wide_tiers": dict(sorted(wide_tiers.items())),
    }


def cmd_verify_ws(rev: str) -> None:
    r12 = rev12(rev)
    full = rev_full(rev)
    ver_out = EXP_DIR / "out" / r12
    ws_dir = ver_out / "ws"

    # 1. Verify base table.json structural integrity (G2c/G2d equivalent)
    base_tbl_path = ver_out / "table.json"
    assert base_tbl_path.exists(), f"Missing base table: {base_tbl_path}"
    base_tbl = json.loads(base_tbl_path.read_text(encoding="utf-8"))
    rows = base_tbl["rows"]
    pv = [r for r in rows if r["engine"] in ("P1", "XV")]
    shi = {b: sum(1 for r in pv for x in r.get("per_build", []) if x["build"] == b and x["verdict"] == "实证") for b in BUILDS5}
    ec_rows = sum(1 for r in rows if r["engine"] == "EC")
    outc_ok = all((r.get("path") or {}).get("outcome") in {"已证明满足", "未找到保护", "可能不满足", "未知", "不适用"} for r in rows)
    base_ok = len(rows) > 0 and all(v > 0 for v in shi.values()) and outc_ok

    # 2. Verify arm & i386 WS provenance
    prov = {
        "rev": r12,
        "full_rev": full,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "base_table": {
            "path": str(base_tbl_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(base_tbl_path),
            "rows": len(rows),
            "by_engine": dict(sorted(Counter(r["engine"] for r in rows).items())),
            "ec_rows": ec_rows,
            "shizheng_per_build": shi,
            "base_integrity_ok": base_ok,
        },
        "modes": {},
    }

    all_modes_ok = True
    for mode in ("arm", "i386"):
        if mode == "arm":
            cfg_p = KBUILD_ROOT / "trees" / f"{r12}_arm_{PROF['arm']}" / "out" / ".config"
            cc_p = ANYVER_ROOT / r12 / "cc_arm.json"
        else:
            cfg_p = WORK_ROOT / r12 / "i386" / "out" / ".config"
            cc_p = WORK_ROOT / r12 / "i386" / "out" / "compile_commands.json"
        tasks_p = ws_dir / mode / "tasks.json.gz"
        assert cfg_p.exists() and cc_p.exists() and tasks_p.exists(), f"Missing artifacts for {r12}/{mode}"

        cc = json.loads(cc_p.read_text(encoding="utf-8"))
        cc_files = {e["file"] for e in cc}
        exp_units = EXPECTED_UNITS.get(r12, {}).get(mode, [])
        unit_presence = {u: any(f.endswith("/" + u) or f == u for f in cc_files) for u in exp_units}
        cfg_flags = parse_cfg_flags(cfg_p)
        tsum = summarize_ws_tasks(tasks_p, mode)

        # Config sanity: arm must be LPAE (64-bit phys_addr_t), i386 must be non-PAE (32-bit phys_addr_t)
        cfg_ok = (
            (not cfg_flags["64BIT"] and cfg_flags["ARM_LPAE"] and cfg_flags["PHYS_ADDR_T_64BIT"])
            if mode == "arm"
            else (not cfg_flags["64BIT"] and not cfg_flags["PHYS_ADDR_T_64BIT"])
        )
        mode_ok = cfg_ok and len(cc) > 500 and all(unit_presence.values())
        all_modes_ok = all_modes_ok and mode_ok

        prov["modes"][mode] = {
            "config_sha256": sha256_file(cfg_p),
            "config_flags": cfg_flags,
            "config_ok": cfg_ok,
            "compile_commands_sha256": sha256_file(cc_p),
            "compile_units": len(cc),
            "expected_units_compiled": unit_presence,
            "tasks": tsum,
            "ok": mode_ok,
        }

    prov["pass"] = base_ok and all_modes_ok
    (ws_dir / "provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[verify_ws]", r12, "pass=", prov["pass"], flush=True)
    print(json.dumps({
        "base_rows": prov["base_table"]["rows"],
        "shizheng": shi,
        "arm_units": prov["modes"]["arm"]["compile_units"],
        "arm_cands": prov["modes"]["arm"]["tasks"]["candidate_count"],
        "arm_exp": prov["modes"]["arm"]["expected_units_compiled"],
        "i386_units": prov["modes"]["i386"]["compile_units"],
        "i386_cands": prov["modes"]["i386"]["tasks"]["candidate_count"],
        "i386_exp": prov["modes"]["i386"]["expected_units_compiled"],
    }, ensure_ascii=False))
    if not prov["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ Clean build trees after verification
def cmd_clean(rev: str) -> None:
    r12 = rev12(rev)
    prov_p = EXP_DIR / "out" / r12 / "ws" / "provenance.json"
    assert prov_p.exists() and json.loads(prov_p.read_text()).get("pass"), f"Refusing to clean before verify_ws passes for {r12}"

    before = df_free_str()
    removed = []
    for a in BUILDS5:
        t = KBUILD_ROOT / "trees" / f"{r12}_{a}_{PROF[a]}"
        if t.exists():
            shutil.rmtree(t)
            removed.append(str(t))
    for p in (
        WORK_ROOT / r12 / "i386",
        KBUILD_ROOT / "pristine" / r12,
        Path("/root/work/ecver") / r12 / "src",
        WORK_ROOT / "perbuild_any" / r12,
    ):
        if p.exists():
            shutil.rmtree(p)
            removed.append(str(p))

    after = df_free_str()
    rec = {"rev": r12, "before_free": before, "after_free": after, "removed": removed}
    (EXP_DIR / "out" / r12 / "clean.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("[clean]", json.dumps(rec), flush=True)


def main() -> None:
    a = sys.argv[1:]
    if not a:
        raise SystemExit("Usage: run_ver.py g0 | base <rev> <step> | build_i386 <rev> | ws_scan <rev> <arm|i386> | verify_ws <rev> | clean <rev>")
    cmd = a[0]
    if cmd == "g0":
        cmd_g0()
    elif cmd == "base":
        cmd_base(a[1], a[2])
    elif cmd == "build_i386":
        cmd_build_i386(a[1])
    elif cmd == "ws_scan":
        cmd_ws_scan(a[1], a[2])
    elif cmd == "verify_ws":
        cmd_verify_ws(a[1])
    elif cmd == "clean":
        cmd_clean(a[1])
    else:
        raise SystemExit(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
