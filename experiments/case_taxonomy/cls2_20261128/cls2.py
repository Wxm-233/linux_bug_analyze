"""cls2_20261128 (plan14 round 1): the senior's new Design merges "资源检查缺失" and "资源更新缺失"; the analyzer's outputs go from
three classes to two. No engine or rule changes: every output of the official pipeline is remapped, the three-class value kept
as check3. Windows Python.

    python cls2.py selftest   K0
    python cls2.py run        K1..K6 -> out/
    python cls2.py scan <dir> map a cls3wire scan output directory (table.json) into out/scan/<name>/
"""
import csv
import gzip
import hashlib
import io
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "cls3_20261128"))
import cls3 as K  # noqa: E402   (read-only: class names, RULES, classify)

S1 = "类型或位宽失配"
S2 = "资源状态失配"                 # the new Design calls it "资源状态缺失（名字不好）"; see criteria 一. Rename here only.
CLASSES2 = (S1, S2)
MAP = {K.F: S1, K.C: S2, K.U: S2}

OFF = CT / "official_20261128" / "out"
WIRE = CT / "cls3wire_20261128"
CONF = (59, 60, 93, 94, 140, 152, 153, 164, 19, 20, 21, 22, 23, 165, 166, 167, 186)     # as official_20261128/build.py


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def to2(c):
    return MAP.get(c, c)


def classify2(r, rev, t3):
    """for future scans: the cls3 classification, then the two-class mapping"""
    n = K.classify(r, rev, t3)
    n["check3"] = n["check"]
    n["check"] = to2(n["check"])
    return n


def row2(r):
    n = dict(r)
    n["check3"] = r["check"]
    n["check"] = to2(r["check"])
    return n


def without(d, keys):
    return {k: v for k, v in d.items() if k not in keys}


# ------------------------------------------------------------------ K0
def selftest():
    rules = K.RULES
    unm = [rid for rid, v in rules.items() if v[0] not in MAP]
    by = Counter(MAP[v[0]] for v in rules.values() if v[0] in MAP)
    cases = [("WT", "A|arg:foo#0|x", S1), ("EC", "EC|SW|__swp_entry|截断:offset|组合 48|构建 arm_lpae", S1),
             ("EC", "EC|PT|pud_leaf|true→false|pud_leaf|组合 1|构建 riscv64_thp", S2), ("P1", "pte_present|x", S2),
             ("EC", "EC|PT|pmd_mkinvalid|true→false|pmd_present|组合 10|构建 arm_lpae", S2)]
    import ast
    tree = ast.parse((CT / "cls3_20261128" / "cls3.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "selftest")
    lit = next(n.value for n in ast.walk(fn) if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "cases")
    t3 = next(ast.literal_eval(n.value) for n in ast.walk(fn) if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "t3")
    for e, s, want_rid in ast.literal_eval(lit):           # criteria 四 K0: every cls3 selftest case, mapped to two classes
        want = MAP.get(rules[want_rid][0]) if want_rid in rules else None
        cases.append((e, s, want))
    res = []
    for e, s, want in cases:
        rid, _ = K.rule_of(e, s, t3 if 't3' in dir() else {})
        got = MAP.get(rules[rid][0]) if rid else None
        res.append({"engine": e, "sig": s, "rule": rid, "want": want, "got": got, "ok": got == want})
    r = {"rules": len(rules), "unmapped": unm, "rules_by_class2": dict(by), "cases": res,
         "pass": not unm and all(x["ok"] for x in res)}
    save("K0", r)
    print("K0", json.dumps(r, ensure_ascii=False))


# ------------------------------------------------------------------ K1..K6
def write_table(rows, meta):
    OUT.mkdir(exist_ok=True)
    json.dump(dict(meta, classification="两类（类型或位宽失配 / 资源状态失配），check3 保留三类（cls2_20261128）", rows=rows),
              open(OUT / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cols = ["no", "check", "check3", "case", "corr", "dir_expected", "dir_measured", "dir_note", "rule_id", "engine", "prio", "file",
            "line", "func", "arch", "sig", "resource", "prop", "ok_if", "verdict", "check_old", "row_key"]
    with open(OUT / "table.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    md = [f"# 正式主表（{meta['rev'][:12]}，{len(rows)} 行，两类）", "",
          "分类按师兄新版 Design 的两类；“原三类”列是 11-28 采用的三类，便于追溯。原行号保留。", "",
          "| 类 | 原三类 | 引擎 | 行数 |", "|---|---|---|---|"]
    for c2 in CLASSES2:
        for c3 in K.CLASSES:
            for e in sorted({r["engine"] for r in rows if r["check"] == c2 and r["check3"] == c3}):
                n = sum(1 for r in rows if r["check"] == c2 and r["check3"] == c3 and r["engine"] == e)
                md.append(f"| {c2} | {c3} | {e} | {n} |")
    md += [f"| **合计** | | | **{len(rows)}** |", ""]
    for c2 in CLASSES2:
        rs = [r for r in rows if r["check"] == c2]
        md += [f"## {c2}（{len(rs)} 行）", "", "| 原号 | 原三类 | 子情形 | 对应程度 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            md.append(f"| {r['no']} | {r['check3']} | {r['case']} | {r['corr']} | {r.get('dir_measured') or '—'} | {r['engine']} | "
                      f"`{r['file']}:{r['line']}` | `{r['func']}` | {r.get('arch') or '-'} |")
        md.append("")
    (OUT / "table.md").write_text("\n".join(md), encoding="utf-8")


def run():
    inputs = {str(p.relative_to(CT)): sha(p) for p in (OFF / "table.json", OFF / "tasks.json.gz", OFF / "removed.json",
                                                         WIRE / "review" / "clusters_cls.json", WIRE / "review" / "ledger_cls.csv",
                                                         WIRE / "eval" / "eval_analysis.json", CT / "cls3_20261128" / "rules.json")}
    save("inputs_sha256", inputs)
    # K1 main table
    t = json.load(open(OFF / "table.json", encoding="utf-8"))
    rows = [row2(r) for r in t["rows"]]
    same = all(without(a, ("check", "check3")) == without(b, ("check",)) for a, b in zip(rows, t["rows"]))
    k1 = {"rows": len(rows), "identical_except_class": same and len(rows) == len(t["rows"]),
          "check3_is_old": all(a["check3"] == b["check"] for a, b in zip(rows, t["rows"])),
          "counts2": dict(Counter(r["check"] for r in rows)), "counts3": dict(Counter(r["check3"] for r in rows))}
    k1["pass"] = k1["identical_except_class"] and k1["check3_is_old"] and k1["counts2"] == {S1: 12, S2: 211}
    write_table(rows, {k: v for k, v in t.items() if k not in ("rows", "classification")})
    rem = json.load(open(OFF / "removed.json", encoding="utf-8"))
    json.dump(rem, open(OUT / "removed.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # K2 tasks
    tk = json.load(gzip.open(OFF / "tasks.json.gz", "rt", encoding="utf-8"))
    tk2 = []
    for x in tk:
        if x.get("check") in MAP:
            y = dict(x, check3=x["check"])
            y["check"] = MAP[x["check"]]
            tk2.append(y)
        else:
            tk2.append(dict(x))
    c3 = Counter(x.get("check") for x in tk)
    c2 = Counter(x.get("check") for x in tk2)
    k2 = {"tasks": len(tk2), "identical_except_class": all(without(a, ("check", "check3")) == without(b, ("check",)) for a, b in zip(tk2, tk)),
          "counts3": dict(c3), "counts2": dict(c2),
          "sums_match": c2[S1] == c3[K.F] and c2[S2] == c3[K.C] + c3[K.U]}
    k2["pass"] = k2["identical_except_class"] and k2["sums_match"] and len(tk2) == len(tk)
    with gzip.open(OUT / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(tk2, fh, ensure_ascii=False)
    # K3 cards
    cd = OUT / "cards"
    if cd.exists():
        shutil.rmtree(cd)
    cd.mkdir()
    n, ok = 0, True
    for p in sorted((WIRE / "cards").glob("*.json")):
        c = json.load(open(p, encoding="utf-8"))
        c2_ = json.loads(json.dumps(c, ensure_ascii=False))
        fen = c2_.get("分类")
        if isinstance(fen, dict) and "检查" in fen:
            fen["原三类"] = fen["检查"]
            fen["检查"] = to2(fen["检查"])
        a = json.loads(json.dumps(c2_, ensure_ascii=False))
        a.get("分类", {}).pop("原三类", None)
        a.get("分类", {}).pop("检查", None)
        b = json.loads(json.dumps(c, ensure_ascii=False))
        b.get("分类", {}).pop("检查", None)
        ok = ok and a == b
        json.dump(c2_, open(cd / p.name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        n += 1
    k3 = {"cards": n, "identical_except_class": ok, "pass": ok and n == 225}
    # K4 clusters
    cl = json.load(open(WIRE / "review" / "clusters_cls.json", encoding="utf-8"))
    cl2, cross2, cross3, okc = [], [], [], True
    for x in cl:
        c3m = x.get("classes", {})
        merged = Counter()
        for k_, v in c3m.items():
            merged[to2(k_)] += v
        y = dict(x, classes=dict(merged), classes3=c3m)
        okc = okc and sum(merged.values()) == sum(c3m.values())
        if len(merged) > 1:
            cross2.append(x["cid"])
        if len(c3m) > 1:
            cross3.append(x["cid"])
        cl2.append(y)
    json.dump(cl2, open(OUT / "clusters_cls2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    k4 = {"clusters": len(cl2), "sums_ok": okc, "cross_class_2": cross2, "cross_class_3": cross3, "pass": okc and len(cl2) == 117}
    # ledger
    raw = open(WIRE / "review" / "ledger_cls.csv", encoding="utf-8-sig").read()
    rd = list(csv.reader(io.StringIO(raw)))
    hdr, body = rd[0], rd[1:]
    with open(OUT / "ledger_cls2.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(hdr + ["原三类"])
        for line in body:
            first = line[0]
            new = first
            for k3_, v3 in MAP.items():
                new = new.replace(k3_, v3)
            w.writerow([new] + line[1:] + [first])
    # K5 eval
    ev = json.load(open(WIRE / "eval" / "eval_analysis.json", encoding="utf-8"))
    ev2 = json.loads(json.dumps(ev, ensure_ascii=False))
    okv = True
    for part in ev2.get("summary", {}).values():
        if isinstance(part, dict) and "by_check" in part:
            b3 = part["by_check"]
            b2 = Counter()
            for k_, v in b3.items():
                b2[to2(k_)] += v
            part["by_check3"] = b3
            part["by_check"] = {c: b2.get(c, 0) for c in CLASSES2}
            okv = okv and sum(b2.values()) == sum(b3.values())
    for r in ev2.get("rows", []):
        if r.get("hit_checks"):
            r["hit_checks3"] = r["hit_checks"]
            r["hit_checks"] = sorted({to2(c) for c in r["hit_checks"]})
    json.dump(ev2, open(OUT / "eval_analysis.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    k5 = {"eval_sums_ok": okv, "ledger_rows": len(body), "pass": okv and len(body) == len(rd) - 1}
    # rules
    rj = json.load(open(CT / "cls3_20261128" / "rules.json", encoding="utf-8"))
    rj2 = dict(rj, classes2=list(CLASSES2), classes3=rj.get("classes"))
    rj2["rules"] = {rid: dict(v, check2=to2(v["check"])) for rid, v in rj["rules"].items()}
    json.dump(rj2, open(OUT / "rules.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # K6 confirmed rows
    byno = {r["no"]: r for r in rows}
    k6 = {"rows": {n_: (byno[n_]["check"], byno[n_]["check3"], byno[n_]["engine"]) if n_ in byno else None for n_ in CONF},
          "missing": [n_ for n_ in CONF if n_ not in byno]}
    k6["pass"] = not k6["missing"]
    for k_, v in (("K1", k1), ("K2", k2), ("K3", k3), ("K4", k4), ("K5", k5), ("K6", k6)):
        save(k_, v)
        print(k_, json.dumps(v, ensure_ascii=False)[:600])


def scan():
    src = Path(sys.argv[2])
    t = json.load(open(src / "table.json", encoding="utf-8"))
    rows = [row2(r) for r in t["rows"]]
    o = OUT / "scan" / src.name
    o.mkdir(parents=True, exist_ok=True)
    json.dump(dict(t, rows=rows), open(o / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("scan", src, len(rows), dict(Counter(r["check"] for r in rows)))


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "scan": scan}[sys.argv[1]]()
