"""mutreg_20261126 (plan10 round 2): analyzer regression set from line-preserving mechanical mutations of df.
WSL. Engines, task3/task4 and their caches are imported read-only; mutated commits live in a --shared clone.

    python3 mutreg.py setup              clone /root/repos/linux -> /root/work/mutreg/repo (shared, no checkout)
    python3 mutreg.py gen                -> mutants.json (generator: criteria 一 + amendment 1)
    python3 mutreg.py run ID [ID ...]    -> /root/work/mutreg/out/<ID>.json.gz   (ID "base" / "base2" = no mutation)
    python3 mutreg.py g0b ID             full riscv re-extraction with the mutant, vs incremental
    python3 mutreg.py score              -> result.json, suite.json
"""
import gzip
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
W = Path("/root/work/mutreg")
REPO2 = W / "repo"
for d in ("task3_20261125", "task4_20261125", "bres_20261125", "covgap_20261125"):
    sys.path.insert(0, str(CT / d))
import task4 as T4  # noqa: E402
T3 = T4.T3
G, O = T3.G, T3.O
C = sys.modules["p1check"]
DF = T4.REV
WT4 = T4.W
BUILDS = T4.BUILDS
PROF = {"riscv": "wide2", "x86_64": "wide2", "arm64": "widemte2", "arm": "widearm2", "powerpc": "wide2"}
COMMONL = ("公共层", "公共层-配置差异", "公共层（部分架构）", "公共层（体内架构配置）")
SEED = 20261126
EXIT = re.compile(r"\b(return|continue|goto|break)\b")
GUARD = re.compile(r"if\s*\(\s*!\s*(pte|pmd|pud)_present\(\s*([^()]+?)\s*\)\s*\)")
ORDTOK = re.compile(r"\b(HPAGE_PMD_ORDER|PMD_ORDER|HPAGE_PUD_ORDER|PUD_ORDER)\b")


def git2(*a, inp=None, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run(["git", "-C", str(REPO2), *a], input=inp, capture_output=True, text=True, env=e, check=True).stdout.strip()


# ------------------------------------------------------------------ setup / generator
def setup():
    W.mkdir(exist_ok=True)
    if not REPO2.exists():
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", "/root/repos/linux", str(REPO2)], check=True)
    print("repo", git2("rev-parse", DF))


def active_lines():
    import pickle
    import zlib
    act = {}
    for b in BUILDS:
        with gzip.open(WT4 / f"lines_{b}.pkl.gz", "rb") as fh:
            files = pickle.load(fh)["files"]
        for f, z in files.items():
            if f.startswith("mm/") or f == "fs/proc/task_mmu.c":
                bm = zlib.decompress(z)
                prev = act.get(f)
                act[f] = bm if prev is None else bytes(max(x, y) for x, y in zip(prev.ljust(len(bm), b"\0"), bm.ljust(len(prev), b"\0")))
    return act


def gen():
    E = json.load(gzip.open(WT4 / "funcs.json.gz", "rt"))
    funcs = [e for e in E if e["kind"] == "func" and e["builds"] and e["label"] in COMMONL and
             ((e["file"].startswith("mm/") and e["file"].endswith(".c")) or e["file"] == "fs/proc/task_mmu.c")]
    files = sorted({e["file"] for e in funcs})
    src = C.cat_files(DF, files)
    act = active_lines()
    L, X = T4.xv_load()
    p1set = set(T3.P1_NAMES)
    xvset = set(X.NAMES["MG"]) - p1set
    fam_of = {**{a: "P1" for a in p1set}, **{a: "XV" for a in xvset}}
    sites = defaultdict(list)
    for e in funcs:
        lines = src.get(e["file"], "").split("\n")
        body = lines[e["start"] - 1:e["end"]]
        bm = act.get(e["file"], b"")
        seen_fam = set()
        for gi, gl in enumerate(body):
            m = GUARD.search(gl)
            if not m:
                continue
            g = e["start"] + gi
            if not (EXIT.search(gl) or (gi + 1 < len(body) and EXIT.search(body[gi + 1]))):
                continue
            lv, V = m.group(1), m.group(2)
            ident = re.match(r"\**\s*([A-Za-z_]\w*)", V)
            if not ident:
                continue
            name = ident.group(1)
            assign = re.compile(r"\b" + re.escape(name) + r"\s*=(?!=)")
            for ci in range(gi + 1, len(body)):
                cl = body[ci]
                for a in sorted(set(re.findall(r"\b([a-z_0-9]+)\s*\(\s*" + re.escape(V) + r"\s*\)", cl))):
                    fam = fam_of.get(a)
                    if not fam or fam in seen_fam:
                        continue
                    pres = sum(len(re.findall(r"_present\(\s*" + re.escape(V) + r"\s*\)", x)) for x in body[:ci])
                    if pres != 1:                                   # amendment 1.1
                        continue
                    c = e["start"] + ci
                    seen_fam.add(fam)
                    sites[fam].append({"fam": fam, "file": e["file"], "func": e["name"], "start": e["start"], "end": e["end"],
                                       "g": g, "c": c, "level": lv, "V": V, "A": a, "guard_line": gl.strip(),
                                       "call_line": cl.strip(), "active": g < len(bm) and bm[g] == 1})
                if assign.search(cl):                                  # amendment 2: the call line itself may assign V
                    break
        # ORD
        txt = "\n".join(body)
        if txt.count("MAX_PAGECACHE_ORDER") == 1 and ORDTOK.search(txt):        # amendment 1.2
            gi = next(i for i, x in enumerate(body) if "MAX_PAGECACHE_ORDER" in x)
            g = e["start"] + gi
            sites["ORD"].append({"fam": "ORD", "file": e["file"], "func": e["name"], "start": e["start"], "end": e["end"], "g": g,
                                 "c": None, "level": "", "V": "", "A": "", "guard_line": body[gi].strip(), "call_line": "",
                                 "active": g < len(bm) and bm[g] == 1})
    rnd = random.Random(SEED)
    allfiles = sorted({s["file"] for v in sites.values() for s in v})
    rnd.shuffle(allfiles)
    half = set(allfiles[: len(allfiles) // 2])
    muts = []
    batches = {}
    for fam in ("P1", "XV", "ORD"):
        S = sorted(sites[fam], key=lambda s: (s["level"], s["file"], s["g"]))
        rnd.shuffle(S)
        if len(S) < 8:
            batches[fam] = {"dev": S[:6], "acc": [], "note": f"守卫点 {len(S)} 个 < 8，全部放开发批（最多 6 个），验收批样本不足"}
        else:
            batches[fam] = {"dev": [s for s in S if s["file"] in half][:6], "acc": [s for s in S if s["file"] not in half][:6], "note": ""}
        for bt in ("dev", "acc"):
            for s in batches[fam][bt]:
                gl = src[s["file"]].split("\n")[s["g"] - 1]
                if fam == "ORD":
                    brk = gl.replace("MAX_PAGECACHE_ORDER", "64", 1)
                    keep = gl.replace("MAX_PAGECACHE_ORDER", "(MAX_PAGECACHE_ORDER + 0)", 1)
                else:
                    mm_ = re.search(r"!\s*" + s["level"] + r"_present\(", gl)
                    i, j = mm_.start(), mm_.end()
                    depth = 1
                    while depth:
                        depth += {"(": 1, ")": -1}.get(gl[j], 0)
                        j += 1
                    inner = gl[i + 1:j].lstrip()
                    brk = gl[:i] + "!1" + gl[j:]
                    keep = gl[:i] + inner + " == 0" + gl[j:]
                for kind, new in (("break", brk), ("keep", keep)):
                    mid = f"{fam}-{bt}-{len([m for m in muts if m['fam'] == fam])//2:02d}-{kind}"
                    muts.append(dict(s, id=mid, batch=bt, kind=kind, old=gl, new=new))
    # negative controls
    tree = C.git("ls-tree", "-r", "--name-only", DF, "--", "mm").split("\n")
    compiled = set()
    for b in BUILDS:
        root = Path(f"/root/work/kbuild/trees/df2908090cda_{b}_{PROF[b]}/src/")
        for x in json.loads((WT4 / f"cc_{b}.json").read_text()):
            if x["file"].startswith(str(root) + "/"):
                compiled.add(x["file"][len(str(root)) + 1:])
    n1 = None
    for f in sorted(p for p in tree if p.endswith(".c") and p not in compiled):
        t = C.cat_files(DF, [f]).get(f, "").split("\n")
        for i, x in enumerate(t, 1):
            if "return 0;" in x:
                n1 = {"id": "N1-nobuild", "fam": "N", "batch": "neg", "kind": "neg", "file": f, "func": "", "g": i, "c": None,
                      "old": x, "new": x.replace("return 0;", "return 1;", 1), "start": 0, "end": 0, "A": "", "V": ""}
                break
        if n1:
            break
    rec_funcs = set()
    for b in BUILDS:
        for r in json.load(gzip.open(WT4 / f"rec_{b}.json.gz", "rt")):
            rec_funcs.add((r["F"]["file"], r["F"]["name"]))
    n2 = None
    for e in sorted(funcs, key=lambda e: (e["file"], e["start"])):
        if (e["file"], e["name"]) in rec_funcs or e["file"] == (n1 or {}).get("file"):
            continue
        body = src[e["file"]].split("\n")[e["start"] - 1:e["end"]]
        for i, x in enumerate(body):
            if "return 0;" in x and e["file"].startswith("mm/") and e["file"].endswith(".c"):
                n2 = {"id": "N2-norecord", "fam": "N", "batch": "neg", "kind": "neg", "file": e["file"], "func": e["name"],
                      "g": e["start"] + i, "c": None, "old": x, "new": x.replace("return 0;", "return 1;", 1),
                      "start": e["start"], "end": e["end"], "A": "", "V": ""}
                break
        if n2:
            break
    muts += [m for m in (n1, n2) if m]
    # commits
    for m in muts:
        t = C.cat_files(DF, [m["file"]])[m["file"]].split("\n")
        assert t[m["g"] - 1] == m["old"]
        t[m["g"] - 1] = m["new"]
        new = "\n".join(t)
        assert len(t) == len(C.cat_files(DF, [m["file"]])[m["file"]].split("\n"))
        blob = git2("hash-object", "-w", "--stdin", inp=new)
        idx = W / "idx" / m["id"]
        idx.parent.mkdir(exist_ok=True)
        env = {"GIT_INDEX_FILE": str(idx), "GIT_AUTHOR_NAME": "mutreg", "GIT_AUTHOR_EMAIL": "mutreg@localhost",
               "GIT_COMMITTER_NAME": "mutreg", "GIT_COMMITTER_EMAIL": "mutreg@localhost"}
        git2("read-tree", DF, env=env)
        git2("update-index", "--cacheinfo", f"100644,{blob},{m['file']}", env=env)
        tree_ = git2("write-tree", env=env)
        m["commit"] = git2("commit-tree", tree_, "-p", DF, "-m", m["id"], env=env)
        idx.unlink()
    info = {"sites": {f: len(v) for f, v in sites.items()}, "batches": {f: {"dev": len(b["dev"]), "acc": len(b["acc"]), "note": b["note"]}
                                                                         for f, b in batches.items()},
            "files_split": {"dev": len(half), "acc": len(allfiles) - len(half)}, "neg": [m["id"] for m in muts if m["fam"] == "N"]}
    json.dump({"info": info, "mutants": muts}, open(HERE / "mutants.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False))


# ------------------------------------------------------------------ one run (no mutation for base/base2)
MUT = {}


def setup_overrides(m):
    """unsaved_files for libclang + Path.read_bytes for snippets, both for the one mutated file of every build tree"""
    import bres_w as Bm
    Bm.WB, Bm.PROF, Bm.COMMONL, Bm.BUILDS = WT4, PROF, COMMONL, BUILDS
    MUT.clear()
    if m:
        t = C.cat_files(DF, [m["file"]])[m["file"]].split("\n")
        t[m["g"] - 1] = m["new"]
        txt = "\n".join(t)
        for b in BUILDS:
            MUT[f"/root/work/kbuild/trees/df2908090cda_{b}_{PROF[b]}/src/{m['file']}"] = txt
    if not getattr(Bm, "_mutreg", False):
        real_create = Bm.CI.Index.create

        class Idx:
            def __init__(self):
                self.ix = real_create()

            def parse(self, path, args=None, options=0):
                uf = [(k, v) for k, v in MUT.items() if k == path]     # amendment 3: only this file's own buffer
                return self.ix.parse(path, args=args, unsaved_files=uf, options=options)
        Bm.CI.Index.create = staticmethod(lambda: Idx())
        base = type(Path("/"))

        class MP(base):
            def read_bytes(self):
                v = MUT.get(str(self))
                return v.encode() if v is not None else super().read_bytes()
        Bm.Path = MP
        Bm._mutreg = True
    return Bm


def reextract(Bm, recs, m):
    """replace the records of the mutated unit in every build that compiles it; returns per-build comparison"""
    cmp_ = {}
    for b in BUILDS:
        root = f"/root/work/kbuild/trees/df2908090cda_{b}_{PROF[b]}/src/"
        js = [j for j in Bm.jobs(b) if j[1]["file"] == root + m["file"]]
        if not js:
            continue
        Bm.init(b)
        Bm.ARCHCFG = set(json.load(open(WT4 / "config_symbols.json"))["arch_related"])
        _, _, rr, st = Bm.one(js[0])
        if rr is None:
            cmp_[b] = {"ok": False}
            continue
        old = [r for r in recs[b] if r.get("unit") == m["file"]]
        key = lambda r: (r["F"]["file"], r["F"]["name"], r["F"]["start"], r["line"], r["kind"], r["iface"])  # noqa: E731
        cmp_[b] = {"ok": True, "old": len(old), "new": len(rr), "keys_same": Counter(map(key, old)) == Counter(map(key, rr)),
                   "starts_same": {(r["F"]["name"], r["F"]["start"]) for r in old} == {(r["F"]["name"], r["F"]["start"]) for r in rr}}
        recs[b] = [r for r in recs[b] if r.get("unit") != m["file"]] + rr
    return cmp_


def run_one(mid, muts, base_recs):
    m = None if mid.startswith("base") else muts[mid]
    out = W / "out" / f"{mid}.json.gz"
    if out.exists():
        return
    recs = {b: list(v) for b, v in base_recs.items()}
    Bm = setup_overrides(m)
    cmp_ = reextract(Bm, recs, m) if m else {}
    rev = m["commit"] if m else DF
    C.REPO = str(REPO2)
    T3.REV = T4.REV = rev
    T3.load_records = lambda: recs
    cap = {}
    _disp, _ana = T3.dispatch, O.analyze

    def disp_w(r_, *a):
        x = _disp(r_, *a)
        if "d" not in cap and any(r_.values()):
            cap["d"] = x
        return x

    def ana_w(blobs, *a, **k):
        x = _ana(blobs, *a, **k)
        cap["ord"], cap["blobs"] = x[0], set(blobs)
        return x
    T3.dispatch, O.analyze = disp_w, ana_w
    d = W / "t3" / mid
    d.mkdir(parents=True, exist_ok=True)
    T3.HERE = d
    try:
        T3.run()
    finally:
        T3.dispatch, O.analyze = _disp, _ana
    v = {}
    for x in json.load(gzip.open(d / "out" / "p1_verdicts.json.gz", "rt")):
        v["P1|" + "|".join(map(str, x["key"]))] = [x["verdict"], x["why"]]
    byf = {}
    for r in cap["ord"]:
        byf.setdefault((r["file"], r["func"]), r)
    for key in cap["d"][1]:
        row = byf.get(key)
        if row is None:
            vv = ["不适用", "不在页缓存上下文"] if key[0] in cap["blobs"] else ["未知", "文件没被分析"]
        elif row["guarded"]:
            vv = ["满足", "guarded"]
        elif not row["horizontal"]:
            vv = ["不适用", "各架构取值相同"]
        else:
            vv = ["候选", "未受页缓存上限约束"]
        v["ORD|" + "|".join(map(str, key))] = vv
    bodies = T3.body_index()
    I = T4.Idx(recs, bodies)
    L, X = T4.xv_load()
    _, _, per, _, _ = T4.xv_run(I, L, X)
    for key, (vv, why) in per.items():
        v["XV|" + "|".join(map(str, key))] = [vv, why]
    with gzip.open(out, "wt") as fh:
        json.dump({"id": mid, "rev": rev, "reextract": cmp_, "verdicts": v}, fh, ensure_ascii=False)
    print("done", mid, len(v), cmp_, flush=True)


def run(ids):
    sys.setrecursionlimit(20000)
    (W / "out").mkdir(parents=True, exist_ok=True)
    muts = {m["id"]: m for m in json.load(open(HERE / "mutants.json", encoding="utf-8"))["mutants"]}
    base_recs = {b: json.load(gzip.open(WT4 / f"rec_{b}.json.gz", "rt")) for b in BUILDS}
    for mid in ids:
        run_one(mid, muts, base_recs)


def g0b(mid):
    """criteria 三 G0: full riscv re-extraction with the mutant vs stored df records + the incremental unit"""
    from multiprocessing import Pool
    muts = {m["id"]: m for m in json.load(open(HERE / "mutants.json", encoding="utf-8"))["mutants"]}
    m = muts[mid]
    Bm = setup_overrides(m)
    b = "riscv"
    js = Bm.jobs(b)
    full = []
    with Pool(12, initializer=Bm._init_worker, initargs=(b,)) as pool:            # fork: workers inherit the overrides
        for _, unit, rr, _ in pool.imap_unordered(Bm.one, js, chunksize=4):
            if rr is not None:
                full += rr
    old = json.load(gzip.open(WT4 / f"rec_{b}.json.gz", "rt"))
    inc = json.load(gzip.open(W / "out" / f"{mid}.json.gz", "rt"))
    norm = lambda r: json.dumps(r, sort_keys=True, ensure_ascii=False)  # noqa: E731
    o_out = Counter(norm(r) for r in old if r.get("unit") != m["file"])
    f_out = Counter(norm(r) for r in full if r.get("unit") != m["file"])
    Bm.init(b)
    Bm.ARCHCFG = set(json.load(open(WT4 / "config_symbols.json"))["arch_related"])
    root = f"/root/work/kbuild/trees/df2908090cda_{b}_{PROF[b]}/src/"
    _, _, rr, _ = Bm.one([j for j in js if j[1]["file"] == root + m["file"]][0])
    f_in = Counter(norm(r) for r in full if r.get("unit") == m["file"])
    res = {"mutant": mid, "build": b, "outside_unit_identical": o_out == f_out, "outside_n": [sum(o_out.values()), sum(f_out.values())],
           "unit_full_eq_incremental": f_in == Counter(norm(r) for r in rr), "unit_n": [sum(f_in.values()), len(rr)],
           "incremental_run_ok": bool(inc["reextract"].get(b, {}).get("ok"))}
    json.dump(res, open(HERE / "g0b.json", "w"), ensure_ascii=False, indent=1)
    print("G0b", res)


# ------------------------------------------------------------------ scoring (criteria 二, 三)
def load(mid):
    return json.load(gzip.open(W / "out" / f"{mid}.json.gz", "rt"))


def target_key(m):
    if m["fam"] == "P1":
        return f"P1|{m['file']}|{m['func']}|{m['c']}|{m['A']}"
    if m["fam"] == "XV":
        return f"XV|dom|{m['file']}|{m['func']}|{m['c']}|{m['A']}"
    if m["fam"] == "ORD":
        return f"ORD|{m['file']}|{m['func']}"
    return None


def score():
    data = json.load(open(HERE / "mutants.json", encoding="utf-8"))
    muts = data["mutants"]
    b1, b2 = load("base")["verdicts"], load("base2")["verdicts"]
    ev = {}
    for t in json.load(gzip.open(CT / "evid_20261126" / "out" / "tasks.json.gz", "rt")):
        if t["engine"] in ("P1", "ORD", "XV"):
            ev[t["engine"] + "|" + "|".join(map(str, t["key"]))] = t
    g0 = {"base_twice_identical": b1 == b2, "n": len(b1),
          "matches_evid": sum(1 for k, (v, _) in b1.items() if k in ev and ev[k]["old"] == v), "in_evid": sum(1 for k in b1 if k in ev)}
    g0["pass_a"] = g0["base_twice_identical"] and g0["matches_evid"] == g0["in_evid"] == len(b1)
    g0b_ = json.load(open(HERE / "g0b.json")) if (HERE / "g0b.json").exists() else None
    g0["g0b"] = g0b_
    g0["pass"] = g0["pass_a"] and bool(g0b_) and g0b_["outside_unit_identical"] and g0b_["unit_full_eq_incremental"]
    rows = []
    for m in muts:
        p = W / "out" / f"{m['id']}.json.gz"
        if not p.exists():
            rows.append({"id": m["id"], "status": "未运行"})
            continue
        d = load(m["id"])
        v = d["verdicts"]
        diff = sorted(k for k in set(b1) | set(v) if b1.get(k, [None])[0] != v.get(k, [None])[0])
        r = {"id": m["id"], "fam": m["fam"], "batch": m["batch"], "kind": m["kind"], "file": m["file"], "func": m["func"],
             "g": m["g"], "c": m.get("c"), "A": m.get("A"), "old": m["old"].strip(), "new": m["new"].strip(),
             "reextract": d["reextract"], "diff": diff}
        valid, why = True, []
        if m["fam"] != "N":
            if not m.get("active"):
                valid, why = False, why + ["改动行在 5 个构建里都不生效"]
            if not d["reextract"] or not all(x.get("ok") for x in d["reextract"].values()):
                valid, why = False, why + ["重新提取失败或没有编入"]
            elif not all(x.get("starts_same") for x in d["reextract"].values()):
                valid, why = False, why + ["函数起止行变了"]
            tk = target_key(m)
            r["target"] = tk
            before, after = b1.get(tk), v.get(tk)
            r["before"], r["after"] = before, after
            if before is None:
                valid, why = False, why + ["df 上没有目标任务（原先就没有任务）"]
            r["evid_class"] = ev.get(tk, {}).get("class")
        r["valid"], r["invalid_why"] = valid, why
        if m["fam"] == "N":
            r["outcome"] = "负控通过" if not diff else "负控失败"
        elif not valid:
            r["outcome"] = "无效"
        elif after is None:
            r["outcome"] = "任务流失"
        elif m["kind"] == "break":
            r["outcome"] = "原先已报" if before[0] == "候选" else ("命中" if after[0] == "候选" else "未命中")
            r["from_unknown"] = before[0] == "未知" and after[0] == "候选"
        else:
            r["outcome"] = "误翻" if after[0] == "候选" and before[0] != "候选" else "正确"
        r["collateral"] = [k for k in diff if k != r.get("target")]
        rows.append(r)
    tab = {}
    for fam in ("P1", "XV", "ORD"):
        for bt in ("dev", "acc"):
            rs = [r for r in rows if r.get("fam") == fam and r.get("batch") == bt and "outcome" in r]
            br = [r for r in rs if r["kind"] == "break"]
            kp = [r for r in rs if r["kind"] == "keep"]
            vb, vk = [r for r in br if r["valid"]], [r for r in kp if r["valid"]]
            t = {"selected_break": len(br), "selected_keep": len(kp), "valid_break": len(vb), "valid_keep": len(vk),
                 "hit": sum(r["outcome"] == "命中" for r in vb), "already": sum(r["outcome"] == "原先已报" for r in vb),
                 "miss": sum(r["outcome"] == "未命中" for r in vb), "false_flip": sum(r["outcome"] == "误翻" for r in vk),
                 "lost": sum(r["outcome"] == "任务流失" for r in rs), "collateral": sum(len(r["collateral"]) for r in rs),
                 "hit_over_all_selected": f"{sum(r['outcome'] == '命中' for r in br)}/{len(br)}",
                 "from_unknown": sum(bool(r.get("from_unknown")) for r in vb),
                 "by_evid_class": dict(Counter(f"{r['evid_class']}:{r['outcome']}" for r in vb + vk))}
            t["baseline"] = "有" if len(vb) >= 4 and len(vk) >= 4 else f"样本不足（有效破坏 {len(vb)}、有效保持 {len(vk)}，各需 4）"
            tab[f"{fam}-{bt}"] = t
    neg = [r for r in rows if r.get("fam") == "N"]
    g2 = {"neg": {r["id"]: r["outcome"] for r in neg}, "pass": bool(neg) and all(r["outcome"] == "负控通过" for r in neg)}
    expected = {"命中", "正确"}
    suite = [{"id": r["id"], "commit": next(m["commit"] for m in muts if m["id"] == r["id"]), "target": r["target"],
              "expect": "候选" if r["kind"] == "break" else r["before"][0], "kind": r["kind"]}
             for r in rows if r.get("valid") and r.get("outcome") in expected]
    known = [{"id": r["id"], "outcome": r["outcome"], "before": r.get("before"), "after": r.get("after")}
             for r in rows if r.get("valid") and r.get("outcome") not in expected and r.get("fam") != "N"]
    json.dump({"suite": suite, "known_failures": known, "negatives": [r["id"] for r in neg if r["outcome"] == "负控通过"]},
              open(HERE / "suite.json", "w"), ensure_ascii=False, indent=1)
    res = {"G0": g0, "G1_G_scores": tab, "G2": g2, "rows": rows, "suite_n": len(suite), "known_failures_n": len(known)}
    json.dump(res, open(HERE / "result.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"G0": {k: v for k, v in g0.items() if k != "g0b"}, "g0b": g0b_, "G2": g2}, ensure_ascii=False))
    for k, t in tab.items():
        print(k, json.dumps(t, ensure_ascii=False))
    print("suite", len(suite), "known failures", len(known))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    c = sys.argv[1]
    if c == "run":
        run(sys.argv[2:])
    elif c == "g0b":
        g0b(sys.argv[2])
    else:
        {"setup": setup, "gen": gen, "score": score}[c]()
