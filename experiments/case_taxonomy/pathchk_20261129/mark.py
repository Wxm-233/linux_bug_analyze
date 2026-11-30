"""Official output after pathchk (user 11-29: “标上”): copy evid4's official table and set “路径保护” = 有 for the XV rows
pathchk judged sufficiently protected (amendment 2: only XV counts). Rows and all other columns stay as they are.

    python pathchk_20261129/mark.py          (Windows or WSL; reads out/verdicts.json, writes out/table.json, out/mark_check.json)
"""
import copy
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "evid4_20261128" / "out" / "table.json"


def main():
    t = json.load(open(SRC, encoding="utf-8"))
    rows = t["rows"] if isinstance(t, dict) else t
    ver = {v["no"]: v for v in json.load(open(HERE / "out" / "verdicts.json", encoding="utf-8"))}
    out = copy.deepcopy(t)
    orows = out["rows"] if isinstance(out, dict) else out
    marked = []
    for r in orows:
        v = ver.get(r["no"])
        if not v or v["engine"] != "XV" or not v["verdict"].startswith("充分保护"):
            continue
        trail = [p for p in v["per"]][0].get("trail", [])
        chain = " → ".join(x["func"] for x in trail)
        why = v["per"][0].get("why")
        while isinstance(why, list):
            why = "、".join(sorted({w if isinstance(w, str) else json.dumps(w, ensure_ascii=False) for w in
                                   (x for y in why for x in (y if isinstance(y, list) else [y]))}))
        r["路径保护"] = {"状态": "有",
                      "内容": f"{v['verdict']}：调用链 {chain}；在 {trail[-1]['func']} 里由 {why} 建立（pathchk 逐路径判断，人工核对属实）",
                      "来源": "pathchk_20261129 逐路径判断"}
        marked.append(r["no"])
    # check: same rows; only “路径保护” of the marked rows differs
    diffs = []
    for a, b in zip(rows, orows):
        for k in set(a) | set(b):
            if a.get(k) != b.get(k) and not (k == "路径保护" and a["no"] in marked):
                diffs.append((a["no"], k))
    res = {"rows": len(orows), "same_rows": len(rows) == len(orows) and all(a["no"] == b["no"] for a, b in zip(rows, orows)),
           "marked": marked, "other_diffs": diffs, "pass": not diffs and len(rows) == len(orows)}
    json.dump(out, open(HERE / "out" / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(res, open(HERE / "out" / "mark_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))
    from collections import Counter
    print(dict(Counter(r["路径保护"]["状态"] for r in orows)))


if __name__ == "__main__":
    main()
