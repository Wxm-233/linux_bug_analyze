"""ecany (evalec criteria 一): EC archive for any revision in one go, from the same code the parent archives came from.
Imports ecarm64_20261124/ec10.py read-only and calls its patch() (the process state recall7 ran in). WSL, root.

    python3 ecany.py variants <rev>         -> /root/work/ecver/<rev12>/cfg_* via ecpud_20261123/mkvariants3.sh
    python3 ecany.py archive <rev>          -> v10/any_<rev12>/<rev12> (fresh mine) + r10/p_<rev12> (refuses to overwrite)
    python3 ecany.py repro [<rev>]          -> G0: fresh run of an archived parent (default 9160cffd45ee) into any_<rev12>, compared
                                               with r10/p_<rev12>; writes g0.json
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "ecarm64_20261124"))
KSRC = "/root/repos/linux"
VER = Path("/root/work/ecver")
V10, R10 = Path("/root/work/ec_cache/v10"), Path("/root/work/ec_cache/r10")


def r12_of(rev):
    return subprocess.run(["git", "-C", KSRC, "rev-parse", "--short=12", rev], capture_output=True, text=True, check=True).stdout.strip()


def ensure_src(r12):
    w = VER / r12 / "src"
    if not (w / "Makefile").exists():
        shutil.rmtree(w, ignore_errors=True)
        w.mkdir(parents=True)
        p1 = subprocess.Popen(["git", "-C", KSRC, "archive", r12], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", str(w)], stdin=p1.stdout, check=True)
        p1.wait()


def drop_src(r12):
    shutil.rmtree(VER / r12 / "src", ignore_errors=True)


def variants(rev):
    r12 = r12_of(rev)
    t0 = time.time()
    r = subprocess.run(["bash", str(CT / "ecpud_20261123" / "mkvariants3.sh"), r12], capture_output=True, text=True)
    st = (VER / r12 / "status.txt").read_text() if (VER / r12 / "status.txt").exists() else ""
    ok = sorted(ln.split()[0] for ln in st.splitlines() if " ok " in f"{ln} ")
    bad = sorted(ln for ln in st.splitlines() if ln and not ln.startswith("secs") and " ok " not in f"{ln} ")
    res = {"rev": r12, "rc": r.returncode, "ok": ok, "n_ok": len(ok), "not_ok": bad, "secs": round(time.time() - t0)}
    print("VARIANTS", json.dumps(res, ensure_ascii=False), flush=True)
    return res


def _ec():
    import ec10
    ec10.patch()
    import ec5
    return ec10, ec10.ec4, ec5


def archive(rev, vtag=None, rtag=None, overwrite_ok=False):
    r12 = r12_of(rev)
    vtag = vtag or f"any_{r12}"
    rtag = rtag or f"p_{r12}"
    if (R10 / rtag).exists() and not overwrite_ok:
        raise SystemExit(f"refuse: {R10 / rtag} exists")
    ec10, ec4, ec5 = _ec()
    ensure_src(r12)
    t0 = time.time()
    shutil.rmtree(V10 / vtag, ignore_errors=True)
    (V10 / vtag).mkdir(parents=True)
    res = ec4.pipeline(vtag, r12, None)
    ec5.R5 = R10
    P = ec5.revote(V10 / vtag / r12, rtag, r12)
    drop_src(r12)
    out = {"rev": r12, "vtag": vtag, "rtag": rtag, "builds": res["builds"], "laws_v10": res["laws"], "devs_v10": res["deviations"],
           "laws": P["laws"], "deviations": P["deviations"], "cands": len(P["cands"]), "secs": round(time.time() - t0),
           "archive": str(R10 / rtag / f"{rtag}.json")}
    print("ARCHIVE", json.dumps(out, ensure_ascii=False), flush=True)
    return out, P


def repro(rev="9160cffd45ee"):
    r12 = r12_of(rev)
    orig = json.load(open(R10 / f"p_{r12}" / f"p_{r12}.json"))
    out, P = archive(r12, vtag=f"any_{r12}", rtag=f"any_{r12}")
    import ec5
    ko = sorted(ec5.key(c) for c in orig["cands"])
    kn = sorted(ec5.key(c) for c in P["cands"])
    lo = set(json.load(open(R10 / f"p_{r12}" / r12 / "laws.json")))
    ln = set(json.load(open(R10 / f"any_{r12}" / r12 / "laws.json")))
    res = {"rev": r12, "orig": {"laws": orig["laws"], "deviations": orig["deviations"], "cands": len(ko)},
           "fresh": {"laws": P["laws"], "deviations": P["deviations"], "cands": len(kn), "builds": out["builds"], "secs": out["secs"]},
           "cands_same": ko == kn, "only_orig": [k for k in ko if k not in kn], "only_fresh": [k for k in kn if k not in ko],
           "laws_same": lo == ln, "laws_only_orig": len(lo - ln), "laws_only_fresh": len(ln - lo)}
    res["pass"] = res["cands_same"] and res["laws_same"]
    json.dump(res, open(HERE / "g0.json", "w"), indent=1, ensure_ascii=False, default=str)
    print("G0", json.dumps({k: v for k, v in res.items() if k not in ("only_orig", "only_fresh")}, ensure_ascii=False, default=str))
    print("only_orig", res["only_orig"][:10], "only_fresh", res["only_fresh"][:10])


if __name__ == "__main__":
    sys.setrecursionlimit(100000)
    cmd = sys.argv[1]
    if cmd == "variants":
        variants(sys.argv[2])
    elif cmd == "archive":
        archive(sys.argv[2])
    elif cmd == "repro":
        repro(*sys.argv[2:3])
