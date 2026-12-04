"""pareval_20261202 (plan16 round 6, criteria 26e1cf62...): do the new fields of the any-version entry (anyverec3) put the fix
locations of two parent versions into the priority list? Reads anyverec3_20261202/out/<rev>/{table,summary}.json and
evalec2_20261130/out/<rev>/score.json read-only; /root/repos/linux read-only (git show). No model calls. WSL.

    python3 pareval.py g0 | score
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
NEW = CT / "anyverec3_20261202" / "out"
OLD = CT / "evalec2_20261130" / "out"
REVS = {"6617da8fb565": "eed9a328aa1a", "5c7388bcd59d": "2e3468778dbe"}
FIX_IFACES = ("pte_wrprotect", "pmd_wrprotect", "pte_mkdirty", "pmd_mkdirty")
KEY = ("engine", "file", "line", "func", "sig")


def key(r):
    return tuple(r.get(k) for k in KEY)


def n_need(r):
    return (r.get("properties") or [{}])[0].get("n_need") or 0


def priority(rows):
    return [r["no"] for r in rows if r["path"]["outcome"] == "未找到保护" and n_need(r) > 0]


def detail(r, pri):
    pb = r.get("per_build") or []
    p0 = (r.get("properties") or [{}])[0]
    return {"no": r["no"], "engine": r["engine"], "loc": f"{r['file']}:{r['line']} {r['func']}", "sig": r["sig"], "check": r.get("check"),
            "evidence": {c: r[c]["状态"] for c in ("依赖操作", "要求的状态", "各架构的处理", "路径保护")},
            "per_build": [[x["build"], x["verdict"], x.get("bad"), (x.get("why") or "")[:60]] for x in pb],
            "n_need": p0.get("n_need"), "need_archs": p0.get("need_archs"), "predicate": p0.get("predicate"),
            "path_outcome": r["path"]["outcome"],
            "path_stop": [[x.get("token"), x.get("verdict"), x.get("stop")] for x in ((r["path"].get("check") or {}).get("per") or [])],
            "in_priority": r["no"] in pri, "priority_pos": (pri.index(r["no"]) + 1) if r["no"] in pri else None}


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def git(*a):
    return subprocess.run(["git", "-C", "/root/repos/linux", *a], capture_output=True, text=True).stdout.strip()


def score():
    res, all_hits = {}, []
    for rev, fix in REVS.items():
        t = json.load(open(NEW / rev / "table.json", encoding="utf-8"))["rows"]
        summ = json.load(open(NEW / rev / "summary.json", encoding="utf-8"))
        pri = priority(t)
        by = {key(r): r for r in t}
        sc = json.load(open(OLD / rev / "score.json", encoding="utf-8"))
        pos = [p for p in sc["positives"] if p["commit"] == fix][0]
        strict = {(f, fn) for f, fn in pos["fix_funcs"]}
        hits = []
        for h in pos["by_table"]["official"]["rows"]:
            r = by.get(key(h))
            e = {"old_no": h["no"], "strict": (h["file"], h["func"]) in strict, "found": r is not None}
            if r:
                e.update(detail(r, pri))
                e["demoted"] = r["path"]["outcome"] == "已证明满足"
            hits.append(e)
            all_hits.append(e)
        fixrows = [detail(r, pri) for r in t if any(i in r["sig"].split("|") for i in FIX_IFACES)]
        pb = [x for r in t for x in (r.get("per_build") or [])]
        res[rev] = {"fix": fix, "rows": len(t), "priority_n": len(pri), "priority_same_as_summary": pri == summ["priority_rows"],
                    "per_build_shizheng": {b: sum(1 for x in pb if x["build"] == b and x["verdict"] == "实证")
                                           for b in ("riscv", "x86_64", "arm64", "arm", "powerpc")},
                    "hits": hits, "fix_iface_rows": fixrows}
    res["E1"] = {"hits": len(all_hits), "not_found": [h["old_no"] for h in all_hits if not h["found"]],
                 "demoted": [h["old_no"] for h in all_hits if h.get("demoted")],
                 "pass": len(all_hits) == 8 and all(h["found"] for h in all_hits) and not any(h.get("demoted") for h in all_hits)}
    sh = [h for h in all_hits if h["strict"]]
    res["E2"] = {"strict_hits": len(sh), "in_priority": [h.get("no") for h in sh if h.get("in_priority")],
                 "why_not": {h.get("no"): (h.get("path_outcome"), h.get("n_need")) for h in sh if h.get("found") and not h.get("in_priority")},
                 "pass": len(sh) == 7 and any(h.get("in_priority") for h in sh)}
    df_ = subprocess.run(["df", "-h", "/"], capture_output=True, text=True).stdout.splitlines()[-1].split()
    res["E3"] = {"head": git("rev-parse", "HEAD")[:12], "status_lines": len(git("status", "--porcelain").splitlines()), "free": df_[3]}
    res["E3"]["pass"] = res["E3"]["head"] == "df2908090cda" and res["E3"]["status_lines"] == 0
    res["pass"] = all(res[k]["pass"] for k in ("E1", "E2", "E3"))
    for k, v in res.items():
        save(k, v)
    print(json.dumps({k: res[k] for k in ("E1", "E2", "E3", "pass")}, ensure_ascii=False))
    for rev in REVS:
        print(rev, "rows", res[rev]["rows"], "priority", res[rev]["priority_n"], "same", res[rev]["priority_same_as_summary"], res[rev]["per_build_shizheng"])
        for h in res[rev]["hits"]:
            print("  hit", h.get("no"), h.get("loc"), h.get("sig"), h.get("path_outcome"), "n_need", h.get("n_need"), "pri", h.get("priority_pos"))


def g0():
    rows = []
    a = {"engine": "XV", "file": "mm/a.c", "line": 10, "func": "f", "sig": "dom|pte_x|*p"}
    b = dict(a, line=11)
    rows.append(("按键匹配：行号不同找不到", key(a) != key(b) and {key(a): 1}.get(key(dict(a))) == 1))
    mk = lambda no, oc, nn: {"no": no, "path": {"outcome": oc}, "properties": [{"n_need": nn}]}  # noqa: E731
    t = [mk(1, "未找到保护", 2), mk(2, "未找到保护", 0), mk(3, "已证明满足", 3), mk(4, "未知", 1), mk(5, "未找到保护", None)]
    rows.append(("优先清单：未找到保护且 n_need>0 才在", priority(t) == [1]))
    full = dict(a, no=7, path={"outcome": "已证明满足"}, properties=[{"n_need": 1}], per_build=[],
                **{c: {"状态": "有"} for c in ("依赖操作", "要求的状态", "各架构的处理", "路径保护")})
    d = detail(full, [])
    rows.append(("压低判定：命中行已证明满足记压低；不在清单", d["path_outcome"] == "已证明满足" and not d["in_priority"]))
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    save("E0", {"pass": ok, "rows": [{"name": n, "ok": v} for n, v in rows]})
    print("E0", ok)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    {"g0": g0, "score": score}[sys.argv[1]]()
