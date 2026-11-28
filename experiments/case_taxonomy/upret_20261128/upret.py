"""upret criteria 二/三: missing check, upward, case one -- some architectures' implementations of an interface explicitly return a
failure state (negative errno / ERR_PTR / NULL) and others do not; the common caller uses the return value without telling the
states apart. downchk.py helpers are imported read-only. WSL (selftest anywhere).

    python3 upret.py selftest   G0
    python3 upret.py run        G1, G4 -> out/
    python3 upret.py check      G2
    python3 upret.py packet     G3 material
    python3 upret.py score      G3 agreement
"""
import gzip
import hashlib
import json
import pickle
import random
import re
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "downchk_20261128"))
import downchk as D  # noqa: E402

D.HERE = HERE
REC = Path("/root/work/task4")
BUILDS = D.BUILDS
ERR = re.compile(r"^(-\s*E[A-Z0-9_]+|ERR_PTR\s*\(.*\)|ERR_CAST\s*\(.*\))$")
CHECKFN = {"IS_ERR", "IS_ERR_OR_NULL", "PTR_ERR", "PTR_ERR_OR_ZERO", "WARN_ON", "WARN_ON_ONCE", "BUG_ON", "likely", "unlikely"}
OK_USES = ("条件", "条件（比较）", "条件（switch）", "比较后丢弃", "作为返回值")
UNKNOWN_USES = ("写入内存", "写入内存/累加", "其他")


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ criteria 二.3
def fail_kind(expr, is_ptr):
    e = re.sub(r"\s+", " ", expr).strip()
    if ERR.match(e):
        return "ERR"
    if is_ptr and e == "NULL":
        return "NULL"
    return None


def returns_of(fn):
    """[(line, expr)] for every `return E;` in the body (stripped text)"""
    out, b = [], fn["body"]
    for m in re.finditer(r"\breturn\b", b):
        end = b.find(";", m.end())
        if end < 0:
            continue
        out.append((D.line_of(fn["text"], fn["body_off"] + m.start()), b[m.end():end]))
    return out


def impl_fail(fn, is_ptr, active):
    kinds = defaultdict(list)
    for ln, e in returns_of(fn):
        if not active(ln):
            continue
        k = fail_kind(e, is_ptr)
        if k:
            kinds[k].append((ln, re.sub(r"\s+", " ", e).strip()))
    return dict(kinds)


# ------------------------------------------------------------------ criteria 二.4
def differing(impls):
    """impls: {impl_key: {kind: [...]}} -> set of kinds that some impl returns and some other impl does not"""
    if len(impls) < 2:
        return set()
    kinds = set(k for v in impls.values() for k in v)
    return {k for k in kinds if any(k in v for v in impls.values()) and any(k not in v for v in impls.values())}


# ------------------------------------------------------------------ criteria 二.5
EXPANDED = {"__builtin_expect"}                       # likely / unlikely / BUG_ON after macro expansion
WARN_VAR = "__ret_warn_on"                            # WARN_ON / WARN_ON_ONCE after macro expansion


def first_use_is_check(u):
    if any(x in u for x in ("条件", "比较", "作为返回值")):
        return True
    if u.startswith("赋给变量") and WARN_VAR in u:
        return True
    m = re.search(r"作为实参传给 ([A-Za-z_]\w*)\(\)", u)
    return bool(m and (m.group(1) in CHECKFN or m.group(1) in EXPANDED))


def caller_verdict(ret):
    use = ret.get("use") or ""
    if use in OK_USES or use.startswith("条件"):
        return "满足", f"返回值用作{use}"
    if use == "丢弃":
        return "丢弃", "返回值被丢弃"
    m = re.match(r"作为实参传给 ([A-Za-z_]\w*)\(\)", use)
    if m:
        return ("满足", f"传给检查函数 {m.group(1)}()") if m.group(1) in CHECKFN else ("未知", f"传给 {m.group(1)}()，它自己可能检查")
    if use.startswith("赋给变量"):
        lu = [x for x in (ret.get("later_uses") or []) if x.split("：", 1)[-1] != "丢弃"]   # `v = other()` overwrites are not uses
        if not lu:
            return "未知", "赋给变量后没有记到使用"
        first = lu[0]
        if first_use_is_check(first.split("：", 1)[-1]):
            return "满足", f"第一次使用是检查：{first}"
        return "候选", f"第一次使用不是检查：{first}"
    if use in UNKNOWN_USES:
        return "未知", f"返回值{use}"
    return "未知", f"用法 {use}"


# ------------------------------------------------------------------ G0
def selftest():
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})
    ok("ERR：-EINVAL", fail_kind(" -EINVAL", False) == "ERR", fail_kind(" -EINVAL", False))
    ok("ERR：ERR_PTR(-ENOMEM)", fail_kind("ERR_PTR(-ENOMEM)", True) == "ERR", None)
    ok("NULL：指针函数", fail_kind(" NULL", True) == "NULL" and fail_kind(" NULL", False) is None, None)
    ok("false、0、-1、ret 都不算失败", all(fail_kind(x, True) is None for x in ("false", "0", "-1", "ret")), None)
    ok("状态不同：一个有 -EOPNOTSUPP，一个没有", differing({"a": {"ERR": [(1, "-EOPNOTSUPP")]}, "b": {}}) == {"ERR"}, None)
    ok("都只返回 true/false：不比较", differing({"a": {}, "b": {}}) == set(), None)
    ok("调用方 if (ret)：满足", caller_verdict({"use": "条件"})[0] == "满足", None)
    ok("调用方 return g()：满足", caller_verdict({"use": "作为返回值"})[0] == "满足", None)
    ok("调用方 IS_ERR(p)：满足", caller_verdict({"use": "赋给变量 p", "later_uses": ["第 5 行：作为实参传给 IS_ERR()"]})[0] == "满足", None)
    ok("调用方先解引用：候选", caller_verdict({"use": "赋给变量 p", "later_uses": ["第 5 行：解引用"]})[0] == "候选", None)
    ok("调用方传给别的函数：未知", caller_verdict({"use": "作为实参传给 foo()"})[0] == "未知", None)
    ok("WARN_ON 展开（__ret_warn_on）：满足", caller_verdict({"use": "赋给变量 ret", "later_uses": ["第 5 行：赋给变量 __ret_warn_on"]})[0] == "满足", None)
    ok("likely/BUG_ON 展开（__builtin_expect）：满足", caller_verdict({"use": "赋给变量 e", "later_uses": ["第 5 行：作为实参传给 __builtin_expect()"]})[0] == "满足", None)
    ok("另一分支里的重新赋值不算使用", caller_verdict({"use": "赋给变量 e", "later_uses": ["第 5 行：丢弃", "第 9 行：条件"]})[0] == "满足", None)
    fn = D.func_in_text("int g(int a)\n{\n\tif (a)\n\t\treturn -EOPNOTSUPP;\n\treturn 0;\n}\n", 1, "g")
    ok("从函数体取失败的 return 和行号", impl_fail(fn, False, lambda ln: True) == {"ERR": [(4, "-EOPNOTSUPP")]}, impl_fail(fn, False, lambda ln: True))
    ok("没编入的行不算", impl_fail(fn, False, lambda ln: ln != 4) == {}, None)
    for x in res:
        print("G0", "OK " if x["ok"] else "BAD", x["case"], "" if x["ok"] else x["got"])
    g0 = {"cases": len(res), "passed": sum(x["ok"] for x in res), "pass": all(x["ok"] for x in res)}
    save("G0", g0)
    print("G0", g0["passed"], "/", g0["cases"])


# ------------------------------------------------------------------ run
def run():
    head = subprocess.run(["git", "-C", str(D.SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    save("G4", {"src_is_df": head == D.REV, "frozen": True, "pass": head == D.REV})
    impls = defaultdict(dict)                 # iface -> {(build, def): {kind: [(line, expr)]}}
    sites = defaultdict(dict)                 # (F file, line, iface) -> {build: (record, impl key)}
    skip = Counter()
    fcache = {}
    for b in BUILDS:
        meta = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        LM = meta["files"]
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            if r["kind"] != "调用" or not str(r["F"].get("label", "")).startswith("公共层") or \
                    not str(r["bind"].get("label", "")).startswith("架构层"):
                continue
            ret = next((x for x in r.get("resources", []) if x.get("role") == "返回"), None)
            if ret is None:
                continue
            gd, why = D.g_def(r, b)
            if gd is None:
                skip[f"绑定：{why}"] += 1
                continue
            ik = (b, f"{gd[0]}:{gd[1]}")
            if ik not in impls[r["iface"]]:
                key = (b, gd[0], gd[1], r["iface"])
                if key not in fcache:
                    t = D.src_text(gd[0])
                    fn = D.func_in_text(t, gd[1], r["iface"]) if t else None
                    if fn is None:
                        fcache[key] = None
                    else:
                        bm = LM.get(gd[0])
                        bmd = zlib.decompress(bm) if bm is not None else None
                        act = (lambda ln, bmd=bmd: bmd is not None and ln < len(bmd) and bmd[ln] == 1)
                        fcache[key] = impl_fail(fn, "*" in str(ret.get("type", "")), act)
                if fcache[key] is None:
                    skip["实现没有函数体"] += 1
                    continue
                impls[r["iface"]][ik] = fcache[key]
            sites[(r["F"]["file"], r["line"], r["iface"])][b] = (r, ik)
    diff = {i: differing(v) for i, v in impls.items()}
    diff = {i: k for i, k in diff.items() if k}
    out = []
    for (f, ln, iface), per in sites.items():
        ks = diff.get(iface)
        if not ks:
            continue
        r0 = next(iter(per.values()))[0]
        ret = next(x for x in r0["resources"] if x.get("role") == "返回")
        v, why = caller_verdict(ret)
        returning = {kk: [{"build": b, "impl": ik[1], "returns": impls[iface][ik].get(kk)} for b, (r, ik) in per.items() if kk in impls[iface][ik]]
                     for kk in ks}
        reach = {kk: bool(x) for kk, x in returning.items()}
        out.append({"site": f"{f}:{ln}", "F": f'{r0["F"]["file"]}:{r0["F"]["start"]} {r0["F"]["name"]}', "iface": iface, "kinds": sorted(ks),
                    "use": ret.get("use"), "later_uses": (ret.get("later_uses") or [])[:3], "verdict": v, "why": why,
                    "builds_returning": returning, "reachable_here": reach, "builds": sorted(per),
                    "impls": {f"{b}|{ik[1]}": impls[iface][ik] for b, (r, ik) in per.items()}})
    # a candidate needs a failure kind that some build compiled here actually returns
    for s in out:
        if s["verdict"] == "候选" and not any(s["reachable_here"].values()):
            s["verdict"], s["why"] = "未知", "这里编入的实现都不返回这种失败"
    cands = sorted([s for s in out if s["verdict"] == "候选"],
                   key=lambda s: ("NULL" not in [k for k, v in s["reachable_here"].items() if v],
                                  min(len(v) for k, v in s["builds_returning"].items() if v), s["site"]))
    for i, c in enumerate(cands, 1):
        c["cid"] = f"U{i:02d}"
    complete = [s for s in out if s["verdict"] in ("候选", "满足")]
    g1 = {"ifaces_with_impls": len(impls), "ifaces_2plus": sum(1 for v in impls.values() if len(v) >= 2), "ifaces_differing": len(diff),
          "differing_by_kind": dict(Counter(k for v in diff.values() for k in v)), "sites": len(out),
          "verdicts": dict(Counter(s["verdict"] for s in out)), "why_unknown": dict(Counter(s["why"].split("：")[0][:20] for s in out if s["verdict"] == "未知")),
          "skip": dict(skip), "complete_ifaces": len({s["iface"] for s in complete}), "complete_sites": len({s["site"] for s in complete}),
          "candidates": len(cands)}
    g1["pass"] = g1["complete_ifaces"] >= 2 and g1["complete_sites"] >= 6
    (HERE / "out").mkdir(exist_ok=True)
    json.dump({i: {"differing": sorted(diff.get(i, [])), "impls": {f"{k[0]}|{k[1]}": v for k, v in d.items()}} for i, d in impls.items() if i in diff},
              open(HERE / "out" / "ifaces.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with gzip.open(HERE / "out" / "sites.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False)
    json.dump(cands, open(HERE / "out" / "candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sha = hashlib.sha256((HERE / "out" / "candidates.json").read_bytes()).hexdigest()
    (HERE / "candidates_sha256.txt").write_text(f"{sha}  out/candidates.json\n")
    g1["candidates_sha256"] = sha
    save("G1", g1)
    print("G1", json.dumps(g1, ensure_ascii=False))
    for c in cands[:25]:
        print("CAND", c["cid"], c["site"], c["iface"], c["kinds"], c["use"], c["later_uses"][:1],
              {k: [x["build"] for x in v] for k, v in c["builds_returning"].items()})


# ------------------------------------------------------------------ G2
def check():
    out = json.load(gzip.open(HERE / "out" / "sites.json.gz", "rt", encoding="utf-8"))
    pool = [s for s in out if s["verdict"] in ("候选", "满足")]
    rnd = random.Random(20261128)
    sample = rnd.sample(pool, min(20, len(pool)))
    lms = {}
    res = []
    for s in sample:
        okc, oks = True, []
        f, ln = s["site"].rsplit(":", 1)
        line = (D.src_text(f) or "").split("\n")[int(ln) - 1] if D.src_text(f) else ""
        call_ok = re.search(r"\b" + re.escape(s["iface"]) + r"\b", line) is not None
        for kk, lst in s["builds_returning"].items():
            for x in lst:
                b = x["build"]
                if b not in lms:
                    lms[b] = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))["files"]
                rel, gl = x["impl"].rsplit(":", 1)
                fn = D.func_in_text(D.src_text(rel), int(gl), s["iface"])
                bm = lms[b].get(rel)
                bmd = zlib.decompress(bm) if bm is not None else None
                for rl, _ in x["returns"]:
                    inb = fn is not None and fn["start_line"] <= rl <= fn["end_line"]
                    act = bmd is not None and rl < len(bmd) and bmd[rl] == 1
                    oks.append(inb and act)
        okc = call_ok and all(oks)
        res.append({"site": s["site"], "iface": s["iface"], "verdict": s["verdict"], "call_ok": call_ok, "returns_ok": all(oks), "ok": okc})
    g2 = {"sampled": len(res), "ok": sum(x["ok"] for x in res), "bad": [x for x in res if not x["ok"]], "pass": all(x["ok"] for x in res)}
    save("G2", g2)
    print("G2", g2["ok"], "/", g2["sampled"])
    for x in g2["bad"]:
        print("  BAD", x)


# ------------------------------------------------------------------ G3
def excerpt(rel, a, z):
    t = D.src_text(rel)
    if t is None:
        return ""
    L = t.split("\n")
    return "\n".join(f"{i + 1:5d}  {L[i]}" for i in range(max(0, a - 1), min(len(L), z)))


def packet():
    cands = json.load(open(HERE / "out" / "candidates.json", encoding="utf-8"))[:10]
    items = []
    for c in cands:
        f, ln = c["site"].rsplit(":", 1)
        ln = int(ln)
        fstart = int(c["F"].split(" ")[0].rsplit(":", 1)[1])
        impls = []
        for kk, lst in c["builds_returning"].items():
            for x in lst[:2]:
                rel, gl = x["impl"].rsplit(":", 1)
                last = max(r[0] for r in x["returns"])
                impls.append({"构建": x["build"], "实现": x["impl"], "失败": kk, "源码": excerpt(rel, int(gl), min(last + 2, int(gl) + 60))})
        others = [k for k in c["impls"] if not any(c["impls"][k].get(kk) for kk in c["kinds"])][:3]
        items.append({"id": c["cid"], "接口": c["iface"], "会返回失败的实现": impls, "不返回这种失败的实现": others,
                      "公共调用点": f'{c["site"]}，在 {c["F"].split(" ")[1]}() 里', "返回值的用法": c["use"], "之后的使用": c["later_uses"],
                      "调用点源码": excerpt(f, max(fstart, ln - 12), ln + 8)})
    (HERE / "review").mkdir(exist_ok=True)
    json.dump(items, open(HERE / "review" / "items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("packet", len(items))


def score():
    mine = {x["id"]: x for x in json.load(open(HERE / "claude_labels.json", encoding="utf-8"))}
    cx = {x["id"]: x for x in json.load(open(HERE / "review" / "codex_answers.json", encoding="utf-8"))}
    tab = json.load(open(CT / "official_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    known = {(r["file"], r["func"]) for r in tab}
    cands = {c["cid"]: c for c in json.load(open(HERE / "out" / "candidates.json", encoding="utf-8"))}
    rows = []
    for i in mine:
        c = cands[i]
        a, b = mine[i].get("label"), cx.get(i, {}).get("label")
        inmain = (c["site"].rsplit(":", 1)[0], c["F"].split(" ")[1]) in known
        rows.append({"id": i, "claude": a, "codex": b, "agree": a == b, "in_main": inmain, "new_chain": a == b == "可能" and not inmain,
                     "codex_reason": cx.get(i, {}).get("reason")})
    g3 = {"n": len(rows), "agree": sum(r["agree"] for r in rows), "both_possible": sum(r["claude"] == r["codex"] == "可能" for r in rows),
          "new_chains": [r["id"] for r in rows if r["new_chain"]], "rows": rows}
    g3["expand"] = bool(g3["new_chains"])
    save("G3", g3)
    print("G3", json.dumps({k: v for k, v in g3.items() if k != "rows"}, ensure_ascii=False))


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "check": check, "packet": packet, "score": score}[sys.argv[1]]()
