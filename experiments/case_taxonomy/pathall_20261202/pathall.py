"""pathall_20261202 (plan16 round 4, criteria b1b95b04...): run pathchk_20261129's per-path guard judgement (rules unchanged, depth 3)
on all P1 and XV rows of the official table and write the outcome back into `path`. pathchk is imported read-only; its fixture output
is redirected here. No model, no build. WSL.

    python3 pathall.py fx | g0 | run
"""
import copy
import gzip
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "pathchk_20261129"))
import pathchk as PC  # noqa: E402

PC.HERE = HERE                                    # fixtures write g0.json here, not into pathchk_20261129
OLD = CT / "perbuild_20261201" / "out"
OUT = HERE / "out"
REGRESS = {140: "B-2026-11-16-1", 152: "B-2026-11-15-2", 164: "B-2026-11-16-2", 23: "B-2026-11-16-3", 59: "S1 B-2026-11-15-1",
           94: "S3 B-2026-11-16-1"}
OUTCOME = {"无保护": "未找到保护", "守卫不充分": "未知", "说不清": "未知"}
_row_task = PC.row_task


def row_task(r):
    """criteria 一.1: P1 and XV-D tasks added; XV-L and ORD as before"""
    if r["engine"] == "P1":
        iface, val = r["sig"].split("|")[:2]
        return [(iface, "present", val)]
    if r["engine"] == "XV" and r.get("rule_id") == "XV-D":
        _, iface, val = r["sig"].split("|")[:3]
        return [(iface, "swap" if re.match(r"(pte|pmd|pud)_swp_", iface) else "present", val)]
    return _row_task(r)


PC.row_task = row_task


def outcome_of(verdict):
    return "已证明满足" if verdict.startswith("充分保护") else OUTCOME.get(verdict, "未知")


def git(*a):
    return subprocess.run(["git", "-C", "/root/repos/linux", *a], capture_output=True, text=True).stdout.strip()


def g0():
    rows = []
    t = {"P1": {"engine": "P1", "sig": "pmd_dirty|*pmd"}, "XVp": {"engine": "XV", "rule_id": "XV-D", "sig": "dom|pte_mkuffd|pte"},
         "XVs": {"engine": "XV", "rule_id": "XV-D", "sig": "dom|pte_swp_exclusive|pte"},
         "XVL": {"engine": "XV", "rule_id": "XV-L", "sig": "lift|pmdp_test_and_clear_young@2|pmd_mkold|*pmd"}}
    rows.append(("取任务：P1、XV-D present/swap、XV-L", row_task(t["P1"]) == [("pmd_dirty", "present", "*pmd")]
                 and row_task(t["XVp"]) == [("pte_mkuffd", "present", "pte")] and row_task(t["XVs"]) == [("pte_swp_exclusive", "swap", "pte")]
                 and row_task(t["XVL"]) == [("pmdp_test_and_clear_young", "present", "*pmd")]))
    m = {v: outcome_of(v) for v in ("充分保护（本函数）", "充分保护（调用方 2 层）", "无保护", "守卫不充分", "说不清")}
    rows.append(("结论映射；守卫不充分不映射成可能不满足", m == {"充分保护（本函数）": "已证明满足", "充分保护（调用方 2 层）": "已证明满足",
                                                   "无保护": "未找到保护", "守卫不充分": "未知", "说不清": "未知"}))
    fx = json.load(open(HERE / "g0.json", encoding="utf-8")) if (HERE / "g0.json").exists() else {}
    rows.append(("pathchk 自带夹具仍全过（先跑 fx）", fx.get("pass") is True and fx.get("n") == 21))
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    save("G0", {"pass": ok, "rows": [{"name": n, "ok": bool(v)} for n, v in rows], "pathchk_fixtures": f"{fx.get('ok')}/{fx.get('n')}"})
    print("G0", ok)
    if not ok:
        sys.exit(1)


def inventory():
    c = Counter()
    for b in ("riscv", "x86_64", "arm64", "arm", "powerpc"):
        for r in json.load(gzip.open(f"/root/work/task4/rec_{b}.json.gz", "rt")):
            for x in r.get("resources", []):
                if x.get("role") == "全局":
                    c["全局（读）" if not x.get("write") else "全局（写）"] += 1
                elif x.get("role") == "出参" or str(x.get("role", "")).startswith("出参"):
                    c["出参"] += 1
    return dict(c)


def run():
    h0, d0 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    old = json.load(open(OLD / "table.json", encoding="utf-8"))
    rows = old["rows"]
    todo = [r for r in rows if r["engine"] in ("P1", "XV")]
    res = {r["no"]: PC.run_row(r) for r in todo}
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "verdicts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    new, changes = [], []
    for r in rows:
        if r["no"] in res:
            n = copy.deepcopy(r)
            v = res[r["no"]]
            n["path"] = dict(r["path"], outcome=outcome_of(v["verdict"]),
                             check={"verdict": v["verdict"], "per": [{k: p.get(k) for k in ("token", "need", "value", "verdict", "stop", "why")}
                                                                     | {"trail": [(t["func"], t["file"], t["depth"]) for t in p.get("trail", [])][:8]}
                                                                     for p in v.get("per", [])], "rules": "pathchk_20261129（规则未改，层数 3）"})
            changes.append({"no": r["no"], "old": r["path"].get("outcome"), "new": n["path"]["outcome"], "verdict": v["verdict"]})
            new.append(n)
        else:
            new.append(r)
    tab = {k: v for k, v in old.items() if k != "rows"}
    tab["note"] = old["note"] + "；pathall_20261202 给 P1、XV 105 行做逐路径判断（pathchk 规则），path.outcome 写回"
    tab["rows"] = new
    json.dump(tab, open(OUT / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(changes, open(OUT / "changes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    (OUT / "cards").mkdir(exist_ok=True)
    byno = {r["no"]: r for r in new}
    ncards = 0
    for p in sorted((OLD / "cards").glob("*.json")):
        c = json.load(open(p, encoding="utf-8"))
        if c["no"] in res:
            c["路径结论"] = byno[c["no"]]["path"]
        json.dump(c, open(OUT / "cards" / p.name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ncards += 1
    out = {}
    oc = {r["no"]: r["path"]["outcome"] for r in new}
    out["G1a"] = {"rows": {str(n): {"bug": b, "outcome": oc.get(n)} for n, b in REGRESS.items()},
                  "pass": all(oc.get(n) != "已证明满足" for n in REGRESS)}
    prev = {x["no"]: x["verdict"] for x in json.load(open(CT / "pathchk_20261129" / "out" / "verdicts.json", encoding="utf-8")) if x["engine"] == "XV"}
    diff = [[n, prev[n], res[n]["verdict"]] for n in prev if n in res and prev[n] != res[n]["verdict"]]
    out["G1b"] = {"116_117": [oc.get(116), oc.get(117)], "xvl_rows": len(prev), "xvl_diff": diff,
                  "pass": oc.get(116) == oc.get(117) == "已证明满足" and not diff}
    newproof = [{"no": n, "engine": byno[n]["engine"], "file": byno[n]["file"], "func": byno[n]["func"], "line": byno[n]["line"],
                 "sig": byno[n]["sig"], "trail": byno[n]["path"]["check"]["per"][0]["trail"] if byno[n]["path"]["check"]["per"] else None}
                for n in res if oc[n] == "已证明满足" and n not in prev]
    out["G1c_candidates"] = {"n": len(newproof), "functions": sorted({p["func"] for p in newproof}), "rows": newproof,
                             "note": "需人工逐行核对；写进 review/proof_check.json 后由 G1c 判定"}
    vals = Counter(r["path"]["outcome"] for r in new)
    bad_export = [r["no"] for r in new if r["no"] in res and r["path"]["outcome"] == "可能不满足"]
    out["G1d"] = {"outcomes": dict(vals), "unreliable_exported": bad_export,
                  "pass": not bad_export and set(vals) <= {"已证明满足", "未找到保护", "可能不满足", "未知", "不适用"}}
    und = []
    for a, b in zip(rows, new):
        ks = {k for k in set(a) | set(b) if a.get(k) != b.get(k)}
        if ks - ({"path"} if a["no"] in res else set()):
            und.append([a["no"], sorted(ks)])
    out["G1e"] = {"undeclared": und, "changed_rows": sum(1 for c in changes if c["old"] != c["new"]), "cards": ncards, "pass": not und and ncards == 301}
    h1, d1 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    out["G1f"] = {"head": [h0, h1], "status": [d0, d1], "pass": h0 == h1 == "df2908090cda" and d0 == d1 == 0}
    dist = Counter((byno[n]["engine"] + ("-" + byno[n].get("rule_id", "") if byno[n]["engine"] == "XV" else ""), res[n]["verdict"].split("（")[0]) for n in res)
    nn = Counter((oc[n], (byno[n]["properties"][0].get("n_need") or 0) > 0) for n in res)
    out["report"] = {"verdicts": {f"{a}|{b}": v for (a, b), v in sorted(dist.items())},
                     "outcome_x_n_need_gt0": {f"{a}|n_need>0={b}": v for (a, b), v in sorted(nn.items())},
                     "priority_rows": sorted(n for n in res if oc[n] == "未找到保护" and (byno[n]["properties"][0].get("n_need") or 0) > 0),
                     "inventory": inventory()}
    for k, v in out.items():
        save(k, v)
    print(json.dumps({k: (v if k != "G1c_candidates" else {"n": v["n"], "functions": v["functions"]}) for k, v in out.items()}, ensure_ascii=False)[:3500])


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    step = sys.argv[1]
    if step == "fx":
        sys.path.insert(0, str(CT / "pathchk_20261129"))
        import fixtures as FX
        FX.main(PC)
    else:
        {"g0": g0, "run": run}[step]()
