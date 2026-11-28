"""official_20261128: the official outputs = cls3wire main table / task classes + the P1/XV proof layer (p1xvprove).
Windows Python, reads existing files only.

    python build.py      -> out/table.json, out/table.csv, out/table.md, out/tasks.json.gz, out/removed.json, result.json
"""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
WIRE = CT / "cls3wire_20261128" / "out"
PROVE = CT / "p1xvprove_20261128" / "out"
CLASSES = ("资源格式不匹配", "资源检查缺失", "资源更新缺失")
CONF = (59, 60, 93, 94, 140, 152, 153, 164, 19, 20, 21, 22, 23, 165, 166, 167, 186)


def key(t):
    return (t["engine"], json.dumps(t["key"], ensure_ascii=False))


def main():
    wt = json.load(open(WIRE / "table.json", encoding="utf-8"))
    rows = wt["rows"]
    removed_nos = json.load(open(PROVE / "table.json", encoding="utf-8"))["removed"]
    proved = {key(x): x for x in json.load(open(PROVE / "proved.json", encoding="utf-8")) if x["proof"]["proved"]}
    new_rows = [r for r in rows if r["no"] not in removed_nos]
    removed = []
    for r in rows:
        if r["no"] in removed_nos:
            p = r["sig"].split("|")
            iface = p[0] if r["engine"] == "P1" else p[1]
            k = next((v for v in proved.values() if v["engine"] == r["engine"] and v["key"][-4:] == [r["file"], r["func"], r["line"], iface]), None)
            removed.append({"no": r["no"], "row_key": r["row_key"], "engine": r["engine"], "site": f'{r["file"]}:{r["line"]} {r["func"]}',
                            "why": "P1/XV 补证层证出调用时要求成立（p1xvprove_20261128）", "proof": k["proof"] if k else None,
                            "taskcard": f"cls3wire_20261128/cards/{r['no']:05d}.json 不再对应主表"})
    # G1
    g1 = {"rows_before": len(rows), "rows_after": len(new_rows), "removed": removed_nos,
          "kept_identical": new_rows == [r for r in rows if r["no"] not in removed_nos], "every_removed_has_proof": all(x["proof"] for x in removed)}
    g1["pass"] = g1["kept_identical"] and g1["every_removed_has_proof"] and len(new_rows) == len(rows) - len(removed_nos) == 223
    # tasks
    base = json.load(gzip.open(WIRE / "tasks_cls.json.gz", "rt", encoding="utf-8"))
    after = {key(t): t for t in json.load(gzip.open(PROVE / "tasks_after.json.gz", "rt", encoding="utf-8"))}
    out, changed, mism = [], [], []
    for t in base:
        a = after.get(key(t))
        if a is None:
            mism.append(key(t))
            out.append(t)
            continue
        if a.get("old_class"):
            n = dict(t, **{"class": a["class"]}, old_class=a["old_class"], proof=a["proof"])
            changed.append((t["class"], n["class"]))
            out.append(n)
        else:
            if a["class"] != t["class"]:
                mism.append(key(t))
            out.append(t)
    g2 = {"tasks": len(out), "unmatched_or_class_differs": len(mism), "changed": len(changed), "transitions": {f"{a}→{b}": n for (a, b), n in Counter(changed).items()},
          "changed_are_proved": {key(t) for t in out if t.get("old_class")} == set(proved.keys())}
    g2["pass"] = len(out) == 6524 and not mism and g2["changed"] == len(proved) == 62 and g2["changed_are_proved"] and \
        all(a in ("候选", "未知") and b == "有证据满足（补证）" for a, b in changed)
    # G3
    nos = {r["no"] for r in new_rows}
    g3 = {"missing": [n for n in CONF if n not in nos]}
    g3["pass"] = not g3["missing"]
    res = {"G1": g1, "G2": g2, "G3": g3, "sources": {"main": "cls3wire_20261128/out/table.json", "tasks": "cls3wire_20261128/out/tasks_cls.json.gz",
                                                    "proof": "p1xvprove_20261128/out/{proved.json,tasks_after.json.gz,table.json}"}}
    json.dump(res, open(HERE / "result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G1", g1)
    print("G2", g2)
    print("G3", g3)
    if not (g1["pass"] and g2["pass"] and g3["pass"]):
        raise SystemExit("gate failed: no outputs written")
    o = HERE / "out"
    o.mkdir(exist_ok=True)
    json.dump({"rev": wt["rev"], "classification": wt.get("classification"), "proof_layer": "p1xvprove_20261128",
               "note": "正式主表：cls3wire 主表去掉补证证出的行；no 和 row_key 保留原值", "rows": new_rows},
              open(o / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(removed, open(o / "removed.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with gzip.open(o / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False)
    cols = ["no", "check", "case", "corr", "dir_expected", "dir_measured", "dir_note", "rule_id", "engine", "prio", "file", "line",
            "func", "arch", "sig", "resource", "prop", "ok_if", "verdict", "check_old", "row_key"]
    with open(o / "table.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in new_rows:
            w.writerow([r.get(c, "") for c in cols])
    md = [f"# 正式主表（{wt['rev'][:12]}，{len(new_rows)} 行）", "",
          "cls3wire 主表去掉 P1/XV 补证证出的行（见 removed.json）；原行号保留。", "",
          "| 类 | 引擎 | 优先级一 | 优先级二 | 合计 |", "|---|---|---|---|---|"]
    for cl in CLASSES:
        for e in sorted({r["engine"] for r in new_rows if r["check"] == cl}):
            a = sum(1 for r in new_rows if r["check"] == cl and r["engine"] == e and r["prio"] == 1)
            b = sum(1 for r in new_rows if r["check"] == cl and r["engine"] == e and r["prio"] == 2)
            md.append(f"| {cl} | {e} | {a} | {b} | {a + b} |")
    md += [f"| **合计** | | | | **{len(new_rows)}** |", ""]
    for cl in CLASSES:
        rs = [r for r in new_rows if r["check"] == cl]
        md += [f"## {cl}（{len(rs)} 行）", "", "| 原号 | 子情形 | 对应程度 | 实测方向 | 引擎 | 位置 | 函数 | 架构 |", "|---|---|---|---|---|---|---|---|"]
        for r in rs:
            md.append(f"| {r['no']} | {r['case']} | {r['corr']} | {r['dir_measured'] or '—'} | {r['engine']} | `{r['file']}:{r['line']}` | `{r['func']}` | {r.get('arch') or '-'} |")
        md.append("")
    (o / "table.md").write_text("\n".join(md), encoding="utf-8")
    print("written", len(new_rows), "rows;", Counter(r["check"] for r in new_rows))


if __name__ == "__main__":
    main()
