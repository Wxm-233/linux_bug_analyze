"""evalec criteria 二: pick 2 parent versions among the 18 positives anyver3 did not run, from labels only. WSL.
    python3 select.py -> select.json"""
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "hugeread_20261130"))
import hugeread as H  # noqa: E402

KSRC = "/root/repos/linux"
RUN_BY_ANYVER3 = {"6617da8fb565", "5c7388bcd59d", "c67ddf59ac44"}
LAWS = Path("/root/work/ec_cache/r10/df/df2908090cda/laws.json")


def git(*a):
    return subprocess.run(["git", "-C", KSRC, *a], capture_output=True, text=True, errors="replace").stdout.strip()


def main():
    s = json.load(open(CT / "heldout2_20261119" / "set_analysis.json", encoding="utf-8"))   # analysis set only
    names = set()
    for k in json.load(open(LAWS)):
        names |= {t for t in re.split(r"[|>]", k) if re.fullmatch(r"[a-z_][a-z0-9_]*", t) and "_" in t or re.fullmatch(r"[a-z]+\d*[a-z_]*", t or "")}
    names = {n for n in names if len(n) > 3}
    per_parent = defaultdict(list)
    rows = []
    for it in s["positives"]:
        c = it["commit"][:12]
        parents = sorted({git("rev-parse", "--short=12", f + "^") for f in it["fixes"]})
        for par in parents:
            if par in RUN_BY_ANYVER3:
                continue
            called, missing = set(), []
            for f, fn in it.get("fix_funcs", []):
                txt = git("show", f"{par}:{f}")
                if not txt:
                    missing.append([f, fn, "文件不在父版本"])
                    continue
                t = H.strip_c(txt)
                L = t.split("\n")
                hit = [x for x in H.functions(t) if x["name"] == fn]
                if not hit:
                    missing.append([f, fn, "函数没找到"])
                    continue
                body = "\n".join(L[hit[0]["open"]:hit[0]["end"] + 1])
                called |= {n for n in names if re.search(rf"\b{re.escape(n)}\s*\(", body)}
            r = {"commit": c, "parent": par, "ec_ifaces_called": sorted(called), "n": len(called), "applicable": bool(called),
                 "missing": missing, "parent_time": int(git("log", "-1", "--format=%ct", par))}
            rows.append(r)
            if called:
                per_parent[par].append(r)
    order = sorted(per_parent, key=lambda p: (-len(per_parent[p]), -max(r["n"] for r in per_parent[p]), -per_parent[p][0]["parent_time"]))
    res = {"ec_iface_names": len(names), "rows": rows,
           "ranking": [{"parent": p, "positives": [r["commit"] for r in per_parent[p]], "max_ifaces": max(r["n"] for r in per_parent[p]),
                        "ifaces": sorted({i for r in per_parent[p] for i in r["ec_ifaces_called"]})} for p in order],
           "picked": order[:2]}
    json.dump(res, open(HERE / "select.json", "w"), indent=1, ensure_ascii=False)
    print("names", len(names), "applicable", sum(r["applicable"] for r in rows), "/", len(rows))
    for r in rows:
        print(" ", r["commit"], r["parent"], r["n"], r["ec_ifaces_called"][:8], r["missing"])
    for x in res["ranking"]:
        print("RANK", x["parent"], x["positives"], x["max_ifaces"], x["ifaces"][:10])
    print("PICKED", res["picked"])


if __name__ == "__main__":
    main()
