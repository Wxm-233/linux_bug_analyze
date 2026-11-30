"""majeff_20261129: majority vote over the *effects* of arch hook implementations across all arches (criteria b7251450...).
Text level, no build, no LLM. Imports recvreq / recvchk / pathchk read-only. WSL.

    python3 majeff.py fixtures | df | parent <rev12> | recall | g4
"""
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
for d in ("recvreq_20261129", "recvchk_20261129", "pathchk_20261129"):
    sys.path.insert(0, str(CT / d))
import recvreq as R    # noqa: E402
import recvchk as RC   # noqa: E402
import pathchk as PC   # noqa: E402

GIT = R.GIT
DF = R.DF
OUT = HERE / "out"
WORK = Path("/root/work/majeff")
NOT_KERNEL = re.compile(r"/boot/|/vdso|/purgatory/|/realmode/|^drivers/firmware/efi/libstub/|^tools/|^scripts/|^Documentation/|^samples/|^usr/")
EXEMPT_CACHE = {"x86", "s390", "um"}
TARGETS = {"7d1d19a11cfb": ("TA", "arch_uprobe_copy_ixol"), "6ca445d8af0e": ("TB", "ftrace_init_nop")}
PARENTS = {"TA": "121f34341d39", "TB": "46cad6cd9b10"}

ICACHE = re.compile(r"icache|^(caches_clean_inval_pou|flushi|sync_icache_aliases|__sync_icache_dcache|flush_icache_range)$")
DCACHE = re.compile(r"dcache|^(flush_cache_\w+|clean_dcache_\w+|dcache_clean_\w+)$")
TLB = re.compile(r"(?=.*tlb)(?=.*(flush|inval))|^(local_flush_tlb_\w+|__tlbi|sfence_vma\w*)$")
BARRIER = re.compile(r"^(smp_mb|smp_wmb|smp_rmb|mb|wmb|rmb|dsb|dmb|isb|RISCV_FENCE|fence|__smp_mb|__mb)$")
CBARRIER = re.compile(r"^barrier$")
ASM_ICACHE = re.compile(r"fence\.i|ic\s+ivau|\bisync\b|\bicbi\b")
CALL_RE = re.compile(r"\b([A-Za-z_]\w*)\s*\(")


def arch_of(rel):
    p = rel.split("/")
    if p[0] == "arch" and len(p) > 2:
        return p[1]
    return None


def keep_file(rel):
    if NOT_KERNEL.search(rel):
        return False
    if rel.startswith("arch/"):
        return True
    return R.layer_of(rel)[0] in ("common", "generic")


# ------------------------------------------------------------------ per-file summary
def top_level_mask(body):
    """positions that are conditional: inside if/else/switch/loops, or after an exiting if"""
    spans = []
    ifs = PC.if_stmts(body)
    for s in ifs:
        end = s["else"][1] if s["else"] else s["then"][1]
        spans.append((s["start"], end))
    for a, b in PC.loops(body):
        spans.append((a, b))
    for m in re.finditer(r"\bswitch\s*\(", body):
        b = R.match_paren(body, m.end() - 1)
        k = body.find("{", b)
        if k > 0:
            spans.append((m.start(), R.match_paren(body, k, "{", "}")))
    exit_at = min([s["start"] for s in ifs if s["else"] is None and PC.exits(body[s["then"][0]:s["then"][1] + 1], False)] + [10 ** 9])
    return lambda off: not any(a <= off <= b for a, b in spans) and off < exit_at


def func_effects(f, raw, params, gl):
    body = f["body"]
    top = top_level_mask(body)
    eff = defaultdict(lambda: [False, []])        # name -> [toplevel_any, lines]
    calls = []

    def add(k, off):
        e = eff[k]
        e[0] = e[0] or top(off)
        e[1].append(off)
    for m in CALL_RE.finditer(body):
        name = m.group(1)
        if name in R.KW:
            continue
        calls.append((name, top(m.start()), m.start()))
        if ICACHE.search(name):
            add("icache 维护", m.start())
        elif DCACHE.search(name):
            add("dcache 维护", m.start())
        if TLB.search(name):
            add("TLB 刷新", m.start())
        if BARRIER.match(name):
            add("内存屏障", m.start())
        if CBARRIER.match(name):
            add("编译器屏障", m.start())
    for m in ASM_ICACHE.finditer(raw):
        add("icache 维护", m.start())
    locs = R.locals_of(body, params)
    for m in re.finditer(r"(?<![\w>.])([A-Za-z_]\w*)\s*->\s*([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*=(?!=)", body):
        if m.group(1) in params:
            add("字段 " + m.group(2), m.start())
    for m in re.finditer(r"(?<![\w>.])\*\s*([A-Za-z_]\w*)\s*=(?!=)", body):
        if m.group(1) in params:
            add("写所指 " + m.group(1), m.start())
    for m in re.finditer(r"(?:^|[;{}]\s*)([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*(?:[+\-|&]?=)(?!=)", body):
        g = m.group(1)
        if g in gl and g not in params and g not in locs:
            add("全局 " + g, m.start(1))
    stripped = re.sub(r"\s+", "", body)
    empty = stripped == "" or bool(re.fullmatch(r"return[^;]*;", stripped))
    return {k: [v[0], v[1]] for k, v in eff.items()}, calls, empty


def scan_file(args):
    root, rel = args
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    P = RC.functions(root, rel)
    if not P:
        return None
    t2, ifs, _ = R.preproc(R.blank(src))
    g, ext, arr, ext_any = RC.globals_of(P["tops"])
    out = []
    for f in P["funcs"]:
        raw = src[f["boff"]:f["boff"] + len(f["body"])]
        hdr = src[max(0, f["boff"] - 300):f["boff"]]
        hdr = re.split(r"[;}]", hdr)[-1]
        lno = f["line"]
        fifs = ifs[lno - 1] if lno - 1 < len(ifs) else []
        weak = "__weak" in hdr
        ifndef = any((kw == "ifndef" and cond.split()[:1] == [f["name"]]) or f"!defined({f['name']})" in cond.replace(" ", "")
                     for kw, cond, neg in fifs)
        eff, calls, empty = func_effects(f, raw, f["params"], g)
        lines = {k: sorted({P["line_of"](f["boff"] + o) for o in v[1]})[:4] for k, v in eff.items()}
        out.append({"name": f["name"], "file": rel, "arch": arch_of(rel), "line": lno, "weak": weak, "ifndef": ifndef,
                    "eff": {k: v[0] for k, v in eff.items()}, "eff_lines": lines,
                    "calls": [(c, tp) for c, tp, _ in calls], "empty": empty, "params": f["params"]})
    return out


def file_list(root, git):
    if git:
        rels = subprocess.run(["git", "-C", str(root), "ls-files", "*.c", "*.h"], capture_output=True, text=True, check=True).stdout.split()
    else:
        rels = [os.path.relpath(os.path.join(dp, f), root).replace("\\", "/") for dp, _, fs in os.walk(root) for f in fs if f.endswith((".c", ".h"))]
    return sorted(r for r in rels if keep_file(r))


# ------------------------------------------------------------------ analysis
def analyse(funcs, root, git):
    by_name = defaultdict(list)
    arch_funcs = defaultdict(dict)          # arch -> name -> [defs]
    common_names, callcount = set(), Counter()
    for f in funcs:
        by_name[f["name"]].append(f)
        if f["arch"]:
            arch_funcs[f["arch"]].setdefault(f["name"], []).append(f)
        else:
            common_names.add(f["name"])
        callcount.update(c for c, _ in f["calls"])

    def effects(f, depth=2, seen=()):
        eff = {k: (v, f["file"] + ":" + str(f["eff_lines"].get(k, [f["line"]])[0])) for k, v in f["eff"].items()}
        for c, tp in f["calls"]:
            if c in common_names and callcount[c] <= 200 and c != f["name"] and (f["arch"] is None or c not in arch_funcs[f["arch"]]):
                k = "调用 " + c
                if k not in eff or (tp and not eff[k][0]):
                    eff[k] = (tp, f["file"] + ":" + str(f["line"]))
            if depth > 0 and f["arch"] and c in arch_funcs[f["arch"]] and c not in seen and c != f["name"]:
                for g in arch_funcs[f["arch"]][c]:
                    for k, (gt, where) in effects(g, depth - 1, seen + (f["name"],)).items():
                        if k.startswith(("字段 ", "写所指 ", "全局 ")):
                            continue                  # writes are only comparable on the hook's own parameters/globals
                        top = tp and gt
                        if k not in eff or (top and not eff[k][0]):
                            eff[k] = (top, where)
        return eff
    cands, hooks = [], 0
    for name, defs in by_name.items():
        archs = {d["arch"] for d in defs if d["arch"]}
        if len(archs) < 3:
            continue
        impls = {}
        for d in defs:
            if d["arch"]:
                impls.setdefault(d["arch"], []).append(d)
            elif d["weak"] or d["ifndef"] or d["file"].startswith("include/asm-generic/"):
                impls.setdefault("通用默认", []).append(d)
        if len(impls) < 3:
            continue
        hooks += 1
        ie = {}
        for a, ds in impls.items():
            m = {}
            for d in ds:
                for k, (tp, where) in effects(d).items():
                    if k not in m or (tp and not m[k][0]):
                        m[k] = (tp, where)
            ie[a] = {"eff": m, "empty": all(d["empty"] for d in ds), "defs": [d["file"] + ":" + str(d["line"]) for d in ds]}
        n = len(ie)
        allk = set().union(*[set(x["eff"]) for x in ie.values()])
        for k in allk:
            have = [a for a in ie if k in ie[a]["eff"]]
            if len(have) / n < 0.6:
                continue
            top_have = [a for a in have if ie[a]["eff"][k][0]]
            for a in ie:
                if a in have:
                    if len(top_have) / n >= 0.6 and not ie[a]["eff"][k][0]:
                        kind = "条件"
                    else:
                        continue
                else:
                    kind = "缺"
                if k.split(" ")[0] in ("icache", "dcache") and a in EXEMPT_CACHE:
                    continue
                cands.append({"hook": name, "effect": k, "kind": kind, "arch": a, "n_impl": n, "have": sorted(have),
                              "have_top": sorted(top_have), "empty": ie[a]["empty"], "defs": ie[a]["defs"],
                              "where_have": {x: ie[x]["eff"][k][1] for x in have[:6]}})
    # dependency for writes (lazy: common callers that read the same field / *arg / global after the call)
    for c in cands:
        if c["effect"].startswith(("字段 ", "写所指 ", "全局 ")):
            c["dep"] = dependency(c, by_name, root, git)
        elif c["effect"].startswith(("icache", "dcache", "TLB", "内存屏障", "编译器屏障")):
            c["dep"] = "类型预定义"
        else:
            c["dep"] = "依赖未查"
    keep = [c for c in cands if c["dep"] not in ("无",)]
    return keep, {"hooks": hooks, "cands_before_dep": len(cands), "cands": len(keep),
                  "by_effect_kind": dict(Counter(c["effect"].split(" ")[0] for c in keep)), "by_kind": dict(Counter(c["kind"] for c in keep))}


def dependency(c, by_name, root, git):
    hook = c["hook"]
    eff = c["effect"]
    defs = [d for d in by_name[hook] if d["params"]]
    params = defs[0]["params"] if defs else []
    hits = grep(root, git, hook)
    for rel in hits:
        if not keep_file(rel) or arch_of(rel):
            continue
        P = PC.parsed(rel) if PC.ROOT[0] == str(root) else RC.functions(str(root), rel)
        if not P:
            continue
        for f in P["funcs"]:
            body = f["body"]
            for m in re.finditer(r"(?<![\w>.])" + re.escape(hook) + r"\s*\(", body):
                b = R.match_paren(body, m.end() - 1)
                if b < 0:
                    continue
                args = R.split_top(body[m.end():b])
                after = body[b:]
                if eff.startswith("全局 "):
                    g = eff[3:]
                    if re.search(r"(?<![\w>.])" + re.escape(g) + r"\b(?!\s*=(?!=))", after):
                        return f"{rel}:{f['name']} 调用后读 {g}"
                    continue
                if eff.startswith("字段 "):
                    fld = eff[3:]
                    for i, a in enumerate(args):
                        a = R.strip_arg(a).lstrip("&")
                        if re.fullmatch(r"[A-Za-z_][\w\.\->]*", a) and re.search(re.escape(a) + r"\s*(->|\.)\s*" + re.escape(fld) + r"\b(?!\s*=(?!=))", after):
                            return f"{rel}:{f['name']} 调用后读 {a}->{fld}"
                    continue
                if eff.startswith("写所指 "):
                    p = eff[4:]
                    if p in params:
                        i = params.index(p)
                        if i < len(args):
                            a = R.strip_arg(args[i])
                            if a.startswith("&"):
                                v = a[1:].strip()
                                if re.fullmatch(r"[A-Za-z_]\w*", v) and re.search(r"(?<![\w>.])" + re.escape(v) + r"\b(?!\s*=(?!=))", after):
                                    return f"{rel}:{f['name']} 调用后读 {v}"
    return "无"


GREP_CACHE = {}


def grep(root, git, name):
    key = (str(root), name)
    if key in GREP_CACHE:
        return GREP_CACHE[key]
    if git:
        r = subprocess.run(["git", "-C", str(root), "grep", "-l", "-w", name, "--", "*.c", "*.h"], capture_output=True, text=True)
        out = r.stdout.split()
    else:
        out = []
        for dp, _, fs in os.walk(root):
            for fn in fs:
                if fn.endswith((".c", ".h")):
                    p = os.path.join(dp, fn)
                    if re.search(r"\b" + re.escape(name) + r"\b", open(p, encoding="utf-8", errors="replace").read()):
                        out.append(os.path.relpath(p, root).replace(os.sep, "/"))
    GREP_CACHE[key] = out
    return out


def scan(root, git, j=16):
    t0 = time.time()
    rels = file_list(root, git)
    with Pool(j) as pool:
        funcs = [f for fs in pool.imap_unordered(scan_file, [(str(root), r) for r in rels], chunksize=64) if fs for f in fs]
    t1 = time.time()
    PC.ROOT[0] = str(root)
    PC.GITMODE[0] = git
    PC.parsed.cache_clear()
    cands, stats = analyse(funcs, root, git)
    stats.update(files=len(rels), funcs=len(funcs), secs={"parse": round(t1 - t0), "analyse": round(time.time() - t1)})
    return cands, stats


def save(tag, cands, stats):
    d = OUT / tag
    d.mkdir(parents=True, exist_ok=True)
    json.dump(cands, open(d / "cands.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(stats, open(d / "stats.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False))


def run_df():
    cands, stats = scan(GIT, True)
    save("df", cands, stats)


def run_parent(rev12):
    full = subprocess.run(["git", "-C", str(GIT), "rev-parse", rev12], capture_output=True, text=True, check=True).stdout.strip()
    d = WORK / rev12
    subprocess.run(["rm", "-rf", str(d)], check=True)
    d.mkdir(parents=True)
    subprocess.run(f"git -C {GIT} archive --format=tar {full} | tar -x -C {d}", shell=True, check=True)
    try:
        cands, stats = scan(d, False)
    finally:
        subprocess.run(["rm", "-rf", str(d)], check=True)       # 跑完就删
    stats["export_removed"] = not d.exists()
    save(rev12, cands, stats)


def recall():
    res = {}
    for fx, (tid, hook) in TARGETS.items():
        p = OUT / PARENTS[tid] / "cands.json"
        if not p.exists():
            res[tid] = {"missing": True}
            continue
        c = json.load(open(p, encoding="utf-8"))
        hit = [x for x in c if x["hook"] == hook and x["arch"] == "riscv" and x["effect"].startswith("icache")]
        res[tid] = {"fix": fx, "parent": PARENTS[tid], "hook": hook, "hit": bool(hit), "rows": hit[:3],
                    "same_hook_rows": [{k: x[k] for k in ("effect", "kind", "arch", "have")} for x in c if x["hook"] == hook][:8]}
    json.dump(res, open(OUT / "recall.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v.get("hit") for k, v in res.items()}), json.dumps(res, ensure_ascii=False)[:3000])


def g4():
    PC.g4.__globals__  # noqa: B018
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    res = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "pass": head == DF and not st,
           "at": time.strftime("%F %T")}
    p = HERE / "g4.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(res)
    json.dump(d, open(p, "w"), indent=1)
    print(res)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    step = sys.argv[1]
    if step == "fixtures":
        sys.path.insert(0, str(HERE))
        import fixtures as FX
        FX.main(sys.modules[__name__])
    elif step == "parent":
        run_parent(sys.argv[2])
    else:
        {"df": run_df, "recall": recall, "g4": g4}[step]()
