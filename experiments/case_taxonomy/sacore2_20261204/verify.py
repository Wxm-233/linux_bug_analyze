"""sacore2_20261204 verification and regression harness (criteria 23abdcd0...).

    python3 verify.py g0       Pure fixtures + Stage 1 G0 regression (0 calls, 0 builds)
    python3 verify.py g1       req_extract df regression vs recvrole1 (0 calls, 0 builds)
    python3 verify.py g2       3-version anyver_recv (df compat+enhanced, 6617, 5c7388) with shared cache (0 calls)
    python3 verify.py g3       WS matching audit + upstream (arch return/outparam) 0-call supply scan
    python3 verify.py g4       Discipline & environment checks (frozen SHAs, no key leak, clean linux tree)
"""
import hashlib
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

from static_analyzer import anyver_recv as AR  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import req_extract as RE  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402
from static_analyzer import upstream_scan as US  # noqa: E402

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


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ G0 (pure fixtures + Stage 1 G0)
def g0():
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # 1. Stage 1 G0 regression (must stay 66/66)
    p = subprocess.run(
        [sys.executable, str(CT / "sacore1_20261204" / "verify.py"), "g0"],
        capture_output=True, text=True,
    )
    ok("S1-G0 阶段一 66 项纯夹具回归全过", p.returncode == 0 and "G0 True 66/66" in p.stdout, p.stdout.splitlines()[-3:])

    # 2. req_extract pure fixtures (function extraction, depth 0/1 propagation, forwarding macro)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "arch/x86/mm").mkdir(parents=True)
        (td / "mm").mkdir(parents=True)
        (td / "arch/x86/mm/ioremap.c").write_text(
            "static void *__ioremap_caller(unsigned long addr, unsigned long size)\n"
            "{\n"
            "\tif (!phys_addr_valid(addr))\n"
            "\t\treturn NULL;\n"
            "\treturn (void *)addr;\n"
            "}\n"
            "void *ioremap_cache(unsigned long addr, unsigned long size)\n"
            "{\n"
            "\treturn __ioremap_caller(addr, size);\n"
            "}\n",
            encoding="utf-8",
        )
        (td / "arch/arm/mm").mkdir(parents=True)
        (td / "arch/arm/mm/ioremap.c").write_text(
            "void *ioremap(unsigned long addr, unsigned long size) { return (void *)addr; }\n",
            encoding="utf-8",
        )
        (td / "arch/arm/mm/nommu.c").write_text(
            "void *ioremap(unsigned long addr, unsigned long size)\n"
            "{\n"
            "\tif (!size) return NULL;\n"
            "\treturn (void *)addr;\n"
            "}\n",
            encoding="utf-8",
        )
        (td / "mm/caller.c").write_text(
            "void *use_it(unsigned long a, unsigned long s)\n"
            "{\n"
            "\treturn ioremap_cache(a, s);\n"
            "}\n",
            encoding="utf-8",
        )
        funcs, reqs, _cross, meta = RE.extract_funcs_and_reqs(td, use_git=False, jobs=1)
        fnames = sorted(f["name"] for f in funcs)
        ok("RE-1 req_extract 提取函数表正确", fnames == ["__ioremap_caller", "ioremap", "ioremap", "ioremap_cache", "use_it"], fnames)
        d0 = [q for q in reqs if q["holder_name"] == "__ioremap_caller" and q["depth"] == 0]
        d1 = [q for q in reqs if q["holder_name"] == "ioremap_cache" and q["depth"] == 1]
        ok("RE-2 depth 0 与 depth 1 继承提取正确", len(d0) == 1 and len(d1) == 1 and d1[0]["pos"] == [0], (len(d0), len(d1)))

        # 3. filter_nommu & seed_ws_receivers
        ctx = RP.VersionContext("test", td, funcs)
        ok("NM-1 filter_arch_files 过滤 nommu.c 并保留 MMU 定义",
           RP.filter_arch_files(["arch/arm/mm/ioremap.c", "arch/arm/mm/nommu.c"], filter_nommu=True) == ["arch/arm/mm/ioremap.c"])
        ws_rows = [
            {"no": 225, "engine": "WS", "properties": [{"id": "225.1", "text": "w"}],
             "evidence": [{"mode": "i386am", "build": "i386", "F": "bert.c:bert_init", "line": 157, "iface": "ioremap_cache", "arg": 0, "bind": None}]},
        ]
        seeded = RP.seed_ws_receivers(ws_rows, ctx.arch_defs, filter_nommu=True)
        ok("WS-S1 seed_ws_receivers 从 WS 证据补出 ioremap_cache 接收方",
           len(seeded) == 1 and seeded[0][:3] == ("arch/x86/mm/ioremap.c", "ioremap_cache", 0), seeded)

        # 4. anyver_recv off & cached modes (0 network calls, cache_miss recorded cleanly)
        rec_dir = td / "recs"
        rec_dir.mkdir()
        base_tbl = td / "base_table.json"
        TU.jdump({"rows": ws_rows, "note": "base"}, base_tbl)
        cards_in = td / "cards_in"
        cards_in.mkdir()
        TU.jdump({"no": 225}, cards_in / "00225.json")
        cache_dir = td / "empty_cache"
        cache_dir.mkdir()

        t_off, g2_off, st_off = AR.run_anyver_recv(
            rev="test", src_root=td, rec_dir=rec_dir, base_table_path=base_tbl, base_cards_dir=cards_in,
            out_dir=td / "out_off", cache_dir=cache_dir, mode="off",
        )
        ok("AR-1 mode=off 透传原表不变且 g2 通过", g2_off["pass"] and t_off["rows"] == ws_rows and st_off["mode"] == "off")

        t_c, g2_c, st_c = AR.run_anyver_recv(
            rev="test", src_root=td, rec_dir=rec_dir, base_table_path=base_tbl, base_cards_dir=cards_in,
            out_dir=td / "out_cached", cache_dir=cache_dir, mode="cached", ws_seed=True, filter_nommu=True, jobs=1,
        )
        ok("AR-2 mode=cached 空缓存不发网络请求、准确记 cache_miss=1 且 g2 通过",
           g2_c["pass"] and st_c["anchors"] == 1 and st_c["cache_misses"] == 1 and st_c["live_calls"] == 0, st_c)

        # 5. upstream_scan pure fixture (hard assert vs err check vs outparam)
        (td / "mm/up_test.c").write_text(
            "int f_up(struct vm_area_struct *vma, unsigned long addr)\n"
            "{\n"
            "\tunsigned long val = arch_calc_val(addr);\n"
            "\tWARN_ON(val & (PAGE_SIZE - 1));\n"
            "\tint rc = arch_init_foo(addr);\n"
            "\tif (rc < 0)\n"
            "\t\treturn rc;\n"
            "\tunsigned long out;\n"
            "\tarch_get_out(addr, &out);\n"
            "\tBUG_ON(!out);\n"
            "\treturn 0;\n"
            "}\n",
            encoding="utf-8",
        )
        sc = TU.SourceCache(td)
        c1, d1_ = US._inspect_caller_check(sc, "mm/up_test.c", 3, "arch_calc_val", "上行", "返回")
        c2, d2_ = US._inspect_caller_check(sc, "mm/up_test.c", 5, "arch_init_foo", "上行", "返回")
        c3, d3_ = US._inspect_caller_check(sc, "mm/up_test.c", 9, "arch_get_out", "下行+上行（出参）", "入参2")
        ok("UP-1 上行返回 WARN_ON 识别为硬断言", c1 == "硬断言" and d1_ and d1_["line"] == 4, (c1, d1_))
        ok("UP-2 上行返回 if (rc < 0) 识别为错误返回检查", c2 == "错误返回检查" and d2_ and d2_["line"] == 6, (c2, d2_))
        ok("UP-3 上行出参 BUG_ON(!out) 识别为硬断言", c3 == "硬断言" and d3_ and d3_["line"] == 10, (c3, d3_))

    allok = all(r["ok"] for r in rows)
    save("G0", {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows})
    print(f"G0 {allok} {sum(r['ok'] for r in rows)}/{len(rows)}")
    if not allok:
        sys.exit(1)


# ------------------------------------------------------------------ G1 (req_extract df regression vs recvrole1)
def g1():
    OUT.mkdir(parents=True, exist_ok=True)
    funcs, reqs, _cross, meta = RE.extract_funcs_and_reqs(LINUX_GIT, use_git=True, jobs=16)
    ref_funcs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz")
    ref_reqs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz")

    f_key = lambda x: (x["file"], x["line"], x["name"], tuple(x["params"]))  # noqa: E731
    got_f = sorted(funcs, key=f_key)
    want_f = sorted(ref_funcs, key=f_key)
    funcs_eq = got_f == want_f

    r_key = lambda x: (x["holder"], x["origin"], x["line"], tuple(x["pos"]), x["depth"], x["cond"], x["form"], x["exit"])  # noqa: E731
    got_r = sorted(reqs, key=r_key)
    want_r = sorted(ref_reqs, key=r_key)
    reqs_eq = got_r == want_r

    g1_res = {
        "meta": meta,
        "funcs_got": len(funcs),
        "funcs_ref": len(ref_funcs),
        "funcs_identical": funcs_eq,
        "reqs_got": len(reqs),
        "reqs_ref": len(ref_reqs),
        "reqs_identical": reqs_eq,
        "pass": funcs_eq and reqs_eq,
    }
    save("G1", g1_res)
    print(json.dumps(g1_res, ensure_ascii=False, indent=1))
    if not g1_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G2 (3-version anyver_recv with shared cache, 0 calls)
def g2():
    OUT.mkdir(parents=True, exist_ok=True)
    empty_primary = OUT / "shared_cache_ro"
    empty_primary.mkdir(parents=True, exist_ok=True)

    # 1. df compat mode (must match recvmain_20261203 301/301 rows identically)
    t_df_c, g2_df_c, st_df_c = AR.run_anyver_recv(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathall_20261202" / "out" / "table.json",
        base_cards_dir=CT / "pathall_20261202" / "out" / "cards",
        out_dir=OUT / "df_compat",
        cache_dir=empty_primary,
        extra_cache_dirs=SHARED_CACHES,
        funcs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz",
        reqs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz",
        mode="cached",
        state_mode="v1",
        ws_seed=False,
        filter_nommu=False,
        criteria_tag="6b021b8b",
        note_suffix="；recvmain_20261203 给接收方有获准使用前提的行追加候选性质（来源：接收方用法，大模型判角色 + 程序复核，门槛 85%）",
    )
    ref_df = TU.jload(CT / "recvmain_20261203" / "out" / "table.json")
    df_compat_eq = t_df_c["rows"] == ref_df["rows"]

    # 2. df enhanced mode (state_v2 + ws_seed + filter_nommu)
    t_df_e, g2_df_e, st_df_e = AR.run_anyver_recv(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathall_20261202" / "out" / "table.json",
        base_cards_dir=CT / "pathall_20261202" / "out" / "cards",
        out_dir=OUT / "df_enhanced",
        cache_dir=empty_primary,
        extra_cache_dirs=SHARED_CACHES,
        funcs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz",
        reqs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz",
        mode="cached",
        state_mode="v2",
        ws_seed=True,
        filter_nommu=True,
        criteria_tag="sacore2_df_enhanced",
    )
    by_no_e = {r["no"]: r for r in t_df_e["rows"]}
    ioremap_cache_rows = [225, 226, 227, 232, 233, 299]
    ic_attached = {
        no: any(s.get("kind") == "接收方用法" for p in by_no_e[no].get("properties", []) for s in p.get("sources", []))
        for no in ioremap_cache_rows
    }

    # 3. Parent versions 6617da8fb565 & 5c7388bcd59d via git_rev (0 disk archive, 0 calls)
    parents = {}
    for rev in ("6617da8fb565", "5c7388bcd59d"):
        base_dir = CT / "anyverec3_20261202" / "out" / rev
        _t, g2p, stp = AR.run_anyver_recv(
            rev=rev,
            src_root=LINUX_GIT,
            git_rev=rev,
            rec_dir=ANYVER_ROOT / rev,
            base_table_path=base_dir / "table.json",
            base_cards_dir=base_dir / "cards",
            out_dir=OUT / "anyver" / rev,
            cache_dir=empty_primary,
            extra_cache_dirs=SHARED_CACHES,
            funcs_path=CT / "recvrole1_20261202" / "out" / rev / "funcs.json.gz",
            reqs_path=CT / "recvrole1_20261202" / "out" / rev / "reqs.json.gz",
            mode="cached",
            state_mode="v2",
            ws_seed=True,
            filter_nommu=True,
            criteria_tag=f"sacore2_{rev}",
        )
        parents[rev] = {
            "g2_pass": g2p["pass"],
            "anchors": stp["anchors"],
            "sent": stp["sent"],
            "cache_hits": stp["cache_hits"],
            "cache_misses": stp["cache_misses"],
            "cache_hit_rate": stp["cache_hit_rate"],
            "live_calls": stp["live_calls"],
            "accepted": stp["accepted"],
            "rows_total": stp["rows_total"],
            "rows_with_receiver_property": stp["rows_with_receiver_property"],
            "rows_by_engine": stp["rows_by_engine"],
        }

    g2_res = {
        "df_compat": {
            "rows_identical": df_compat_eq,
            "g2_pass": g2_df_c["pass"],
            "rows_with_receiver_property": st_df_c["rows_with_receiver_property"],
            "live_calls": st_df_c["live_calls"],
        },
        "df_enhanced": {
            "g2_pass": g2_df_e["pass"],
            "anchors": st_df_e["anchors"],
            "ws_seeded_slots": st_df_e["ws_seeded_slots"],
            "cache_hits": st_df_e["cache_hits"],
            "cache_misses": st_df_e["cache_misses"],
            "live_calls": st_df_e["live_calls"],
            "accepted": st_df_e["accepted"],
            "rows_with_receiver_property": st_df_e["rows_with_receiver_property"],
            "rows_by_engine": st_df_e["rows_by_engine"],
            "ioremap_cache_rows_attached": ic_attached,
        },
        "parents": parents,
        "pass": (
            df_compat_eq
            and g2_df_c["pass"]
            and g2_df_e["pass"]
            and st_df_c["live_calls"] == 0
            and st_df_e["live_calls"] == 0
            and all(ic_attached.values())
            and all(v["g2_pass"] and v["live_calls"] == 0 for v in parents.values())
        ),
    }
    save("G2", g2_res)
    print(json.dumps(g2_res, ensure_ascii=False, indent=1))
    if not g2_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G3 (WS matching audit + upstream 0-call supply scan)
def g3():
    OUT.mkdir(parents=True, exist_ok=True)
    funcs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz")
    reqs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz")
    ctx = RP.VersionContext(DF_REV, LINUX_GIT, funcs)
    base_rows = TU.jload(CT / "pathall_20261202" / "out" / "table.json")["rows"]
    ref_prems = TU.jload(CT / "recvmain_20261203" / "out" / "receiver_premises.json")["premises"]

    ws_audit = US.audit_ws_matching(base_rows, ref_prems, ANYVER_ROOT / DF_REV, ctx.arch_defs, reqs)
    TU.jdump(ws_audit, OUT / "ws_match_audit.json")

    up_supply = US.scan_upstream_supply(ANYVER_ROOT / DF_REV, LINUX_GIT, table_rows=base_rows)
    TU.jdump(up_supply, OUT / "upstream_supply.json")

    g3_res = {
        "ws_audit_summary": {k: ws_audit[k] for k in (
            "ws_total_rows", "ws_matched_rows", "ws_unmatched_rows",
            "q_ws_fallback_attachments", "q_ws_nommu_hits", "q_ws_multi_file_hits",
            "q_ws_same_arg_all", "unmatched_reason_counts",
        )},
        "upstream_summary": {k: up_supply[k] for k in (
            "raw_records_by_dir", "unique_sites_total", "unique_sites_non_utility",
            "distinct_ifaces_total", "distinct_ifaces_non_utility",
            "classification_all", "classification_non_utility", "classification_outparam",
            "hard_assert_distinct_ifaces", "range_align_distinct_ifaces",
            "overlap_hard_ifaces_in_table", "overlap_hard_caller_funcs_in_table",
        )},
        "pass": (
            ws_audit["ws_total_rows"] == 78
            and up_supply["raw_records_by_dir"].get("上行", 0) > 0
            and (OUT / "ws_match_audit.json").exists()
            and (OUT / "upstream_supply.json").exists()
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
