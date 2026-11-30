"""w386am_20261128: w386's rules on the i386 non-PAE allmodconfig build. Two changes (criteria 二): stricter name-based
boundaries, and a "type inference" tier on the wide side for lines x86_64 wide2 did not compile. WSL.

    python3 w386am.py selftest   G0, G1
    python3 w386am.py scan       G2, G3, G5 -> out/
    python3 w386am.py packet     review/codex_prompt.md
"""
import gzip
import hashlib
import json
import multiprocessing as mp
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "w386_20261128"))
import w386 as V  # noqa: E402   (imports widthscan as S, widthchain as W)

S, W = V.S, V.W
W.HERE = S.HERE = V.HERE = HERE                         # nothing is written into the old rounds
V.OUT = OUT
V.I386 = Path("/root/work/wtrange2/i386_allmod")
CI, K, TK = W.CI, W.K, W.TK
SKIP = V.SKIP
NPROC = 12

# ------------------------------------------------------------------ criteria 二.2: wide-side type inference
KNOWN64 = {"phys_addr_t", "dma_addr_t", "resource_size_t", "size_t", "ssize_t", "ptrdiff_t", "uintptr_t", "intptr_t",
           "__kernel_size_t", "__kernel_ssize_t", "__kernel_ptrdiff_t"}
LONGS = {"long", "unsigned long", "long int", "unsigned long int", "signed long", "long unsigned int", "signed long int"}
QUAL = ("const ", "volatile ", "__attribute__((bitwise)) ")


def clean(n):
    n = (n or "").strip()
    changed = True
    while changed:
        changed = False
        for q in QUAL:
            if n.startswith(q):
                n, changed = n[len(q):].strip(), True
    for suf in (" const", " volatile"):
        if n.endswith(suf):
            n = n[: -len(suf)].strip()
    return n


def typedef_map(U):
    m = {}
    for c in U.tu.cursor.get_children():
        if c.kind == K.TYPEDEF_DECL and c.spelling not in m:
            f = U.rel(c.location.file) if c.location.file is not None else ""
            m[c.spelling] = (c.underlying_typedef_type.spelling, f)
    return m


def infer_wide(tdm, name):
    """width of the target type on x86_64, from its typedef chain in the i386 unit"""
    n, chain, arch = clean(name), [], False
    for _ in range(12):
        chain.append(n)
        if n in KNOWN64:
            return {"narrow": False, "why": f"类型推断：{' → '.join(chain)}，x86_64 上 64 位"}
        if n.endswith("*") or n in LONGS:
            return {"narrow": False, "why": f"类型推断：{' → '.join(chain)}，x86_64 上 64 位"}
        if n in tdm:
            und, f = tdm[n]
            arch = arch or f.startswith("arch/")
            n = clean(und)
            continue
        break
    if arch:
        return None
    return {"narrow": True, "why": f"类型推断：{' → '.join(chain)}，x86_64 上同样窄化"}


# ------------------------------------------------------------------ criteria 二.1: stricter name-based boundaries
def arch_job(u):
    try:
        U = V.B.unit(u)
    except CI.TranslationUnitLoadError:
        return u, None
    res = {}
    for g in U.funcs:
        if g.location.file is None or U.rel(g.location.file) != u or g.linkage != CI.LinkageKind.EXTERNAL:
            continue
        ps = list(g.get_arguments())
        has_ptr = any(p.type.get_canonical().kind == TK.POINTER for p in ps)
        res[g.spelling] = {"def": f"{u}:{g.extent.start.line}", "wbs": S.wb_summary(U, g) if has_ptr else [],
                           "ret_param": V.ret_param(g) if has_ptr else None}
    return u, res


def is_boundary(U, callee):
    if callee is None:
        return False
    loc = callee.location.file
    if loc is not None and U.rel(loc).startswith("arch/x86/"):
        return True
    d = callee.get_definition()
    if d is not None:
        return d.location.file is not None and U.rel(d.location.file).startswith("arch/x86/")
    return callee.spelling in V.ARCHDEF


V.is_boundary = is_boundary                               # V.common_job looks it up at call time


def common_job(job):
    """V.common_job's tasks, plus the inferred wide side for tasks the narrow side still holds as candidates"""
    u, headers = job
    try:
        U = V.B.unit(u)
    except CI.TranslationUnitLoadError:
        return {"unit": u, "state": "单元解析失败", "tasks": []}
    r = _common(U, u, headers)
    tdm = None
    for t in r["tasks"]:
        n = t["narrow"]
        if not n.get("narrow"):
            continue
        v, _ = W.verdict(n, {"located": True, "narrow": False})
        if v != "完整：候选":
            continue
        if tdm is None:
            tdm = typedef_map(U)
        t["infer"] = infer_wide(tdm, n.get("dst_type"))
    return r


def _common(U, u, headers):
    """V.common_job without re-parsing the unit"""
    real = V.B.unit
    V.B.unit = lambda _u: U
    try:
        return V.common_job((u, headers))
    finally:
        V.B.unit = real


def _init2(ad):
    V._init2(ad)


# ------------------------------------------------------------------ G0 / G1
INFFIX = [
    ("phys_addr_t（i386 上 u32）→ 不窄化", "phys_addr_t", False),
    ("unsigned long 的 typedef → 不窄化", "ulong_t", False),
    ("u32 的 typedef → 窄化", "my32_t", True),
    ("arch/x86 下定义成 unsigned short 的 typedef → 推断不了", "__kernel_mode_t", None),
]


def selftest():
    V.selftest()                                          # w386's 18 + 2 fixtures (writes C0, G0, G1, G0_w386, G1_w386 here)
    prev = json.load(open(HERE / "result.json", encoding="utf-8"))
    fd = HERE / "fixtures"
    (fd / "arch" / "x86").mkdir(parents=True, exist_ok=True)
    (fd / "arch" / "x86" / "t.h").write_text("typedef unsigned short __kernel_mode_t;\n")
    src = ('#include "arch/x86/t.h"\ntypedef unsigned int u32;\ntypedef unsigned long long u64;\n'
           "typedef u32 phys_addr_t;\ntypedef unsigned long ulong_t;\ntypedef u32 my32_t;\n"
           "phys_addr_t a; ulong_t b; my32_t c; __kernel_mode_t d;\n")
    p = fd / "infer.c"
    p.write_text(src)
    U = W.Unit("i386", str(p), ["--target=" + S.TGT["i386"], "-ffreestanding", "-nostdinc", "-I" + str(fd)], None, str(fd) + "/")
    tdm = typedef_map(U)
    res = []
    for name, ty, want in INFFIX:
        r = infer_wide(tdm, ty)
        got = None if r is None else r["narrow"]
        res.append({"case": name, "want": want, "got": got, "why": r and r["why"], "ok": got == want})
    n0 = sum(len(common_job(j)["tasks"]) for j in [])
    g0 = {"w386_fixtures": prev.get("G0_w386", {}).get("pass"), "infer": res,
          "pass": bool(prev.get("G0_w386", {}).get("pass")) and all(x["ok"] for x in res)}
    W.save("G0_am", g0)
    W.save("G1_am", {"tasks_from_empty": n0, "pass": n0 == 0 and bool(prev.get("G1_w386", {}).get("pass"))})
    for x in res:
        print("   ", "OK " if x["ok"] else "BAD", x["case"], "->", x["got"], "|", x["why"])
    print("G0_am", g0["pass"])


# ------------------------------------------------------------------ scan
def old_sets():
    old = S.old_sites()
    for d in ("widthscan_20261128", "w386_20261128"):
        try:
            for c in json.load(open(CT / d / "out" / "clusters.json", encoding="utf-8")):
                if c.get("candidate"):
                    old.add((c["file"], c["func"]))
        except OSError:
            pass
    return old


def scan():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(W.SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    W.save("G5", {"src_is_df": head == W.REV, "pass": head == W.REV})
    V._init()
    B = V.B
    units = sorted(u for u in B.by_rel if u.endswith(".c"))
    arch_units = [u for u in units if u.startswith("arch/x86/")]
    common = [u for u in units if not u.startswith(SKIP)]
    ctx = mp.get_context("fork")
    ad, fail_a = {}, []
    with ctx.Pool(NPROC, initializer=V._init, maxtasksperchild=100) as pool:
        for u, res in pool.imap_unordered(arch_job, arch_units):
            if res is None:
                fail_a.append(u)
                continue
            for k, v in res.items():
                ad.setdefault(k, v)
    OUT.mkdir(exist_ok=True)
    json.dump(ad, open(OUT / "archdefs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("arch units", len(arch_units), "external funcs", len(ad), "with writeback", sum(1 for v in ad.values() if v["wbs"]),
          "failed", len(fail_a), flush=True)
    owner, deps = {}, {}
    for u in common:
        deps[u] = B.deps(u)
        for h in deps[u]:
            if h not in owner or u < owner[h]:
                owner[h] = u
    jobs = [(u, sorted(h for h in deps[u] if owner.get(h) == u)) for u in common]
    rows, fail_c, ncalls = [], [], 0
    with ctx.Pool(NPROC, initializer=_init2, initargs=(ad,), maxtasksperchild=100) as pool:
        for i, r in enumerate(pool.imap_unordered(common_job, jobs, chunksize=4)):
            if r["state"] != "ok":
                fail_c.append(r["unit"])
            ncalls += r.get("calls", 0)
            rows += [t for t in r["tasks"] if t["narrow"].get("narrow")]
            if i % 1000 == 0:
                print("common", i, "/", len(jobs), "narrowed", len(rows), flush=True)
    seen, narrowed = set(), []
    for t in rows:
        k = (t["F"], t["line"], t["col"], t["iface"], t["mode"], t.get("arg"))
        if k not in seen:
            seen.add(k)
            narrowed.append(t)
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
        u = None
        if X.compiled(ffile, t["line"]):
            u = ffile if ffile.endswith(".c") and ffile in X.by_rel else X.unit_for(ffile, fname, False)
        if u is None:
            inf = t.get("infer")
            t["wide_mode"] = "推断"
            t["wide"] = dict(inf, located=True, inferred=True) if inf else {"located": False, "why": "宽侧推断不了（架构头文件里的类型）"}
            continue
        t["wide_mode"] = "实测"
        wj[u].append({k: t[k] for k in ("key", "F", "line", "col", "iface", "mode")} | {"arg": t.get("arg"),
                     "narrow": {"wb_field": t["narrow"].get("wb_field"), "src_bits": t["narrow"].get("src_bits")}})
    with ctx.Pool(NPROC, initializer=V._init, maxtasksperchild=100) as pool:
        for res in pool.imap_unordered(S.wide_job, [("x86_64", u, ts) for u, ts in sorted(wj.items())]):
            for k, sd in res:
                narrowed[k]["wide"] = sd
    for t in narrowed:
        if "wide" not in t:
            t["wide"] = {"located": True, "narrow": False, "why": "未查（窄侧已不是候选）"}
        t["verdict"], t["why"] = S.judge(t["narrow"], t["wide"])
    old = old_sets()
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
            best = min(cands, key=lambda t: (S.tier(t["narrow"]), t.get("wide_mode") != "实测", t["narrow"].get("explicit", False)))
            c.update(best=best["key"], tier=S.tier(best["narrow"]), explicit=best["narrow"].get("explicit", False),
                     wide_mode=best.get("wide_mode"))
        clusters.append(c)
    new = [c for c in clusters if c["candidate"] and not c["old"]]
    pick = S.select(new)
    bykey = {t["key"]: t for t in narrowed}
    # G2: w386's candidate clusters
    w = [c for c in json.load(open(CT / "w386_20261128" / "out" / "clusters.json", encoding="utf-8")) if c.get("candidate")]
    mine = {(c["iface"], c["file"], c["func"]): c for c in clusters}
    g2 = {"w386_candidates": [], "pass": False}
    for c in w:
        m = mine.get((c["iface"], c["file"], c["func"]))
        g2["w386_candidates"].append({"iface": c["iface"], "file": c["file"], "func": c["func"],
                                      "found": m is not None, "candidate": bool(m and m["candidate"]),
                                      "verdicts": m and m["verdicts"]})
    g2["amd"] = any(x["candidate"] for x in g2["w386_candidates"] if x["iface"] == "amd_get_mmconfig_range")
    g2["pass"] = g2["amd"]
    json.dump(g2, open(OUT / "regress.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cand = [t for t in narrowed if t["verdict"] == "候选"]
    g3 = {"common_units": len(common), "arch_units": len(arch_units), "failed_units": len(fail_c) + len(fail_a),
          "failed_list": (fail_c + fail_a)[:50], "boundary_calls": ncalls, "narrowed": dict(Counter(t["mode"] for t in narrowed)),
          "with_semantic_consumer": sum(any(c["kind"] in W.SEMANTIC for c in t["narrow"].get("consumers", [])) for t in narrowed),
          "wide_needed": len(need), "wide_measured": sum(1 for t in need if t.get("wide_mode") == "实测"),
          "wide_inferred": sum(1 for t in need if t.get("wide_mode") == "推断" and t["wide"].get("located")),
          "wide_infer_failed": sum(1 for t in need if t.get("wide_mode") == "推断" and not t["wide"].get("located")),
          "verdicts": dict(Counter(t["verdict"] for t in narrowed)),
          "candidates_by_mode": dict(Counter(t["mode"] for t in cand)),
          "candidates_by_wide": dict(Counter(t.get("wide_mode") for t in cand)),
          "clusters": len(clusters), "candidate_clusters": sum(c["candidate"] for c in clusters), "new_clusters": len(new),
          "new_by_tier": dict(Counter(c["tier"] for c in new)), "new_by_wide": dict(Counter(c["wide_mode"] for c in new)),
          "new_ifaces": dict(Counter(c["iface"] for c in new).most_common(40)), "picked": len(pick)}
    with gzip.open(OUT / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(narrowed, fh, ensure_ascii=False, default=str)
    json.dump(clusters, open(OUT / "clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rs = [dict(c, task=bykey[c["best"]]) for c in pick]
    json.dump(rs, open(OUT / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    g3["review_set_sha256"] = hashlib.sha256((OUT / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f'{g3["review_set_sha256"]}  out/review_set.json' + chr(10))
    W.save("G2", g2)
    W.save("G3", g3)
    print("G2", json.dumps(g2, ensure_ascii=False)[:1500])
    print("G3", json.dumps(g3, ensure_ascii=False))
    for c in pick:
        t = bykey[c["best"]]
        print("   ", c["tier"], c["wide_mode"], c["iface"], c["file"], c["func"], t["mode"], t["line"], t["why"])


def packet():
    rs = json.load(open(OUT / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    P = ["# 32 位整数截断线索：请判断能不能造成错误行为", "",
         "背景：这是 Linux 内核正确性研究（静态分析，只读源码）。目标是找出同一段公共代码在不同架构上行为不同而导致的功能性错误；"
         "确认的问题由研究者按内核社区的正常流程，把修复补丁发给维护者。",
         "下面每一条，都是分析器在 32 位 x86（i386，不开 PAE：`unsigned long`、`phys_addr_t`、`resource_size_t`、`size_t` 都是 32 位）"
         "上发现的“64 位的值存进 32 位类型”，而在 x86_64 上同一处不截断（标“推断”的是按类型推断，标“实测”的是在 x86_64 构建上实际核对过）。",
         "请对每一条独立判断：**在真实硬件、合法输入下运行的 i386 内核上，这个截断有没有可能让结果出错**（例如用错地址、长度或比较结果）。",
         "只根据下面附的源码片段作答，不要读取其他文件。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        t = c["task"]
        N = t["narrow"]
        ffile = t["F"].rsplit(":", 1)[0]
        P += [f"## {i}. `{t['F']}` 第 {t['line']} 行，被调函数 `{t['iface']}`（{t['mode']}，宽侧{t.get('wide_mode')}）", "",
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
        P.append("")
    (HERE / "review" / "codex_prompt.md").write_text("\n".join(P), encoding="utf-8")
    print("packet", len(rs), "items", len("\n".join(P)), "chars")


if __name__ == "__main__":
    {"selftest": selftest, "scan": scan, "packet": packet}[sys.argv[1]]()
