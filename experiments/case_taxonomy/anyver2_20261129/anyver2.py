"""anyver2_20261129: one analysis-set parent end to end through the official chain (criteria 二). Imports round 1's anyver
read-only; adds the version-specific inputs (old eight-engine table from drive, empty EC), drops the df-only row-number gates,
stops at the official table, scores against fix_funcs, cleans the build trees. WSL.

    python3 anyver2.py <rev> avail | oldtable | segA | bres | t3 | task4 | wire | prove | official | score | g2 | clean
"""
import gzip
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyver_20261129"))
import anyver as AV  # noqa: E402

AV.HERE = HERE                                    # outputs of this round go to anyver2_20261129/out/<rev12>
GIT, DF = AV.GIT, AV.DF
POS = "eed9a328aa1a"                              # criteria 一: the analysis-set positive of the pilot


# ------------------------------------------------------------------ criteria 二.3: empty EC for versions without EC caches
def ec_stub(v):
    d = v.wv / "ec_stub"
    d.mkdir(exist_ok=True)
    (d / "ec.json").write_text(json.dumps({"cands": [], "note": "anyver2: 该版本没有 EC 整版结果，EC 记为缺失"}))
    (d / "laws.json").write_text("{}")
    (d / "deviations.json").write_text("[]")
    return d


_t3mod_orig = AV._t3mod


def _t3mod(v):
    T = _t3mod_orig(v)
    if v.full != DF:
        d = ec_stub(v)
        T.EC_FILE, T.EC_DIR = d / "ec.json", d
    return T


AV._t3mod = _t3mod                                 # _t4mod / _wire call it through the module


# ------------------------------------------------------------------ criteria 二.2: old eight-engine table from drive
def oldtable(v):
    sys.path.insert(0, str(CT / "drive_20261125"))
    import drive as D
    D.HERE = v.out / "drive_here"                   # logs / checks stay in this round
    (D.HERE / "logs").mkdir(parents=True, exist_ok=True)
    man, rows = D.scan(v.full, generate=False, out_root=v.out / "drive")
    src = v.out / "drive" / v.r12 / "table.json"
    dst = v.out / "oldtable" / "table.json"
    dst.parent.mkdir(exist_ok=True)
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    os.symlink(src, dst)
    print("oldtable rows", len(rows), "engines", {e: x["state"] for e, x in man["engines"].items()})


# ------------------------------------------------------------------ criteria 二.4: df-only gates
G1_BUGS = '"G1_bugs_ok": all(x["ok"] for x in n_res["G1"])}'
G1_NA = '"G1_bugs_ok": "不适用（df 已确认缺陷的检查，非 df 版本）"}'


def wire(v):
    """amendment 1: on other versions evid's G1_bugs_ok (df confirmed bugs present) is not applicable. evid.run is re-defined
    in evid's own namespace from its source with that one line replaced; the file on disk is not changed."""
    import inspect
    import textwrap
    Wm, E, T4 = AV._wire(v)
    if v.full != DF:
        src = textwrap.dedent(inspect.getsource(E.run))
        assert src.count(G1_BUGS) == 1, "evid.run changed: G1_bugs_ok line not found exactly once"
        exec(compile(src.replace(G1_BUGS, G1_NA), E.__file__, "exec"), E.__dict__)
    Wm.table()
    Wm.tasks()


def prove(v):
    AV._t4mod(v)
    sys.path.insert(0, str(CT / "p1xvprove_20261128"))
    import p1xvprove as P
    D = P.D
    D.SRC, D.REV = v.src, v.full
    if hasattr(D, "REC"):
        D.REC = v.wv
    P.REC, P.CT, P.HERE = v.wv, AV.shadow(v), v.out / "p1xvprove"
    if v.full != DF:
        P.CONF_ROWS = ()
    P.HERE.mkdir(exist_ok=True)
    P.run()


def official(v):
    sys.path.insert(0, str(CT / "official_20261128"))
    import build as Ob
    Ob.WIRE, Ob.PROVE, Ob.HERE = v.out / "cls3wire" / "out", v.out / "p1xvprove" / "out", v.out / "official"
    if v.full != DF:
        Ob.CONF = ()
        # amendment 2: drop the three df counts from G1/G2; every structural condition stays
        import inspect
        import textwrap
        src = textwrap.dedent(inspect.getsource(Ob.main))
        for a, b in (("len(rows) - len(removed_nos) == 223", "len(rows) - len(removed_nos)"),
                     ('len(out) == 6524 and not mism', "not mism"),
                     ('g2["changed"] == len(proved) == 62', 'g2["changed"] == len(proved)')):
            assert src.count(a) == 1, f"official build.main changed: {a!r} not found exactly once"
            src = src.replace(a, b)
        exec(compile(src, Ob.__file__, "exec"), Ob.__dict__)
    Ob.HERE.mkdir(exist_ok=True)
    Ob.main()


# ------------------------------------------------------------------ criteria 二.6: score
def score(v):
    s = json.load(open(CT / "heldout2_20261119" / "set_analysis.json", encoding="utf-8"))
    it = next(x for x in s["positives"] if x["commit"].startswith(POS))
    names = {fn for _, fn in it.get("fix_funcs", [])}

    def hits(rows, label):
        h = [{k: r.get(k) for k in ("no", "engine", "check", "file", "line", "func", "sig")} for r in rows if r.get("func") in names]
        return {"table": label, "rows": len(rows), "hit": bool(h), "hits": h[:10]}

    def rows_of(p):
        x = json.load(open(p, encoding="utf-8"))
        return x["rows"] if isinstance(x, dict) and "rows" in x else (x.get("six_engines", []) + x.get("round3_engines", []) if isinstance(x, dict) else x)
    res = {"positive": it["commit"][:12], "fix": it["fixes"], "fix_funcs": sorted(names), "version": v.full,
           "official": hits(rows_of(v.out / "official" / "out" / "table.json"), "official 主表"),
           "task4": hits(rows_of(v.out / "out" / "table.json"), "task4 主表"),
           "compare": hits(rows_of(v.out / "out" / "compare_table.json"), "task4 对照表"),
           "oldtable": hits(rows_of(v.out / "oldtable" / "table.json"), "旧八引擎表")}
    json.dump(res, open(v.out / "score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False)[:3000])


# ------------------------------------------------------------------ criteria 三 G2: no df content
def g2(v):
    res = {}
    revs = set()
    samp = []
    rng = random.Random(20261129)
    for b in AV.BUILDS:
        R = json.load(gzip.open(v.wv / f"rec_{b}.json.gz", "rt"))
        revs |= {r.get("rev") for r in R}
        samp += rng.sample(R, 4)
    res["record_revs"] = sorted(x for x in revs if x)
    bad = []
    for r in samp:
        f, ln = r["F"]["file"], r["line"]
        try:
            n = len(subprocess.run(["git", "-C", str(GIT), "show", f"{v.full}:{f}"], capture_output=True, text=True, check=True).stdout.split("\n"))
            ok = ln <= n
        except subprocess.CalledProcessError:
            ok = False
        if not ok:
            bad.append(f"{f}:{ln}")
    res["sample"] = len(samp)
    res["sample_not_in_version_source"] = bad
    leak = []
    for p in list(v.wv.glob("cc_*.json")) + [v.out / "official" / "out" / "table.json", v.out / "out" / "table.json"]:
        if p.exists() and "df2908090cda_" in p.read_text(errors="replace"):
            leak.append(str(p))
    res["df_tree_paths_in_outputs"] = leak
    res["pass"] = res["record_revs"] == [v.full] and not bad and not leak
    json.dump(res, open(v.out / "g2.json", "w"), indent=1)
    print(json.dumps(res))


# ------------------------------------------------------------------ criteria 二.7: clean
def clean(v):
    before = shutil.disk_usage("/").free
    gone = []
    for b in AV.BUILDS:
        t = v.tree_of(b)
        if t.exists() and v.full != DF:
            shutil.rmtree(t)
            gone.append(str(t))
    after = shutil.disk_usage("/").free
    res = {"removed_trees": gone, "free_before_gb": round(before / 2**30, 1), "free_after_gb": round(after / 2**30, 1)}
    json.dump(res, open(v.out / "clean.json", "w"), indent=1)
    print(res)


def segA(v):
    AV.cc(v)
    AV.ensure_avail(v)
    AV.l5(v).avail()
    for b in AV.BUILDS:
        AV.pp(v, b, 12)
    AV.layer(v)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step == "bres":
        AV.bres(v, 12)
    else:
        {"segA": segA, "oldtable": oldtable, "t3": AV.t3, "task4": AV.task4, "wire": wire, "prove": prove,
         "official": official, "score": score, "g2": g2, "clean": clean}[step](v)
    AV.log_time(v, step, t0)
