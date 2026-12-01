"""anyverec_20261130: EC archives wired into the any-version official chain (criteria 3236cfb5...).
Imports anyver3 (and through it anyver2 / anyver) read-only; output goes to anyverec_20261130/out/<rev12>. The only change
is where task3 reads EC from: df as before, a parent version with an EC archive (/root/work/ec_cache/r10/p_<rev12>/) from that
archive, everything else the empty stub with an explicit "缺输入" state. WSL.

    python3 anyverec.py - g0 | g3
    python3 anyverec.py <rev> oldtable | segA | bres | t3 | task4 | wire | prove | official | ecscore | g2 | clean
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyver3_20261129"))
import anyver3 as A3  # noqa: E402

A2, AV = A3.A2, A3.AV
AV.HERE = HERE
A3.HERE = HERE
DF = AV.DF
R10 = Path("/root/work/ec_cache/r10")
EC_CODE = CT / "ecarm64_20261124" / "code_sha256.txt"
_t3mod_base = A2._t3mod_orig                     # anyver's own _t3mod (the one anyver2 wrapped with the stub)


def ec_source(full, r12, root=R10):
    """-> (ec_file, ec_dir, status dict). criteria 一."""
    if full == DF:
        f, d = root / "df" / "df.json", root / "df" / "df2908090cda"
        why = "df 原有接线"
    else:
        f, d = root / f"p_{r12}" / f"p_{r12}.json", root / f"p_{r12}" / r12
        why = "父版本存档"
    st = {"source": str(f), "dir": str(d)}
    if not f.exists():
        return None, None, dict(st, state="缺输入", reason="没有 EC 存档")
    try:
        j = json.load(open(f))
    except Exception as ex:                       # noqa: BLE001
        return None, None, dict(st, state="缺输入", reason=f"存档读不出：{ex}")
    rev = str(j.get("rev", ""))
    if not j.get("ok") or not rev.startswith(r12 if full != DF else "df2908090cda"):
        return None, None, dict(st, state="缺输入", reason=f"存档身份不符：ok={j.get('ok')} rev={rev[:12]}")
    if not (d / "laws.json").exists() or not (d / "deviations.json").exists():
        return None, None, dict(st, state="缺输入", reason="laws.json 或 deviations.json 缺失")
    n = len(j.get("cands", []))
    st.update(state="已跑有候选" if n else "已跑无候选", reason=why, rev=rev, n_cands=n,
              n_laws=j.get("laws"), n_devs=j.get("deviations"),
              engine="ecarm64_20261124/ec10.py", engine_sha=EC_CODE.read_text().split()[0] if EC_CODE.exists() else None)
    return f, d, st


def _t3mod(v):
    T = _t3mod_base(v)
    f, d, st = ec_source(v.full, v.r12)
    if f is None:
        d = A2.ec_stub(v)
        f = d / "ec.json"
    T.EC_FILE, T.EC_DIR = f, d
    v.out.mkdir(parents=True, exist_ok=True)
    json.dump(st, open(v.out / "ec_status.json", "w"), ensure_ascii=False, indent=1)
    return T


AV._t3mod = _t3mod


# ------------------------------------------------------------------ G0: adapter fixtures (no build)
def g0():
    import tempfile
    rows = []
    f, d, st = ec_source(DF, "df2908090cda")
    rows.append(("df 路径不变", f == R10 / "df" / "df.json" and d == R10 / "df" / "df2908090cda", st.get("state")))
    f, d, st = ec_source("4dd7724f02ab" + "0" * 28, "4dd7724f02ab")
    rows.append(("v6.11 用 p_ 存档、有候选 29", f == R10 / "p_4dd7724f02ab" / "p_4dd7724f02ab.json" and st["state"] == "已跑有候选"
                 and st.get("n_cands") == 29, st))
    f, d, st = ec_source("6617da8fb565" + "0" * 28, "6617da8fb565")
    rows.append(("6617 缺输入（没有存档）", f is None and st["state"] == "缺输入" and "没有" in st["reason"], st))
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "p_aaaaaaaaaaaa" / "aaaaaaaaaaaa").mkdir(parents=True)
        json.dump({"ok": True, "rev": "bbbbbbbbbbbb", "cands": [1]}, open(t / "p_aaaaaaaaaaaa" / "p_aaaaaaaaaaaa.json", "w"))
        for n in ("laws.json", "deviations.json"):
            (t / "p_aaaaaaaaaaaa" / "aaaaaaaaaaaa" / n).write_text("{}")
        f, d, st = ec_source("a" * 40, "aaaaaaaaaaaa", root=t)
        rows.append(("rev 不符的伪造存档 → 缺输入", f is None and "身份不符" in st["reason"], st))
    ok = all(r[1] for r in rows)
    for r in rows:
        print("OK " if r[1] else "BAD", r[0], json.dumps(r[2], ensure_ascii=False, default=str)[:200])
    save("G0", {"pass": ok, "rows": [{"name": r[0], "ok": r[1]} for r in rows]})
    print("G0", ok)


# ------------------------------------------------------------------ G1 scoring of EC rows (criteria 三 G1)
FIX = {"4dd7724f02ab": ("144bb0aee33a", "arch/x86/include/asm/pgtable.h", "pud_leaf"),
       "9160cffd45ee": ("6f74c0ec2095", None, None)}


def ecscore(v):
    tab = json.load(open(v.out / "official" / "out" / "table.json", encoding="utf-8"))
    rows = tab["rows"] if isinstance(tab, dict) else tab
    st = json.load(open(v.out / "ec_status.json", encoding="utf-8"))
    ec_rows = [r for r in rows if r.get("engine") == "EC"]
    arch_funcs = set()
    if st.get("state", "").startswith("已跑"):
        arch_funcs = {c.get("func") for c in json.load(open(st["source"]))["cands"]}
    not_in = [{"no": r.get("no"), "func": r.get("func")} for r in ec_rows if r.get("func") not in arch_funcs]
    t3log = v.out / "t3"
    fx = FIX.get(v.r12)
    hit = []
    if fx and fx[2]:
        hit = [{k: r.get(k) for k in ("no", "prio", "file", "line", "func", "arch", "sig")} for r in ec_rows
               if r.get("func") == fx[2] and "x86" in json.dumps(r, ensure_ascii=False)]
    res = {"version": v.r12, "ec_state": st.get("state"), "rows_total": len(rows), "ec_rows": len(ec_rows),
           "ec_rows_not_in_archive": not_in, "fix": fx, "fix_row": hit,
           "pass_G1_rows": len(ec_rows) >= 1 and not not_in}
    json.dump(res, open(v.out / "ecscore.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False)[:1500])
    del t3log


# ------------------------------------------------------------------ G3 frozen
def g3():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = A3.git("rev-parse", "HEAD")
    st = A3.git("status", "--porcelain")
    free = subprocess.run(["df", "-h", "/"], capture_output=True, text=True).stdout.splitlines()[-1].split()[3]
    res = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "free": free,
           "pass": head == DF and not st, "at": time.strftime("%F %T")}
    p = HERE / "g3.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(res)
    json.dump(d, open(p, "w"), indent=1)
    print(res)


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "-":
        {"g0": g0, "g3": g3}[a[1]]()
        sys.exit(0)
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step == "bres":
        AV.bres(v, 12)
    else:
        {"segA": A2.segA, "oldtable": A2.oldtable, "t3": AV.t3, "task4": AV.task4, "wire": A2.wire, "prove": A2.prove,
         "official": A2.official, "ecscore": ecscore, "g2": A2.g2, "clean": A2.clean}[step](v)
    AV.log_time(v, step, t0)
