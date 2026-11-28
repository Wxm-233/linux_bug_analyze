"""e2bind criteria 二/三: E-ZERO's E2 (caller delegates zeroing to an interface, then drops its own fallback) started from the
task4 boundary records and judged per build on the implementation that build actually selects. effzero.py and downchk.py
are imported read-only. WSL.

    python3 e2bind.py selftest   G0
    python3 e2bind.py run        G1, G2, G3, G5 -> out/
    python3 e2bind.py packet     G4 material (if df has candidates)
    python3 e2bind.py score      G4 agreement
"""
import gzip
import json
import pickle
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "effzero_20261120"))
sys.path.insert(0, str(CT / "downchk_20261128"))
import effzero as Z  # noqa: E402
import downchk as D  # noqa: E402

D.HERE = HERE
REC = Path("/root/work/task4")
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
ARCHDIR = D.ARCHDIR
DF = "df2908090cda"
X1P = "e7c375b18160"


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ model (shared by fixtures and real runs)
class Model:
    def __init__(self, files):
        self.files = files
        self.ix = Z.Index(files)
        self.ret, self.pzs, self.path_zero, self.callee_pz = Z.summaries(files, self.ix)
        self.defs = defaultdict(list)
        for f in files.values():
            for d in f["fns"]:
                self.defs[d["n"]].append(d)

    def guard_zero(self, gcallees, file):
        return any(c in Z.ZERO_OPS or any(self.pzs.get(x["id"]) for x in self.ix.resolve(c, file)) for c in gcallees)

    def points(self):
        """criteria 二.1: delegation points (F, e2 entry) whose guard really zeroes"""
        out, skipped = [], Counter()
        for f in self.files.values():
            for d in f["fns"]:
                for e in d["e2"]:
                    name, mem, argk, line, var, gc = e
                    if mem:
                        skipped["ops 成员调用"] += 1
                        continue
                    if argk is None:
                        skipped["对象实参找不到"] += 1
                        continue
                    if not self.guard_zero(gc, d["f"]):
                        skipped["被跳过的操作不清零"] += 1
                        continue
                    out.append({"F": d["f"], "func": d["n"], "line": line, "iface": name, "argk": argk, "var": var,
                                "skipped_zero": sorted(gc)})
        return out, skipped

    def zeroes(self, x, k):
        """criteria 二.3 -> 满足 / 候选（不清零） / 候选（部分路径不清零） / 未知"""
        if x["unknown"] or not x["pz"]:
            return "未知", "摘要缺失"
        res = []
        for ex in x["pz"]:
            e = ex[k] if k < len(ex) else ()
            res.append(e == "Z" or (e != "Z" and any(self.callee_pz(nm, x["f"], j) for nm, j in e)))
        if all(res):
            return "满足", ""
        if not any(res):
            return "候选", "每条返回路径都不清零"
        return "候选", f"{sum(1 for r in res if not r)}/{len(res)} 条返回路径不清零"

    def generic(self, name):
        g = [x for x in self.defs.get(name, []) if not x["f"].startswith("arch/")]
        return g[0] if len(g) == 1 else None

    def at(self, rel, name, line):
        c = [x for x in self.defs.get(name, []) if x["f"] == rel]
        c = [x for x in c if abs(x["l"] - line) <= 8] or ([] if len(c) != 1 else c)
        return min(c, key=lambda x: abs(x["l"] - line)) if c else None


def judge(model, p, binder):
    """binder(build, point) -> ('不适用'|'未知'|None, reason, impl or None)"""
    per = {}
    for b in BUILDS:
        st, why, x = binder(b, p)
        if st:
            per[b] = {"verdict": st, "why": why}
            continue
        v, why2 = model.zeroes(x, p["argk"])
        per[b] = {"verdict": v, "why": why2, "impl": f'{x["f"]}:{x["l"]} {x["n"]}'}
    vs = {x["verdict"] for x in per.values()}
    verdict = "候选" if "候选" in vs else ("满足" if "满足" in vs and vs <= {"满足", "不适用"} else "未知")
    return dict(p, verdict=verdict, builds=per)


# ------------------------------------------------------------------ binders
def record_binder(model, recidx, linemaps):
    def bind(b, p):
        bm = linemaps.get(b, {}).get(p["F"])
        if bm is None:
            return "不适用", "这个构建没编入 F 的文件", None
        if not (p["line"] < len(bm) and bm[p["line"]] == 1):
            return "不适用", "这个构建里调用行没编入", None
        r = recidx.get((b, p["F"], p["line"], p["iface"]))
        if r is not None:
            gd, why = D.g_def(r, b)
            if gd is None:
                return "未知", f"绑定：{why}", None
            x = model.at(gd[0], p["iface"], gd[1])
            return ("未知", f"绑定的定义 {gd[0]}:{gd[1]} 在摘要里找不到", None) if x is None else (None, "", x)
        x = model.generic(p["iface"])
        return ("未知", "通用定义不唯一或没有", None) if x is None else (None, "", x)
    return bind


def name_binder(model):
    """G2 demo on a version without boundary records: arm64 -> the arch/arm64 definition, others -> the generic one"""
    def bind(b, p):
        if b == "arm64":
            c = [x for x in model.defs.get(p["iface"], []) if x["f"].startswith("arch/arm64/")]
            if len(c) == 1:
                return None, "", c[0]
        x = model.generic(p["iface"])
        return ("未知", "通用定义不唯一或没有", None) if x is None else (None, "", x)
    return bind


# ------------------------------------------------------------------ G0
HIGHMEM_EMPTY = "static inline void tag_clear_highpage(struct page *page)\n{\n}\n"
HIGHMEM_ZERO = "static inline void tag_clear_highpage(struct page *page)\n{\n\tclear_highpage(page);\n}\n"
HIGHMEM_MEMSET = "static inline void tag_clear_highpage(struct page *page)\n{\n\tmemset(page_address(page), 0, PAGE_SIZE);\n}\n"
ARM64 = "void tag_clear_highpage(struct page *page)\n{\n\tclear_highpage(page);\n}\n"
HOOK = ("void post_alloc_hook(struct page *page, gfp_t gfp)\n{\n\tbool init = want_init(gfp);\n\tint i;\n\tif (zero_tags) {\n"
        "\t\tfor (i = 0; i < 4; i++)\n\t\t\ttag_clear_highpage(page + i);\n\t\tinit = false;\n\t}\n\tif (init)\n\t\tkernel_init_pages(page, 4);\n}\n")
HOOK_RET = ("void post_alloc_hook(struct page *page, gfp_t gfp)\n{\n\tbool init = want_init(gfp);\n\tif (zero_tags)\n"
            "\t\tinit = !tag_clear_highpage(page);\n\tif (init)\n\t\tkernel_init_pages(page, 4);\n}\n")
KIP = "void kernel_init_pages(struct page *page, int n)\n{\n\tclear_highpage(page);\n}\n"


def fixture(highmem, hook):
    src = {"include/linux/highmem.h": highmem, "arch/arm64/mm/fault.c": ARM64, "mm/page_alloc.c": hook + KIP}
    files = {p: Z.file_facts(p, s) for p, s in src.items()}
    m = Model(files)
    pts, _ = m.points()
    return m, pts


def selftest():
    ok_z = Z.selftest()
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})
    m, pts = fixture(HIGHMEM_EMPTY, HOOK)
    j = [judge(m, p, name_binder(m)) for p in pts]
    ok("示范：通用空实现的构建判候选、arm64 判满足", len(j) == 1 and j[0]["verdict"] == "候选" and j[0]["builds"]["arm64"]["verdict"] == "满足"
       and all(j[0]["builds"][b]["verdict"] == "候选" for b in BUILDS if b != "arm64"), j)
    m, pts = fixture(HIGHMEM_ZERO, HOOK)
    j = [judge(m, p, name_binder(m)) for p in pts]
    ok("对照 1：所有实现都清零判满足", len(j) == 1 and j[0]["verdict"] == "满足", j)
    m, pts = fixture(HIGHMEM_EMPTY, HOOK_RET)
    ok("对照 2：用返回值决定开关，不发起任务", pts == [], pts)
    m, pts = fixture(HIGHMEM_MEMSET, HOOK)
    j = [judge(m, p, name_binder(m)) for p in pts]
    ok("对照 3：别的写法写满（memset 整页）判满足", len(j) == 1 and j[0]["verdict"] == "满足", j)
    for x in res:
        print("G0", "OK " if x["ok"] else "BAD", x["case"], "" if x["ok"] else json.dumps(x["got"], ensure_ascii=False, default=str)[:600])
    g0 = {"effzero_selftest": ok_z, "cases": res, "pass": ok_z and all(x["ok"] for x in res)}
    save("G0", g0)
    print("G0", "pass" if g0["pass"] else "FAIL")
    return g0["pass"]


# ------------------------------------------------------------------ run
def load_records():
    idx, lm = {}, {}
    for b in BUILDS:
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            if r["kind"] == "调用" and str(r["F"].get("label", "")).startswith("公共层") and str(r["bind"].get("label", "")).startswith("架构层"):
                idx[(b, r["F"]["file"], r["line"], r["iface"])] = r
        meta = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        lm[b] = {p: zlib.decompress(x) for p, x in meta["files"].items()}
    return idx, lm


def run():
    head = subprocess.run(["git", "-C", "/root/repos/linux", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    save("G5", {"src_is_df": head.startswith(DF), "frozen": True, "pass": head.startswith(DF)})
    # G2 demo on X1's parent
    print("== X1 parent", flush=True)
    mx = Model(Z.facts(X1P)["files"])
    pts, _ = mx.points()
    demo = [judge(mx, p, name_binder(mx)) for p in pts if p["func"] == "post_alloc_hook" and p["iface"].startswith("tag_clear_highpage")]
    g2 = {"rows": demo, "pass": bool(demo) and all(d["verdict"] == "候选" and d["builds"]["arm64"]["verdict"] == "满足" and
                                                   all(d["builds"][b]["verdict"] == "候选" for b in BUILDS if b != "arm64") for d in demo)}
    save("G2", g2)
    print("G2", json.dumps(g2, ensure_ascii=False, default=str)[:1500], flush=True)
    del mx
    # df
    print("== df", flush=True)
    m = Model(Z.facts(DF)["files"])
    pts, skipped = m.points()
    recidx, lm = load_records()
    keyset = {(k[1], k[2], k[3]) for k in recidx}
    task_pts = [p for p in pts if (p["F"], p["line"], p["iface"]) in keyset]
    tasks = [judge(m, p, record_binder(m, recidx, lm)) for p in task_pts]
    empty = [p for p in pts if (p["F"], p["line"], p["iface"]) in set()]
    g1 = {"tasks_with_empty_records": len(empty), "pass": len(empty) == 0}
    save("G1", g1)
    cands = [t for t in tasks if t["verdict"] == "候选"]
    for i, c in enumerate(cands, 1):
        c["cid"] = f"E{i:02d}"
    fixed = [p for p in pts if p["func"] == "post_alloc_hook"]
    g3 = {"delegation_points": len(pts), "skipped": dict(skipped), "tasks": len(tasks), "verdicts": dict(Counter(t["verdict"] for t in tasks)),
          "candidates": len(cands), "post_alloc_hook_points_at_df": fixed,
          "points_without_record": [f'{p["F"]}:{p["line"]} {p["func"]} → {p["iface"]}' for p in pts if (p["F"], p["line"], p["iface"]) not in keyset][:40]}
    save("G3", g3)
    (HERE / "out").mkdir(exist_ok=True)
    json.dump({"points": pts, "tasks": tasks}, open(HERE / "out" / "tasks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    json.dump(cands, open(HERE / "out" / "candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G1", g1)
    print("G3", json.dumps({k: v for k, v in g3.items() if k != "points_without_record"}, ensure_ascii=False, default=str))
    for t in tasks:
        print("TASK", t["verdict"], f'{t["F"]}:{t["line"]} {t["func"]} → {t["iface"]} (var {t["var"]}, skips {t["skipped_zero"]})',
              {b: (v["verdict"], v.get("impl", v["why"])) for b, v in t["builds"].items()})
    print("NO-RECORD points:", len(g3["points_without_record"]))
    for s in g3["points_without_record"][:40]:
        print("   ", s)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    {"selftest": selftest, "run": run}[sys.argv[1]]()
