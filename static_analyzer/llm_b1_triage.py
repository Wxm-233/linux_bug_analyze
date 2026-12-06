"""Evidence-backed Kimi-K3.1-Pro semantic triage for B1 cross-build width narrowings
and Top-99 insufficient-evidence (`证据不足`) hardware/WS families (Plan 21 Direction C).

Reuses `llm_witness.GitSourceReader` and strict verbatim source-line grounding (B-W1..B-W4)
so no candidate is dismissed without a mechanically verified source witness.
"""
import concurrent.futures
import copy
import hashlib
import json
import re
import threading
import time
from collections import Counter
from pathlib import Path

from . import llm_witness as LW
from . import recv_premise as RP
from . import textutil as TU

HERE = Path(__file__).resolve().parent
PROMPT_B1_PATH = HERE / "prompt_b1_triage.txt"

_PROTO_PATHS = ("include/", "mm/", "kernel/", "lib/", "drivers/base/")


def _find_callee_proto(reader, callee_name):
    """Lookup prototype / short definition of a sink callee for grounded API-contract evidence."""
    if not callee_name:
        return None
    hits = reader.grep_word(callee_name, paths=_PROTO_PATHS)
    pat = re.compile(rf"\b{re.escape(callee_name)}\s*\(")
    for fpath, lno, txt in hits:
        s = txt.strip()
        if s.startswith(("//", "/*", "*")) or "EXPORT_SYMBOL" in s:
            continue
        if not pat.search(s):
            continue
        if re.match(r"^(?:static|inline|__always_inline|extern|void|int|long|unsigned|signed|bool|size_t|ssize_t|u\d+|s\d+|phys_addr_t|resource_size_t|struct\s+\w+|void\s*\*)", s):
            lines = reader.get_lines(fpath)
            if lines:
                s1 = max(1, lno - 2)
                e1 = min(len(lines), lno + 12)
                return {"file": fpath, "start": s1, "end": e1, "lines": lines}
    return None


def build_b1_context_package(row, reader):
    """Build grounded source + sink prototype context package for one B1 narrowing row."""
    rel_file = row["file"]
    target_line = int(row["line"])
    func_name = row["func"]
    callee = row.get("callee") or row.get("sink_name") or ""
    site_kind = row.get("site_kind") or ""

    lines = reader.get_lines(rel_file) or []
    f_start, f_end = LW.extract_func_bounds(lines, target_line, func_name)
    allowed_lines = {}
    func_snippet = LW._format_numbered(
        lines, f_start, f_end, allowed_lines, rel_file,
        max_lines=220, focus_line=target_line,
    )

    proto_block = ""
    proto_file = None
    if callee:
        proto = _find_callee_proto(reader, callee)
        if proto:
            proto_file = proto["file"]
            psnip = LW._format_numbered(proto["lines"], proto["start"], proto["end"], allowed_lines, proto["file"], max_lines=25)
            proto_block = f"\n=== 被调函数原型/定义 ({proto['file']}:{proto['start']}-{proto['end']}) ===\n{psnip}"

    arm_src = row.get("arm_src") or {}
    arm_dst = row.get("arm_dst") or {}
    arm64_src = row.get("arm64_src") or {}
    arm64_dst = row.get("arm64_dst") or {}
    prompt_text = "\n".join([
        "=== 待分诊 B1 跨架构位宽窄化告警 ===",
        f"文件: {rel_file} | 函数: {func_name} | 窄化行: {target_line} | 形态(site_kind): {site_kind} | 被调/汇点: {callee or '无'}",
        f"ARM(32位 LPAE): {arm_src.get('spelling')}({arm_src.get('bits')}b, signed={arm_src.get('signed')}) -> {arm_dst.get('spelling')}({arm_dst.get('bits')}b, signed={arm_dst.get('signed')})",
        f"ARM64(64位):    {arm64_src.get('spelling')}({arm64_src.get('bits')}b) -> {arm64_dst.get('spelling')}({arm64_dst.get('bits')}b)",
        "",
        f"=== 目标函数源码 ({rel_file}:{f_start}-{f_end}) ===",
        func_snippet,
        proto_block,
    ]).strip()

    return {
        "file": rel_file,
        "func": func_name,
        "line": target_line,
        "site_kind": site_kind,
        "callee": callee,
        "func_start": f_start,
        "func_end": f_end,
        "proto_file": proto_file,
        "allowed_lines": allowed_lines,
        "prompt_text": prompt_text,
    }


def verify_b1_witness(ctx_pkg, llm_ans):
    """Deterministic 4-gate mechanical verifier (B-W1..B-W4) for B1 semantic triage."""
    if not isinstance(llm_ans, dict):
        return "llm_uncertain", ["B-W1: JSON 解析失败"], []

    verdict = llm_ans.get("verdict")
    bkind = llm_ans.get("benign_kind")
    risk = llm_ans.get("truncation_risk")
    raw_w = llm_ans.get("witness")

    if verdict == "suspicious_truncation":
        # Ground any provided witness lines for audit readability, but never reject a suspicious finding
        verified = []
        for w in (raw_w or []):
            ok, res = LW._ground_witness_item(w, ctx_pkg["allowed_lines"])
            if ok:
                verified.append(res)
        return "llm_suspicious_truncation", [], verified
    if verdict == "uncertain":
        return "llm_uncertain", [], []
    if verdict != "benign_bounded":
        return "llm_rejected_unverified", [f"B-W1: 非法 verdict={verdict!r}"], []

    # B-W1
    fails = []
    if risk != "none":
        fails.append(f"B-W1: truncation_risk={risk!r} != 'none'")
    if bkind not in ("explicit_range_clamp", "small_domain_invariant", "api_32bit_va_size"):
        fails.append(f"B-W1: 非法 benign_kind={bkind!r}")
    if not isinstance(raw_w, list) or not raw_w:
        fails.append("B-W1: witness 为空")
    if fails:
        return "llm_rejected_unverified", fails, []

    # B-W2: verbatim source-line grounding
    verified = []
    for idx, w in enumerate(raw_w):
        ok, res = LW._ground_witness_item(w, ctx_pkg["allowed_lines"])
        if not ok:
            fails.append(f"B-W2[{idx}]: {res}")
        else:
            verified.append(res)
    if fails:
        return "llm_rejected_unverified", fails, verified

    tfile = ctx_pkg["file"]
    tline = ctx_pkg["line"]

    # B-W3: explicit_range_clamp requires grounded pre-line in target function
    if bkind == "explicit_range_clamp":
        pre = [v for v in verified if v["file"] == tfile and ctx_pkg["func_start"] <= v["line"] <= tline]
        if not pre:
            fails.append(f"B-W3: explicit_range_clamp 缺少目标函数内 <= 行 {tline} 的前置约束证据")

    # B-W4: api_32bit_va_size restricted strictly to call_arg#* with grounded call/proto witness
    if bkind == "api_32bit_va_size":
        if not str(ctx_pkg.get("site_kind") or "").startswith("call_arg#"):
            fails.append(f"B-W4: api_32bit_va_size 仅适用于 call_arg#*，当前为 {ctx_pkg.get('site_kind')!r}")
        else:
            has_call_or_proto = any(
                (v["file"] == tfile and abs(v["line"] - tline) <= 3)
                or (ctx_pkg.get("proto_file") and v["file"] == ctx_pkg["proto_file"])
                for v in verified
            )
            if not has_call_or_proto:
                fails.append("B-W4: api_32bit_va_size 缺少目标调用行或被调函数原型证据")

    if fails:
        return "llm_rejected_unverified", fails, verified
    return "llm_benign_bounded", [], verified


def triage_b1_rows(
    b1_rows,
    repo_dir,
    rev,
    *,
    cache_dir,
    out_dir,
    model=RP.MODEL,
    url=RP.URL,
    key_file=None,
    transport=None,
    prompt_path=PROMPT_B1_PATH,
    mode="live",
    max_workers=6,
    budget=120,
):
    """Run Kimi-K3.1-Pro + B-W1..W4 semantic triage on all B1 qualified rows."""
    if mode not in ("off", "cached", "live"):
        raise ValueError(f"invalid mode: {mode}")
    reader = LW.GitSourceReader(repo_dir, rev)
    cache_only = mode == "cached"
    lock = threading.Lock()

    pkgs = [build_b1_context_package(r, reader) for r in b1_rows]

    def _one(idx):
        pkg = pkgs[idx]
        rec, hit = LW.ask_witness(
            pkg["prompt_text"],
            cache_dir=cache_dir,
            out_dir=out_dir,
            model=model,
            url=url,
            key_file=key_file,
            transport=transport,
            prompt_path=prompt_path,
            cache_only=cache_only,
            budget=budget,
            _lock=lock,
        )
        ans = RP.parse_answer(rec.get("content")) if rec.get("ok") else None
        if rec.get("cache_miss"):
            st, fails, vw = "llm_cache_miss", ["cache_miss"], []
        else:
            st, fails, vw = verify_b1_witness(pkg, ans)
        return idx, {
            "status": st,
            "cached": hit,
            "ok": bool(rec.get("ok")),
            "model": rec.get("model"),
            "secs": rec.get("secs"),
            "error": rec.get("error"),
            "llm_verdict": (ans or {}).get("verdict") if isinstance(ans, dict) else None,
            "benign_kind": (ans or {}).get("benign_kind") if isinstance(ans, dict) else None,
            "truncation_risk": (ans or {}).get("truncation_risk") if isinstance(ans, dict) else None,
            "reason": (ans or {}).get("reason") if isinstance(ans, dict) else None,
            "verifier_fails": fails,
            "verified_witness": vw,
        }

    results = {}
    if max_workers <= 1 or cache_only:
        for i in range(len(b1_rows)):
            idx, res = _one(i)
            results[idx] = res
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = [ex.submit(_one, i) for i in range(len(b1_rows))]
            for fut in concurrent.futures.as_completed(futs):
                idx, res = fut.result()
                results[idx] = res

    annotated = []
    surviving_rows = []
    benign_rows = []
    status_counts = Counter()
    for i, r in enumerate(b1_rows):
        nr = copy.deepcopy(r)
        nr["llm_b1_triage"] = results[i]
        annotated.append(nr)
        st = results[i]["status"]
        status_counts[st] += 1
        if st == "llm_benign_bounded":
            benign_rows.append(nr)
        else:
            surviving_rows.append(nr)

    def _fams(rows_list):
        return sorted({f"{r['file']}|{r['func']}|{r.get('site_kind', '').split('#')[0]}" for r in rows_list})

    surv_fams = _fams(surviving_rows)
    all_fams = _fams(annotated)
    cache_hits = sum(1 for r in results.values() if r["cached"])
    cache_misses = sum(1 for r in results.values() if r["status"] == "llm_cache_miss")
    report = {
        "mode": mode,
        "rev": str(rev),
        "model": model,
        "prompt_sha": LW.load_prompt(prompt_path)[1],
        "total_rows": len(annotated),
        "total_families": len(all_fams),
        "surviving_rows": len(surviving_rows),
        "surviving_families": len(surv_fams),
        "benign_rows": len(benign_rows),
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "live_calls": len(annotated) - cache_hits - cache_misses,
        "status_counts": dict(status_counts),
        "surviving_family_list": surv_fams,
    }
    return annotated, report
