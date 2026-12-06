"""llm_b1_triage_20261206: Kimi-K3.1-Pro B1 width-narrowing triage + Top-99 `证据不足` resolution (Plan 21 Direction C).

Usage:
    python3 run_b1_triage.py g0       Run 10 pure unit fixtures (0 LLM calls)
    python3 run_b1_triage.py run_c1   Run live Kimi-K3.1-Pro triage on all 58 B1 rows (52 families) on df2908090cda
    python3 run_b1_triage.py run_c2   Run live Kimi-K3.1-Pro semantic audit on all 11 Top-99 `证据不足` families on 07b4377bdbe7
"""
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(REPO))

from static_analyzer import llm_b1_triage as BT  # noqa: E402
from static_analyzer import llm_witness as LW  # noqa: E402
from static_analyzer import recv_premise as RP  # noqa: E402
from static_analyzer import textutil as TU  # noqa: E402

LINUX_GIT = Path("/root/repos/linux")
KEY_FILE = REPO / ".env.kimi"
OUT = HERE / "out"
CACHE_DIR = OUT / "cache"

KNOWN_B1_BUGS = {
    ("kernel/crash_core.c", "crash_shrink_memory"): "B-2026-11-28-2",
    ("kernel/rcu/srcutree.c", "srcu_should_expedite"): "B-2026-11-28-1",
}

INSUFF_PROMPT = """你是 Linux 内核跨架构静态分析与硬件地址域专家。以下是一条目前人工标注为“证据不足”的候选告警（主要是 32 位 ARM/i386 上 64 位物理地址/资源大小向 32 位 unsigned long 窄化，或特定架构页表编码问题）。

请**仅依据本次提供的真实内核源码片段**，严谨评估该告警在 32 位 LPAE/PAE (`PHYS_ADDR_T_64BIT` / 64 位 BAR / >4GB 物理地址) 或目标架构下的真实缺陷可能性，给出三选一结论：
- `"likely_real_bug"`：存在清晰源码路径表明 >4GB 物理地址或非法编码可到达目标位置且无前置拦截；
- `"likely_benign"`：源码中存在明确前置范围/上界/架构限制证明不会触发截断或非法状态；
- `"still_insufficient"`：关键前置约束取决于外部设备树/固件/BIOS 或未给出的跨文件调用方，无法从当前片段定论。

只输出严格 JSON：
```json
{
  "verdict": "likely_real_bug | likely_benign | still_insufficient",
  "witness": [
    {"file": "相对路径", "line": 123, "quote": "逐字连续源码子串", "role": "risk_path | bound_guard | domain_fact"}
  ],
  "reason": "不超过120字的中文严谨说明"
}
```
禁止编造上下文未给出的文件或源码行。"""


def run_g0():
    checks = []
    def ok(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        print(f"{'OK  ' if cond else 'FAIL'} {name}" + (f" ({detail})" if detail else ""))

    pkg_assign = {
        "file": "kernel/foo.c", "func": "foo", "line": 20, "site_kind": "assign", "callee": "",
        "func_start": 10, "func_end": 30, "proto_file": None,
        "allowed_lines": {
            "kernel/foo.c": {
                10: "static void foo(u64 sz)",
                14: "    if (sz > UINT_MAX) return;",
                20: "    unsigned long x = sz;",
                25: "    if (x > 10) return;",
            }
        },
    }
    pkg_call = {
        "file": "drivers/bar.c", "func": "bar", "line": 40, "site_kind": "call_arg#1", "callee": "ioremap",
        "func_start": 30, "func_end": 50, "proto_file": "include/asm-generic/io.h",
        "allowed_lines": {
            "drivers/bar.c": {40: "    base = ioremap(res->start, resource_size(res));"},
            "include/asm-generic/io.h": {100: "void __iomem *ioremap(phys_addr_t offset, size_t size);"},
        },
    }

    # B-F01: valid explicit_range_clamp
    st, fails, vw = BT.verify_b1_witness(pkg_assign, {
        "verdict": "benign_bounded", "benign_kind": "explicit_range_clamp", "truncation_risk": "none",
        "witness": [{"file": "kernel/foo.c", "line": 14, "quote": "if (sz > UINT_MAX) return;", "role": "clamp"}],
        "reason": "前置上界检查",
    })
    ok("B-F01 合法 explicit_range_clamp 通过", st == "llm_benign_bounded" and len(vw) == 1, f"{st} {fails}")

    # B-F02: hallucinated quote rejected by B-W2
    st, fails, _ = BT.verify_b1_witness(pkg_assign, {
        "verdict": "benign_bounded", "benign_kind": "explicit_range_clamp", "truncation_risk": "none",
        "witness": [{"file": "kernel/foo.c", "line": 14, "quote": "sz = min_t(u64, sz, 100);", "role": "clamp"}],
        "reason": "幻觉",
    })
    ok("B-F02 B-W2 拒收幻觉引文", st == "llm_rejected_unverified" and any("B-W2" in f for f in fails))

    # B-F03: post-line clamp rejected by B-W3
    st, fails, _ = BT.verify_b1_witness(pkg_assign, {
        "verdict": "benign_bounded", "benign_kind": "explicit_range_clamp", "truncation_risk": "none",
        "witness": [{"file": "kernel/foo.c", "line": 25, "quote": "if (x > 10) return;", "role": "clamp"}],
        "reason": "后置检查",
    })
    ok("B-F03 B-W3 拒收窄化之后的行", st == "llm_rejected_unverified" and any("B-W3" in f for f in fails))

    # B-F04: api_32bit_va_size on assign rejected by B-W4
    st, fails, _ = BT.verify_b1_witness(pkg_assign, {
        "verdict": "benign_bounded", "benign_kind": "api_32bit_va_size", "truncation_risk": "none",
        "witness": [{"file": "kernel/foo.c", "line": 20, "quote": "unsigned long x = sz;", "role": "truncation_site"}],
        "reason": "错用于 assign",
    })
    ok("B-F04 B-W4 拒收将 api_32bit_va_size 用于 assign", st == "llm_rejected_unverified" and any("B-W4" in f for f in fails))

    # B-F05: valid api_32bit_va_size on call_arg#1 with prototype passes
    st, fails, vw = BT.verify_b1_witness(pkg_call, {
        "verdict": "benign_bounded", "benign_kind": "api_32bit_va_size", "truncation_risk": "none",
        "witness": [
            {"file": "drivers/bar.c", "line": 40, "quote": "ioremap(res->start, resource_size(res))", "role": "truncation_site"},
            {"file": "include/asm-generic/io.h", "line": 100, "quote": "void __iomem *ioremap(phys_addr_t offset, size_t size);", "role": "api_signature"},
        ],
        "reason": "ioremap 长度参数为 32 位虚拟地址空间 size_t",
    })
    ok("B-F05 合法 call_arg#1 api_32bit_va_size 通过", st == "llm_benign_bounded" and len(vw) == 2, f"{st} {fails}")

    # B-F06: truncation_risk != none rejected by B-W1
    st, fails, _ = BT.verify_b1_witness(pkg_call, {
        "verdict": "benign_bounded", "benign_kind": "api_32bit_va_size", "truncation_risk": "possible",
        "witness": [{"file": "drivers/bar.c", "line": 40, "quote": "ioremap(res->start, resource_size(res))", "role": "truncation_site"}],
        "reason": "存在风险",
    })
    ok("B-F06 B-W1 拒收 truncation_risk=possible", st == "llm_rejected_unverified" and any("B-W1" in f for f in fails))

    # B-F07: suspicious_truncation & uncertain preserved cleanly
    st1, _, _ = BT.verify_b1_witness(pkg_assign, {"verdict": "suspicious_truncation", "benign_kind": "none", "truncation_risk": "high", "witness": [], "reason": "可能截断"})
    st2, _, _ = BT.verify_b1_witness(pkg_assign, {"verdict": "uncertain", "benign_kind": "none", "truncation_risk": "possible", "witness": [], "reason": "不确定"})
    ok("B-F07 suspicious 与 uncertain 均保留", st1 == "llm_suspicious_truncation" and st2 == "llm_uncertain")

    # B-F08: Real context extraction on df crash_shrink_memory + mock replay 0-call match
    b1_scan = TU.jload(CT / "b1width_20261206/out/b1_df_scan.json")
    row_crash = next(r for r in b1_scan["qualified_rows"] if r["func"] == "crash_shrink_memory")
    reader = LW.GitSourceReader(LINUX_GIT, "df2908090cda")
    pkg_crash = BT.build_b1_context_package(row_crash, reader)
    ok(
        "B-F08 真实提取 crash_shrink_memory 上下文",
        488 in pkg_crash["allowed_lines"]["kernel/crash_core.c"],
        f"bounds={pkg_crash['func_start']}-{pkg_crash['func_end']}",
    )

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        seen = []
        def mock_tr(body):
            seen.append(body)
            return {"choices": [{"message": {"content": json.dumps({
                "verdict": "suspicious_truncation", "benign_kind": "none", "truncation_risk": "high",
                "witness": [{"file": "kernel/crash_core.c", "line": 488, "quote": "ram_size", "role": "truncation_site"}],
                "reason": "物理内存大小可能超过4GB",
            })}}], "usage": {"total_tokens": 40}}
        ann1, rep1 = BT.triage_b1_rows([row_crash], LINUX_GIT, "df2908090cda", cache_dir=td / "c", out_dir=td / "o", transport=mock_tr, mode="live", max_workers=1)
        ann2, rep2 = BT.triage_b1_rows([row_crash], LINUX_GIT, "df2908090cda", cache_dir=td / "c", out_dir=td / "o", transport=RP.no_net_transport, mode="cached", max_workers=1)
        ok(
            "B-F09 mock 调 Kimi-K3.1-Pro 且二次离线回放 0 调用一致",
            len(seen) == 1 and seen[0]["model"] == "Kimi-K3.1-Pro"
            and rep1["live_calls"] == 1 and rep2["live_calls"] == 0
            and rep1["surviving_families"] == rep2["surviving_families"] == 1,
        )

    all_pass = all(c["pass"] for c in checks)
    OUT.mkdir(parents=True, exist_ok=True)
    TU.jdump({"g0_pass": all_pass, "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}, OUT / "g0_fixtures.json")
    print(f"\nDirection C G0 SUMMARY: {'PASS' if all_pass else 'FAIL'} ({sum(c['pass'] for c in checks)}/{len(checks)})")
    if not all_pass:
        sys.exit(1)


def run_c1():
    OUT.mkdir(parents=True, exist_ok=True)
    b1_scan = TU.jload(CT / "b1width_20261206/out/b1_df_scan.json")
    qrows = b1_scan["qualified_rows"]
    print(f"[C1] Running live Kimi-K3.1-Pro triage on {len(qrows)} B1 rows (52 families)...")
    ann, rep = BT.triage_b1_rows(
        qrows, LINUX_GIT, "df2908090cda",
        cache_dir=CACHE_DIR, out_dir=OUT / "c1_b1",
        key_file=KEY_FILE, mode="live", max_workers=2, budget=120,
    )
    TU.jdump({"report": rep, "rows": ann}, OUT / "c1_b1_triaged.json")

    # Verify offline 0-call replay exact match on all ok=True cached rows
    ann_r, rep_r = BT.triage_b1_rows(
        qrows, LINUX_GIT, "df2908090cda",
        cache_dir=CACHE_DIR, out_dir=OUT / "c1_b1_replay",
        transport=RP.no_net_transport, mode="cached", max_workers=1,
    )
    ok_live = {i: r["llm_b1_triage"]["status"] for i, r in enumerate(ann) if r["llm_b1_triage"]["ok"]}
    ok_repl = {i: r["llm_b1_triage"]["status"] for i, r in enumerate(ann_r) if i in ok_live}
    assert rep_r["live_calls"] == 0 and ok_live == ok_repl, f"C1 replay mismatch: {len(ok_live)} vs {len(ok_repl)}"
    print(f"[C1] offline 0-call replay EXACT MATCH on {len(ok_live)}/{len(ann)} ok rows!")

    print("\n=== C1 B1 Triage Summary ===")
    print({k: rep[k] for k in ("total_rows", "total_families", "surviving_rows", "surviving_families", "benign_rows", "live_calls", "status_counts")})
    print("\n--- Known B1 Bugs Check (MUST BE 2/2 SURVIVING) ---")
    for r in ann:
        k = (r["file"], r["func"])
        if k in KNOWN_B1_BUGS:
            t = r["llm_b1_triage"]
            print(f"  {KNOWN_B1_BUGS[k]} {r['file']}:{r['line']} {r['func']} -> {t['status']} (risk={t['truncation_risk']}) | {t['reason']}")

    print(f"\n--- ALL Surviving B1 Rows ({rep['surviving_rows']} rows / {rep['surviving_families']} families) ---")
    for r in ann:
        t = r["llm_b1_triage"]
        if t["status"] != "llm_benign_bounded":
            print(f"  [{t['status']:24s}] {r['file']}:{r['line']} {r['func']} ({r['site_kind']} {r.get('callee') or ''}) | {t['reason']}")


def run_c2():
    """Run Kimi-K3.1-Pro grounded semantic resolution on all 11 Top-99 `证据不足` families on 07b4377bdbe7."""
    OUT.mkdir(parents=True, exist_ok=True)
    aud = TU.jload(CT / "plan20_accept_20261206/out/full_96_families_audit.json")
    tbl = TU.jload(CT / "pathproof_20261206/out/table_pathv2_07b4377bdbe7.json")
    t35_fams = {f["family"] for f in aud["top35_B4"]["families"]}
    insuff_fams = [f["family"] for f in aud["top99_B4"]["families"] if f["verdict"] == "证据不足"]

    # Map family -> representative row from 07b4 table
    fam_rows = {}
    for r in tbl["rows"]:
        fk = f"{r['engine']}|{r['file']}|{r['func']}"
        if fk in insuff_fams and fk not in fam_rows:
            fam_rows[fk] = r

    reader = LW.GitSourceReader(LINUX_GIT, "07b4377bdbe7")
    prompt_file = OUT / "_insuff_prompt.txt"
    prompt_file.write_text(INSUFF_PROMPT, encoding="utf-8")

    results = []
    print(f"[C2] Auditing {len(insuff_fams)} Top-99 `证据不足` families on 07b4377bdbe7...")
    for fk in insuff_fams:
        r = fam_rows[fk]
        rel_file, target_line, func_name = r["file"], int(r["line"]), r["func"]
        lines = reader.get_lines(rel_file) or []
        fs, fe = LW.extract_func_bounds(lines, target_line, func_name)
        allowed = {}
        snip = LW._format_numbered(lines, fs, fe, allowed, rel_file, max_lines=220, focus_line=target_line)
        cinfo = LW._find_callers(reader, func_name, rel_file, fs, fe, max_callers=4)
        cblocks = []
        for idx, (cf, cl, _ct) in enumerate(cinfo["shown_sites"], 1):
            clines = reader.get_lines(cf) or []
            cs, ce = LW.extract_func_bounds(clines, cl)
            csnip = LW._format_numbered(clines, max(cs, cl - 30), min(ce, cl + 10), allowed, cf, max_lines=50, focus_line=cl)
            cblocks.append(f"### 调用方 C{idx}: {cf}:{cl}\n{csnip}")
        prop_txt = ((r.get("properties") or [{}])[0].get("text")) or ""
        ev_summ = json.dumps((r.get("evidence") or [])[:3], ensure_ascii=False)
        pkg_text = "\n".join([
            f"=== 告警: {fk} (line={target_line}, in_Top35={fk in t35_fams}) ===",
            f"sig: {r.get('sig')} | 性质: {prop_txt}",
            f"证据摘要: {ev_summ}",
            f"调用方统计: total={cinfo['total_callers']}, shown={len(cblocks)}, complete={cinfo['callers_complete']}",
            "",
            f"=== 目标函数 ({rel_file}:{fs}-{fe}) ===",
            snip,
            "",
            "=== 调用方 ===",
            "\n".join(cblocks) if cblocks else "（无直接调用方）",
        ])
        rec, hit = LW.ask_witness(
            pkg_text, cache_dir=CACHE_DIR, out_dir=OUT / "c2_insuff",
            key_file=KEY_FILE, prompt_path=prompt_file, budget=50,
        )
        ans = RP.parse_answer(rec.get("content")) if rec.get("ok") else None
        grounded_w = []
        bad_w = []
        for w in ((ans or {}).get("witness") or []):
            ok_w, res_w = LW._ground_witness_item(w, allowed)
            if ok_w:
                grounded_w.append(res_w)
            else:
                bad_w.append(res_w)
        item = {
            "family": fk,
            "in_top35": fk in t35_fams,
            "file": rel_file, "line": target_line, "func": func_name,
            "cached": hit, "ok": bool(rec.get("ok")),
            "verdict": (ans or {}).get("verdict") if isinstance(ans, dict) else None,
            "reason": (ans or {}).get("reason") if isinstance(ans, dict) else None,
            "grounded_witness": grounded_w,
            "ungrounded_witness_errors": bad_w,
        }
        results.append(item)
        print(f"  [{'T35' if item['in_top35'] else 'M99'}] {fk:52s} -> {str(item['verdict']):20s} (w_ok={len(grounded_w)}, w_bad={len(bad_w)}) | {item['reason']}")

    TU.jdump({"count": len(results), "verdict_counts": dict(Counter(x["verdict"] for x in results)), "results": results}, OUT / "c2_insuff_results.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "g0"
    if cmd == "g0":
        run_g0()
    elif cmd == "run_c1":
        run_c1()
    elif cmd == "run_c2":
        run_c2()
    else:
        raise SystemExit(f"unknown cmd: {cmd}")
