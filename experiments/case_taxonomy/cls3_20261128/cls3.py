"""cls3 criteria 二-五: reclassify the frozen main table (evid_20261126) and the compare table (task4_20261125) into the three
classes of the new direction document. No engine is run, no rule, priority, evidence or property column changes. Windows Python.

    python cls3.py selftest   -> criteria 四 G0
    python cls3.py run        -> rules.json, out/*, result.json (G0-G3, G5)
    python cls3.py packet     -> blind/ (G4 material for Codex)
    python cls3.py score      -> blind/agreement.json, result.json G4
"""
import csv
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
MAIN = CT / "evid_20261126" / "out" / "table.json"
COMP = CT / "task4_20261125" / "out" / "compare_table.json"
TLB_HEAD = CT / "tlbhook2_20261117" / "head.json"
DOC = CT / "plan11_20261128" / "fuzz_doc_text.txt"
OUT = HERE / "out"
BLIND = HERE / "blind"

F, C, U = "资源格式不匹配", "资源检查缺失", "资源更新缺失"
ORIG, PROXY, EXT = "原文形态", "代理证据", "扩展形态"
UNMAPPED = "未映射"
CLASSES = (F, C, U)
NEW_FIELDS = ("check_old", "case", "corr", "dir_expected", "dir_measured", "dir_note", "rule_id", "row_key")

# criteria 三: rule id -> (check, case, corr, dir_expected)
RULES = {
    "WT-A": (F, "架构来源的值在公共侧被窄化", ORIG, "上行"),
    "WT-B": (F, "移位后再扩宽，高位已丢", ORIG, "上行"),
    "WT-C": (F, "掩码丢高位", ORIG, "上行"),
    "EC-TR": (F, "编码后字段被截断（多数架构原样保留）", ORIG, "下行+上行"),
    "EC-BO": (C, "架构判别不完整（判断函数漏认一种合法状态）", EXT, "上行"),
    "EC-BM": (U, "修改 / 构造后的状态与多数架构不同", PROXY, "上行"),
    "EC-CK": (U, "多数架构会改的位，本架构没改", PROXY, "上行"),
    "EC-KC": (U, "多数架构保持的位，本架构改了（非预期改动）", EXT, "上行"),
    "P1": (C, "present 专用接口用在可能非 present 的项上", PROXY, "下行"),
    "XV-D": (C, "接口定义域（present / 交换项）未保证", PROXY, "下行"),
    "XV-L": (C, "经包装函数传入的项，定义域未保证", PROXY, "下行"),
    "XA-B": (C, "架构实现断言 present，公共调用方可能传非 present", PROXY, "下行"),
    "XA-A": (U, "读清不是原子的", EXT, "上行"),
    "CTX": (C, "调用时的执行上下文不满足架构实现的隐式要求（可睡眠 / 可等待 IPI）", EXT, "下行"),
    "ORD": (C, "各架构派生的阶数不同，公共页缓存不与上限比较就用", ORIG, "上行"),
    "WK": (U, "弱定义的架构覆盖实现在某些路径上少了默认效果", PROXY, "上行"),
    "TLB-T2": (U, "公共侧改了内核页表，没发起刷新", EXT, "下行"),
    "TLB-T4": (U, "公共侧写页 / 装映射后没做缓存维护", EXT, "下行"),
    "TLB-HK": (U, "架构钩子没让维护对这段映射生效", PROXY, "上行"),
    "TLB-T3P": (C, "传参单位 / 定义域可疑", EXT, "下行"),
    "TLB-T3R": (U, "刷新覆盖范围可疑", EXT, "下行"),
}
NOTES = {"检查缺失·上行情形二": "按“存在合法产生的不安全状态，公共使用点要求 P 却未检查或处置”理解；本轮没有引擎对应（criteria 一.2）"}
BOOL = {"true→false", "false→true"}


def norm(s):
    return re.sub(r"\s+", "", str(s))


def t3_reasons():
    """TLB T3 original reasons from tlbhook2 head.json, keyed by the whitespace-free call text (= the sig's second field)"""
    h = json.load(open(TLB_HEAD, encoding="utf-8"))
    out = {}
    for x in h.get("candidates", []):
        if x.get("rule") == "T3":
            out.setdefault(norm(x["what"]), set()).add(x["why"])
    return out


def rule_of(engine, sig, t3=None):
    """criteria 三: (rule_id or None, note). None means 未映射."""
    p = str(sig).split("|")
    if engine == "WT":
        return ({"A": "WT-A", "B": "WT-B", "C": "WT-C"}.get(p[0]), "")
    if engine == "EC":
        if len(p) < 5 or p[0] != "EC":
            return None, "EC 签名字段不足"
        law = p[3]
        if law.startswith("截断:"):
            return "EC-TR", ""
        if law in BOOL:
            return ("EC-BO" if p[2] == p[4] else "EC-BM"), ""
        if law == "改变→保持":
            return "EC-CK", ""
        if law == "保持→改变":
            return "EC-KC", ""
        return None, f"EC 规律 {law} 不认识"
    if engine == "P1":
        return "P1", ""
    if engine == "XV":
        return ({"dom": "XV-D", "lift": "XV-L"}.get(p[0]), "")
    if engine == "XA":
        return ({"A": "XA-A", "B": "XA-B"}.get(p[1]) if len(p) > 1 and p[0] == "XA" else None), ""
    if engine == "CTX":
        return ("CTX" if len(p) > 2 and p[2] in ("sleep", "ipi") else None), ""
    if engine == "ORD":
        return "ORD", ""
    if engine == "WK":
        return ("WK" if p[0] == "WK" else None), ""
    if engine == "TLB":
        if p[0] == "T2":
            return "TLB-T2", ""
        if p[0] == "T4":
            return "TLB-T4", ""
        if p[0] in ("T1a", "T1c", "R1"):
            return "TLB-HK", ""
        if p[0] == "T3":
            why = (t3 or {}).get(norm(p[1]) if len(p) > 1 else "", set())
            if why == {"arg3-not-pfn"}:
                return "TLB-T3P", ""
            if why == {"pmd-same-branch"}:
                return "TLB-T3R", ""
            return None, "未映射（T3 理由缺失）" if not why else f"T3 理由不唯一 {sorted(why)}"
        return None, f"TLB 形态 {p[0]} 不认识"
    return None, f"引擎 {engine} 不认识"


def row_key(rev, r):
    return "|".join(str(x) for x in (rev[:12], r["engine"], r["sig"], r["file"], r["func"], r["line"], r.get("arch", "")))


def classify(r, rev, t3):
    rid, note = rule_of(r["engine"], r["sig"], t3)
    n = dict(r)
    n["check_old"] = r.get("check")
    n["rule_id"] = rid
    n["row_key"] = row_key(rev, r)
    n["dir_measured"] = None
    n["dir_note"] = "第 2 轮补两端证据"
    if rid is None:
        n.update(check=UNMAPPED, case=note or UNMAPPED, corr=None, dir_expected=None)
    else:
        chk, case, corr, d = RULES[rid]
        n.update(check=chk, case=case, corr=corr, dir_expected=d)
    return n


def strip(n):
    """inverse of classify (G1)"""
    o = {k: v for k, v in n.items() if k not in NEW_FIELDS and k != "check"}
    o["check"] = n["check_old"]
    return o


# ------------------------------------------------------------------ G0
def selftest():
    t3 = {"flush_cache_page(vma,addr,pfn)": {"arg3-not-pfn"}, "flush_cache_page(vma,addr,x)": {"pmd-same-branch"}}
    cases = [
        ("WT", "A|arg:foo#0|x", "WT-A"), ("WT", "B|assign:v|x<<3", "WT-B"), ("WT", "C|mask|x&y", "WT-C"),
        ("EC", "EC|SW|__swp_entry|截断:offset|组合 48|构建 arm_lpae", "EC-TR"),
        ("EC", "EC|PT|pud_leaf|true→false|pud_leaf|组合 1|构建 riscv64_thp", "EC-BO"),
        ("EC", "EC|PT|pmd_mkinvalid|true→false|pmd_present|组合 10|构建 arm_lpae", "EC-BM"),
        ("EC", "EC|PT|pmd_mkinvalid|false→true|pmd_present|组合 10|构建 x", "EC-BM"),
        ("EC", "EC|PT|pte_wrprotect|改变→保持|pte_dirty|组合 1|构建 x", "EC-CK"),
        ("EC", "EC|PT|pmd_mkinvalid|保持→改变|pmd_dirty|组合 1|构建 loongarch", "EC-KC"),
        ("P1", "pte_pfn|pte", "P1"), ("XV", "dom|pte_mkold|pte", "XV-D"), ("XV", "lift|h@0|pte_dirty|pte", "XV-L"),
        ("XA", "XA|B|pmdp_get_and_clear|powerpc", "XA-B"), ("XA", "XA|A|ptep_get_and_clear|x", "XA-A"),
        ("CTX", "init|x86|sleep|调用点 a.c:1 f", "CTX"), ("CTX", "h|riscv|ipi|调用点 a.c:1 f", "CTX"),
        ("ORD", "PMD_ORDER", "ORD"), ("WK", "WK|f|x86|eff|early-return|c", "WK"),
        ("TLB", "T2|set_pte_at(&init_mm)", "TLB-T2"), ("TLB", "T4|x", "TLB-T4"), ("TLB", "R1|riscv|kasan|f", "TLB-HK"),
        ("TLB", "T1a|arm|x", "TLB-HK"), ("TLB", "T1c|arm|x", "TLB-HK"),
        ("TLB", "T3|flush_cache_page(vma, addr, pfn)", "TLB-T3P"), ("TLB", "T3|flush_cache_page(vma,addr,x)", "TLB-T3R"),
        # must be unmapped
        ("TLB", "T3|flush_cache_page(unknown)", None), ("TLB", "T1b|x", None), ("EC", "EC|PT|f|奇怪|g|组合 1|构建 x", None),
        ("XA", "XA|Z|f|x", None), ("CTX", "h|x|other|c", None), ("XV", "zzz|a|b", None), ("WT", "Z|x", None),
        ("NEW", "x", None), ("WK", "other|x", None),
    ]
    res = []
    for e, s, want in cases:
        got = rule_of(e, s, t3)[0]
        res.append({"engine": e, "sig": s, "want": want, "got": got, "ok": got == want})
    ok = all(x["ok"] for x in res)
    for x in res:
        if not x["ok"]:
            print("BAD", x)
    print("G0", f"{sum(x['ok'] for x in res)}/{len(res)}", "pass" if ok else "FAIL")
    return {"cases": len(res), "passed": sum(x["ok"] for x in res), "pass": ok, "bad": [x for x in res if not x["ok"]]}


# ------------------------------------------------------------------ G3 selectors (task3/task4 G1)
def g3(rows):
    sel = [
        ("smaps", C, None, lambda r: r["engine"] == "P1" and r["file"] == "fs/proc/task_mmu.c" and r["func"] == "smaps_pmd_entry" and r["line"] == 1129),
        ("DAX（P1）", C, None, lambda r: r["engine"] == "P1" and r["file"] == "mm/memory.c" and r["func"] == "insert_page_into_pte_locked" and r["line"] in (2494, 2495)),
        ("DAX（XV）", C, None, lambda r: r["engine"] == "XV" and r["file"] == "mm/memory.c" and r["func"] == "insert_page_into_pte_locked"),
        ("回收", C, None, lambda r: r["engine"] == "XV" and r["file"] == "mm/rmap.c" and r["func"] == "folio_referenced_one"),
        ("MGLRU", C, None, lambda r: r["engine"] == "XV" and r["file"] == "mm/vmscan.c" and r["func"] == "lru_gen_look_around"),
        ("shmem（ORD）", C, None, lambda r: r["engine"] == "ORD" and r["file"] == "mm/shmem.c"),
        ("riscv pud_leaf", C, EXT, lambda r: r["engine"] == "EC" and r["func"] == "pud_leaf" and "riscv" in r["sig"]),
        ("arm LPAE pmd_mkinvalid", U, None, lambda r: r["engine"] == "EC" and r["func"] == "pmd_mkinvalid" and "arm_lpae" in r["sig"]),
        ("arm LPAE __swp_entry", F, None, lambda r: r["engine"] == "EC" and r["func"] == "__swp_entry" and "arm_lpae" in r["sig"]),
    ]
    out = []
    for tag, want, want_corr, f in sel:
        hit = [r for r in rows if f(r)]
        ok = bool(hit) and all(r["check"] == want and (want_corr is None or r["corr"] == want_corr) for r in hit)
        out.append({"bug": tag, "rows": [r["no"] for r in hit], "classes": sorted({r["check"] for r in hit}),
                    "corr": sorted({r["corr"] for r in hit}), "want": want, "want_corr": want_corr, "ok": ok})
    shm = {r["func"] for r in rows if r["engine"] == "ORD" and r["file"] == "mm/shmem.c"}
    need = {"shmem_alloc_and_add_folio", "shmem_hpage_pmd_enabled", "shmem_init", "shmem_parse_huge", "shmem_writeout"}
    out[5]["funcs_ok"] = need <= shm
    out[5]["ok"] = out[5]["ok"] and need <= shm
    return out


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_tables(rows, rev):
    OUT.mkdir(exist_ok=True)
    json.dump({"rev": rev, "classification": "cls3_20261128", "source": "evid_20261126/out/table.json", "rows": rows},
              open(OUT / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cols = ["no", "check", "case", "corr", "dir_expected", "rule_id", "engine", "prio", "file", "line", "func", "arch", "sig",
            "resource", "prop", "ok_if", "verdict", "check_old", "row_key"]
    with open(OUT / "table.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    md = [f"# 主表（新三类，{rev[:12]}）", "", "来源：`evid_20261126/out/table.json`，只加分类列，其余不变。分类规则见 `../rules.json`。", ""]
    for cl in CLASSES:
        rs = [r for r in rows if r["check"] == cl]
        cnt = Counter(r["corr"] for r in rs)
        md += [f"## {cl}（{len(rs)} 行：" + "、".join(f"{k} {cnt[k]}" for k in (ORIG, PROXY, EXT) if cnt[k]) + "）", "",
               "| 原号 | 优先级 | 子情形 | 对应程度 | 预期方向 | 引擎 | 位置 | 函数 | 架构 | 关键资源 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            md.append(f"| {r['no']} | {r['prio']} | {r['case']} | {r['corr']} | {r['dir_expected']} | {r['engine']} | "
                      f"`{r['file']}:{r['line']}` | `{r['func']}` | {r.get('arch') or '-'} | {str(r.get('resource', '')).replace('|', '/')} |")
        md.append("")
    (OUT / "table.md").write_text("\n".join(md), encoding="utf-8")


def run():
    g0 = selftest()
    if not g0["pass"]:
        sys.exit("G0 failed, stop")
    t3 = t3_reasons()
    src = json.load(open(MAIN, encoding="utf-8"))
    rev, old = src["rev"], src["rows"]
    rows = [classify(r, rev, t3) for r in old]
    # G1
    same = len(rows) == len(old) and all(strip(n) == o for n, o in zip(rows, old))
    keys = [r["row_key"] for r in rows]
    g1 = {"rows": len(rows), "identical_after_strip": same, "unique_keys": len(set(keys)) == len(keys), "pass": same and len(set(keys)) == len(keys)}
    # G2
    by_cls = Counter(r["check"] for r in rows)
    eng_old, eng_new = Counter(r["engine"] for r in old), Counter(r["engine"] for r in rows)
    want = {F: 12, C: 169, U: 43}
    g2 = {"by_class": dict(by_cls), "unmapped": by_cls.get(UNMAPPED, 0), "engines_same": eng_old == eng_new,
          "expected": want, "distribution_ok": all(by_cls.get(k, 0) == v for k, v in want.items()),
          "by_class_engine": {f"{r[0]}|{r[1]}": n for r, n in sorted(Counter((r["check"], r["engine"]) for r in rows).items())},
          "by_rule": dict(sorted(Counter(r["rule_id"] for r in rows if r["rule_id"]).items())),
          "by_class_corr": {f"{a}|{b}": n for (a, b), n in sorted(Counter((r["check"], r["corr"]) for r in rows).items())},
          "by_class_dir": {f"{a}|{b}": n for (a, b), n in sorted(Counter((r["check"], r["dir_expected"]) for r in rows).items())}}
    g2["pass"] = g2["unmapped"] == 0 and g2["engines_same"] and g2["distribution_ok"]
    # G3
    g3r = g3(rows)
    g3p = all(x["ok"] for x in g3r)
    # G5 compare table (report only)
    comp = json.load(open(COMP, encoding="utf-8"))
    comp_new, g5 = {}, {}
    for part, rs in comp.items():
        crs = [classify(r, rev, t3) for r in rs]
        comp_new[part] = crs
        g5[part] = {"rows": len(crs), "by_class": dict(Counter(r["check"] for r in crs)),
                    "by_rule": dict(sorted(Counter(r["rule_id"] or ("未映射:" + r["case"]) for r in crs).items())),
                    "same_after_strip": all(strip(n) == o for n, o in zip(crs, rs))}
    # outputs
    write_tables(rows, rev)
    json.dump(comp_new, open(OUT / "compare_table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({str(r["no"]): r["row_key"] for r in rows}, open(OUT / "idmap.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"classes": list(CLASSES), "corr": [ORIG, PROXY, EXT], "notes": NOTES,
               "rules": {k: dict(zip(("check", "case", "corr", "dir_expected"), v)) for k, v in RULES.items()}},
              open(HERE / "rules.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    res = {"inputs": {"main": str(MAIN.relative_to(CT)), "main_sha256": sha(MAIN), "compare": str(COMP.relative_to(CT)),
                      "compare_sha256": sha(COMP), "tlb_head_sha256": sha(TLB_HEAD), "criteria_sha256": sha(HERE / "criteria.md")},
           "G0": g0, "G1": g1, "G2": g2, "G3": g3r, "G3_pass": g3p, "G5": g5}
    old_res = json.load(open(HERE / "result.json", encoding="utf-8")) if (HERE / "result.json").exists() else {}
    if "G4" in old_res:
        res["G4"] = old_res["G4"]
    json.dump(res, open(HERE / "result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("G1", g1)
    print("G2", {k: g2[k] for k in ("by_class", "unmapped", "engines_same", "distribution_ok", "pass")})
    for x in g3r:
        print("G3", "OK " if x["ok"] else "BAD", x["bug"], x["rows"], x["classes"], x["corr"])
    for part, v in g5.items():
        print("G5", part, v["rows"], v["by_class"], v["same_after_strip"])
        print("   ", v["by_rule"])


# ------------------------------------------------------------------ G4 blind classification
ENGINE_DESC = {
    "WT": "位宽检查：在 32 位和 64 位构建之间找“值被赋给或传给更窄的类型”的地方，主表只留这个值来自架构接口（架构函数的返回值或架构宏）的行。签名第一段是形态：A 窄化（宽值赋给窄类型）、B 移位后再扩宽、C 掩码丢高位。",
    "ORD": "页大小派生阶数检查：对每种“架构 × 页大小”算出由页大小派生的阶数或大小（如 HPAGE_PMD_ORDER、PMD_ORDER），和页缓存的上限 MAX_PAGECACHE_ORDER 比较；在页缓存相关的公共函数里用到它，而本函数没出现与上限的比较时报出。签名是用到的宏。",
    "P1": "公共函数把页表项交给只对 present 项有定义的架构接口（如 pte_pfn、pte_dirty、pmd_pfn），向前查同一个值上有没有 present 一类的判断，没有就报。签名：接口|实参。",
    "XV": "和“present 专用接口”检查类似，接口组更多：只对 present 项有定义的读接口和修改接口，以及只对交换格式项有定义的读接口和修改接口。dom 在调用处直接判断；lift 是某包装函数把形参直接交给这类接口，再到包装函数的调用处判断。签名：dom|接口|实参，或 lift|包装函数@形参号|接口|实参。",
    "XA": "在同一组页表接口的各架构实现之间比较。规则 A：读清类接口在多数架构上用原子操作实现，少数架构不是；规则 B：少数架构的实现里断言入参是 present（VM_BUG_ON(!p?d_present)），再看公共调用方会不会传进非 present 的项。签名第二段是 A 或 B。",
    "CTX": "公共代码里找原子区间和关中断区间（自旋锁、local_irq_save 等），沿调用链向下传播；再看各架构对被调用钩子的实现会不会睡眠，或发 IPI 并等待；只有少数架构的实现会这样时报出。签名：钩子|架构|sleep 或 ipi|调用点。",
    "WK": "__weak 默认实现和架构覆盖实现比较：默认实现会调用某个效果函数，某架构的覆盖实现只在条件成立时才调用它，或者提前返回跳过它。签名：WK|函数|架构|效果函数|形态|条件。",
    "TLB": "TLB / 缓存刷新钩子检查。T2：公共函数改了内核页表（如 set_pte_at(&init_mm, …)），向上 8 层调用链里没有调用刷新钩子；T1a/T1c/R1：架构的刷新钩子对某段地址不生效，或与同架构其他钩子不一致；T3：flush_cache_page 的页框号参数或刷新范围可疑；T4：公共侧写页或装映射后没做缓存维护。",
    "EC": "页表 / 交换项编码检查：在 21 个构建上逐位求值页表的构造、修改和判断接口，按多数构建归纳规律（例如“经过某修改接口后，某判断接口的结果为真”“某位在修改后保持或改变”“编码后再解码，字段原样读回”），报告偏离多数的构建。签名：EC|族|报告接口|规律（多数→本构建，或“截断:字段”）|观察接口|组合号|构建。",
}
STRATA_ALL = ("CTX", "TLB-T2", "WK", "XA-B", "EC-TR", "EC-BO")
STRATA_RAND = {"WT-A": 2, "P1": 2, "XV-D": 2, "XV-L": 1, "ORD": 2, "EC-BM": 2, "EC-CK": 1, "EC-KC": 1}


def packet():
    rows = json.load(open(OUT / "table.json", encoding="utf-8"))["rows"]
    rnd = random.Random(20261128)
    pick = [r for r in rows if r["rule_id"] in STRATA_ALL]
    for rid, n in STRATA_RAND.items():
        pool = [r for r in rows if r["rule_id"] == rid]
        pick += rnd.sample(pool, n)
    assert len(pick) == 30, len(pick)
    rnd.shuffle(pick)
    BLIND.mkdir(exist_ok=True)
    items, key = [], {}
    for i, r in enumerate(pick, 1):
        bid = f"B{i:02d}"
        key[bid] = {"no": r["no"], "row_key": r["row_key"], "rule_id": r["rule_id"], "check": r["check"], "corr": r["corr"],
                    "dir_expected": r["dir_expected"]}
        ev = [{k: e.get(k) for k in ("build", "F", "line", "kind", "iface", "bind", "guards", "config")} for e in r.get("evidence", [])[:2]]
        items.append({"id": bid, "位置": f"{r['file']}:{r['line']}", "函数": r["func"], "架构": r.get("arch") or "",
                      "规则做了什么": ENGINE_DESC[r["engine"]], "签名": r["sig"], "关键资源": r.get("resource"),
                      "要观察的性质": r.get("prop"), "不算失配的条件": r.get("ok_if"), "前两条边界证据": ev})
    json.dump(items, open(BLIND / "items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(key, open(HERE / "blind_key.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)  # not in blind/
    lines = DOC.read_text(encoding="utf-8").splitlines()
    defs = ["# 师兄文档摘录（《跨架构缺陷bug Fuzz》，2026-11-28 版）", "", "## 两个例子（原文第 9～13 行）", ""] + lines[8:13] + \
           ["", "## 依赖的来源（原文第 21～24 行）", ""] + lines[20:24] + \
           ["", "## 定义（原文第 107～134 行）", ""] + lines[106:134]
    (BLIND / "definitions.md").write_text("\n".join(defs), encoding="utf-8")
    print("packet", len(items), "items ->", BLIND)


def score():
    key = json.load(open(HERE / "blind_key.json", encoding="utf-8"))
    ans = json.load(open(BLIND / "codex_answers.json", encoding="utf-8"))
    ans = {a["id"]: a for a in (ans if isinstance(ans, list) else ans["answers"])}
    short = {"格式": F, "检查": C, "更新": U}
    def cls(s):
        s = str(s or "")
        for k, v in short.items():
            if k in s:
                return v
        return s
    rows, agree, corr_agree, dir_agree = [], 0, 0, 0
    for bid, k in key.items():
        a = ans.get(bid, {})
        c_ok = cls(a.get("class")) == k["check"]
        r_ok = str(a.get("corr", "")).strip() == k["corr"] or (str(a.get("corr", ""))[:2] == k["corr"][:2])
        d_ok = str(a.get("dir", "")).strip() == k["dir_expected"]
        agree += c_ok
        corr_agree += r_ok
        dir_agree += d_ok
        rows.append({"id": bid, "no": k["no"], "rule_id": k["rule_id"], "mine": [k["check"], k["corr"], k["dir_expected"]],
                     "codex": [a.get("class"), a.get("corr"), a.get("dir")], "class_agree": c_ok, "corr_agree": r_ok,
                     "dir_agree": d_ok, "reason": a.get("reason")})
    g4 = {"n": len(key), "class_agree": agree, "corr_agree": corr_agree, "dir_agree": dir_agree, "pass": agree >= 27,
          "disagreements": [x for x in rows if not x["class_agree"]]}
    json.dump(rows, open(BLIND / "agreement.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    res = json.load(open(HERE / "result.json", encoding="utf-8"))
    res["G4"] = g4
    json.dump(res, open(HERE / "result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("G4 class", agree, "/", len(key), "corr", corr_agree, "dir", dir_agree, "pass" if g4["pass"] else "FAIL")
    for x in g4["disagreements"]:
        print("  ", x["id"], x["no"], x["rule_id"], x["mine"], x["codex"], x["reason"])


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "packet": packet, "score": score}[sys.argv[1]]()
