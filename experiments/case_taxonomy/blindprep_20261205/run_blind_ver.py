#!/usr/bin/env python3
"""Frozen target-blind whole-version runner (Plan 19 Round 2, blindprep_20261205).

Accepts ONLY (rev12, generic 5+1 build matrix, frozen analysis profile).
ZERO target fix files, ZERO fix function names, ZERO EXPECTED_UNITS.
Generates BOTH ws_legacy (depth=1) and ws_v2 (ws_consumer depth=3 + bitfield write)
from the exact same build trees before cleaning, and writes a complete run_manifest.json.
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
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

LINUX_REPO = Path("/root/repos/linux")
WORK_ROOT = Path("/root/work/blind_eval")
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


def df_free_str() -> str:
    out = subprocess.check_output(["df", "-h", "/"], text=True).splitlines()[-1].split()
    return out[3] if len(out) >= 4 else "?"


def _out_base(out_root: Path | None) -> Path:
    return out_root if out_root is not None else (EXP_DIR / "out")


def cmd_base(rev: str, step: str, out_root: Path | None = None) -> None:
    sys.setrecursionlimit(20000)
    sys.path.insert(0, str(CT / "anyverec3_20261202"))
    import anyverec3 as AR3  # noqa: E402

    # Redirect ALL writes into the caller's out_root parent (zero writes to anyverec3_20261202)
    target_exp = _out_base(out_root).parent
    AR3.HERE = target_exp
    AR3.AE.HERE = target_exp
    AR3.AV.HERE = target_exp
    AR3.A3.HERE = target_exp
    AR3.AR2.HERE = target_exp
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


def cmd_build_i386(rev: str, out_root: Path | None = None) -> None:
    r12 = rev12(rev)
    t0 = time.time()
    ob = _out_base(out_root)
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

    log_dir = ob.parent / "logs"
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
    meta_dir = ob / r12
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / "i386_build.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print("[build_i386]", json.dumps(info), flush=True)


def cmd_ws_scan(rev: str, mode: str, variant: str, out_root: Path | None = None) -> None:
    """Run real WS scan on <rev> for mode in (arm, i386) and variant in (legacy, v2)."""
    assert mode in ("arm", "i386"), f"Unsupported WS mode: {mode}"
    assert variant in ("legacy", "v2"), f"Unsupported WS variant: {variant}"
    r12 = rev12(rev)
    full = rev_full(rev)
    t0 = time.time()
    ob = _out_base(out_root)

    sys.path.insert(0, str(CT / "wfix_20261129"))
    import wfix as WF  # noqa: E402
    from static_analyzer import ws_consumer as WC  # noqa: E402

    W, S, V, X, W32 = WF.W, WF.S, WF.X.V, WF.X, WF.W32
    if variant == "v2":
        wc_meta = WC.install_ws_consumer(W, max_depth=3)
    else:
        wc_meta = {"installed": False, "max_depth": 1, "variant": "legacy"}

    sub = "ws_v2" if variant == "v2" else "ws_legacy"
    out_dir = ob / r12 / sub / mode
    out_dir.mkdir(parents=True, exist_ok=True)

    rec_dir = ANYVER_ROOT / r12
    assert (rec_dir / "cc_arm.json").exists() and (rec_dir / "cc_x86_64.json").exists(), f"Missing anyver caches in {rec_dir}"
    W.REC = rec_dir
    S.REC = rec_dir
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
        "variant": variant,
        "ws_consumer": wc_meta,
        "seconds": round(time.time() - t0),
        "stats_main": dict(WF.STATS),
    }
    (out_dir / "wfix_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[ws_scan]", json.dumps(stats, ensure_ascii=False), flush=True)


def parse_cfg_flags(cfg_path: Path) -> dict[str, bool]:
    txt = cfg_path.read_text(errors="replace")
    keys = (
        "64BIT", "32BIT", "ARM_LPAE", "PHYS_ADDR_T_64BIT", "ARCH_DMA_ADDR_T_64BIT",
        "KEXEC", "CRASH_DUMP", "ACPI", "PCI", "LRU_GEN", "DEVICE_PRIVATE",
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


def cmd_verify(rev: str, out_root: Path | None = None) -> None:
    """Target-blind provenance verification + run_manifest.json emission (ZERO target unit names)."""
    r12 = rev12(rev)
    full = rev_full(rev)
    ob = _out_base(out_root)
    ver_out = ob / r12

    base_tbl_path = ver_out / "table.json"
    assert base_tbl_path.exists(), f"Missing base table: {base_tbl_path}"
    base_tbl = json.loads(base_tbl_path.read_text(encoding="utf-8"))
    rows = base_tbl["rows"]
    pv = [r for r in rows if r["engine"] in ("P1", "XV")]
    shi = {
        b: sum(1 for r in pv for x in r.get("per_build", []) if x["build"] == b and x["verdict"] == "实证")
        for b in BUILDS5
    }
    ec_rows = sum(1 for r in rows if r["engine"] == "EC")
    outc_ok = all(
        (r.get("path") or {}).get("outcome") in {"已证明满足", "未找到保护", "可能不满足", "未知", "不适用"}
        for r in rows
    )
    base_ok = len(rows) > 0 and all(v > 0 for v in shi.values()) and outc_ok

    # Record 5-build config hashes & unit counts
    builds_meta = {}
    for a in BUILDS5:
        cfg_p = KBUILD_ROOT / "trees" / f"{r12}_{a}_{PROF[a]}" / "out" / ".config"
        cc_p = ANYVER_ROOT / r12 / f"cc_{a}.json"
        cc_units = len(json.loads(cc_p.read_text(encoding="utf-8"))) if cc_p.exists() else 0
        builds_meta[a] = {
            "profile": PROF[a],
            "config_sha256": sha256_file(cfg_p) if cfg_p.exists() else None,
            "cc_sha256": sha256_file(cc_p) if cc_p.exists() else None,
            "compile_units": cc_units,
        }

    # Verify both ws_legacy and ws_v2 for arm and i386
    ws_meta = {}
    all_ws_ok = True
    for variant in ("legacy", "v2"):
        sub = "ws_v2" if variant == "v2" else "ws_legacy"
        ws_meta[variant] = {}
        for mode in ("arm", "i386"):
            if mode == "arm":
                cfg_p = KBUILD_ROOT / "trees" / f"{r12}_arm_{PROF['arm']}" / "out" / ".config"
                cc_p = ANYVER_ROOT / r12 / "cc_arm.json"
            else:
                cfg_p = WORK_ROOT / r12 / "i386" / "out" / ".config"
                cc_p = WORK_ROOT / r12 / "i386" / "out" / "compile_commands.json"
            tasks_p = ver_out / sub / mode / "tasks.json.gz"
            assert cfg_p.exists() and cc_p.exists() and tasks_p.exists(), f"Missing {r12}/{sub}/{mode}"

            cc = json.loads(cc_p.read_text(encoding="utf-8"))
            cfg_flags = parse_cfg_flags(cfg_p)
            tsum = summarize_ws_tasks(tasks_p, mode)
            cfg_ok = (
                (not cfg_flags["64BIT"] and cfg_flags["ARM_LPAE"] and cfg_flags["PHYS_ADDR_T_64BIT"])
                if mode == "arm"
                else (not cfg_flags["64BIT"] and not cfg_flags["PHYS_ADDR_T_64BIT"])
            )
            mode_ok = cfg_ok and len(cc) > 500
            all_ws_ok = all_ws_ok and mode_ok
            ws_meta[variant][mode] = {
                "config_sha256": sha256_file(cfg_p),
                "config_flags": cfg_flags,
                "config_ok": cfg_ok,
                "compile_commands_sha256": sha256_file(cc_p),
                "compile_units": len(cc),
                "tasks": tsum,
                "ok": mode_ok,
            }

    manifest = {
        "rev": r12,
        "full_rev": full,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "target_blind": True,
        "builds5": builds_meta,
        "base_table": {
            "path": str(base_tbl_path.relative_to(REPO_ROOT)),
            "sha256": sha256_file(base_tbl_path),
            "rows": len(rows),
            "by_engine": dict(sorted(Counter(r["engine"] for r in rows).items())),
            "ec_rows": ec_rows,
            "shizheng_per_build": shi,
            "base_integrity_ok": base_ok,
        },
        "ws": ws_meta,
        "missing_or_failures": [],
        "pass": base_ok and all_ws_ok,
    }
    (ver_out / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[verify]", r12, "pass=", manifest["pass"], flush=True)
    if not manifest["pass"]:
        sys.exit(1)


def cmd_clean(rev: str, out_root: Path | None = None) -> None:
    r12 = rev12(rev)
    ob = _out_base(out_root)
    man_p = ob / r12 / "run_manifest.json"
    assert man_p.exists() and json.loads(man_p.read_text()).get("pass"), f"Refusing to clean before verify passes for {r12}"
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
    (ob / r12 / "clean.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("[clean]", json.dumps(rec), flush=True)


def main() -> None:
    args = sys.argv[1:]
    out_root = None
    if "--out-root" in args:
        i = args.index("--out-root")
        out_root = Path(args[i + 1]).resolve()
        args = args[:i] + args[i + 2:]
    if not args:
        raise SystemExit("Usage: run_blind_ver.py [--out-root DIR] base|build_i386|ws_scan|verify|clean ...")
    cmd = args[0]
    if cmd == "base":
        cmd_base(args[1], args[2], out_root)
    elif cmd == "build_i386":
        cmd_build_i386(args[1], out_root)
    elif cmd == "ws_scan":
        cmd_ws_scan(args[1], args[2], args[3], out_root)
    elif cmd == "verify":
        cmd_verify(args[1], out_root)
    elif cmd == "clean":
        cmd_clean(args[1], out_root)
    else:
        raise SystemExit(f"Unknown command: {cmd}")


if __name__ == "__main__":
    main()
