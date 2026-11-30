"""anyver_20261129: run the official output chain on any kernel version. Earlier rounds are imported read-only; only their
path / version constants are overridden (criteria 二). WSL.

    python3 anyver.py <rev> cc              compile databases from the five build trees      -> WV/cc_<b>.json
    python3 anyver.py <rev> avail           config symbols (allyesconfig + real .config)    -> WV/config_symbols.json
    python3 anyver.py <rev> pp <b> [-j N]   preprocessed line maps                          -> WV/lines_<b>.pkl.gz
    python3 anyver.py <rev> layer           relative layering                               -> WV/{funcs,edges}.json.gz
    python3 anyver.py <rev> cmpA            regression of segment A against /root/work/covgap (df only)
"""
import gzip
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
GIT = Path("/root/repos/linux")
DF = "df2908090cda368b01ff43709f51890076c56157"
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
ARCH = {"riscv": "riscv", "arm64": "arm64", "x86_64": "x86_64", "arm": "arm", "powerpc": "powerpc"}
PROF = {"riscv": "wide2", "x86_64": "wide2", "arm64": "widemte2", "arm": "widearm2", "powerpc": "wide2"}
COMMONL = ("公共层", "公共层-配置差异", "公共层（部分架构）", "公共层（体内架构配置）")
for d in ("widebuild_20261125", "layerbound_20261124", "covgap_20261125", "bres_20261125", "task3_20261125", "task4_20261125"):
    sys.path.insert(0, str(CT / d))


class Ver:
    def __init__(self, rev):
        self.full = subprocess.run(["git", "-C", str(GIT), "rev-parse", rev], capture_output=True, text=True, check=True).stdout.strip()
        self.r12 = self.full[:12]
        self.wv = Path("/root/work/anyver") / self.r12
        self.out = HERE / "out" / self.r12
        self.tree = f"/root/work/kbuild/trees/{self.r12}_{{}}_{{}}"
        self.wv.mkdir(parents=True, exist_ok=True)
        self.out.mkdir(parents=True, exist_ok=True)

    def tree_of(self, b):
        return Path(self.tree.format(b, PROF[b]))

    @property
    def src(self):
        """criteria 二: source of this version = the riscv build tree's own src (not the /root/repos/linux work tree)"""
        return self.tree_of("riscv") / "src"


def log_time(v, step, t0):
    p = v.out / "times.json"
    d = json.load(open(p)) if p.exists() else {}
    d[step] = round(time.time() - t0)
    json.dump(d, open(p, "w"), indent=1)


# ------------------------------------------------------------------ segment A
def cc(v):
    for b in BUILDS:
        t = v.tree_of(b)
        r = subprocess.run(["python3", str(t / "src/scripts/clang-tools/gen_compile_commands.py"), "-d", str(t / "out"),
                            "-o", str(v.wv / f"cc_{b}.json")], capture_output=True, text=True)
        n = len(json.load(open(v.wv / f"cc_{b}.json"))) if (v.wv / f"cc_{b}.json").exists() else 0
        print("cc", b, "entries", n, "rc", r.returncode, flush=True)


def ensure_avail(v):
    """allyesconfig trees: df reuses layerbound5's (as covgap did); other versions get their own (config only)"""
    for b in BUILDS:
        dst = v.wv / f"avail_{b}"
        if dst.exists():
            continue
        if v.full == DF:
            os.symlink(f"/root/work/layerbound5/avail_{b}", dst)
            continue
        dst.mkdir()
        ka = {"x86_64": "x86_64", "arm64": "arm64", "riscv": "riscv", "arm": "arm", "powerpc": "powerpc"}[b]
        r = subprocess.run(["make", "-C", str(v.src), f"O={dst}", f"ARCH={ka}", "LLVM=1", "allyesconfig"], capture_output=True, text=True)
        print("allyesconfig", b, "rc", r.returncode, flush=True)


def l5(v):
    import layer5 as L5
    L5.W5, L5.PROF, L5.HERE, L5.BUILDS, L5.TREE = v.wv, PROF, v.out, BUILDS, v.tree
    return L5


def avail(v):
    ensure_avail(v)
    l5(v).avail()


def pp(v, b, j):
    l5(v).pp(b, j)


def layer(v):
    import layer_c as Lm
    Lm.W, Lm.HERE, Lm.BUILDS, Lm.SRC = v.wv, v.out / "layer_c_out", BUILDS, v.src
    Lm.HERE.mkdir(exist_ok=True)
    Lm.main()


def _lines(p):
    d = pickle.load(gzip.open(p, "rb"))
    return {"files": {k: zlib.decompress(x) for k, x in d["files"].items()}, "units": d["units"], "failed": sorted(d["failed"]),
            "includers": d.get("includers")}


def _jz(p):
    return json.load(gzip.open(p, "rt"))


def cmpA(v):
    ref = Path("/root/work/covgap")
    res = {}
    res["cc"] = {b: json.load(open(v.wv / f"cc_{b}.json")) == json.load(open(ref / f"cc_{b}.json")) for b in BUILDS}
    res["config_symbols"] = json.load(open(v.wv / "config_symbols.json")) == json.load(open(ref / "config_symbols.json"))
    res["lines"] = {}
    for b in BUILDS:
        a, r = _lines(v.wv / f"lines_{b}.pkl.gz"), _lines(ref / f"lines_{b}.pkl.gz")
        same = a == r
        info = {"same": same}
        if not same:
            info["files_only_new"] = sorted(set(a["files"]) - set(r["files"]))[:10]
            info["files_only_ref"] = sorted(set(r["files"]) - set(a["files"]))[:10]
            info["files_diff"] = sorted(k for k in set(a["files"]) & set(r["files"]) if a["files"][k] != r["files"][k])[:10]
            info["units"] = (a["units"], r["units"])
            info["failed"] = (len(a["failed"]), len(r["failed"]))
            info["includers_same"] = a["includers"] == r["includers"]
        res["lines"][b] = info
    for n in ("funcs.json.gz", "edges.json.gz"):
        a, r = _jz(v.wv / n), _jz(ref / n)
        res[n] = a == r
        if a != r and isinstance(a, list):
            res[n + "_len"] = (len(a), len(r))
    json.dump(res, open(v.out / "cmpA.json", "w"), indent=1, default=str)
    print(json.dumps(res, default=str)[:3000])


# ------------------------------------------------------------------ shadow case_taxonomy (criteria 二)
# Earlier rounds read some reference files at run time through their module-level CT (e.g. the old eight-engine table
# outfmt_20261124/tables/df2908090cda.json, or task4_20261125/out/table.json as evid's replay reference). For a version
# the shadow CT is a directory of symlinks to every real round directory, except that those reference files point to
# this version's own outputs. On df they point to the original files, which makes the df run a test of the mechanism.
SHADOW = {  # path inside CT -> function(v) giving this version's file
    "outfmt_20261124/tables/df2908090cda.json": lambda v: v.out / "oldtable" / "table.json",
    "task4_20261125/out/table.json": lambda v: v.out / "out" / "table.json",
    "task4_20261125/out/compare_table.json": lambda v: v.out / "out" / "compare_table.json",
    "task4_20261125/result.json": lambda v: v.out / "result.json",
    "task4_20261125/t3/result.json": lambda v: v.out / "t3" / "result.json",
    "evid_20261126/out/tasks.json.gz": lambda v: v.out / "cls3wire" / "evid" / "out" / "tasks.json.gz",
    "cls3wire_20261128/out/table.json": lambda v: v.out / "cls3wire" / "out" / "table.json",
}


def shadow(v):
    d = v.wv / "ct"
    if d.exists():
        return d
    old = v.out / "oldtable" / "table.json"
    if v.full == DF and not old.exists():           # df's own old eight-engine table is the original file
        old.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(CT / "outfmt_20261124" / "tables" / "df2908090cda.json", old)
    d.mkdir()
    over = {k: f(v) for k, f in SHADOW.items()}
    tops = {k.split("/")[0] for k in over}
    for e in CT.iterdir():
        if e.name not in tops:
            os.symlink(e, d / e.name)
    for top in tops:
        _mirror(CT / top, d / top, top, over)
    return d


def _mirror(src, dst, rel, over):
    dst.mkdir()
    for e in src.iterdir():
        r = f"{rel}/{e.name}"
        if r in over:
            os.symlink(over[r] if v_is_other(over[r], e) else e, dst / e.name)
        elif any(k.startswith(r + "/") for k in over):
            _mirror(e, dst / e.name, r, over)
        else:
            os.symlink(e, dst / e.name)


def v_is_other(target, orig):
    """always this version's own output: evid's replay gate (replay == reference) must compare a version with itself, and
    on df the original task4 table carries record-order-dependent evidence samples (see cmpB_content.json)"""
    return True


CURRENT = [None]


# ------------------------------------------------------------------ segment B
def bres(v, j):
    import bres_w as Bm
    Bm.WB, Bm.PROF, Bm.HERE, Bm.COMMONL, Bm.BUILDS = v.wv, PROF, v.out / "bres_out", COMMONL, BUILDS
    Bm.FXROOT = CT / "bres_20261125" / "fixtures"
    Bm.SRC, Bm.TREE, Bm.REV = v.src, v.tree, v.full
    Bm.HERE.mkdir(exist_ok=True)
    Bm.run(j)


def _t3mod(v):
    import task3 as T
    T.WB, T.REV, T.SRC, T.CT = v.wv, v.full, v.src, shadow(v)
    if v.full == DF:
        T.EC_FILE, T.EC_DIR = Path("/root/work/ec_cache/r10/df/df.json"), Path("/root/work/ec_cache/r10/df/df2908090cda")
    else:
        T.EC_FILE, T.EC_DIR = Path(f"/root/work/ec_cache/r10/{v.r12}/{v.r12}.json"), Path(f"/root/work/ec_cache/r10/{v.r12}/{v.r12}")
    return T


def t3(v):
    T = _t3mod(v)
    T.HERE = v.out / "t3"
    T.HERE.mkdir(exist_ok=True)
    T.run()


def _t4mod(v):
    T3 = _t3mod(v)
    import task4 as T4
    T4.T3 = T3
    T3.WB = v.wv                                        # task4 sets T3.WB = /root/work/task4 on import
    T4.W, T4.REV, T4.CT, T4.HERE = v.wv, v.full, shadow(v), v.out
    return T4


def task4(v):
    T4 = _t4mod(v)
    T4.T3.HERE = v.out / "t3"
    T4.run()


def _cmp_json(a, b):
    try:
        x, y = json.load(open(a, encoding="utf-8")), json.load(open(b, encoding="utf-8"))
    except OSError as e:
        return f"missing: {e}"
    return x == y


def cmpB(v):
    res = {"records": {}}
    for b in BUILDS:
        x, y = _jz(v.wv / f"rec_{b}.json.gz"), _jz(Path("/root/work/task4") / f"rec_{b}.json.gz")
        res["records"][b] = {"same": x == y, "n": (len(x), len(y))}
    ref = CT / "task4_20261125"
    for rel in ("t3/out/cands.json", "out/table.json", "out/compare_table.json"):
        res[rel] = _cmp_json(v.out / rel, ref / rel)
    for rel in ("t3/result.json", "result.json"):
        x, y = json.load(open(v.out / rel, encoding="utf-8")), json.load(open(ref / rel, encoding="utf-8"))
        res[rel] = {k: x.get(k) == y.get(k) for k in sorted(set(x) | set(y))}
    res["records_total"] = sum(r["n"][0] for r in res["records"].values())
    json.dump(res, open(v.out / "cmpB.json", "w"), indent=1, default=str)
    print(json.dumps(res, default=str)[:3000])


# ------------------------------------------------------------------ segment C
def _wire(v):
    T4 = _t4mod(v)
    for d in ("cls3wire_20261128", "evid_20261126", "outfmt_20261124"):
        sys.path.insert(0, str(CT / d))
    import evid as E
    E.CT = shadow(v)
    import wire as Wm
    Wm.HERE = v.out / "cls3wire"
    Wm.RES_PATH = Wm.HERE / "result.json"
    Wm.REC, Wm.CT = v.wv, shadow(v)
    (Wm.HERE / "out").mkdir(parents=True, exist_ok=True)
    return Wm, E, T4


def wire(v):
    Wm, E, T4 = _wire(v)
    Wm.table()
    Wm.tasks()


def prove(v):
    _t4mod(v)
    sys.path.insert(0, str(CT / "p1xvprove_20261128"))
    import p1xvprove as P
    D = P.D
    D.SRC, D.REV = v.src, v.full
    if hasattr(D, "REC"):
        D.REC = v.wv
    P.REC, P.CT, P.HERE = v.wv, shadow(v), v.out / "p1xvprove"
    P.HERE.mkdir(exist_ok=True)
    P.run()


def official(v):
    sys.path.insert(0, str(CT / "official_20261128"))
    import build as Ob
    Ob.WIRE, Ob.PROVE, Ob.HERE = v.out / "cls3wire" / "out", v.out / "p1xvprove" / "out", v.out / "official"
    Ob.HERE.mkdir(exist_ok=True)
    Ob.main()


def cls2(v):
    """cls2 also reads the human review ledger, review clusters, task cards and the analysis-set score of cls3wire. Those are
    df review artefacts: on df they come from the original cls3wire directory; other versions have none (round 2)."""
    sys.path.insert(0, str(CT / "cls2_20261128"))
    import cls2 as C2
    C2.OFF = v.out / "official" / "out"
    C2.HERE = v.out / "cls2"
    C2.OUT = C2.HERE / "out"
    C2.OUT.mkdir(parents=True, exist_ok=True)
    if v.full != DF:
        raise SystemExit("cls2 needs df review artefacts; for other versions stop at the official table (round 2)")
    C2.run()


def evid4(v):
    sys.path.insert(0, str(CT / "evid4_20261128"))
    import evid4 as E4
    E4.TABLE, E4.CARDS = v.out / "cls2" / "out" / "table.json", v.out / "cls2" / "out" / "cards"
    E4.PROOF = v.out / "p1xvprove" / "out" / "proved.json"
    E4.HERE = v.out / "evid4"
    E4.OUT = E4.HERE / "out"
    E4.OUT.mkdir(parents=True, exist_ok=True)
    E4.run()


def cmpC(v):
    pairs = [("cls3wire/out/table.json", "cls3wire_20261128/out/table.json"),
             ("p1xvprove/out/proved.json", "p1xvprove_20261128/out/proved.json"),
             ("official/out/table.json", "official_20261128/out/table.json"),
             ("cls2/out/table.json", "cls2_20261128/out/table.json"),
             ("evid4/out/table.json", "evid4_20261128/out/table.json")]
    res = {}
    for a, b in pairs:
        try:
            x, y = json.load(open(v.out / a, encoding="utf-8")), json.load(open(CT / b, encoding="utf-8"))
        except OSError as e:
            res[a] = {"error": str(e)}
            continue
        xr = x["rows"] if isinstance(x, dict) and "rows" in x else x
        yr = y["rows"] if isinstance(y, dict) and "rows" in y else y
        dk = {}
        if isinstance(xr, list) and isinstance(yr, list):
            for p, q in zip(xr, yr):
                if isinstance(p, dict) and isinstance(q, dict):
                    for k in set(p) | set(q):
                        if p.get(k) != q.get(k):
                            dk[k] = dk.get(k, 0) + 1
        res[a] = {"identical": x == y, "n": [len(xr), len(yr)] if isinstance(xr, list) else None, "diff_keys": dk}
    json.dump(res, open(v.out / "cmpC.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, ensure_ascii=False)[:3000])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    v = Ver(a[0])
    CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    j = int(a[a.index("-j") + 1]) if "-j" in a else 10
    if step == "pp":
        pp(v, a[2], j)
        step = f"pp_{a[2]}"
    elif step == "bres":
        bres(v, j)
    else:
        {"cc": cc, "avail": avail, "layer": layer, "cmpA": cmpA, "t3": t3, "task4": task4, "cmpB": cmpB,
         "wire": wire, "prove": prove, "official": official, "cls2": cls2, "evid4": evid4, "cmpC": cmpC}[step](v)
    log_time(v, step, t0)
