"""cls3wire criteria 一-三 (+ amendment 1): wire the three new classes (cls3_20261128 rules) into the official outputs.
Old modules are imported read-only and their output paths are redirected here.

    python3 wire.py selftest          (any)      K0
    python3 wire.py table             (WSL)      K1: evid replay -> classify -> measured direction  -> out/
    python  wire.py tasks             (Windows)  K2: task-level classes                              -> out/tasks_cls.json.gz
    python3 wire.py scan <rev>        (WSL)      K3: drive.scan (no generation) -> classify         -> scan/<rev12>/
    python3 wire.py evalscore         (WSL)      K4: analysis set only                               -> eval/
    python  wire.py cards             (Windows)  K5: task cards + 分类 block                          -> cards/
    python  wire.py review            (Windows)  K6: reviewq clusters / ledger + classes             -> review/
"""
import csv
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "cls3_20261128"))
import cls3 as K  # noqa: E402

F, C, U = K.F, K.C, K.U
REC = Path("/root/work/task4")
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
RES_PATH = HERE / "result.json"
OBSERVE = {F: "观察这个值在提供端和使用端的位宽与符号：合法输入能否原样表示，转换或编解码之后有没有丢高位、变符号",
           C: "观察使用这项资源的那一刻它是否满足所需条件（例如页表项是 present），以及到达使用点的路径上有没有对应的检查或准备",
           U: "观察调用前、正常返回后、以及第一个公共使用者处同一资源的状态，看期待的状态有没有产生、不该变的有没有被改"}


def save_res(name, obj):
    res = json.load(open(RES_PATH, encoding="utf-8")) if RES_PATH.exists() else {}
    res[name] = obj
    json.dump(res, open(RES_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ criteria 二.3: TLB T3 reason from the call text
def split_args(call):
    i = call.find("(")
    if i < 0:
        return []
    depth, cur, out = 0, "", []
    for ch in call[i + 1:]:
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                out.append(cur)
                return out
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        cur += ch
    out.append(cur)
    return out


def t3_why(call):
    """same formula as tlbhook2.py lines 210-214"""
    args = split_args(call)
    a3 = K.norm(args[2]) if len(args) >= 3 else ""
    bad = bool(re.search(r"addr|address|_SIZE", a3)) and "pfn" not in a3
    return "arg3-not-pfn" if bad else "pmd-same-branch"


_rule_of_v1 = K.rule_of


def rule_of2(engine, sig, t3=None):
    if engine == "TLB" and str(sig).startswith("T3|"):
        return ("TLB-T3P" if t3_why(str(sig)[3:]) == "arg3-not-pfn" else "TLB-T3R"), ""
    return _rule_of_v1(engine, sig, t3)


K.rule_of = rule_of2          # cls3.classify() now uses the recomputed T3 reason


def classify(r, rev):
    return K.classify(r, rev, None)


# ------------------------------------------------------------------ criteria 二.4: measured direction
OBJ = {"P1": "arg", "XV-D": "arg", "XA-B": "arg_any", "XV-L": "wrap", "ORD": "const", "EC-TR": "argret",
       **{k: "ret" for k in ("WT-A", "WT-B", "WT-C", "EC-BO", "EC-BM", "EC-CK", "EC-KC")}}
NO_OBJ = "被查对象不是边界记录里的资源"


def two_ends(rec):
    return str(rec["F"].get("label", "")).startswith("公共层") and str(rec["bind"].get("label", "")).startswith("架构层")


def sig_arg(rid, sig):
    p = str(sig).split("|")
    if rid == "P1":
        return p[1] if len(p) > 1 else None
    if rid == "XV-D":
        return p[2] if len(p) > 2 else None
    return None


def sig_iface(rid, sig):
    p = str(sig).split("|")
    return p[2] if rid == "XV-L" and len(p) > 2 else None


def one_dir(rec, rid, sig):
    """(direction or None, role, why)"""
    obj = OBJ.get(rid)
    if obj is None:
        return None, None, NO_OBJ
    if not two_ends(rec):
        return None, None, f"两端不全（F：{rec['F'].get('label')}，绑定：{rec['bind'].get('label')} {rec['bind'].get('def')}）"
    res, kind = rec.get("resources") or [], rec["kind"]
    args = [x for x in res if str(x.get("role", "")).startswith("入参")]
    rets = [x for x in res if x.get("role") == "返回"]
    if obj in ("arg", "arg_any"):
        want = sig_arg(rid, sig)
        hit = args if obj == "arg_any" else [x for x in args if want is not None and K.norm(x.get("expr", "")) == K.norm(want)]
        if not hit:
            return None, None, "记录里没有对应的实参"
        ds = {"下行+上行" if "出参" in str(x.get("dir")) else x.get("dir") for x in hit}
        d = "下行+上行" if "下行+上行" in ds else (ds.pop() if len(ds) == 1 else "冲突")
        return d, hit[0]["role"], ""
    if obj == "wrap":
        g = sig_iface(rid, sig)
        if kind == "包装一层" and any(w.get("G") == g and w.get("param_to_arg") for w in rec.get("wrapper", [])):
            return "下行", "包装形参", ""
        return None, None, "包装记录里没有把形参交给该接口的映射"
    if obj == "ret":
        if kind == "调用" and rets:
            return "上行", "返回", ""
        if kind in ("宏", "常量"):
            return "上行", "宏值", ""
        return None, None, "记录里没有返回值资源"
    if obj == "const":
        return ("上行", "常量", "") if kind == "常量" else (None, None, "不是常量记录")
    if obj == "argret":                                   # amendment 1.2: a macro's value counts as its return
        has_ret = bool(rets) or kind == "宏"
        if args and has_ret:
            return "下行+上行", "入参+返回", ""
        if has_ret:
            return "上行", "返回", ""
        if args:
            return "下行", args[0]["role"], ""
        return None, None, "记录里既没有入参也没有返回"
    return None, None, NO_OBJ


def evkey(e):
    return (e["build"], e["unit"], e["F"], e["line"], e["kind"], e["iface"], e["bind"])


def reckey(r):
    return (r["build"], r["unit"], f'{r["F"]["file"]}:{r["F"]["start"]} {r["F"]["name"]}', r["line"], r["kind"], r["iface"], r["bind"]["def"])


def measure(row, idx):
    rid = row.get("rule_id")
    if OBJ.get(rid) is None:
        return None, NO_OBJ, []
    if not row.get("evidence"):
        return None, "这一行没有边界证据", []
    got, whys = [], []
    for e in row["evidence"]:
        recs = idx.get(evkey(e), [])
        if not recs:
            whys.append("证据对应的原始记录没找到")
            continue
        for rec in recs:
            d, role, why = one_dir(rec, rid, row["sig"])
            if d is None:
                whys.append(why)
            else:
                got.append({"dir": d, "key": "|".join(str(x) for x in reckey(rec)) + f"|{role}"})
    ds = sorted({g["dir"] for g in got})
    if not ds:
        return None, "；".join(sorted(set(whys))) or "没有可用证据", []
    if len(ds) == 1:
        return ds[0], "", got
    return "冲突", "证据给出的方向不同：" + "、".join(ds), got


def load_index():
    idx = defaultdict(list)
    for b in BUILDS:
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            idx[reckey(r)].append(r)
    return idx


# ------------------------------------------------------------------ K0
def selftest():
    out = {}
    K.rule_of = _rule_of_v1                       # cls3's own G0 checks the round-1 rule table as it was
    try:
        out["cls3_G0"] = K.selftest()["pass"]
    finally:
        K.rule_of = rule_of2
    t3s = [("flush_cache_page(vma, addr, address)", "TLB-T3P"), ("flush_cache_page(vma,addr,PAGE_SIZE)", "TLB-T3P"),
           ("flush_cache_page(vma, addr, pfn)", "TLB-T3R"), ("flush_cache_page(vma,addr,page_to_pfn(p))", "TLB-T3R"),
           ("flush_cache_page(vma, addr_pfn, x)", "TLB-T3R")]
    out["t3_synthetic"] = [{"call": c, "want": w, "got": rule_of2("TLB", "T3|" + c)[0]} for c, w in t3s]
    pub, arc = {"file": "mm/a.c", "start": 1, "name": "f", "label": "公共层"}, {"def": "arch/x/a.h:1", "label": "架构层A0"}
    base = {"build": "riscv", "unit": "mm/a.c", "F": pub, "line": 5, "iface": "pte_pfn", "bind": arc}
    fx = [
        ("入参 → 下行", dict(base, kind="调用", resources=[{"role": "入参1", "dir": "下行", "expr": "pte"}]), "P1", "pte_pfn|pte", "下行"),
        ("返回 → 上行", dict(base, kind="调用", resources=[{"role": "返回", "dir": "上行"}]), "WT-A", "A|x|y", "上行"),
        ("出参 → 下行+上行", dict(base, kind="调用", resources=[{"role": "入参1", "dir": "下行+上行（出参）", "expr": "pte"}]), "P1", "pte_pfn|pte", "下行+上行"),
        ("常量 → 上行", dict(base, kind="常量", resources=[{"role": "常量", "dir": "下行"}]), "ORD", "PMD_ORDER", "上行"),
        ("没有证据 → null", None, "EC-CK", "EC|PT|m|改变→保持|o|组合 1|构建 x", None),
        ("绑定在公共层 → null", dict(base, kind="调用", bind={"def": "include/linux/pgtable.h:1", "label": "公共层"},
                                    resources=[{"role": "入参1", "dir": "下行", "expr": "pte"}]), "P1", "pte_pfn|pte", None),
    ]
    fres = []
    for name, rec, rid, sig, want in fx:
        if rec is None:
            got = measure({"rule_id": rid, "sig": sig, "evidence": []}, {})[0]
        else:
            ev = {"build": rec["build"], "unit": rec["unit"], "F": "mm/a.c:1 f", "line": rec["line"], "kind": rec["kind"],
                  "iface": rec["iface"], "bind": rec["bind"]["def"]}
            got = measure({"rule_id": rid, "sig": sig, "evidence": [ev]}, {reckey(rec): [rec]})[0]
        fres.append({"case": name, "want": want, "got": got, "ok": got == want})
    out["dir_fixtures"] = fres
    # T3 reason on df vs tlbhook2 head.json
    h = json.load(open(CT / "tlbhook2_20261117" / "head.json", encoding="utf-8"))
    t3 = [x for x in h.get("candidates", []) if x.get("rule") == "T3"]
    t3c = [{"what": x["what"], "head": x["why"], "recomputed": t3_why(x["what"])} for x in t3]
    out["t3_df"] = {"n": len(t3c), "agree": sum(x["head"] == x["recomputed"] for x in t3c), "items": t3c}
    out["pass"] = bool(out["cls3_G0"] and all(x["ok"] for x in fres) and t3c and all(x["head"] == x["recomputed"] for x in t3c)
                       and all(x["want"] == x["got"] for x in out["t3_synthetic"]))
    for x in out["t3_synthetic"]:
        print("K0 t3 synthetic", "OK " if x["want"] == x["got"] else "BAD", x)
    for x in fres:
        print("K0 dir", "OK " if x["ok"] else "BAD", x)
    print("K0 t3", out["t3_df"]["agree"], "/", out["t3_df"]["n"], "| pass", out["pass"])
    save_res("K0", out)
    return out


# ------------------------------------------------------------------ K1 main table (WSL)
DIRF = ("dir_measured", "dir_note", "dir_evidence")


def write_main(rows, rev, d):
    d.mkdir(parents=True, exist_ok=True)
    json.dump({"rev": rev, "classification": "cls3_20261128 + cls3wire_20261128", "rows": rows},
              open(d / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cols = ["no", "check", "case", "corr", "dir_expected", "dir_measured", "dir_note", "rule_id", "engine", "prio", "file", "line",
            "func", "arch", "sig", "resource", "prop", "ok_if", "verdict", "check_old", "row_key"]
    with open(d / "table.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    md = [f"# 主表（新三类，{rev[:12]}）", "", "按原优先级和行号排；“实测方向”来自这一行自己的边界证据，取不到写原因。", "",
          "| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |", "|---|---|---|---|---|"]
    for cl in K.CLASSES:
        for e in sorted({r["engine"] for r in rows if r["check"] == cl}):
            a = sum(1 for r in rows if r["check"] == cl and r["engine"] == e and r["prio"] == 1)
            b = sum(1 for r in rows if r["check"] == cl and r["engine"] == e and r["prio"] == 2)
            md.append(f"| {cl} | {e} | {a} | {b} | {a + b} |")
    md += [f"| **合计** | | | | **{len(rows)}** |", ""]
    for cl in K.CLASSES:
        rs = [r for r in rows if r["check"] == cl]
        md += [f"## {cl}（{len(rs)} 行）", "", "| 原号 | 子情形 | 对应程度 | 预期方向 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |", "|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            md.append(f"| {r['no']} | {r['case']} | {r['corr']} | {r['dir_expected']} | {r['dir_measured'] or '—（' + r['dir_note'][:30] + '）'} | "
                      f"{r['engine']} | `{r['file']}:{r['line']}` | `{r['func']}` | {r.get('arch') or '-'} |")
        md.append("")
    (d / "table.md").write_text("\n".join(md), encoding="utf-8")


def table():
    sys.setrecursionlimit(20000)
    sys.path.insert(0, str(CT / "evid_20261126"))
    import evid as E
    E.HERE = HERE / "evid"
    E.RP = E.HERE / "replay"
    E.OUT = E.HERE / "out"
    E.HERE.mkdir(exist_ok=True)
    E.run()
    er = json.load(open(E.HERE / "result.json", encoding="utf-8"))
    src = json.load(open(E.OUT / "table.json", encoding="utf-8"))
    rev = src["rev"]
    rows = [classify(r, rev) for r in src["rows"]]
    print("== index records", flush=True)
    idx = load_index()
    for r in rows:
        d, note, ev = measure(r, idx)
        r["dir_measured"], r["dir_note"], r["dir_evidence"] = d, note, ev[:10]
    ref = json.load(open(CT / "cls3_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    strip = lambda r: {k: v for k, v in r.items() if k not in DIRF}  # noqa: E731
    same = len(rows) == len(ref) and all(strip(a) == strip(b) for a, b in zip(rows, ref))
    no_reason = [r["no"] for r in rows if r["dir_measured"] is None and not r["dir_note"]]
    bad_ev = [r["no"] for r in rows if r["dir_measured"] not in (None,) and not r["dir_evidence"]]
    mism = [{"no": r["no"], "rule_id": r["rule_id"], "expected": r["dir_expected"], "measured": r["dir_measured"], "note": r["dir_note"]}
            for r in rows if r["dir_measured"] is not None and r["dir_measured"] != r["dir_expected"]]
    k1 = {"evid_gates": {g: er.get(g, {}).get("pass") for g in ("G1", "G2", "G3")}, "rows": len(rows), "same_as_cls3_except_dir": same,
          "null_without_reason": no_reason, "measured_without_evidence": bad_ev,
          "measured": dict(Counter(str(r["dir_measured"]) for r in rows)),
          "by_rule_measured": {f"{a}|{b}": n for (a, b), n in sorted(Counter((r["rule_id"], str(r["dir_measured"])) for r in rows).items())},
          "null_reasons": dict(Counter(r["dir_note"] for r in rows if r["dir_measured"] is None)),
          "measured_ne_expected": mism}
    k1["pass"] = all(k1["evid_gates"].values()) and same and not no_reason and not bad_ev
    write_main(rows, rev, HERE / "out")
    print("K1", json.dumps({k: v for k, v in k1.items() if k not in ("measured_ne_expected", "by_rule_measured")}, ensure_ascii=False))
    print("K1 by rule", k1["by_rule_measured"])
    print("K1 mismatches", len(mism), mism[:10])
    save_res("K1", k1)


# ------------------------------------------------------------------ K2 tasks (Windows)
def task_class(t):
    e, key = t["engine"], t["key"]
    if e in ("P1", "XV", "ORD"):
        return C
    if e == "WT":
        return F
    if e in ("TLB", "CTX", "WK", "XA"):
        rid, _ = K.rule_of(e, key[-1], None)
        return K.RULES[rid][0] if rid else K.UNMAPPED
    if e == "EC":
        return "覆盖账" if t["class"] == "无规则/仅阳性" else "按偏离归类"
    return K.UNMAPPED


def tasks():
    new = json.load(gzip.open(HERE / "evid" / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
    old = json.load(gzip.open(CT / "evid_20261126" / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
    cnt = lambda ts: Counter((t["engine"], t["class"]) for t in ts)  # noqa: E731
    for t in new:
        t["check"] = task_class(t)
    by = Counter((t["check"], t["class"]) for t in new)

    def nz(o):                      # evid collects facts from sets: their order follows the per-process string hash
        if isinstance(o, dict):
            return {k: (sorted((nz(x) for x in v), key=lambda x: json.dumps(x, ensure_ascii=False)) if k == "facts" and isinstance(v, list)
                        else nz(v)) for k, v in o.items()}
        if isinstance(o, list):
            return [nz(x) for x in o]
        return o
    bare = [{k: v for k, v in t.items() if k != "check"} for t in new]
    raw_diff = sum(a != b for a, b in zip(bare, old))
    k2 = {"tasks": len(new), "counts_same_as_evid": cnt(new) == cnt(old), "raw_diffs_fact_order_only": raw_diff,
          "same_tasks_as_evid": len(bare) == len(old) and all(nz(a) == nz(b) for a, b in zip(bare, old)),
          "unmapped": sum(t["check"] == K.UNMAPPED for t in new),
          "by_check_conclusion": {f"{a}|{b}": n for (a, b), n in sorted(by.items())},
          "P1_unknown": sum(1 for t in new if t["engine"] == "P1" and t["class"] == "未知"),
          "XV_unknown": sum(1 for t in new if t["engine"] == "XV" and t["class"] == "未知"),
          "transfer": sum(1 for t in new if t["class"] == "转交上层")}
    k2["pass"] = k2["counts_same_as_evid"] and k2["same_tasks_as_evid"] and k2["unmapped"] == 0 and \
        (k2["P1_unknown"], k2["XV_unknown"], k2["transfer"]) == (178, 146, 9)
    with gzip.open(HERE / "out" / "tasks_cls.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(new, fh, ensure_ascii=False)
    print("K2", json.dumps(k2, ensure_ascii=False))
    save_res("K2", k2)


# ------------------------------------------------------------------ K3 whole-version scan (WSL)
def scan(rev):
    sys.setrecursionlimit(20000)
    sys.path.insert(0, str(CT / "drive_20261125"))
    import drive as D
    raw = HERE / "scan" / "raw"
    man, _ = D.scan(rev, generate=False, out_root=raw)
    full = man["rev"]
    tag = full[:12]
    src = json.load(open(raw / tag / "table.json", encoding="utf-8"))
    rows = [classify(r, full) for r in src["rows"]]
    d = HERE / "scan" / tag
    d.mkdir(parents=True, exist_ok=True)
    json.dump({"rev": full, "info": src["info"], "status": src["status"], "classification": "cls3_20261128 + cls3wire_20261128",
               "rows": rows}, open(d / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cols = [("no", "序号"), ("check", "类"), ("case", "子情形"), ("corr", "对应程度"), ("dir_expected", "预期方向"), ("engine", "引擎"),
            ("prio", "优先级"), ("file", "文件"), ("line", "行"), ("func", "函数"), ("arch", "受影响架构"), ("sig", "特征"),
            ("resource", "关键资源"), ("prop", "要观察的性质"), ("ok_if", "不算失配的条件")]
    with open(d / "table.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow([c[1] for c in cols])
        for r in rows:
            w.writerow([("一" if r[k] == 1 else "二") if k == "prio" else r.get(k, "") for k, _ in cols])
    ce = Counter((r["check"], r["engine"], r["prio"]) for r in rows)
    L = [f"# 候选表（新三类）：{src['info']}", "", "| 引擎 | 状态 | 说明 |", "|---|---|---|"]
    for e, x in man["engines"].items():
        L.append(f"| {e} | {x['state']} | {x['detail'] or '—'} |")
    L += ["", "| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |", "|---|---|---|---|---|"]
    tot = 0
    for cl in list(K.CLASSES) + [K.UNMAPPED]:
        for e in sorted({k[1] for k in ce if k[0] == cl}):
            a, b = ce.get((cl, e, 1), 0), ce.get((cl, e, 2), 0)
            tot += a + b
            L.append(f"| {cl} | {e} | {a} | {b} | {a + b} |")
    L += [f"| **合计** | | | | **{tot}** |", "", f"**{'完整' if man['complete'] else '不完整'}**：共 {len(rows)} 行。"]
    (d / "table.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    man2 = dict(man, classification="cls3_20261128 + cls3wire_20261128", raw_dir=str(raw / tag),
                by_class={k: v for k, v in Counter(r["check"] for r in rows).items()},
                by_class_engine={f"{a}|{b}": n for (a, b), n in sorted(Counter((r["check"], r["engine"]) for r in rows).items())})
    (d / "manifest.json").write_text(json.dumps(man2, indent=1, ensure_ascii=False), encoding="utf-8")
    keys = ["no", "check", "engine", "prio", "file", "line", "func", "arch", "sig", "resource", "prop", "ok_if"]
    stripped = [dict(K.strip(r)) for r in rows]
    same_raw = stripped == src["rows"]
    prev = CT / "drive_20261125" / "out" / tag / "table.json"
    same_prev = None
    if tag == "df2908090cda" and prev.exists():
        pr = json.load(open(prev, encoding="utf-8"))["rows"]
        same_prev = len(pr) == len(stripped) and all(all(a[k] == b[k] for k in keys) for a, b in zip(stripped, pr))
    k3 = {"rev": full, "rows": len(rows), "status": src["status"], "unmapped": sum(r["check"] == K.UNMAPPED for r in rows),
          "subtotal_sum": tot, "same_as_raw": same_raw, "same_as_previous_drive_output": same_prev,
          "ec_rows": sum(r["engine"] == "EC" for r in rows), "by_class": man2["by_class"]}
    if tag == "df2908090cda":
        k3["pass"] = len(rows) == 978 and k3["unmapped"] == 0 and tot == 978 and same_raw and same_prev is True
    else:
        k3["pass"] = k3["unmapped"] == 0 and tot == len(rows) and same_raw and \
            (src["status"].get("EC") == "缺失" and k3["ec_rows"] == 0 if tag == "6617da8fb565" else True)
    print("K3", json.dumps(k3, ensure_ascii=False))
    res = json.load(open(RES_PATH, encoding="utf-8")) if RES_PATH.exists() else {}
    res.setdefault("K3", {})[tag] = k3
    json.dump(res, open(RES_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ K4 evaluation score, analysis set only (WSL)
def evalscore():
    sys.setrecursionlimit(20000)
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    M = S3.M
    s = json.loads(S3.SETS["analysis"].read_text(encoding="utf-8"))
    per, sizes = [], []
    for it in s["positives"]:
        names = {fn for _, fn in it.get("fix_funcs", [])}
        r = {"commit": it["commit"][:12], "used": bool(it.get("used")), "versions": [], "hit": False, "hit1": False,
             "hit_engines": [], "hit_checks": [], "status_bad": []}
        for f in it["fixes"]:
            v = M.full(f + "^")
            rows, st = S3.rows_of(v)
            sizes.append(len(rows))
            r["status_bad"] += [f"{e}:{x}" for e, x in st.items() if x != "ok"]
            hits = [classify(x, v) for x in rows if x["func"] in names]
            r["versions"].append(v[:12])
            if hits:
                r["hit"] = True
                r["hit1"] = r["hit1"] or any(x["prio"] == 1 for x in hits)
                r["hit_engines"] = sorted(set(r["hit_engines"]) | {x["engine"] for x in hits})
                r["hit_checks"] = sorted(set(r["hit_checks"]) | {x["check"] for x in hits})
                r.setdefault("hits", []).extend(f"{x['engine']} {x['file']}:{x['line']} {x['func']} {x['sig'][:80]}" for x in hits[:8])
                r.setdefault("hit_rows", []).extend({"engine": x["engine"], "check": x["check"], "rule_id": x["rule_id"],
                                                     "file": x["file"], "line": x["line"], "func": x["func"]} for x in hits[:8])
        per.append(r)

    def summ(rs):
        return {"pos": len(rs), "hit": sum(r["hit"] for r in rs), "hit_prio1": sum(r["hit1"] for r in rs),
                "by_check": {g: sum(g in r["hit_checks"] for r in rs) for g in K.CLASSES},
                "by_engine": {e: sum(e in r["hit_engines"] for r in rs) for e in S3.ENGINE_ORDER},
                "engine_not_ok": sum(bool(r["status_bad"]) for r in rs)}
    res = {"all": summ(per), "clean": summ([r for r in per if not r["used"]]), "versions": len(sizes)}
    (HERE / "eval").mkdir(exist_ok=True)
    json.dump({"summary": res, "rows": per}, open(HERE / "eval" / "eval_analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    old = json.load(open(S3.HERE / "eval_analysis.json", encoding="utf-8"))
    fields = ("commit", "used", "versions", "hit", "hit1", "hit_engines", "status_bad", "hits")
    diff = [a["commit"] for a, b in zip(per, old["rows"]) if any(a.get(k) != b.get(k) for k in fields)]
    sf = ("pos", "hit", "hit_prio1", "by_engine", "engine_not_ok")
    sdiff = [f"{p}.{k}" for p in ("all", "clean") for k in sf if res[p][k] != old["summary"][p][k]]
    k4 = {"positives": len(per), "rows_same": len(per) == len(old["rows"]) and not diff, "row_diffs": diff,
          "summary_diffs": sdiff, "old_by_check": {p: old["summary"][p]["by_check"] for p in ("all", "clean")},
          "new_by_check": {p: res[p]["by_check"] for p in ("all", "clean")},
          "hit": res["all"]["hit"], "hit_prio1": res["all"]["hit_prio1"]}
    k4["pass"] = k4["rows_same"] and not sdiff
    print("K4", json.dumps(k4, ensure_ascii=False))
    save_res("K4", k4)


# ------------------------------------------------------------------ K5 task cards (Windows)
def cards():
    tab = json.load(open(HERE / "out" / "table.json", encoding="utf-8"))
    rev, byno = tab["rev"], {r["no"]: r for r in tab["rows"]}
    df = json.load(open(CT / "outfmt_20261124" / "tables" / "df2908090cda.json", encoding="utf-8"))["rows"]
    src = CT / "taskcard3_20261125" / "cards"
    (HERE / "cards").mkdir(exist_ok=True)
    out, bad = [], []
    for p in sorted(src.glob("*.json")):
        c = json.load(open(p, encoding="utf-8"))
        no = c["no"]
        if no < 10000:
            r = byno.get(no)
        else:
            j = next((x for x in df if x["no"] == no - 10000), None)
            r = classify(dict(j), rev) if j else None
            if r is not None:
                r.update(dir_measured=None, dir_note="表外行，没有边界证据", dir_evidence=[])
        rep = c.get("定位", {}).get("report", "")
        ok = r is not None and rep == f"{r['file']}:{r['line']} {r['func']}" and c["定位"].get("engine") == r["engine"]
        if not ok:
            bad.append({"no": no, "report": rep, "row": r and f"{r['file']}:{r['line']} {r['func']} {r['engine']}"})
            continue
        n = dict(c)
        n["分类"] = {"类别": r["check"], "子情形": r["case"], "对应程度": r["corr"], "预期方向": r["dir_expected"],
                   "实测方向": r["dir_measured"], "方向说明": r["dir_note"], "方向证据": r["dir_evidence"][:3],
                   "规则": r["rule_id"], "行键": r["row_key"], "按类的观察要点": OBSERVE.get(r["check"])}
        json.dump(n, open(HERE / "cards" / p.name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        same = {k: v for k, v in n.items() if k != "分类"} == c
        out.append({"no": no, "check": r["check"], "unchanged": same})
    k5 = {"cards": len(out) + len(bad), "joined": len(out), "bad": bad, "changed_besides_class": [x["no"] for x in out if not x["unchanged"]],
          "by_class": dict(Counter(x["check"] for x in out))}
    k5["pass"] = k5["cards"] == 225 and not bad and not k5["changed_besides_class"]
    print("K5", json.dumps(k5, ensure_ascii=False))
    save_res("K5", k5)


# ------------------------------------------------------------------ K6 review clusters (Windows)
def review():
    tab = json.load(open(HERE / "out" / "table.json", encoding="utf-8"))["rows"]
    cls = {r["no"]: r["check"] for r in tab}
    cl = json.load(open(CT / "reviewq_20261126" / "clusters.json", encoding="utf-8"))
    seen = Counter(n for c in cl["clusters"] for n in c["rows"])
    out = []
    for c in cl["clusters"]:
        cs = Counter(cls[n] for n in c["rows"])
        out.append({"cid": c["cid"], "family": c["family"], "key": c["key"], "rows": c["rows"], "classes": dict(cs)})
    with open(CT / "reviewq_20261126" / "ledger.csv", encoding="utf-8-sig") as fh:
        led = list(csv.DictReader(fh))
    bycid = {x["cid"]: x for x in out}
    (HERE / "review").mkdir(exist_ok=True)
    json.dump(out, open(HERE / "review" / "clusters_cls.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(HERE / "review" / "ledger_cls.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["新类"] + list(led[0].keys()))
        for x in led:
            w.writerow(["、".join(f"{k} {v}" for k, v in bycid[x["簇"]]["classes"].items())] + list(x.values()))
    multi = [{"cid": x["cid"], "family": x["family"], "classes": x["classes"]} for x in out if len(x["classes"]) > 1]
    led_status = Counter(x["列账"] for x in led)
    k6 = {"clusters": len(out), "rows_covered": len(seen), "rows_in_table": len(cls), "dup_rows": [n for n, k in seen.items() if k > 1],
          "missing_rows": sorted(set(cls) - set(seen)), "ledger_rows": len(led), "ledger_status": dict(led_status),
          "cross_class_clusters": multi,
          "class_of_status": {f"{s}|{c}": n for (s, c), n in sorted(Counter((x["列账"], k) for x in led for k in bycid[x["簇"]]["classes"]).items())}}
    k6["pass"] = len(out) == 117 and len(seen) == 224 == len(cls) and not k6["dup_rows"] and not k6["missing_rows"] and len(led) == 117
    print("K6", json.dumps(k6, ensure_ascii=False))
    save_res("K6", k6)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "scan":
        scan(sys.argv[2])
    else:
        {"selftest": selftest, "table": table, "tasks": tasks, "evalscore": evalscore, "cards": cards, "review": review}[c]()
