"""evalec2 criteria 三: pick up to 2 parent versions from labels and the df EC interface list only. WSL.
    python3 select2.py -> select2.json"""
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(HERE))
import ecscore2 as E  # noqa: E402

KSRC = "/root/repos/linux"
EC_DF = Path("/root/work/ec_cache/r10/df/df2908090cda")
EXCLUDE = {"4eb5bbde3ccb"}                 # evaluated validly in evalec
CUTOFF = "2022-09-11"                      # date of 4eb5bbde3ccb, oldest parent built end to end with current kbuild
HDR = re.compile(r"^(arch/[^/]+/include/|include/asm-generic/|include/linux/pgtable\.h$)")


def git(*a):
    return subprocess.run(["git", "-C", KSRC, *a], capture_output=True, text=True, errors="replace").stdout.strip()


def changed_calls(diff_text, files, names):
    """names called (`name(`) on changed lines, comments/strings/context excluded (same rules as S3)."""
    out = set()
    cur, in_c = None, False
    for raw in diff_text.split("\n"):
        if raw.startswith("diff --git "):
            m = re.match(r"diff --git a/(\S+) b/(\S+)", raw)
            cur, in_c = (m.group(2) if m else None), False
            continue
        if raw.startswith(("+++ ", "--- ", "@@")):
            in_c = False if raw.startswith("@@") else in_c
            continue
        if not raw or raw[0] not in "+- ":
            continue
        code, in_c = E._strip_comments(raw[1:], in_c)
        if raw[0] == " " or cur not in files:
            continue
        out |= {n for n in re.findall(r"\b([A-Za-z_]\w*)\s*\(", code) if n in names}
    return out


def main():
    U = set(json.load(open(EC_DF / "names.json"))["names"])
    law_ids = set()
    for k in json.load(open(EC_DF / "laws.json")):
        law_ids |= set(E.IDENT.findall(k))
    U_law = U & law_ids
    s = json.load(open(CT / "heldout2_20261119" / "set_analysis.json", encoding="utf-8"))   # analysis set only
    rows = []
    for it in s["positives"]:
        c = it["commit"][:12]
        ff = it.get("fix_funcs", [])
        files = {f for f, _ in ff}
        a_funcs = sorted({fn for f, fn in ff if HDR.match(f) and fn in U})
        b_calls = set()
        for fx in it["fixes"]:
            b_calls |= changed_calls(git("show", "--format=", fx), files, U_law)
        cls = "A" if a_funcs else ("B" if b_calls else "-")
        for par in sorted({git("rev-parse", "--short=12", f + "^") for f in it["fixes"]}):
            date = git("log", "-1", "--format=%cs", par)
            st = "排除（已评）" if par in EXCLUDE else ("需修 kbuild" if date < CUTOFF else "可跑")
            rows.append({"commit": c, "fixes": it["fixes"], "parent": par, "date": date, "class": cls,
                         "A_funcs": a_funcs, "B_calls": sorted(b_calls),
                         "n_match": len(a_funcs) if cls == "A" else len(b_calls), "status": st,
                         "parent_time": int(git("log", "-1", "--format=%ct", par) or 0)})
    per = defaultdict(list)
    for r in rows:
        if r["class"] != "-" and r["status"] == "可跑":
            per[r["parent"]].append(r)

    def key(p):
        rs = per[p]
        best = min(0 if r["class"] == "A" else 1 for r in rs)
        return (best, -len(rs), -max(r["n_match"] for r in rs), -rs[0]["parent_time"])
    order = sorted(per, key=key)
    res = {"U": len(U), "U_law": len(U_law), "cutoff": CUTOFF, "exclude": sorted(EXCLUDE), "rows": rows,
           "ranking": [{"parent": p, "class": min(r["class"] for r in per[p]), "positives": [r["commit"] for r in per[p]],
                        "match": sorted({x for r in per[p] for x in r["A_funcs"] + r["B_calls"]})} for p in order],
           "blocked": [r for r in rows if r["class"] != "-" and r["status"] != "可跑"],
           "picked": order[:2]}
    json.dump(res, open(HERE / "select2.json", "w"), indent=1, ensure_ascii=False)
    print("U", len(U), "U_law", len(U_law))
    for r in rows:
        print(" ", r["class"], r["commit"], r["parent"], r["date"], r["status"], r["A_funcs"], r["B_calls"][:8])
    for x in res["ranking"]:
        print("RANK", x)
    print("PICKED", res["picked"])


if __name__ == "__main__":
    main()
