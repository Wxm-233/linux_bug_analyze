"""callbelief_20261128 (plan13 round 2): check the arch implementations' returns against the common callers' beliefs.
Implementation side as upret (per build, compiled `return E;` lines, classified); caller side: how each common call site
treats the value. Contradictions C1 (IS_ERR vs NULL), C2 (NULL check vs ERR_PTR), C3 (< 0 vs positive errno); statistics S1
(unchecked sites of interfaces that can fail, ranked by z over the other call sites). WSL.

    python3 callbelief.py selftest   G0, G1
    python3 callbelief.py run        G2, G4 -> out/
    python3 callbelief.py packet     review/codex_prompt.md
"""
import gzip
import hashlib
import json
import math
import pickle
import re
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "upret_20261128"))
import upret as U  # noqa: E402   (imports downchk; their HERE is redirected so nothing is written there)

D = U.D
U.HERE = D.HERE = HERE
REC = Path("/root/work/task4")
SRC = D.SRC
BUILDS = D.BUILDS
ISERR = {"IS_ERR", "PTR_ERR", "PTR_ERR_OR_ZERO"}
P0 = 0.9


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def errno_names():
    out = set()
    for f in ("include/uapi/asm-generic/errno-base.h", "include/uapi/asm-generic/errno.h"):
        try:
            for m in re.finditer(r"#define\s+(E[A-Z0-9]+)\s+\d+", (SRC / f).read_text()):
                out.add(m.group(1))
        except OSError:
            pass
    return out


ERRNO = set()


# ------------------------------------------------------------------ criteria 二.1
def ret_class(expr, is_ptr):
    e = re.sub(r"\s+", " ", expr).strip()
    while e.startswith("(") and e.endswith(")") and e.count("(") == e.count(")"):
        inner = e[1:-1].strip()
        if inner.count("(") != inner.count(")"):
            break
        e = inner
    if re.fullmatch(r"-\s*E[A-Z0-9_]+", e):
        return "负错误码"
    if e in ERRNO:
        return "正错误码"
    if re.match(r"(ERR_PTR|ERR_CAST)\s*\(", e):
        return "错误指针"
    if is_ptr and e == "NULL":
        return "NULL"
    if e in ("0", "false", "0UL", "0L", "0U"):
        return "零"
    if e == "true" or re.fullmatch(r"[1-9][0-9]*[uUlL]*|0x[0-9a-fA-F]*[1-9a-fA-F][0-9a-fA-F]*[uUlL]*", e):
        return "正常量"
    return "其他"


FAIL = {"负错误码", "正错误码", "错误指针", "NULL"}


def impl_classes(fn, is_ptr, active):
    out = defaultdict(list)
    for ln, e in U.returns_of(fn):
        if active(ln):
            out[ret_class(e, is_ptr)].append((ln, re.sub(r"\s+", " ", e).strip()))
    return dict(out)


# ------------------------------------------------------------------ criteria 二.2
CMP_RE = r"(<=|>=|==|!=|<|>)\s*([-\w>().]+)"


def cmp_class(line_text, var=None, iface=None):
    t = line_text
    m = None
    if var:
        m = re.search(r"\b" + re.escape(var) + r"\s*" + CMP_RE, t) or re.search(r"([-\w>().]+)\s*(<=|>=|==|!=|<|>)\s*\b" + re.escape(var) + r"\b", t)
        if m and not m.group(0).lstrip().startswith(var):
            op, rhs = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}.get(m.group(2), m.group(2)), m.group(1)
        elif m:
            op, rhs = m.group(1), m.group(2)
    if m is None and iface:
        i = t.find(iface + "(")
        if i >= 0:
            depth, j = 0, i + len(iface)
            while j < len(t):
                if t[j] == "(":
                    depth += 1
                elif t[j] == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            m = re.match(r"\s*" + CMP_RE, t[j + 1:]) if j < len(t) else None
            if m:
                op, rhs = m.group(1), m.group(2)
    if m is None:
        return "其他比较"
    rhs = rhs.strip("()")
    if op in ("<", "<=") and rhs == "0":
        return "小于零"
    if op in (">=", ">") and rhs == "0":
        return "小于零"                                  # `ret >= 0` is the same belief, seen from the success side
    if rhs == "NULL" and op in ("==", "!="):
        return "判 NULL"
    if rhs == "0" and op in ("==", "!="):
        return "判零"
    return "其他比较"


def check_form(ret, line_of_text):
    """ret: the 返回 resource; line_of_text(n) -> source line -> (form, detail)"""
    use = ret.get("use") or ""
    m = re.match(r"作为实参传给 ([A-Za-z_]\w*)\(\)", use)
    if m:
        f = m.group(1)
        if f == "IS_ERR_OR_NULL":
            return "IS_ERR_OR_NULL", use
        if f in ISERR:
            return "IS_ERR 类", use
    if use.startswith("赋给变量"):
        var = use.split(" ")[1] if len(use.split(" ")) > 1 else None
        lu = [x for x in (ret.get("later_uses") or []) if x.split("：", 1)[-1] != "丢弃"]
        if lu:
            first = lu[0]
            u2 = first.split("：", 1)[-1]
            m2 = re.search(r"作为实参传给 ([A-Za-z_]\w*)\(\)", u2)
            if m2 and m2.group(1) == "IS_ERR_OR_NULL":
                return "IS_ERR_OR_NULL", first
            if m2 and m2.group(1) in ISERR:
                return "IS_ERR 类", first
            if u2.startswith("条件（比较）"):
                ln = re.match(r"第 (\d+) 行", first)
                return cmp_class(line_of_text(int(ln.group(1))) if ln else "", var=var), first
    v, why = U.caller_verdict(ret)
    if use.startswith("条件（比较）"):
        return cmp_class(line_of_text(None), iface=ret.get("_iface")), use
    if use.startswith("条件"):
        return "真值", use
    if use == "作为返回值":
        return "原样返回", use
    if use == "丢弃":
        return "丢弃", use
    if v == "满足":
        if "比较" in why:
            return "其他比较", why
        return ("真值" if "条件" in why else "已处理（其他检查）"), why
    if v == "候选":
        return "未检查", why
    return "未知", why


HANDLED = {"IS_ERR 类", "IS_ERR_OR_NULL", "真值", "小于零", "判 NULL", "判零", "其他比较", "原样返回", "已处理（其他检查）"}


# ------------------------------------------------------------------ criteria 三
def contradictions(form, is_ptr, impl_by_build):
    """impl_by_build: {build: {class: [(line, expr)]}} for the builds this site is compiled in -> [(tmpl, build, evidence)]"""
    out = []
    for b, cl in impl_by_build.items():
        if form == "IS_ERR 类" and "NULL" in cl:
            out.append(("C1", b, cl["NULL"]))
        if is_ptr and form in ("真值", "判 NULL") and "错误指针" in cl:
            out.append(("C2", b, cl["错误指针"]))
        if form == "小于零" and "正错误码" in cl:
            out.append(("C3", b, cl["正错误码"]))
    return out


def z_of(s, n):
    return None if n == 0 else (s / n - P0) / math.sqrt(P0 * (1 - P0) / n)


# ------------------------------------------------------------------ G0 / G1
def selftest():
    global ERRNO
    ERRNO = {"EINVAL", "ENOMEM", "EBUSY"}
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})
    for e, p, want in (("-EINVAL", False, "负错误码"), ("EINVAL", False, "正错误码"), ("ERR_PTR(-ENOMEM)", True, "错误指针"),
                       ("NULL", True, "NULL"), ("NULL", False, "其他"), ("0", False, "零"), ("1", False, "正常量"),
                       ("(-EBUSY)", False, "负错误码"), ("ret", False, "其他"), ("true", False, "正常量")):
        g = ret_class(e, p)
        ok(f"ret_class({e},{p})", g == want, g)
    for t, var, ifc, want in (("if (ret < 0)", "ret", None, "小于零"), ("if (0 > ret)", "ret", None, "小于零"),
                              ("if (p == NULL)", "p", None, "判 NULL"), ("if (err != 0)", "err", None, "判零"),
                              ("if (foo(a, b) < 0)", None, "foo", "小于零"), ("if (x == -ENODEV)", "x", None, "其他比较"),
                              ("if (ret >= 0)", "ret", None, "小于零")):
        g = cmp_class(t, var=var, iface=ifc)
        ok(f"cmp_class({t})", g == want, g)
    f1, _ = check_form({"use": "作为实参传给 IS_ERR()"}, lambda n: "")
    ok("IS_ERR 直接", f1 == "IS_ERR 类", f1)
    f2, _ = check_form({"use": "赋给变量 p", "later_uses": ["第 10 行：作为实参传给 IS_ERR_OR_NULL()"]}, lambda n: "")
    ok("IS_ERR_OR_NULL 经变量", f2 == "IS_ERR_OR_NULL", f2)
    f3, _ = check_form({"use": "赋给变量 ret", "later_uses": ["第 12 行：条件（比较）"]}, lambda n: "\tif (ret < 0)" if n == 12 else "")
    ok("变量后小于零", f3 == "小于零", f3)
    f4, _ = check_form({"use": "条件"}, lambda n: "")
    ok("真值", f4 == "真值", f4)
    c = contradictions("IS_ERR 类", True, {"arm": {"NULL": [(5, "NULL")]}})
    ok("C1 正", c and c[0][0] == "C1", c)
    ok("C1 反（IS_ERR_OR_NULL）", not contradictions("IS_ERR_OR_NULL", True, {"arm": {"NULL": [(5, "NULL")]}}), [])
    c = contradictions("真值", True, {"x86_64": {"错误指针": [(7, "ERR_PTR(-EIO)")]}})
    ok("C2 正", c and c[0][0] == "C2", c)
    ok("C2 反（IS_ERR 类）", not contradictions("IS_ERR 类", True, {"x86_64": {"错误指针": [(7, "ERR_PTR(-EIO)")]}}), [])
    c = contradictions("小于零", False, {"riscv": {"正错误码": [(9, "EINVAL")]}})
    ok("C3 正", c and c[0][0] == "C3", c)
    ok("C3 反（负错误码）", not contradictions("小于零", False, {"riscv": {"负错误码": [(9, "-EINVAL")]}}), [])
    ok("z 99/100 = 3", abs(z_of(99, 100) - 3.0) < 1e-9, z_of(99, 100))
    ok("z 9/10 = 0", abs(z_of(9, 10)) < 1e-9, z_of(9, 10))
    r = {"cases": res, "pass": all(x["ok"] for x in res), "passed": sum(x["ok"] for x in res)}
    save("G0", r)
    save("G1", {"tasks_from_empty": len(collect([])[1]), "pass": len(collect([])[1]) == 0})
    for x in res:
        if not x["ok"]:
            print("BAD", x)
    print("G0", r["passed"], "/", len(res), "G1 pass", len(collect([])[1]) == 0)


# ------------------------------------------------------------------ collection
def collect(builds=BUILDS):
    impls = defaultdict(dict)        # iface -> {(build, def): classes}
    sites = defaultdict(dict)        # (F file, line, iface) -> {build: (record, impl key)}
    skip = Counter()
    fcache = {}
    for b in builds:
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
                        fcache[key] = impl_classes(fn, "*" in str(ret.get("type", "")), act)
                if fcache[key] is None:
                    skip["实现没有函数体"] += 1
                    continue
                impls[r["iface"]][ik] = fcache[key]
            sites[(r["F"]["file"], r["line"], r["iface"])][b] = (r, ik)
    return impls, sites, skip


def run():
    global ERRNO
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    save("G4", {"src_is_df": head == D.REV, "pass": head == D.REV})
    ERRNO = errno_names()
    impls, sites, skip = collect()
    can_fail = {i for i, v in impls.items() if any(set(c) & FAIL for c in v.values())}
    out, incons = [], 0
    for (f, ln, iface), per in sites.items():
        recs = [r for r, _ in per.values()]
        r0 = recs[0]
        ret = dict(next(x for x in r0["resources"] if x.get("role") == "返回"), _iface=iface)
        is_ptr = "*" in str(ret.get("type", ""))
        lines = D.src_text(f).split("\n") if D.src_text(f) else []
        lot = (lambda n, lines=lines, ln=ln: lines[(n if n else ln) - 1] if lines and 0 < (n if n else ln) <= len(lines) else "")
        form, detail = check_form(ret, lot)
        others = set()
        for r in recs[1:]:
            rr = dict(next(x for x in r["resources"] if x.get("role") == "返回"), _iface=iface)
            others.add(check_form(rr, lot)[0])
        if others - {form}:
            incons += 1
        ibb = {b: impls[iface][ik] for b, (r, ik) in per.items()}
        cons = contradictions(form, is_ptr, ibb)
        out.append({"site": f"{f}:{ln}", "F": f'{r0["F"]["file"]}:{r0["F"]["start"]} {r0["F"]["name"]}', "iface": iface, "is_ptr": is_ptr,
                    "form": form, "detail": detail, "builds": sorted(per), "use": ret.get("use"),
                    "later_uses": (ret.get("later_uses") or [])[:3],
                    "impl": {f"{b}|{ik[1]}": {k: v[:4] for k, v in impls[iface][ik].items()} for b, (r, ik) in per.items()},
                    "can_fail_here": any(set(c) & FAIL for c in ibb.values()),
                    "contradictions": [{"tmpl": t, "build": b, "returns": ev[:4]} for t, b, ev in cons]})
    # S1
    by_if = defaultdict(list)
    for s in out:
        by_if[s["iface"]].append(s)
    s1 = []
    for iface, ss in by_if.items():
        if iface not in can_fail:
            continue
        for s in ss:
            if s["form"] != "未检查" or not s["can_fail_here"]:
                continue
            rest = [x for x in ss if x is not s]
            sh = sum(1 for x in rest if x["form"] in HANDLED)
            sv = sum(1 for x in rest if x["form"] == "未检查")
            s1.append({**{k: s[k] for k in ("site", "F", "iface", "form", "detail", "builds", "use", "later_uses", "impl")},
                       "s": sh, "v": sv, "n": sh + sv, "z": z_of(sh, sh + sv)})
    s1.sort(key=lambda x: (x["z"] is None, -(x["z"] or 0), x["site"]))
    cons = [s for s in out if s["contradictions"]]
    g2 = {"ifaces": len(impls), "ifaces_with_sites": len(by_if), "ifaces_can_fail": len(can_fail),
          "ifaces_2plus_impls": sum(1 for v in impls.values() if len(v) >= 2),
          "impl_classes": dict(Counter(k for v in impls.values() for c in v.values() for k in c)),
          "sites": len(out), "forms": dict(Counter(s["form"] for s in out)), "form_inconsistent_across_builds": incons,
          "contradictions": dict(Counter(c["tmpl"] for s in cons for c in s["contradictions"])), "contradiction_sites": len(cons),
          "s1": len(s1), "s1_with_z": sum(x["z"] is not None for x in s1), "skip": dict(skip)}
    # selection (criteria 五)
    def ckey(s):
        return (s["iface"], s["F"].split(":")[0], s["F"].split(" ")[-1])
    pick, seen = [], set()
    for s in sorted(cons, key=lambda s: s["site"]):
        if ckey(s) in seen:
            continue
        seen.add(ckey(s))
        pick.append({"src": "+".join(sorted({c["tmpl"] for c in s["contradictions"]})), **s})
    per_if = Counter()
    for s in s1:
        if len(pick) >= 12:
            break
        if ckey(s) in seen or per_if[s["iface"]] >= 2 or s["z"] is None:
            continue
        seen.add(ckey(s))
        per_if[s["iface"]] += 1
        pick.append({"src": "S1", **s})
    pick = pick[:12]
    OUT.mkdir(exist_ok=True)
    json.dump({i: {"impls": {f"{k[0]}|{k[1]}": {c: v[:4] for c, v in d.items()} for k, d in v.items()},
                   "forms": dict(Counter(s["form"] for s in by_if.get(i, [])))} for i, v in impls.items()},
              open(OUT / "ifaces.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with gzip.open(OUT / "sites.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False)
    json.dump(cons, open(OUT / "contradictions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(s1, open(OUT / "s1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(pick, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sha = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f"{sha}  out/review_set.json" + chr(10))
    g2["picked"] = len(pick)
    g2["picked_src"] = dict(Counter(p["src"] for p in pick))
    g2["review_set_sha256"] = sha
    save("G2", g2)
    print("G2", json.dumps(g2, ensure_ascii=False))
    for p in pick:
        print("   ", p["src"], p["site"], p["iface"], p["form"], p.get("z"), p.get("s"), p.get("v"),
              [(c["tmpl"], c["build"], c["returns"][:1]) for c in p.get("contradictions", [])][:2])
    print("S1 top 20")
    for x in s1[:20]:
        print("   ", round(x["z"], 2) if x["z"] is not None else None, x["s"], x["v"], x["site"], x["iface"], x["detail"][:60])


# ------------------------------------------------------------------ review packet
def excerpt(path, line, before=20, after=12):
    try:
        L = (SRC / path).read_text(errors="replace").split("\n")
    except OSError:
        return ""
    a, z = max(1, line - before), min(len(L), line + after)
    return "\n".join(f"{i:5d}  {L[i - 1]}" for i in range(a, z + 1))


def packet():
    rs = json.load(open(OUT / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    parts = ["# 公共调用方 ↔ 架构实现 返回值约定 盲审", "",
             "背景：Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。",
             "分析器在 5 个构建（riscv、arm64、x86_64、arm LPAE、powerpc64）上，比较公共代码对某个架构接口返回值的处理方式，和该构建实际选中的架构实现会返回什么。",
             "请对每一条独立判断：**在合法输入、真实运行的内核上，这里有没有可能因为返回值约定不一致（或返回值没被检查）而出现可观察的错误行为**。",
             "只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        f, ln = c["site"].rsplit(":", 1)
        parts += [f"## {i}. `{c['site']}`（{c['F'].split(' ')[-1]}），接口 `{c['iface']}`", "",
                  f"- 来源：{c['src']}；公共调用方的处理方式：{c['form']}（{c['detail'][:80]}）",
                  f"- 编入这个调用点的构建：{', '.join(c['builds'])}"]
        if c.get("contradictions"):
            for x in c["contradictions"][:3]:
                parts.append(f"- 矛盾 {x['tmpl']}：{x['build']} 上的实现返回 {x['returns'][:3]}")
        if c["src"] == "S1":
            parts.append(f"- 同一接口其他公共调用点：已处理 {c['s']} 个、未检查 {c['v']} 个")
        parts += ["", "```c", excerpt(f, int(ln)), "```"]
        shown = set()
        for k, cl in list(c["impl"].items())[:3]:
            b, loc = k.split("|", 1)
            p, _, l2 = loc.rpartition(":")
            if (p, l2) in shown or not l2.isdigit():
                continue
            shown.add((p, l2))
            parts += ["", f"{b} 上选中的实现 `{loc}`（返回类别：{', '.join(cl)}）：", "```c", excerpt(p, int(l2), 2, 30), "```"]
        parts.append("")
    (HERE / "review" / "codex_prompt.md").write_text("\n".join(parts), encoding="utf-8")
    print("packet", len(rs), "items", len("\n".join(parts)), "chars")


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "packet": packet}[sys.argv[1]]()
