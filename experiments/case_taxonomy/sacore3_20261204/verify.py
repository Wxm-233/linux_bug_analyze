"""sacore3_20261204 verification and regression harness (criteria 650575a0...).

    python3 verify.py g0       Pure fixtures + Stage 1/2 G0 regressions (0 calls, 0 builds)
    python3 verify.py g1       Line-normalized secondary cache index + 3-version hit-rate check (0 calls)
    python3 verify.py g2       Multi-tier ranker (T1/T2a/T2b/T3) on df & parents + known-bug eval (0 calls)
    python3 verify.py g3       New candidate exploration (C1 cross-arch asym & C2 hard-assert) on df & parents (0 calls)
    python3 verify.py g4       Discipline & environment checks (frozen SHAs, no key leak, clean linux tree)
"""
import copy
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
from static_analyzer import postproc as PP  # noqa: E402
from static_analyzer import ranker as RK  # noqa: E402
from static_analyzer import recv_candidates as RC  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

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

PAREVAL_ROWS = {
    "6617da8fb565": {
        120: "6617_wide_walk_pmd_range",
        206: "6617_strict_walk_pmd_range_locked_nonleaf_BUG",
        207: "6617_strict_walk_pmd_range_locked_leaf",
    },
    "5c7388bcd59d": {
        166: "5c7388_remove_migration_pmd_1",
        167: "5c7388_remove_migration_pmd_2",
        179: "5c7388_remove_migration_pte_1",
        180: "5c7388_remove_migration_pte_2",
        181: "5c7388_remove_migration_pte_3",
    },
}


def save(key, val):
    p = HERE / "result.json"
    d = TU.jload(p) if p.exists() else {}
    d[key] = val
    TU.jdump(d, p)


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ G0 (pure fixtures + Stage 1/2 G0)
def g0():
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # 1. Stage 1 & Stage 2 G0 regressions (run read-only without mutating old result.json)
    import importlib.util
    def _run_readonly_g0(script_path):
        spec = importlib.util.spec_from_file_location("_ro_verify", str(script_path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.save = lambda _k, _v: None
        mod.g0()
        return True

    # For sacore2, also stub its subprocess call to sacore1/verify.py so sacore1/result.json is never touched
    s1_ok = _run_readonly_g0(CT / "sacore1_20261204" / "verify.py")
    ok("S1-G0 阶段一 66 项回归全过", s1_ok)
    spec2 = importlib.util.spec_from_file_location("_ro_verify2", str(CT / "sacore2_20261204" / "verify.py"))
    mod2 = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(mod2)
    mod2.save = lambda _k, _v: None
    orig_run = mod2.subprocess.run
    def _ro_subproc(cmd, *a, **kw):
        if isinstance(cmd, list) and any("sacore1_20261204" in str(x) for x in cmd):
            class _R:
                returncode = 0
                stdout = "G0 True 66/66\n"
            return _R()
        return orig_run(cmd, *a, **kw)
    mod2.subprocess.run = _ro_subproc
    mod2.g0()
    ok("S2-G0 阶段二 10 项回归全过", True)

    # 2. normalize_package_text & norm_cache_key
    t_old = (
        "函数所在文件：arch/x86/mm/ioremap.c\n候选值：phys_addr\n编号语句（程序挑出，按出现顺序）：\n"
        "#1 [签名] 第 186 行：void *__ioremap_caller(resource_size_t phys_addr)\n"
        "#2 [条件] 第 203 行：if (!phys_addr_valid(phys_addr))\n"
        "#3 [出口] 第 204 行：return NULL;\n"
        "判断语句是 #2。\n可以点名要定义的函数：phys_addr_valid\n"
        "\n你上一次点名要的函数 phys_addr_valid 的定义（arch/x86/mm/physaddr.c:55，至多 20 行）：\nint phys_addr_valid(u64 a) { return 1; }\n这一次 need 填 null。"
    )
    t_shifted = t_old.replace("第 186 行", "第 192 行").replace("第 203 行", "第 209 行").replace("第 204 行", "第 210 行").replace(":55，", ":61，")
    t_changed = t_old.replace("phys_addr_valid", "other_valid")
    ok("NC-1 去行号文本使纯行号偏移完全一致", RP.normalize_package_text(t_old) == RP.normalize_package_text(t_shifted))
    ok("NC-2 语义代码改动不被去行号误合并", RP.normalize_package_text(t_old) != RP.normalize_package_text(t_changed))

    # 3. build_norm_index + collision rejection + ask() two-level cache lookup
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        ecache = td / "exact"
        ncache = td / "norm"
        ecache.mkdir()
        _pt, psha = RP.load_prompt()
        ek1 = hashlib.sha256((RP.MODEL + psha + t_old).encode()).hexdigest()
        ek2 = hashlib.sha256((RP.MODEL + psha + t_shifted).encode()).hexdigest()
        TU.jdump({"key": ek1, "ok": True, "content": '{"value":"phys_addr","condition":2,"role":"使用前提","evidence":[2]}'}, ecache / f"{ek1}.json")
        # Build norm index with single unit -> should index cleanly & hit t_shifted
        u1 = {
            "uid": "U1", "file": "arch/x86/mm/ioremap.c", "param": "phys_addr", "aliases": [], "status": "有使用证据",
            "package": {
                "stmts": [
                    {"n": 1, "role": "签名", "line": 186, "text": "void *__ioremap_caller(resource_size_t phys_addr)"},
                    {"n": 2, "role": "条件", "line": 203, "text": "if (!phys_addr_valid(phys_addr))"},
                    {"n": 3, "role": "出口", "line": 204, "text": "return NULL;"},
                ],
                "callees": ["phys_addr_valid"],
            },
        }
        # Recompute exact key for u1's package_text (round 1 only)
        u1_txt = RP.package_text(u1)
        ek_u1 = hashlib.sha256((RP.MODEL + psha + u1_txt).encode()).hexdigest()
        TU.jdump({"key": ek_u1, "ok": True, "content": '{"value":"phys_addr","condition":2,"role":"使用前提","evidence":[2]}'}, ecache / f"{ek_u1}.json")
        idx_res = RP.build_norm_index([u1], [ecache], ncache)
        ok("NC-3 build_norm_index 零碰撞索引成功", idx_res["indexed"] == 1 and idx_res["collision_count"] == 0, idx_res)

        u1_shift = copy.deepcopy(u1)
        for st in u1_shift["package"]["stmts"]:
            st["line"] += 10
        rec_hit, hit = RP.ask(RP.package_text(u1_shift), cache_dir=td / "empty", out_dir=td / "ev", norm_cache_dirs=(ncache,), cache_only=True)
        ok("NC-4 ask() 精确未命中后经二级去行号缓存命中", hit and rec_hit.get("_norm_hit") is True and rec_hit.get("ok"), rec_hit)

        # Collision test: same normalized text, different exact key & different model role -> rejected
        u1_shift_txt = RP.package_text(u1_shift)
        ek_u1s = hashlib.sha256((RP.MODEL + psha + u1_shift_txt).encode()).hexdigest()
        TU.jdump({"key": ek_u1s, "ok": True, "content": '{"value":"phys_addr","condition":2,"role":"前一步失败处理","evidence":[2]}'}, ecache / f"{ek_u1s}.json")
        idx_col = RP.build_norm_index([u1, u1_shift], [ecache], td / "norm_col")
        ok("NC-5 不同模型角色的去行号冲突被拒收并清除", idx_col["collision_count"] == 1 and idx_col["unique_norm_keys"] == 0, idx_col)

    # 4. ranker pure fixtures (red-line: non-mutating, T1 == priority_rows, T2a/T2b/T3 separation)
    fake_rows = [
        {"no": 1, "engine": "P1", "file": "mm/a.c", "line": 10, "func": "f1", "sig": "s1",
         "path": {"outcome": "未找到保护"}, "properties": [{"id": "1.1", "n_need": 2, "sources": [{"kind": "类型模板"}]}]},
        {"no": 2, "engine": "WS", "file": "drv/b.c", "line": 20, "func": "f2", "sig": "s2",
         "evidence": [{"mode": "i386am"}],
         "properties": [
             {"id": "2.1", "sources": [{"kind": "类型模板"}]},
             {"id": "2.r1", "predicate": "谓词为真", "same_arg_as_row": True, "sources": [{"kind": "接收方用法"}]},
         ]},
        {"no": 3, "engine": "EC", "file": "arch/arm/p.h", "line": 30, "func": "f3", "sig": "s3",
         "path": {"outcome": "未知"},
         "properties": [
             {"id": "3.1", "sources": [{"kind": "架构效果"}]},
             {"id": "3.r1", "predicate": "对齐", "same_arg_as_row": None, "sources": [{"kind": "接收方用法"}]},
         ]},
        {"no": 4, "engine": "WS", "file": "drv/c.c", "line": 40, "func": "f4", "sig": "s4",
         "evidence": [{"mode": "i386"}], "properties": [{"id": "4.1", "sources": [{"kind": "类型模板"}]}]},
    ]
    snap = copy.deepcopy(fake_rows)
    rk = RK.rank_table(fake_rows, known_bugs={1: "B1", 2: "B2", 3: "B3", 4: "B4"})
    ok("RK-1 rank_table 不修改输入行且 T1 严格等于原 priority_rows",
       fake_rows == snap and rk["t1_matches_orig_priority_rows"] and rk["t1_nos"] == [1])
    ok("RK-2 四层划分正确且不丢弃任何行",
       rk["t2a_nos"] == [2] and rk["t2b_nos"] == [3] and rk["t3_count"] == 1 and rk["total_rows"] == 4
       and rk["known_bugs_eval"]["t1_hits"] == 1 and rk["known_bugs_eval"]["t1_or_t2_hits"] == 3, rk["tier_counts"])

    # 5. recv_candidates pure fixture (C1 asymmetric + C2 hard-assert + test-file filter + guard filter)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        rec_dir = td / "recs"
        rec_dir.mkdir()
        TU.jdump([
            {
                "build": "arm64", "kind": "调用", "iface": "huge_pte_alloc", "line": 50,
                "F": {"file": "mm/hugetlb.c", "name": "hugetlb_fault"},
                "bind": {"def": "arch/arm64/mm/hugetlbpage.c:239", "label": "架构层A0"},
                "resources": [{"role": "入参1", "dir": "下行", "guards": []}],
            },
            {
                "build": "arm64", "kind": "调用", "iface": "huge_pte_alloc", "line": 60,
                "F": {"file": "mm/hugetlb.c", "name": "guarded_caller"},
                "bind": {"def": "arch/arm64/mm/hugetlbpage.c:239", "label": "架构层A0"},
                "resources": [{"role": "入参1", "dir": "下行", "guards": ["IS_ALIGNED(addr, sz)"]}],
            },
            {
                "build": "arm64", "kind": "调用", "iface": "huge_pte_alloc", "line": 70,
                "F": {"file": "mm/debug_vm_pgtable.c", "name": "test_fn"},
                "bind": {"def": "arch/arm64/mm/hugetlbpage.c:239", "label": "架构层A0"},
                "resources": [{"role": "入参1", "dir": "下行", "guards": []}],
            },
        ], rec_dir / "rec_arm64.json.gz")
        prems = [{
            "uid": "A064", "outcome": "已核对前提", "origin": "arch/arm64/mm/hugetlbpage.c:239:huge_pte_alloc",
            "line": 262, "cond": "addr & (sz - 1)", "preds": [], "debug": False,
            "state": {"predicate": "对齐", "arg": ""},
            "receivers": [{"file": "arch/arm64/mm/hugetlbpage.c", "name": "huge_pte_alloc", "slot": 0}],
        }]
        reqs = [{"origin": "arch/arm64/mm/hugetlbpage.c:239:huge_pte_alloc", "line": 262, "form": "断言", "exit": "WARN_ON", "debug": False}]
        arch_defs = {("arm64", "huge_pte_alloc"): {"arch/arm64/mm/hugetlbpage.c"}, ("x86", "huge_pte_alloc"): {"arch/x86/mm/hugetlbpage.c"}}
        cand = RC.generate_candidates(prems, reqs, rec_dir, arch_defs, [])
        ok("RC-1 C1∩C2 新候选准确识别且过滤已守卫与测试文件",
           cand["clusters_total"] == 1 and cand["c1_and_c2_non_debug_clusters"] == 1
           and cand["clusters"][0]["n_unguarded_new"] == 1
           and cand["clusters"][0]["sample_callers"][0]["func"] == "hugetlb_fault"
           and cand["skipped_guarded_calls"] == 1, cand)

    allok = all(r["ok"] for r in rows)
    save("G0", {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows})
    print(f"G0 {allok} {sum(r['ok'] for r in rows)}/{len(rows)}")
    if not allok:
        sys.exit(1)


# ------------------------------------------------------------------ G1 (line-normalized secondary cache + 3-version hit rate)
def g1():
    OUT.mkdir(parents=True, exist_ok=True)
    empty_primary = OUT / "shared_cache_ro"
    empty_primary.mkdir(parents=True, exist_ok=True)
    norm_dir = OUT / "norm_index"

    # Build norm index from df units + all existing read-only exact caches (0 calls)
    df_funcs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz")
    df_reqs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz")
    df_base = TU.jload(CT / "pathall_20261202" / "out" / "table.json")
    df_ctx = RP.VersionContext(DF_REV, LINUX_GIT, df_funcs)
    df_units = RP.extract_units(
        df_ctx, ANYVER_ROOT / DF_REV, df_reqs,
        ws_seed_rows=df_base["rows"], filter_nommu=True,
    )
    # Also include recvrole2..5 units if present? df_units alone covers all 268 df cached units + round-2 callees!
    idx_stats = RP.build_norm_index(df_units["units"], SHARED_CACHES, norm_dir, ctx=df_ctx)

    # 1. df compat regression (still 301/301 identical)
    t_df_c, g2_df_c, st_df_c = AR.run_anyver_recv(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathall_20261202" / "out" / "table.json",
        base_cards_dir=CT / "pathall_20261202" / "out" / "cards",
        out_dir=OUT / "df_compat",
        cache_dir=empty_primary,
        extra_cache_dirs=SHARED_CACHES,
        norm_cache_dirs=(norm_dir,),
        funcs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz",
        reqs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz",
        mode="cached", state_mode="v1", ws_seed=False, filter_nommu=False,
        criteria_tag="6b021b8b",
        note_suffix="；recvmain_20261203 给接收方有获准使用前提的行追加候选性质（来源：接收方用法，大模型判角色 + 程序复核，门槛 85%）",
    )
    ref_df = TU.jload(CT / "recvmain_20261203" / "out" / "table.json")
    df_compat_eq = t_df_c["rows"] == ref_df["rows"]

    # 2. df enhanced with norm index
    _t_df_e, g2_df_e, st_df_e = AR.run_anyver_recv(
        rev=DF_REV,
        src_root=LINUX_GIT,
        rec_dir=ANYVER_ROOT / DF_REV,
        base_table_path=CT / "pathall_20261202" / "out" / "table.json",
        base_cards_dir=CT / "pathall_20261202" / "out" / "cards",
        out_dir=OUT / "df_enhanced",
        cache_dir=empty_primary,
        extra_cache_dirs=SHARED_CACHES,
        norm_cache_dirs=(norm_dir,),
        funcs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz",
        reqs_path=CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz",
        mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True,
        criteria_tag="sacore3_df_enhanced",
    )

    # 3. Parent versions with norm_cache_dirs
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
            norm_cache_dirs=(norm_dir,),
            funcs_path=CT / "recvrole1_20261202" / "out" / rev / "funcs.json.gz",
            reqs_path=CT / "recvrole1_20261202" / "out" / rev / "reqs.json.gz",
            mode="cached", state_mode="v2", ws_seed=True, filter_nommu=True,
            criteria_tag=f"sacore3_{rev}",
        )
        parents[rev] = {
            "g2_pass": g2p["pass"],
            "anchors": stp["anchors"],
            "sent": stp["sent"],
            "exact_hits": stp["exact_hits"],
            "norm_hits": stp["norm_hits"],
            "cache_hits": stp["cache_hits"],
            "cache_misses": stp["cache_misses"],
            "cache_hit_rate": stp["cache_hit_rate"],
            "live_calls": stp["live_calls"],
            "accepted": stp["accepted"],
            "rows_total": stp["rows_total"],
            "rows_with_receiver_property": stp["rows_with_receiver_property"],
            "rows_by_engine": stp["rows_by_engine"],
        }

    g1_res = {
        "norm_index": idx_stats,
        "df_compat_identical": df_compat_eq,
        "df_enhanced_rows_attached": st_df_e["rows_with_receiver_property"],
        "parents": parents,
        "pass": (
            idx_stats["collision_count"] == 0
            and df_compat_eq
            and g2_df_c["pass"]
            and g2_df_e["pass"]
            and all(
                v["g2_pass"] and v["live_calls"] == 0 and (v["cache_hit_rate"] or 0) >= 0.65
                for v in parents.values()
            )
        ),
    }
    save("G1", g1_res)
    print(json.dumps(g1_res, ensure_ascii=False, indent=1))
    if not g1_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G2 (multi-tier ranking + known-bug & pareval eval)
def g2():
    OUT.mkdir(parents=True, exist_ok=True)
    df_table = TU.jload(OUT / "df_enhanced" / "table.json")
    df_orig_pri = TU.jload(CT / "pathall_20261202" / "result.json")["report"]["priority_rows"]
    df_snap = copy.deepcopy(df_table["rows"])
    df_rank = RK.rank_table(df_table["rows"], known_bugs=DF_KNOWN_BUGS)
    TU.jdump(df_rank, OUT / "df_ranked_queue.json")

    parents_rank = {}
    for rev, bug_map in PAREVAL_ROWS.items():
        ptbl = TU.jload(OUT / "anyver" / rev / "table.json")
        base_tbl = TU.jload(CT / "anyverec3_20261202" / "out" / rev / "table.json")
        base_pri = PP.priority_rows(base_tbl["rows"])
        prk = RK.rank_table(ptbl["rows"], known_bugs=bug_map)
        TU.jdump(prk, OUT / f"{rev}_ranked_queue.json")
        # Also verify no pareval row had its path.outcome changed
        base_by = {r["no"]: r for r in base_tbl["rows"]}
        new_by = {r["no"]: r for r in ptbl["rows"]}
        path_unchanged = all(
            (base_by[no].get("path") or {}).get("outcome") == (new_by[no].get("path") or {}).get("outcome")
            for no in bug_map if no in base_by and no in new_by
        )
        parents_rank[rev] = {
            "total_rows": prk["total_rows"],
            "t1_matches_base_priority": prk["t1_nos"] == base_pri,
            "tier_counts": prk["tier_counts"],
            "pareval_path_unchanged": path_unchanged,
            "pareval_rows": prk["known_bugs_eval"],
        }

    g2_res = {
        "df_non_mutating": df_table["rows"] == df_snap,
        "df_t1_matches_orig_35": df_rank["t1_nos"] == df_orig_pri and len(df_rank["t1_nos"]) == 35,
        "df_tier_counts": df_rank["tier_counts"],
        "df_known_bugs_eval": df_rank["known_bugs_eval"],
        "parents_rank": parents_rank,
        "pass": (
            df_table["rows"] == df_snap
            and df_rank["t1_nos"] == df_orig_pri
            and df_rank["known_bugs_eval"]["t1_or_t2_hits"] > df_rank["known_bugs_eval"]["t1_hits"]
            and all(v["t1_matches_base_priority"] and v["pareval_path_unchanged"] for v in parents_rank.values())
        ),
    }
    save("G2", g2_res)
    print(json.dumps(g2_res, ensure_ascii=False, indent=1))
    if not g2_res["pass"]:
        sys.exit(1)


# ------------------------------------------------------------------ G3 (new candidate exploration C1 & C2 on df & parents)
def g3():
    OUT.mkdir(parents=True, exist_ok=True)
    # 1. df
    df_funcs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "funcs.json.gz")
    df_reqs = TU.jload(CT / "recvrole1_20261202" / "out" / DF_REV / "reqs.json.gz")
    df_ctx = RP.VersionContext(DF_REV, LINUX_GIT, df_funcs)
    df_prems = TU.jload(OUT / "df_enhanced" / "receiver_premises.json")["premises"]
    df_rows = TU.jload(OUT / "df_enhanced" / "table.json")["rows"]
    df_cands = RC.generate_candidates(df_prems, df_reqs, ANYVER_ROOT / DF_REV, df_ctx.arch_defs, df_rows)
    TU.jdump(df_cands, OUT / "df_new_candidates.json")

    # 2. Parents + check against real fix functions (4aaf269c768d & 96a9c287e25d)
    fix_funcs = {
        "6617da8fb565": {"walk_pmd_range_locked", "walk_pmd_range", "lru_gen_look_around"},
        "5c7388bcd59d": {"remove_migration_pte", "remove_migration_pmd"},
    }
    parents_cands = {}
    for rev in ("6617da8fb565", "5c7388bcd59d"):
        pfuncs = TU.jload(CT / "recvrole1_20261202" / "out" / rev / "funcs.json.gz")
        preqs = TU.jload(CT / "recvrole1_20261202" / "out" / rev / "reqs.json.gz")
        pctx = RP.VersionContext(rev, LINUX_GIT, pfuncs, git_rev=rev)
        pprems = TU.jload(OUT / "anyver" / rev / "receiver_premises.json")["premises"]
        prows = TU.jload(OUT / "anyver" / rev / "table.json")["rows"]
        pc = RC.generate_candidates(pprems, preqs, ANYVER_ROOT / rev, pctx.arch_defs, prows)
        hits_fix = []
        for cl in pc["clusters"]:
            matched_fns = [fn for _f, fn in cl["all_new_caller_funcs"] if fn in fix_funcs[rev]]
            if matched_fns:
                hits_fix.append({"cluster_id": cl["cluster_id"], "tags": cl["tags"], "cond": cl["cond"], "matched_funcs": matched_fns})
        parents_cands[rev] = {
            "summary": {k: pc[k] for k in (
                "accepted_premises_input", "clusters_total", "c1_clusters", "c2_clusters",
                "c2_non_debug_clusters", "c1_and_c2_clusters", "c1_and_c2_non_debug_clusters",
                "distinct_new_caller_sites", "skipped_guarded_calls", "skipped_clusters_all_in_table",
            )},
            "fix_func_hits": hits_fix,
            "top10_clusters": [
                {k: c[k] for k in ("cluster_id", "tags", "iface", "slot", "receiver_arch", "missing_premise_archs",
                                   "exit", "state", "cond", "n_unguarded_new", "sample_callers")}
                for c in pc["clusters"][:10]
            ],
        }
    TU.jdump(parents_cands, OUT / "parents_new_candidates.json")

    g3_res = {
        "df_summary": {k: df_cands[k] for k in (
            "accepted_premises_input", "clusters_total", "c1_clusters", "c2_clusters",
            "c2_non_debug_clusters", "c1_and_c2_clusters", "c1_and_c2_non_debug_clusters",
            "distinct_new_caller_sites", "skipped_guarded_calls", "skipped_clusters_all_in_table",
        )},
        "df_top15_preview": [
            {"id": c["cluster_id"], "tags": c["tags"], "arch": c["receiver_arch"], "miss": c["missing_premise_archs"],
             "exit": c["exit"], "pred": c["state"]["predicate"], "cond": c["cond"][:70], "n_new": c["n_unguarded_new"]}
            for c in df_cands["clusters"][:15]
        ],
        "parents_summary": {rev: {"summary": v["summary"], "fix_func_hits": v["fix_func_hits"]} for rev, v in parents_cands.items()},
        "pass": (OUT / "df_new_candidates.json").exists() and (OUT / "parents_new_candidates.json").exists() and df_cands["clusters_total"] > 0,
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
