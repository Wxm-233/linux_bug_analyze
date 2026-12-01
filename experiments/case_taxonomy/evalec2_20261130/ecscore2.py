"""evalec2 criteria 一: EC scoring with definition hits (S1), evidence call-site hits (S2) and mechanical relevance (S3).

Runs in WSL (needs git on /root/repos/linux) except `fixtures`, which is pure.
    python3 ecscore2.py fixtures                 -> fixtures check (prints, exit 1 on failure)
    python3 ecscore2.py g0                       -> g0.json (fixtures + evalec 4eb5 + anyverec 4dd7)
    python3 ecscore2.py score <outdir>           -> <outdir>/ecscore2.json, positives from <outdir>/score.json
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
KSRC = "/root/repos/linux"
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def git(*a):
    return subprocess.run(["git", "-C", KSRC, *a], capture_output=True, text=True, errors="replace").stdout


def changed_idents(diff_text, files=None):
    """Identifiers on +/- lines of a unified diff, comments removed, file headers and context lines excluded.
    files: restrict to these paths (b/ side or a/ side); None = all files."""
    out = set()
    cur = None
    in_c = False
    for raw in diff_text.split("\n"):
        if raw.startswith("diff --git "):
            m = re.match(r"diff --git a/(\S+) b/(\S+)", raw)
            cur = m.group(2) if m else None
            in_c = False
            continue
        if raw.startswith("+++ ") or raw.startswith("--- ") or raw.startswith("@@"):
            if raw.startswith("@@"):
                in_c = False
            continue
        if not raw or raw[0] not in "+- ":
            continue
        kind, body = raw[0], raw[1:]
        code, in_c2 = _strip_comments(body, in_c)
        # context lines update the comment state too; a removed line shares state with the old side only,
        # approximated by the same running state (enough for the fixtures and real fixes)
        in_c = in_c2
        if kind == " ":
            continue
        if files is not None and cur not in files:
            continue
        out |= set(IDENT.findall(code))
    return out


def _strip_comments(line, in_c):
    res = []
    i = 0
    n = len(line)
    while i < n:
        if in_c:
            j = line.find("*/", i)
            if j < 0:
                return "".join(res), True
            i = j + 2
            in_c = False
            continue
        if line.startswith("//", i):
            break
        if line.startswith("/*", i):
            in_c = True
            i += 2
            continue
        if line[i] == '"':           # skip string literals
            j = i + 1
            while j < n and line[j] != '"':
                j += 2 if line[j] == "\\" else 1
            res.append(" ")
            i = j + 1
            continue
        res.append(line[i])
        i += 1
    return "".join(res), in_c


def site_of(ev):
    f = ev.get("F", "") or ""
    path, _, fn = f.partition(" ")
    return path.split(":")[0], fn.strip()


def sig_parts(sig):
    p = (sig or "").split("|")
    return (p[2] if len(p) > 2 else ""), (p[4] if len(p) > 4 else "")


def score_positive(rows, fix_funcs, idents):
    """rows: official rows; fix_funcs: [[file, func], ...]; idents: changed identifiers of the fix (set)."""
    F = {tuple(x) for x in fix_funcs}
    names = {fn for _, fn in F}
    s1, s2 = [], []
    for r in rows:
        if r.get("engine") != "EC":
            continue
        iface, obs = sig_parts(r.get("sig"))
        base = {"no": r.get("no"), "file": r.get("file"), "func": r.get("func"), "arch": r.get("arch"), "sig": r.get("sig")}
        if r.get("func") in names:
            s1.append({**base, "strict": (r.get("file"), r.get("func")) in F})
        sites = []
        for ev in r.get("evidence", []) or []:
            path, fn = site_of(ev)
            if fn in names:
                sites.append({"site": ev.get("F"), "build": ev.get("build"), "strict": (path, fn) in F})
        if sites:
            rel = sorted({x for x in (iface, obs) if x and x in idents})
            s2.append({**base, "sites": sites, "strict": any(x["strict"] for x in sites), "S3": bool(rel), "S3_by": rel})
    eff_strict = [x["no"] for x in s1 if x["strict"]] + [x["no"] for x in s2 if x["strict"] and x["S3"]]
    eff_loose = [x["no"] for x in s1] + [x["no"] for x in s2 if x["S3"]]
    return {"S1": s1, "S2": s2,
            "n_S1": len(s1), "n_S1_strict": sum(x["strict"] for x in s1),
            "n_S2": len(s2), "n_S2_strict": sum(x["strict"] for x in s2),
            "n_S3": sum(x["S3"] for x in s2), "n_S3_strict": sum(x["S3"] and x["strict"] for x in s2),
            "effective_strict": sorted(set(eff_strict), key=str), "effective_loose": sorted(set(eff_loose), key=str),
            "hit_strict": bool(eff_strict), "hit_loose": bool(eff_loose)}


def fix_idents(fixes, fix_funcs):
    files = {f for f, _ in fix_funcs}
    ids = set()
    for c in fixes:
        ids |= changed_idents(git("show", "--format=", c), files)
    return ids


def score_table(table_json, positives):
    rows = json.loads(Path(table_json).read_text(encoding="utf-8"))["rows"]
    res = []
    for p in positives:
        ids = fix_idents(p["fixes"], p["fix_funcs"])
        r = score_positive(rows, p["fix_funcs"], ids)
        res.append({"commit": p.get("commit"), "fixes": p["fixes"], "fix_funcs": p["fix_funcs"], "n_changed_idents": len(ids), **r})
    return {"table": str(table_json), "ec_rows": sum(1 for r in rows if r.get("engine") == "EC"), "positives": res}


# ---------------- fixtures (criteria 二.1) ----------------
def _diff(file, lines):
    return f"diff --git a/{file} b/{file}\n--- a/{file}\n+++ b/{file}\n@@ -1,3 +1,3 @@\n" + "\n".join(lines) + "\n"


def _row(no, iface, obs, site, file="arch/x/include/asm/pgtable.h"):
    return {"engine": "EC", "no": no, "file": file, "func": iface, "arch": "x",
            "sig": f"EC|PT|{iface}|保持→改变|{obs}|组合 1|构建 x", "evidence": [{"F": site, "build": "x"}]}


def fixtures():
    FF = [["mm/a.c", "caller"]]
    cases = []
    # 1 changed line calls the interface -> relevant
    d = _diff("mm/a.c", ["-\tif (pmd_leaf(p))", "+\tif (pmd_leaf(p) && x)"])
    cases.append(("改动行有接口名→相关", score_positive([_row(1, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3_strict"] == 1))
    # 2 only on context line -> not relevant
    d = _diff("mm/a.c", [" \tif (pmd_leaf(p))", "-\tfoo();", "+\tbar();"])
    cases.append(("只在上下文行→不相关", score_positive([_row(2, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3"] == 0))
    # 3 only in a comment (single-line and multi-line) -> not relevant
    d = _diff("mm/a.c", ["+\t/* pmd_leaf() may be racy */", "+\tfoo(); // pmd_leaf", "+\t/*", "+\t * pmd_leaf too", "+\t */"])
    cases.append(("只在注释里→不相关", score_positive([_row(3, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3"] == 0))
    # 4 only in +++/--- header -> not relevant
    d = "diff --git a/mm/pmd_leaf b/mm/pmd_leaf\n--- a/mm/pmd_leaf\n+++ b/mm/pmd_leaf\n@@ -1 +1 @@\n-x\n+y\n"
    cases.append(("只在文件头→不相关", "pmd_leaf" not in changed_idents(d, None)))
    # 5 longer identifier -> not relevant
    d = _diff("mm/a.c", ["+\tsz = pmd_leaf_size(p);"])
    cases.append(("更长标识符的一部分→不相关", score_positive([_row(5, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3"] == 0))
    # 6 site in a different file -> loose only
    d = _diff("mm/a.c", ["+\tif (pmd_leaf(p))"])
    r = score_positive([_row(6, "pmd_leaf", "pmd_leaf", "mm/b.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))
    cases.append(("调用点文件不同→只算宽", r["n_S2"] == 1 and r["n_S2_strict"] == 0 and r["hit_loose"] and not r["hit_strict"]))
    # 7 observed function (sig field 5) counts too
    d = _diff("mm/a.c", ["+\tif (pmd_savedwrite(p))"])
    cases.append(("观察函数也算", score_positive([_row(7, "pfn_pmd", "pmd_savedwrite", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3_strict"] == 1))
    # 8 change in another file of the commit is ignored
    d = _diff("mm/other.c", ["+\tif (pmd_leaf(p))"]) + _diff("mm/a.c", ["+\tfoo();"])
    cases.append(("别的文件的改动不算", score_positive([_row(8, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")], FF, changed_idents(d, {"mm/a.c"}))["n_S3"] == 0))
    # 9 S1 definition hit strict
    rows = [{"engine": "EC", "no": 9, "file": "arch/x86/include/asm/pgtable.h", "func": "pud_leaf", "sig": "EC|PT|pud_leaf|t|pud_leaf", "evidence": []}]
    r = score_positive(rows, [["arch/x86/include/asm/pgtable.h", "pud_leaf"]], set())
    cases.append(("定义命中（严）", r["n_S1_strict"] == 1 and r["hit_strict"]))
    # 10 non-EC rows ignored; string literal ignored
    d = _diff("mm/a.c", ['+\tpr_info("pmd_leaf");'])
    rr = [_row(10, "pmd_leaf", "pmd_leaf", "mm/a.c:10 caller")]
    rr.append({**rr[0], "engine": "P1", "no": 11})
    r = score_positive(rr, FF, changed_idents(d, {"mm/a.c"}))
    cases.append(("非 EC 行不算、字符串里不算", r["n_S2"] == 1 and r["n_S3"] == 0))
    ok = all(c[1] for c in cases)
    return {"cases": [{"name": n, "ok": o} for n, o in cases], "n": len(cases), "pass": ok}


def g0():
    fx = fixtures()
    res = {"fixtures": fx}
    # evalec 4eb5: positives from its score.json
    d = CT / "evalec_20261130" / "out" / "4eb5bbde3ccb"
    pos = json.loads((d / "score.json").read_text(encoding="utf-8"))["positives"]
    a = score_table(d / "official/out/table.json", pos)
    p = a["positives"][0]
    res["evalec_4eb5"] = {"result": a,
                          "expect": "S1 严 0；S2 严 2（212、227）；S3 0；有效 0",
                          "pass": p["n_S1_strict"] == 0 and p["n_S2_strict"] == 2
                          and sorted(x["no"] for x in p["S2"] if x["strict"]) == [212, 227]
                          and p["n_S3"] == 0 and not p["hit_strict"]}
    # anyverec 4dd7: fix record from its ecscore.json
    d = CT / "anyverec_20261130" / "out" / "4dd7724f02ab"
    fx_rec = json.loads((d / "ecscore.json").read_text(encoding="utf-8"))["fix"]
    pos = [{"commit": None, "fixes": [fx_rec[0]], "fix_funcs": [[fx_rec[1], fx_rec[2]]]}]
    b = score_table(d / "official/out/table.json", pos)
    q = b["positives"][0]
    res["anyverec_4dd7"] = {"result": b, "expect": "S1 严命中第 280 行",
                            "pass": 280 in [x["no"] for x in q["S1"] if x["strict"]] and q["hit_strict"]}
    res["pass"] = fx["pass"] and res["evalec_4eb5"]["pass"] and res["anyverec_4dd7"]["pass"]
    (HERE / "g0.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"fixtures": [fx["n"], fx["pass"]], "4eb5": res["evalec_4eb5"]["pass"], "4dd7": res["anyverec_4dd7"]["pass"],
                      "4eb5_counts": {k: p[k] for k in ("n_S1", "n_S1_strict", "n_S2", "n_S2_strict", "n_S3", "n_S3_strict")},
                      "4dd7_counts": {k: q[k] for k in ("n_S1", "n_S1_strict", "n_S2", "n_S2_strict", "n_S3", "n_S3_strict")},
                      "pass": res["pass"]}, ensure_ascii=False))
    return res["pass"]


def score_dir(outdir):
    d = Path(outdir)
    pos = json.loads((d / "score.json").read_text(encoding="utf-8"))["positives"]
    r = score_table(d / "official/out/table.json", pos)
    (d / "ecscore2.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({p["commit"]: {k: p[k] for k in ("n_S1_strict", "n_S2_strict", "n_S3_strict", "hit_strict", "hit_loose")}
                      for p in r["positives"]}, ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "fixtures":
        f = fixtures()
        print(json.dumps(f, ensure_ascii=False))
        sys.exit(0 if f["pass"] else 1)
    if cmd == "g0":
        sys.exit(0 if g0() else 1)
    if cmd == "score":
        score_dir(sys.argv[2])
