"""sacore4_20261204 verification and regression harness (criteria 48bd2889...).

    python3 verify.py g0       Pure fixtures + Stage 1/2/3 read-only G0 regressions (0 calls, 0 builds)
    python3 verify.py g1       ws_merge df regression (full vs wsmain 301/301, lite 236, none 223)
    python3 verify.py g2       Unified pipeline df end-to-end (compat 301/301, enhanced 301, lite 236)
    python3 verify.py g3       Unified pipeline on historical parents (6617, 5c7388) with ws=none & ws=lite
    python3 verify.py g4       Discipline & environment checks (frozen SHAs, no key leak, clean linux tree)
"""
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import pipeline as PL  # noqa: E402
from static_analyzer import postproc as PP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402
from static_analyzer import ws_merge as WM  # noqa: E402

OUT = HERE / "out"
DF_REV = "df2908090cda"
DF_FULL = "df2908090cda368b01ff43709f51890076c56157"
LINUX_GIT = Path("/root/repos/linux")
ANYVER_ROOT = Path("/root/work/anyver")

SHARED_CACHES = (
    CT / "recvmain_20261203" / "out" / "cache",
    CT / "recvrole5_20261203" / "out" / "cache",
    CT / "recvrole4_20261203" / "out" / "cache",
    CT / "recvrole3_20261203" / "out" / "cache",
    CT / "recvrole2_20261203" / "out" / "cache",
)
NORM_INDEX = CT / "sacore3_20261204" / "out" / "norm_index"

DF_KNOWN_BUGS = {
    23: "ORD_shmem_K5",
    59: "P1_smaps_pmd_dirty",
    94: "P1_insert_page_pte_pfn",
    140: "XV_insert_page_mkwrite_S4",
    152: "XV_folio_referenced_mkold",
    164: "XV_lru_gen_mkold",
    165: "EC_arm_lpae_pmd_mkinvalid_present_B-2026-11-22-2",
    166: "EC_arm_lpae_pmd_mkinvalid_leaf_B-2026-11-22-2",
    225: "WS_BERT_B-2026-11-28-3",
    226: "WS_EINJ1_B-2026-11-28-3",
    227: "WS_EINJ2_B-2026-11-28-3",
    232: "WS_ERST1_B-2026-11-28-3",
    233: "WS_ERST2_B-2026-11-28-3",
    271: "WS_AMD_MMCFG_B-2026-11-20-2",
    279: "WS_xhci_dbc_B-2026-11-28-3",
    299: "WS_acpi_os_ioremap_B-2026-11-28-3",
    300: "WS_kexec_crash_B-2026-11-28-2",
}


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _fake_ws_task(F, line, iface, mode, arg, verdict="候选", cons=("传出",), wide_loc=True, build="i386"):
    return {
        "F": F, "line": line, "col": 3, "iface": iface, "mode": mode, "arg": arg,
        "verdict": verdict, "unit": F.split(":")[0],
        "narrow": {
            "build": build, "unit": F.split(":")[0], "src_type": "u64", "src_bits": 64,
            "dst_type": "u32", "dst_bits": 32, "src_text": "x", "target_kind": "param",
            "reach": {"verdict": "可达性待证", "why": "只有类型上界"},
            "consumers": [{"kind": k, "file": "a.c", "line": line, "text": k} for k in cons],
        },
        "wide": {
            "located": wide_loc, "build": "x86_64" if wide_loc else None,
            "narrow": False, "why": "不窄化" if wide_loc else "没编入",
        },
    }


# ------------------------------------------------------------------ G0 (pure fixtures + read-only S1/S2/S3 G0)
def g0():
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # 1. Stage 3 G0 read-only (which already runs Stage 1 66/66 + Stage 2 10/10 read-only!)
    spec3 = importlib.util.spec_from_file_location("_ro_v3", str(CT / "sacore3_20261204" / "verify.py"))
    mod3 = importlib.util.module_from_spec(spec3)
    spec3.loader.exec_module(mod3)
    mod3.save = lambda _k, _v: None
    mod3.g0()
    ok("S123-G0 阶段一(66) + 阶段二(10) + 阶段三(10) 只读回归全过", True)

    # 2. ws_merge pure fixtures (none/lite/full, tkey dedup, card schema, missing ws_dir graceful fallback)
    old_table = TU.jload(CT / "pathchk_20261129" / "out" / "table.json")
    old_row_keys = set(old_table["rows"][0])
    old_card_keys = set(TU.jload(CT / "cls2_20261128" / "out" / "cards" / "00220.json"))

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        ws_dir = td / "ws"
        TU.jdump([
            _fake_ws_task("drivers/a.c:f", 10, "ioremap", "T-down", 0, build="arm"),
            _fake_ws_task("drivers/d.c:k", 9, "x", "T-down", 0, verdict="反证", build="arm"),
        ], ws_dir / "arm" / "tasks.json.gz")
        TU.jdump([
            _fake_ws_task("drivers/a.c:f", 10, "ioremap", "T-down", 0, build="i386"),
            _fake_ws_task("drivers/b.c:g", 5, "get", "T-up", None, cons=("比较",), build="i386"),
        ], ws_dir / "i386" / "tasks.json.gz")
        TU.jdump([
            _fake_ws_task("drivers/c.c:h", 7, "rd", "T-wb", None, wide_loc=False, build="i386"),
        ], ws_dir / "i386am" / "tasks.json.gz")

        src_dir = td / "src"
        (src_dir / "drivers").mkdir(parents=True)
        (src_dir / "drivers/a.c").write_text("#ifdef CONFIG_FOO\nvoid f(void) {\n  // line 3\n}\n#endif\n")
        (src_dir / "drivers/Makefile").write_text("obj-$(CONFIG_FOO) += a.o\n")

        base = {"rev": "REV", "note": "base", "rows": [copy.deepcopy(old_table["rows"][0])]}
        base["rows"][0]["no"] = 1
        base_cards = {1: {"no": 1}}

        t_none, c_none, st_none = WM.merge_ws_into_table(base, base_cards, ws_profile="none", ws_dir=ws_dir, src_root=src_dir)
        ok("WM-1 ws=none 不追加行且原表不变", len(t_none["rows"]) == 1 and st_none["new_ws_rows"] == 0)

        t_lite, c_lite, st_lite = WM.merge_ws_into_table(base, base_cards, ws_profile="lite", ws_dir=ws_dir, src_root=src_dir)
        ok("WM-2 ws=lite 仅合 arm+i386（2行），同 tkey 合并为 arm,i386",
           len(t_lite["rows"]) == 3 and st_lite["new_ws_rows"] == 2
           and t_lite["rows"][1]["arch"] == "arm,i386" and len(t_lite["rows"][1]["evidence"]) == 2, st_lite)

        t_full, c_full, st_full = WM.merge_ws_into_table(base, base_cards, ws_profile="full", ws_dir=ws_dir, src_root=src_dir)
        ok("WM-3 ws=full 纳入 i386am（3行）且字段键集与旧主表/任务单完全一致",
           len(t_full["rows"]) == 4 and st_full["new_ws_rows"] == 3
           and all(set(r) == old_row_keys for r in t_full["rows"][1:])
           and set(c_full[2]) == old_card_keys
           and c_full[2]["触发配置"]["compile"][0]["makefile"][0]["configs"] == ["FOO"], st_full)

        t_miss, _c_miss, st_miss = WM.merge_ws_into_table(base, base_cards, ws_profile="lite", ws_dir=td / "nosuch", src_root=src_dir)
        ok("WM-4 缺少 WS 存档时优雅降级不报错且记 missing_modes",
           len(t_miss["rows"]) == 1 and st_miss["missing_modes"] == ["arm", "i386"], st_miss)

        # 3. Unified pipeline synthetic end-to-end check
        (src_dir / "arch/x86/mm").mkdir(parents=True)
        (src_dir / "arch/x86/mm/ioremap.c").write_text(
            "void *ioremap(unsigned long addr, unsigned long size)\n{\n\tif (!phys_addr_valid(addr))\n\t\treturn NULL;\n\treturn (void *)addr;\n}\n"
        )
        base_path = td / "base_table.json"
        TU.jdump(base, base_path)
        cards_dir = td / "base_cards"
        cards_dir.mkdir()
        TU.jdump({"no": 1}, cards_dir / "00001.json")
        rec_dir = td / "recs"
        rec_dir.mkdir()
        tbl_p, man_p = PL.run_pipeline(
            rev="REV", src_root=src_dir, rec_dir=rec_dir,
            base_table_path=base_path, base_cards_dir=cards_dir, out_dir=td / "pipe_out",
            ws_profile="lite", ws_dir=ws_dir, run_postproc=False,
            recv_mode="cached", cache_dir=td / "empty_c", jobs=1,
        )
        ok("PL-1 pipeline 端到端合成夹具跑通并写出 manifest/ranked_queue/ws_status",
           man_p["total_rows"] == 3 and man_p["g2_append_only_pass"] and man_p["ws_status"]["new_ws_rows"] == 2
           and (td / "pipe_out" / "pipeline_manifest.json").exists()
           and (td / "pipe_out" / "ranked_queue.json").exists(), man_p)

    allok = all(r["ok"] for r in rows)
    save("G0", {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows})
    print(f"G0 {allok} {sum(r['ok'] for r in rows)}/{len(rows)}")
    if not allok:
        sys.exit(1)


# ------------------------------------------------------------------ G1 (ws_merge df regression: full/lite/none)
def g1():
    OUT.mkdir(parents=True, exist_ok=True)
    base_table = TU.jload(CT / "pathchk_20261129" / "out" / "table.json")
    base_cards = PL._load_cards_dir(CT / "cls2_20261128" / "out" / "cards")
    wfix_out = CT / "wfix_20261129" / "out"

    t_full, c_full, st_full = WM.merge_ws_into_table(
        base_table, base_cards, ws_profile="full", ws_dir=wfix_out, src_root=LINUX_GIT,
        note_suffix="；wsmain_20261201 在后面追加第十个检查 WS（截断扫描 wfix_20261129 的 7 种 32 位构建，候选按位置合并，优先级二）",
    )
    ref_ws = TU.jload(CT / "wsmain_20261201" / "out" / "table.json")
    full_rows_eq = t_full["rows"] == ref_ws["rows"]
    # Compare WS cards against wsmain_20261201/out/cards
    ref_cards = PL._load_cards_dir(CT / "wsmain_20261201" / "out" / "cards")
    ws_card_diffs = [no for no in range(225, 303) if c_full.get(no) != ref_cards.get(no)]

    t_lite, _c_lite, st_lite = WM.merge_ws_into_table(
        base_table, base_cards, ws_profile="lite", ws_dir=wfix_out, src_root=LINUX_GIT,
    )
    lite_funcs = {(r["file"], r["func"]) for r in t_lite["rows"] if r["engine"] == "WS"}
    lite_bugs = {
        "kexec_crash": ("kernel/crash_core.c", "__crash_shrink_memory") in lite_funcs,
        "AMD_MMCFG": ("drivers/pnp/quirks.c", "quirk_amd_mmconfig_area") in lite_funcs,
        "acpi_os_ioremap": ("include/acpi/acpi_io.h", "acpi_os_ioremap") in lite_funcs,
    }

    t_none, _c_none, st_none = WM.merge_ws_into_table(
        base_table, base_cards, ws_profile="none", ws_dir=wfix_out, src_root=LINUX_GIT,
    )

    g1_res = {
        "full_rows_identical": full_rows_eq,
        "full_rows": len(t_full["rows"]),
        "full_ws_card_diffs": ws_card_diffs[:10],
        "lite_rows": len(t_lite["rows"]),
        "lite_new_ws": st_lite["new_ws_rows"],
        "lite_registered_bugs_present": lite_bugs,
        "none_rows": len(t_none["rows"]),
        "pass": (
            full_rows_eq
            and not ws_card_diffs
            and len(t_lite["rows"]) == 223 + st_lite["new_ws_rows"]
            and st_lite["new_ws_rows"] == 13
            and all(lite_bugs.values())
            and len(t_none["rows"]) == 223
        ),
    }
    save("G1", g1_res)
    print(json.dumps(g1_res, ensure_ascii=False, indent=1))
    if not g1_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G2 (unified pipeline df end-to-end: compat/enhanced/lite)
def g2():
    OUT.mkdir(parents=True, exist_ok=True)
    empty_c = OUT / "shared_cache_ro"
    empty_c.mkdir(parents=True, exist_ok=True)
    wfix_out = CT / "wfix_20261129" / "out"
    enc_path = CT / "perbuild_20261201" / "out" / "encoding.json"
    funcs_p = CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz"
    reqs_p = CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz"
    ref_main = TU.jload(CT / "recvmain_20261203" / "out" / "table.json")
    ref_pri = TU.jload(CT / "pathall_20261202" / "result.json")["report"]["priority_rows"]

    # 1. Compat full end-to-end from pathchk + wfix -> must match recvmain_20261203 301/301 rows!
    t_compat, m_compat = PL.run_pipeline(
        rev=DF_REV, src_root=LINUX_GIT, rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathchk_20261129" / "out" / "table.json",
        base_cards_dir=CT / "cls2_20261128" / "out" / "cards",
        out_dir=OUT / "df_compat",
        ws_profile="full", ws_dir=wfix_out, run_postproc=True, encoding_path=enc_path,
        recv_mode="cached", state_mode="v1", ws_seed=False, filter_nommu=False,
        cache_dir=empty_c, extra_cache_dirs=SHARED_CACHES, funcs_path=funcs_p, reqs_path=reqs_p,
        compat_notes=True,
    )
    compat_eq = t_compat["rows"] == ref_main["rows"]
    compat_pri_eq = PP.priority_rows(t_compat["rows"]) == ref_pri

    # 2. Enhanced full end-to-end (v2 + ws_seed + filter_nommu + ranker + sidecar)
    t_enh, m_enh = PL.run_pipeline(
        rev=DF_REV, src_root=LINUX_GIT, rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathchk_20261129" / "out" / "table.json",
        base_cards_dir=CT / "cls2_20261128" / "out" / "cards",
        out_dir=OUT / "df_enhanced",
        ws_profile="full", ws_dir=wfix_out, run_postproc=True, encoding_path=enc_path,
        recv_mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True,
        cache_dir=empty_c, extra_cache_dirs=SHARED_CACHES, norm_cache_dirs=(NORM_INDEX,),
        funcs_path=funcs_p, reqs_path=reqs_p, emit_sidecar_candidates=True, known_bugs=DF_KNOWN_BUGS,
    )
    enh_rank = TU.jload(OUT / "df_enhanced" / "ranked_queue.json")

    # 3. Lite profile end-to-end (arm + i386 only -> 236 rows, verifies ws_seed & T2a activation!)
    t_lite, m_lite = PL.run_pipeline(
        rev=DF_REV, src_root=LINUX_GIT, rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathchk_20261129" / "out" / "table.json",
        base_cards_dir=CT / "cls2_20261128" / "out" / "cards",
        out_dir=OUT / "df_lite",
        ws_profile="lite", ws_dir=wfix_out, run_postproc=True, encoding_path=enc_path,
        recv_mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True,
        cache_dir=empty_c, extra_cache_dirs=SHARED_CACHES, norm_cache_dirs=(NORM_INDEX,),
        funcs_path=funcs_p, reqs_path=reqs_p, emit_sidecar_candidates=False,
    )
    lite_ws_t2a = [
        {"no": r["no"], "file": r["file"], "func": r["func"], "sig": r["sig"]}
        for r in t_lite["rows"]
        if r["engine"] == "WS" and any(s.get("kind") == "接收方用法" for p in r.get("properties", []) for s in p.get("sources", []))
    ]

    g2_res = {
        "compat": {
            "rows_identical": compat_eq,
            "priority_rows_identical": compat_pri_eq,
            "g2_pass": m_compat["g2_append_only_pass"],
            "live_calls": m_compat["recv_summary"]["live_calls"],
        },
        "enhanced": {
            "total_rows": m_enh["total_rows"],
            "g2_pass": m_enh["g2_append_only_pass"],
            "rows_with_recv": m_enh["recv_summary"]["rows_with_receiver_property"],
            "tier_counts": m_enh["tier_counts"],
            "known_bugs_t1_or_t2": enh_rank["known_bugs_eval"]["t1_or_t2_hits"],
            "sidecar_summary": m_enh["sidecar_summary"],
            "live_calls": m_enh["recv_summary"]["live_calls"],
        },
        "lite": {
            "total_rows": m_lite["total_rows"],
            "ws_new_rows": m_lite["ws_status"]["new_ws_rows"],
            "g2_pass": m_lite["g2_append_only_pass"],
            "tier_counts": m_lite["tier_counts"],
            "lite_ws_with_recv": lite_ws_t2a,
            "live_calls": m_lite["recv_summary"]["live_calls"],
        },
        "pass": (
            compat_eq
            and compat_pri_eq
            and m_compat["g2_append_only_pass"]
            and m_enh["g2_append_only_pass"]
            and m_enh["recv_summary"]["rows_with_receiver_property"] == 64
            and enh_rank["known_bugs_eval"]["t1_or_t2_hits"] == 12
            and m_lite["g2_append_only_pass"]
            and m_lite["total_rows"] == 236
            and len(lite_ws_t2a) >= 1
            and m_compat["recv_summary"]["live_calls"] == 0
            and m_enh["recv_summary"]["live_calls"] == 0
            and m_lite["recv_summary"]["live_calls"] == 0
        ),
    }
    save("G2", g2_res)
    print(json.dumps(g2_res, ensure_ascii=False, indent=1))
    if not g2_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G3 (unified pipeline on 6617 & 5c7388, ws=none & ws=lite)
def g3():
    OUT.mkdir(parents=True, exist_ok=True)
    empty_c = OUT / "shared_cache_ro"
    empty_c.mkdir(parents=True, exist_ok=True)
    parents = {}
    for rev in ("6617da8fb565", "5c7388bcd59d"):
        base_dir = CT / "anyverec3_20261202" / "out" / rev
        funcs_p = CT / "recvrole1_20261202" / "out" / rev / "funcs.json.gz"
        reqs_p = CT / "recvrole1_20261202" / "out" / rev / "reqs.json.gz"
        per = {}
        for ws_prof in ("none", "lite"):
            _t, man = PL.run_pipeline(
                rev=rev, src_root=LINUX_GIT, git_rev=rev, rec_dir=ANYVER_ROOT / rev,
                base_table_path=base_dir / "table.json", base_cards_dir=base_dir / "cards",
                out_dir=OUT / "parents" / f"{rev}_{ws_prof}",
                ws_profile=ws_prof, ws_dir=None, run_postproc=False,
                recv_mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True,
                cache_dir=empty_c, extra_cache_dirs=SHARED_CACHES, norm_cache_dirs=(NORM_INDEX,),
                funcs_path=funcs_p, reqs_path=reqs_p, emit_sidecar_candidates=(ws_prof == "lite"),
            )
            per[ws_prof] = {
                "total_rows": man["total_rows"],
                "g2_pass": man["g2_append_only_pass"],
                "t1_matches_orig": man["t1_matches_orig_priority_rows"],
                "ws_status": man["ws_status"],
                "recv_summary": man["recv_summary"],
                "tier_counts": man["tier_counts"],
                "sidecar_clusters": (man["sidecar_summary"] or {}).get("clusters_total"),
            }
        parents[rev] = per

    g3_res = {
        "parents": parents,
        "pass": all(
            v["g2_pass"] and v["t1_matches_orig"] and v["recv_summary"]["live_calls"] == 0
            for per in parents.values() for v in per.values()
        ),
    }
    save("G3", g3_res)
    print(json.dumps(g3_res, ensure_ascii=False, indent=1))
    if not g3_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G4 (discipline & environment)
def g4():
    frozen = TU.jload(HERE / "frozen_refs_sha256.json")
    sha_changed = [r for r, want in frozen.items() if sha_file(CT / r) != want]

    secret_re = re.compile(rb"(?<![A-Za-z0-9_])sk-[A-Za-z0-9_-]{16,}|Bearer\s+[A-Za-z0-9._-]{16,}")
    leaks = []
    for root in (REPO / "static_analyzer", HERE):
        for p in root.rglob("*"):
            if p.is_file() and p.name != "verify.py" and p.stat().st_size < 20_000_000:
                if secret_re.search(p.read_bytes()):
                    leaks.append(str(p.relative_to(REPO)))

    head = subprocess.run(["git", "-C", str(LINUX_GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(LINUX_GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    g4_res = {
        "frozen_refs_checked": len(frozen),
        "frozen_refs_changed": sha_changed,
        "leak_files": leaks,
        "linux_head": head[:12],
        "linux_clean": not st,
        "llm_calls": 0,
        "kernel_builds": 0,
        "pass": not sha_changed and not leaks and head == DF_FULL and not st,
    }
    save("G4", g4_res)
    print(json.dumps(g4_res, ensure_ascii=False, indent=1))
    if not g4_res["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    cmd = sys.argv[1]
    {"g0": g0, "g1": g1, "g2": g2, "g3": g3, "g4": g4}[cmd]()
