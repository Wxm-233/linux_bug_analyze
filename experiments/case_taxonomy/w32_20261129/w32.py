"""w32_20261129: the truncation scan (w386am rules + wscan's fit_guard / const_source) on four more 32-bit builds:
arm32 (multi_v7, no LPAE), mips32 (malta), ppc32 (pmac32), rv32 (closure_20261108_rv32_abi). WSL.

    python3 w32.py selftest
    python3 w32.py scan <arm32|mips32|ppc32|rv32>     -> out/<build>/
    python3 w32.py merge                              -> out/merged.json, out/review_set.json (frozen)
    python3 w32.py packet                             -> review/codex_prompt.md
"""
import gzip
import hashlib
import json
import multiprocessing as mp
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "wscan_20261128"))
import wscan as X  # noqa: E402   (wires fit_guard / const_source into widthscan's side_of / wb_summary)

G, C, S, W, V, A = X.G, X.C, X.S, X.W, X.V, X.A
CI, K, TK = W.CI, W.K, W.TK
ROOT = V.ROOT
SEED = 20261129
NPROC = 10
BUILDS32 = {"arm32": ("/root/work/w32/arm32", "arm"), "mips32": ("/root/work/w32/mips32", "mips"),
            "ppc32": ("/root/work/w32/ppc32", "powerpc"), "rv32": ("/root/work/boundary_build/closure_20261108_rv32_abi", "riscv")}
ARCHDIR = None


def redirect(d):
    d.mkdir(parents=True, exist_ok=True)
    for m in (W, S, V, A, G, C, X):
        m.HERE = d
    for m in (S, V, A):
        m.OUT = d


redirect(HERE)
_lb = G.long_bits
G.long_bits = lambda U: 32 if U.build in BUILDS32 else _lb(U)


class BArch(V.B386):
    def __init__(self, name):
        path, arch = BUILDS32[name]
        self.b, self.dir, self.arch = name, Path(path), arch
        self.cc = json.load(open(self.dir / "compile_commands.json"))
        self.by_rel = {e["file"][len(ROOT):]: e for e in self.cc if e["file"].startswith(ROOT)}

    def unit(self, u):
        e = self.by_rel[u]
        return W.Unit(self.b, e["file"], W.X.cmd_args(e), e["directory"], ROOT)

    def deps(self, u):
        d, f = u.rsplit("/", 1) if "/" in u else ("", u)
        try:
            t = (self.dir / d / f".{f[:-2]}.o.cmd").read_text(errors="replace")
        except OSError:
            return []
        return sorted({m for m in re.findall(re.escape(ROOT) + r"([\w./+-]+\.h)", t) if not m.startswith("arch/")})

    def config(self):
        c = (self.dir / ".config").read_text(errors="replace")
        return {k: bool(re.search(rf"^CONFIG_{k}=y", c, re.M)) for k in
                ("64BIT", "32BIT", "ARM_LPAE", "PHYS_ADDR_T_64BIT", "ARCH_DMA_ADDR_T_64BIT", "XPA", "PPC32", "MMU")}


def is_boundary(U, callee):
    """w386am's rule with arch/x86/ replaced by this build's arch directory"""
    if callee is None:
        return False
    loc = callee.location.file
    if loc is not None and U.rel(loc).startswith(ARCHDIR):
        return True
    d = callee.get_definition()
    if d is not None:
        return d.location.file is not None and U.rel(d.location.file).startswith(ARCHDIR)
    return callee.spelling in V.ARCHDEF


def setup(name):
    global ARCHDIR
    B = BArch(name)
    ARCHDIR = f"arch/{B.arch}/"
    V.B = B
    V.is_boundary = is_boundary
    cfg = B.config()
    S.PHYS_BITS[name] = 64 if cfg["PHYS_ADDR_T_64BIT"] else 32
    return B, cfg


def _init_common(ad):
    V.ARCHDEF = ad


def common_job(job):
    r = A.common_job(job)
    for t in r["tasks"]:
        t["narrow"]["build"] = V.B.b                       # w386's common_job labels write-backs "i386"
    return r


# ------------------------------------------------------------------ selftest (G0, G1)
def selftest():
    X.selftest()
    g0 = json.load(open(HERE / "result.json", encoding="utf-8"))["G0"]
    rng = random.Random(SEED)
    parse = {}
    for name in BUILDS32:
        try:
            B, cfg = setup(name)
        except OSError as e:
            parse[name] = {"error": str(e)}
            continue
        common = sorted(u for u in B.by_rel if u.endswith(".c") and not u.startswith(V.SKIP))
        sample = rng.sample(common, min(30, len(common)))
        bad = []
        for u in sample:
            try:
                U = B.unit(u)
                if not U.funcs and not list(U.tu.cursor.get_children()):
                    bad.append(u)
            except CI.TranslationUnitLoadError:
                bad.append(u)
        parse[name] = {"units": len(B.by_rel), "common": len(common), "sample": len(sample), "failed": bad,
                       "rate": round(len(bad) / max(1, len(sample)), 3), "config": cfg, "pass": len(bad) <= 0.1 * len(sample)}
        print(name, parse[name], flush=True)
    n0 = sum(len(common_job(j)["tasks"]) for j in [])
    W.save("G0", {"wscan": g0, "parse": parse, "pass": g0["pass"] and all(p.get("pass") for p in parse.values())})
    W.save("G1", {"tasks_from_empty": n0, "pass": n0 == 0})
    print("G0", g0["pass"], {k: v.get("pass") for k, v in parse.items()}, "G1", n0 == 0)


# ------------------------------------------------------------------ scan (G2 per build)
def old_sets():
    old = A.old_sets()                                   # widthscan main/compare tables + widthscan/w386 candidates
    for p in [CT / "w386am_20261128" / "out" / "clusters.json"] + [CT / "wscan_20261128" / "out" / m / "clusters.json" for m in X.MODES]:
        try:
            for c in json.load(open(p, encoding="utf-8")):
                if c.get("candidate"):
                    old.add((c["file"], c["func"]))
        except OSError:
            pass
    return old


def scan(name):
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(W.SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    d = HERE / "out" / name
    redirect(d)
    W.save("G4", {"src_is_df": head == W.REV, "pass": head == W.REV})
    t0 = time.time()
    B, cfg = setup(name)
    S.init_builds(list(W.WIDES))
    units = sorted(u for u in B.by_rel if u.endswith(".c"))
    arch_units = [u for u in units if u.startswith(ARCHDIR)]
    common = [u for u in units if not u.startswith(V.SKIP)]
    ctx = mp.get_context("fork")
    ad, fail_a = {}, []
    with ctx.Pool(NPROC, maxtasksperchild=100) as pool:
        for u, res in pool.imap_unordered(A.arch_job, arch_units):
            if res is None:
                fail_a.append(u)
                continue
            for k, v in res.items():
                ad.setdefault(k, v)
    json.dump(ad, open(d / "archdefs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(name, cfg, "arch units", len(arch_units), "external funcs", len(ad), "with writeback", sum(1 for v in ad.values() if v["wbs"]), flush=True)
    owner, deps = {}, {}
    for u in common:
        deps[u] = B.deps(u)
        for h in deps[u]:
            if h not in owner or u < owner[h]:
                owner[h] = u
    jobs = [(u, sorted(h for h in deps[u] if owner.get(h) == u)) for u in common]
    rows, fail_c, ncalls = [], [], 0
    with ctx.Pool(NPROC, initializer=_init_common, initargs=(ad,), maxtasksperchild=100) as pool:
        for i, r in enumerate(pool.imap_unordered(common_job, jobs, chunksize=4)):
            if r["state"] != "ok":
                fail_c.append(r["unit"])
            ncalls += r.get("calls", 0)
            rows += [t for t in r["tasks"] if t["narrow"].get("narrow")]
            if i % 500 == 0:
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
    wj = defaultdict(list)
    for t in need:
        ffile, fname = t["F"].rsplit(":", 1)
        hit = None
        for wb in W.WIDES:
            Xb = S.BUILDS[wb]
            if Xb.compiled(ffile, t["line"]):
                u = ffile if ffile.endswith(".c") and ffile in Xb.by_rel else Xb.unit_for(ffile, fname, False)
                if u is not None:
                    hit = (wb, u)
                    break
        if hit is None:
            inf = t.get("infer")
            t["wide_mode"] = "推断"
            t["wide"] = dict(inf, located=True, inferred=True) if inf else {"located": False, "why": "宽侧推断不了（架构头文件里的类型）"}
            continue
        t["wide_mode"] = "实测:" + hit[0]
        wj[hit].append({k: t[k] for k in ("key", "F", "line", "col", "iface", "mode")} | {"arg": t.get("arg"),
                       "narrow": {"wb_field": t["narrow"].get("wb_field"), "src_bits": t["narrow"].get("src_bits")}})
    with ctx.Pool(NPROC, maxtasksperchild=100) as pool:
        for res in pool.imap_unordered(S.wide_job, [(wb, u, ts) for (wb, u), ts in sorted(wj.items())]):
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
            best = min(cands, key=lambda t: (S.tier(t["narrow"]), not str(t.get("wide_mode", "")).startswith("实测"),
                                             t["narrow"].get("explicit", False)))
            c.update(best=best["key"], tier=S.tier(best["narrow"]), explicit=best["narrow"].get("explicit", False),
                     wide_mode=best.get("wide_mode"))
        clusters.append(c)
    new = [c for c in clusters if c["candidate"] and not c["old"]]
    cand = [t for t in narrowed if t["verdict"] == "候选"]
    g2 = {"build": name, "config": cfg, "phys_bits": S.PHYS_BITS[name], "common_units": len(common), "arch_units": len(arch_units),
          "failed_units": len(fail_c) + len(fail_a), "failed_list": (fail_c + fail_a)[:30], "boundary_calls": ncalls,
          "narrowed": dict(Counter(t["mode"] for t in narrowed)),
          "with_semantic_consumer": sum(any(c["kind"] in W.SEMANTIC for c in t["narrow"].get("consumers", [])) for t in narrowed),
          "proved_by_new_checks": sum(1 for t in narrowed if (t["narrow"].get("upper_bound") or {}).get("kind", "").startswith(("反证：已有可表示性", "反证：值只来自常量"))
                                      or str((t["narrow"].get("reach") or {}).get("verdict", "")).startswith(("反证：已有可表示性", "反证：值只来自常量"))),
          "wide_needed": len(need), "wide_modes": dict(Counter(str(t.get("wide_mode")).split(":")[0] for t in need)),
          "verdicts": dict(Counter(t["verdict"] for t in narrowed)), "candidates_by_mode": dict(Counter(t["mode"] for t in cand)),
          "clusters": len(clusters), "candidate_clusters": sum(c["candidate"] for c in clusters), "new_clusters": len(new),
          "new_ifaces": dict(Counter(c["iface"] for c in new).most_common(30)), "seconds": round(time.time() - t0)}
    with gzip.open(d / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(narrowed, fh, ensure_ascii=False, default=str)
    json.dump(clusters, open(d / "clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    W.save("G2", g2)
    print("G2", json.dumps(g2, ensure_ascii=False), flush=True)


# ------------------------------------------------------------------ merge + freeze (G2 merged, G3 set)
def merge():
    redirect(HERE)
    S.SEED = SEED
    allc = defaultdict(list)
    for name in BUILDS32:
        p = HERE / "out" / name / "clusters.json"
        if not p.exists():
            continue
        T = {t["key"]: t for t in json.load(gzip.open(HERE / "out" / name / "tasks.json.gz", "rt", encoding="utf-8"))}
        for c in json.load(open(p, encoding="utf-8")):
            if c["candidate"] and not c["old"]:
                allc[(c["iface"], c["file"], c["func"])].append(dict(c, build=name, task=T[c["best"]]))
    merged = []
    for k, cs in sorted(allc.items()):
        best = min(cs, key=lambda c: (c["tier"], not str(c.get("wide_mode", "")).startswith("实测"), c["explicit"]))
        merged.append(dict(best, builds=sorted(c["build"] for c in cs)))
    pick = S.select(merged)
    json.dump(merged, open(HERE / "out" / "merged.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    json.dump(pick, open(HERE / "out" / "review_set.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    sha = hashlib.sha256((HERE / "out" / "review_set.json").read_bytes()).hexdigest()
    (HERE / "review_set_sha256.txt").write_text(f"{sha}  out/review_set.json\n")
    g = {"merged_new": len(merged), "by_iface": dict(Counter(c["iface"] for c in merged).most_common(40)),
         "by_tier": dict(Counter(c["tier"] for c in merged)), "by_nbuilds": dict(Counter(len(c["builds"]) for c in merged)),
         "by_build": dict(Counter(b for c in merged for b in c["builds"])), "picked": len(pick), "review_set_sha256": sha}
    W.save("G2_merged", g)
    print(json.dumps(g, ensure_ascii=False))
    for c in pick:
        t = c["task"]
        N = t["narrow"]
        print("   ", c["tier"], c["builds"], c["iface"], t["F"], t["line"], t["mode"], N.get("src_text"), "->", N.get("dst_type"), "|", c.get("wide_mode"))


def packet():
    rs = json.load(open(HERE / "out" / "review_set.json", encoding="utf-8"))
    (HERE / "review").mkdir(exist_ok=True)
    P = ["# 32 位整数截断线索：请判断能不能造成错误行为", "",
         "背景：这是 Linux 内核正确性研究（静态分析，只读源码）。目标是找出同一段公共代码在不同架构上行为不同而导致的功能性错误；"
         "确认的问题由研究者按内核社区的正常流程，把修复补丁发给维护者。",
         "下面每一条，都是分析器在某个 32 位构建（arm32 = arm 不开 LPAE，mips32 = malta，ppc32 = pmac32，rv32 = riscv 32 位；"
         "这些构建上 `unsigned long`、`size_t`、`phys_addr_t`、`resource_size_t` 都是 32 位）上发现的“64 位的值存进 32 位类型”，"
         "而在 64 位构建上同一处不截断（标“推断”的是按类型推断，标“实测”的是在 64 位构建上实际核对过）。",
         "请对每一条独立判断：**在真实硬件、合法输入下运行的对应 32 位内核上，这个截断有没有可能让结果出错**（例如用错地址、长度或比较结果）。",
         "只根据下面附的源码片段作答，不要读取其他文件。每条回答一行：`编号：可能 / 不可能 / 说不清 —— 一句理由`。", ""]
    for i, c in enumerate(rs, 1):
        t = c["task"]
        N = t["narrow"]
        ffile = t["F"].rsplit(":", 1)[0]
        P += [f"## {i}. `{t['F']}` 第 {t['line']} 行，被调函数 `{t['iface']}`（{t['mode']}；构建：{', '.join(c['builds'])}；宽侧{c.get('wide_mode')}）", "",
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
    a = sys.argv[1:]
    if a[0] == "scan":
        scan(a[1])
    else:
        {"selftest": selftest, "merge": merge, "packet": packet}[a[0]]()
