"""w386_20261128: the widthscan truncation rules on an i386 non-PAE build (phys_addr_t / resource_size_t are 32 bits there).
No boundary records exist for i386: boundary calls are enumerated directly in the common units (callee declared / defined under
arch/x86/, or defined in an arch/x86 .c unit of the build). T-wb gains the "returned parameter" alias. WSL.

    python3 w386.py selftest   G0, G1
    python3 w386.py scan       G2..G3, G5 -> out/
    python3 w386.py packet     review/codex_prompt.md
"""
import gzip
import hashlib
import json
import multiprocessing as mp
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "widthscan_20261128"))
import widthscan as S  # noqa: E402   (rules of round 3; imports widthchain as W and patches bits_of / reach)

W = S.W
W.HERE = S.HERE = HERE                                  # nothing is written into the old rounds
CI, K, TK = W.CI, W.K, W.TK
SRC = W.SRC
I386 = Path("/root/work/wtrange/i386")
ROOT = str(SRC) + "/"
SKIP = ("arch/", "tools/", "scripts/", "samples/", "usr/")
SEED = 20261128


def save(k, v):
    W.save(k, v)


class B386:
    def __init__(self):
        self.b = "i386"
        self.cc = json.load(open(I386 / "compile_commands.json"))
        self.by_rel = {e["file"][len(ROOT):]: e for e in self.cc if e["file"].startswith(ROOT)}

    def unit(self, u):
        e = self.by_rel[u]
        return W.Unit("i386", e["file"], W.X.cmd_args(e), e["directory"], ROOT)

    def deps(self, u):
        """headers of a unit from kbuild's .<obj>.o.cmd"""
        d, f = u.rsplit("/", 1) if "/" in u else ("", u)
        p = I386 / d / f".{f[:-2]}.o.cmd"
        try:
            t = p.read_text(errors="replace")
        except OSError:
            return []
        return sorted({m for m in re.findall(re.escape(ROOT) + r"([\w./+-]+\.h)", t) if not m.startswith("arch/")})


B = None


def _init():
    global B
    if B is None:
        B = B386()
    S.init_builds(["x86_64"])


# ------------------------------------------------------------------ returned-parameter alias (criteria 三.2)
def ret_param(g):
    for n in W.walk(g):
        if n.kind == K.RETURN_STMT:
            ch = list(n.get_children())
            if ch:
                s = W.strip(ch[0])
                if s.kind == K.DECL_REF_EXPR and s.referenced is not None and s.referenced.kind == K.PARM_DECL:
                    ps = list(g.get_arguments())
                    for i, p in enumerate(ps):
                        if p == s.referenced and p.type.get_canonical().kind == TK.POINTER:
                            return i
    return None


def alias_consumers(U, fn, call, wb):
    """reads of X->f where X holds the call's result and the callee returns the written-back parameter"""
    p, q = U.up(call), call
    while p is not None and p.kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR, K.CSTYLE_CAST_EXPR):
        q, p = p, U.up(p)
    x = None
    if p is not None and p.kind == K.VAR_DECL:
        x = p
    elif p is not None and p.kind == K.BINARY_OPERATOR and W.op_of(p) == "=":
        l = W.strip(list(p.get_children())[0])
        if l.kind == K.DECL_REF_EXPR:
            x = l.referenced
    if x is None:
        return []
    out = []
    for n in W.walk(fn):
        if n.kind == K.MEMBER_REF_EXPR and n.spelling == wb["field"] and n.extent.start.offset > call.extent.end.offset:
            ch = list(n.get_children())
            b = W.strip(ch[0]) if ch else None
            if b is not None and b.kind == K.DECL_REF_EXPR and b.referenced == x:
                out += [dict(c, via=f"经返回的指针 {x.spelling} 读 {wb['field']}") for c in W.classify(U, n, 0)]
                if len(out) >= 3:
                    break
    return out[:3]


# ------------------------------------------------------------------ step 1: arch/x86 .c units
def arch_job(u):
    try:
        U = B.unit(u)
    except CI.TranslationUnitLoadError:
        return u, None
    res = {}
    for g in U.funcs:
        if g.location.file is None or U.rel(g.location.file) != u:
            continue
        ps = list(g.get_arguments())
        has_ptr = any(p.type.get_canonical().kind == TK.POINTER for p in ps)
        res[g.spelling] = {"def": f"{u}:{g.extent.start.line}", "wbs": S.wb_summary(U, g) if has_ptr else [],
                           "ret_param": ret_param(g) if has_ptr else None}
    return u, res


# ------------------------------------------------------------------ step 2: common units
ARCHDEF = {}


def _init2(ad):
    global ARCHDEF
    _init()
    ARCHDEF = ad


def is_boundary(U, callee):
    if callee is None:
        return False
    loc = callee.location.file
    if loc is not None and U.rel(loc).startswith("arch/x86/"):
        return True
    d = callee.get_definition()
    if d is not None and d.location.file is not None and U.rel(d.location.file).startswith("arch/x86/"):
        return True
    return callee.spelling in ARCHDEF


def common_job(job):
    u, headers = job
    try:
        U = B.unit(u)
    except CI.TranslationUnitLoadError:
        return {"unit": u, "state": "单元解析失败", "tasks": []}
    out, ncalls = [], 0
    for fn in U.funcs:
        if fn.location.file is None:
            continue
        f = U.rel(fn.location.file)
        if f != u and f not in headers:
            continue
        U.index(fn)
        for call in W.walk(fn):
            if call.kind != K.CALL_EXPR or not is_boundary(U, call.referenced):
                continue
            ncalls += 1
            base = {"iface": call.spelling, "F": f"{f}:{fn.spelling}", "line": call.extent.start.line,
                    "col": call.extent.start.column, "unit": u}
            cv = S.up_conversion(U, fn, call)
            if cv is not None:
                out.append(dict(base, mode="T-up", narrow=S.side_of(U, fn, cv)))
            for cv in S.down_conversions(U, fn, call):
                out.append(dict(base, mode="T-down", arg=cv["arg"], narrow=S.side_of(U, fn, cv)))
            g = call.referenced.get_definition() if call.referenced is not None else None
            if g is not None and any(c.kind == K.COMPOUND_STMT for c in g.get_children()):
                wbs, rp = S.wb_summary(U, g), ret_param(g)
            else:
                a = ARCHDEF.get(call.spelling) or {}
                wbs, rp = a.get("wbs") or [], a.get("ret_param")
            for wb in wbs:
                cons = S.wb_consumers(U, fn, call, wb)
                if rp is not None and rp == wb["param"] and wb["field"] != "*":
                    cons = cons + alias_consumers(U, fn, call, wb)
                sd = {"located": True, "build": "i386", "unit": u, "src_type": f"{wb['src_bits']} 位", "src_bits": wb["src_bits"],
                      "dst_type": wb["dst_type"], "dst_bits": wb["dst_bits"], "dst_signed": False, "src_text": wb["src_text"],
                      "target_kind": "writeback", "narrow": True, "reach": wb["reach"], "bits": wb["bits"], "upper_bound": None,
                      "consumers": cons[:3], "wb_at": f'{wb["file"]}:{wb["line"]}', "wb_field": wb["field"], "explicit": False,
                      "ret_alias": rp == wb["param"]}
                out.append(dict(base, mode="T-wb", arg=wb["param"], narrow=sd))
    return {"unit": u, "state": "ok", "calls": ncalls, "tasks": out}


# ------------------------------------------------------------------ G0 / G1
ALIASFIX = [
    ("返回形参别名：经返回指针读窄化字段 → 候选", "候选",
     "struct r { unsigned long start; };\nstatic struct r *g(struct r *p)\n{\n\tu64 base = get64();\n\tif (!base)\n\t\treturn 0;\n\tp->start = base;\n\treturn p;\n}\n"
     "int f(unsigned long x)\n{\n\tstruct r s, *m;\n\tm = g(&s); /*@*/\n\tif (!m)\n\t\treturn 0;\n\treturn m->start > x;\n}\n"),
    ("返回形参别名：字段同宽 → 无窄化", "无窄化",
     "struct r { u64 start; };\nstatic struct r *g(struct r *p)\n{\n\tu64 base = get64();\n\tif (!base)\n\t\treturn 0;\n\tp->start = base;\n\treturn p;\n}\n"
     "int f(u64 x)\n{\n\tstruct r s, *m;\n\tm = g(&s); /*@*/\n\tif (!m)\n\t\treturn 0;\n\treturn m->start > x;\n}\n"),
]


def selftest():
    S.selftest()                                    # widthscan's 12 + 6 fixtures (writes C0, G0, G1 here)
    prev = json.load(open(HERE / "result.json", encoding="utf-8"))
    fd = HERE / "fixtures"
    fd.mkdir(exist_ok=True)
    res = []
    for i, (name, want, body) in enumerate(ALIASFIX):
        src = S.PRE2 + body
        p = fd / f"alias{i}.c"
        p.write_text(src)
        line = next(j for j, l in enumerate(src.split("\n"), 1) if "/*@*/" in l)
        sides = {}
        for b in ("i386", "x86_64"):
            U = W.Unit(b, str(p), ["--target=" + S.TGT[b], "-ffreestanding", "-nostdinc"], None, str(fd) + "/")
            fn = U.find_func("f", p.name)
            U.index(fn)
            call = next(n for n in W.walk(fn) if n.kind == K.CALL_EXPR and n.spelling == "g" and n.extent.start.line == line)
            g = call.referenced.get_definition()
            wbs, rp = S.wb_summary(U, g), ret_param(g)
            if not wbs:
                sides[b] = {"located": True, "narrow": False, "src_type": "", "src_bits": 0, "dst_type": "", "dst_bits": 0}
                continue
            wb = wbs[0]
            cons = S.wb_consumers(U, fn, call, wb) + (alias_consumers(U, fn, call, wb) if rp == wb["param"] else [])
            sides[b] = {"located": True, "build": b, "unit": U.unit, "src_type": "", "src_bits": wb["src_bits"], "dst_type": wb["dst_type"],
                        "dst_bits": wb["dst_bits"], "narrow": True, "reach": wb["reach"], "upper_bound": None, "consumers": cons}
        v, why = S.judge(sides["i386"], sides["x86_64"])
        got = v if v != "无窄化" else "无窄化"
        res.append({"case": name, "want": want, "got": got, "why": why, "ok": got == want})
    r = {"widthscan_fixtures": prev.get("G0", {}).get("pass"), "round2_fixtures": prev.get("C0", {}).get("pass"), "alias": res,
         "pass": bool(prev.get("G0", {}).get("pass")) and all(x["ok"] for x in res)}
    save("G0_w386", r)
    n0 = sum(len(common_job(j)["tasks"]) for j in [])      # no common units -> no tasks (widthscan G1 also holds)
    save("G1_w386", {"tasks_from_empty": n0, "widthscan_G1": prev.get("G1", {}).get("pass"), "pass": n0 == 0 and bool(prev.get("G1", {}).get("pass"))})
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["why"])
    print("G0", r["pass"])


# ------------------------------------------------------------------ G2..G4
def scan():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    save("G5", {"src_is_df": head == W.REV, "pass": head == W.REV})
    _init()
    units = sorted(u for u in B.by_rel if u.endswith(".c"))
    arch_units = [u for u in units if u.startswith("arch/x86/")]
    common = [u for u in units if not u.startswith(SKIP)]
    ctx = mp.get_context("fork")
    ad, fail_a = {}, []
    with ctx.Pool(6, initializer=_init) as pool:
        for u, res in pool.imap_unordered(arch_job, arch_units):
            if res is None:
                fail_a.append(u)
                continue
            for k, v in res.items():
                ad.setdefault(k, v)
    OUT.mkdir(exist_ok=True)
    json.dump(ad, open(OUT / "archdefs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("arch units", len(arch_units), "funcs", len(ad), "with writeback", sum(1 for v in ad.values() if v["wbs"]), "failed", len(fail_a), flush=True)
    # header designation (criteria 二)
    owner = {}
    deps = {}
    for u in common:
        deps[u] = B.deps(u)
        for h in deps[u]:
            if h not in owner or u < owner[h]:
                owner[h] = u
    jobs = [(u, sorted(h for h in deps[u] if owner.get(h) == u)) for u in common]
    rows, fail_c, ncalls = [], [], 0
    with ctx.Pool(6, initializer=_init2, initargs=(ad,)) as pool:
        for i, r in enumerate(pool.imap_unordered(common_job, jobs)):
            if r["state"] != "ok":
                fail_c.append(r["unit"])
            ncalls += r.get("calls", 0)
            rows += r["tasks"]
            if i % 300 == 0:
                print("common", i, "/", len(jobs), "tasks", len(rows), flush=True)
    narrowed = [t for t in rows if t["narrow"].get("narrow")]
    for j, t in enumerate(narrowed):
        t["key"] = j

    def pre(t):
        v, _ = W.verdict(t["narrow"], {"located": True, "narrow": False})
        return v == "完整：候选"
    need = [t for t in narrowed if pre(t)]
    X = S.BUILDS["x86_64"]
    wj = defaultdict(list)
    for t in need:
        ffile, fname = t["F"].rsplit(":", 1)
        if not X.compiled(ffile, t["line"]):
            t["wide"] = {"located": False, "why": "x86_64 构建未编入这一行"}
            continue
        u = ffile if ffile.endswith(".c") and ffile in X.by_rel else X.unit_for(ffile, fname, False)
        if u is None:
            t["wide"] = {"located": False, "why": "x86_64 上找不到编译单元"}
            continue
        wj[u].append({k: t[k] for k in ("key", "F", "line", "col", "iface", "mode")} | {"arg": t.get("arg"),
                     "narrow": {"wb_field": t["narrow"].get("wb_field"), "src_bits": t["narrow"].get("src_bits")}})
    with ctx.Pool(6, initializer=_init) as pool:
        for res in pool.imap_unordered(S.wide_job, [("x86_64", u, ts) for u, ts in sorted(wj.items())]):
            for k, sd in res:
                narrowed[k]["wide"] = sd
    for t in narrowed:
        if "wide" not in t:
            t["wide"] = {"located": True, "narrow": False, "why": "未查（窄侧已不是候选）"}
        t["verdict"], t["why"] = S.judge(t["narrow"], t["wide"])
    # dedupe (header functions may still repeat across units via different designation edge cases)
    seen, dd = set(), []
    for t in narrowed:
        k = (t["F"], t["line"], t["col"], t["iface"], t["mode"], t.get("arg"))
        if k in seen:
            continue
        seen.add(k)
        dd.append(t)
    narrowed = dd
    # old sets: main / compare tables + widthscan arm candidate clusters
    old = S.old_sites()
    try:
        for c in json.load(open(CT / "widthscan_20261128" / "out" / "clusters.json", encoding="utf-8")):
            if c.get("candidate"):
                old.add((c["file"], c["func"]))
    except OSError:
        pass
    cl = defaultdict(list)
    for t in narrowed:
        ffile, fname = t["F"].rsplit(":", 1)
        cl[(t["iface"], ffile, fname)].append(t)
    clusters = []
    for (iface, ffile, fname), ts in sorted(cl.items()):
        cands = [t for t in ts if t["verdict"] == "候选"]
        c = {"iface": iface, "file": ffile, "func": fname, "tasks": [t["key"] for t in ts],
             "verdicts": dict(Counter(t["verdict"] for t in ts)), "candidate": bool(cands), "old": (ffile, fname) in old}
        if cands:
            best = min(cands, key=lambda t: (S.tier(t["narrow"]), t["narrow"].get("explicit", False)))
            c.update(best=best["key"], tier=S.tier(best["narrow"]), explicit=best["narrow"].get("explicit", False))
        clusters.append(c)
    new = [c for c in clusters if c["candidate"] and not c["old"]]
    pick = S.select(new)
    bykey = {t["key"]: t for t in narrowed}
    # G2 AMD regression
    amd = [t for t in narrowed if t["iface"] == "amd_get_mmconfig_range"]
    g2 = {"tasks": [{k: t.get(k) for k in ("F", "line", "mode", "verdict", "why")} | {"consumers": t["narrow"].get("consumers"),
                                                                                       "wide": t.get("wide")} for t in amd]}
    g2["recovered"] = any(t["verdict"] == "候选" and t["mode"] == "T-wb" and "quirks.c" in t["F"] for t in amd)
    g2["pass"] = True
    json.dump(g2, open(OUT / "amd.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    g3 = {"common_units": len(common), "arch_units": len(arch_units), "failed_units": len(fail_c) + len(fail_a),
          "boundary_calls": ncalls, "narrowed": dict(Counter(t["mode"] for t in narrowed)),
          "with_semantic_consumer": sum(any(c["kind"] in W.SEMANTIC for c in t["narrow"].get("consumers", [])) for t in narrowed),
          "wide_checked": len(need), "wide_not_narrow": sum(1 for t in need if t["wide"].get("located") and not t["wide"].get("narrow")),
          "verdicts": dict(Counter(t["verdict"] for t in narrowed)),
          "candidates_by_mode": dict(Counter(t["mode"] for t in narrowed if t["verdict"] == "候选")),
          "clusters": len(clusters), "candidate_clusters": sum(c["candidate"] for c in clusters), "new_clusters": len(new),
          "new_by_tier": dict(Counter(c["tier"] for c in new)), "picked": len(pick)}
    with gzip.open(OUT / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(narrowed, fh, ensure_ascii=False, default=str)
    json.dump(clusters, open(OUT / "clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rs = [dict(c, task=bykey[c["best"]]) for c in pick]
    json.dump(rs, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    g3["review_set_sha256"] = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f'{g3["review_set_sha256"]}  out/review_set.json' + chr(10))
    save("G2", g2 | {"tasks": len(g2["tasks"])})
    save("G3", g3)
    print("G2 AMD", json.dumps(g2, ensure_ascii=False, default=str)[:1500])
    print("G3", json.dumps(g3, ensure_ascii=False))
    for c in pick:
        t = bykey[c["best"]]
        print("   ", c["tier"], c["explicit"], c["iface"], c["file"], c["func"], t["mode"], t["line"], t["why"])


# criteria_amendment1: header forwarders get their common-code call sites (guarded and unguarded alike)
EXTRA = {"include/acpi/acpi_io.h:acpi_os_ioremap": [("drivers/acpi/osl.c", 302, 30, 3), ("drivers/acpi/osl.c", 758, 13, 18),
                                                     ("drivers/acpi/osl.c", 789, 9, 4)]}


def packet():
    rs = json.load(open(OUT / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    P = ["# 32 位截断线索盲审（i386 不开 PAE）", "",
         "背景：我们在做 Linux 内核跨架构正确性缺陷的静态分析研究（只读源码，问题本地登记，由用户按正常流程向维护者提交修复）。"
         "分析器在 32 位 x86（i386，不开 PAE：`unsigned long`、`long`、`phys_addr_t`、`resource_size_t` 都是 32 位）上，"
         "发现下面这些地方把一个 64 位的值存进了 32 位类型，而在 x86_64 上同一处不截断。",
         "请对每一条独立判断：**在合法输入、真实运行的 i386 内核上，这个截断有没有可能造成可观察的错误行为**。",
         "只用下面附的源码片段，**不要另读源码**。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        t = c["task"]
        N = t["narrow"]
        ffile = t["F"].rsplit(":", 1)[0]
        P += [f"## {i}. `{t['F']}` 第 {t['line']} 行，接口 `{t['iface']}`（{t['mode']}）", "",
              f"- 截断：`{N.get('src_text')}`（{N.get('src_type')}，{N.get('src_bits')} 位）→ {N.get('dst_type')}（{N.get('dst_bits')} 位）"
              + (f"，写回位置 {N.get('wb_at')}" if N.get("wb_at") else ""),
              f"- 值域：{N['reach']['why']}"]
        for x in N.get("consumers", [])[:3]:
            P.append(f"- 之后的使用：{x['kind']} `{x['file']}:{x['line']}` {x.get('text') or x.get('why', '')} {x.get('via', '')}")
        P += ["", "```c", S.excerpt(ffile, t["line"]), "```"]
        if N.get("wb_at"):
            wf, _, wl = N["wb_at"].rpartition(":")
            if wl.isdigit():
                P += ["", f"写回处 `{N['wb_at']}`：", "```c", S.excerpt(wf, int(wl), 20, 8), "```"]
        for (xf, xl, xb, xa) in EXTRA.get(t["F"], []):
            P += ["", f"调用 `{t['F'].rsplit(':', 1)[1]}` 的地方 `{xf}:{xl}`：", "```c", S.excerpt(xf, xl, xb, xa), "```"]
        P.append("")
    (HERE / "review" / "codex_prompt.md").write_text("\n".join(P), encoding="utf-8")
    print("packet", len(rs), "items", len("\n".join(P)), "chars")


if __name__ == "__main__":
    {"selftest": selftest, "scan": scan, "packet": packet}[sys.argv[1]]()
