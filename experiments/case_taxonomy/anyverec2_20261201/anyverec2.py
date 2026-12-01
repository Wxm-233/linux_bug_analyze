"""anyverec2_20261201: the any-version official entry with a shadow CT that is never reused across rounds (criteria d1dfc636...).
Imports anyverec_20261130/anyverec.py (and through it anyver3 / anyver2 / anyver) read-only; output goes to
anyverec2_20261201/out/<rev12>. WSL.

    python3 anyverec2.py - g0 | g3
    python3 anyverec2.py <rev> caches|oldtable|segA|bres|t3|task4|wire|prove|official|ecscore|g2|clean
    python3 anyverec2.py - g1b <rev12> <reference official table.json>
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyverec_20261130"))
import anyverec as AE  # noqa: E402

A3, A2, AV = AE.A3, AE.A2, AE.AV
AE.HERE = AV.HERE = A3.HERE = HERE
CACHE_ENGINES = [("TLB", "commitmode_tlb_20261117/cmtlb.py"), ("CTX3", "ctxeff3_20261118/ctxeff3.py"),
                 ("WK", "weakov2_20261118/weakov2.py"), ("XA2", "xvatom2_20261119/xvatom2.py")]
_shadow_orig = AV.shadow


# ------------------------------------------------------------------ criteria 一.1: safe shadow
def shadow_problems(v, ct=None):
    """reasons why an existing ct must not be reused (empty list = reuse)"""
    d = ct or v.wv / "ct"
    probs = []
    for rel, f in AV.SHADOW.items():
        p = d / rel
        want = str(f(v))
        if not p.is_symlink():
            probs.append(f"缺链接 {rel}")
        elif os.readlink(p) != want:
            probs.append(f"{rel} 指向 {os.readlink(p)}")
    have = {e.name for e in d.iterdir()} if d.is_dir() else set()
    miss = sorted(e.name for e in CT.iterdir() if e.name not in have)
    if miss:
        probs.append(f"缺顶层条目 {len(miss)} 个：{', '.join(miss[:5])}")
    return probs


def shadow(v):
    d = v.wv / "ct"
    rec = None
    if d.exists() or d.is_symlink():
        probs = shadow_problems(v)
        if probs:
            stale = v.wv / f"ct.stale_{time.strftime('%Y%m%d%H%M%S')}"
            n = 0
            while stale.exists():
                n += 1
                stale = v.wv / f"ct.stale_{time.strftime('%Y%m%d%H%M%S')}_{n}"
            d.rename(stale)
            rec = {"at": time.strftime("%F %T"), "moved_to": str(stale), "problems": probs[:20], "n_problems": len(probs)}
    out = _shadow_orig(v)
    if rec:
        p = v.out / "shadow.json"
        log = json.load(open(p, encoding="utf-8")) if p.exists() else []
        log.append(rec)
        v.out.mkdir(parents=True, exist_ok=True)
        json.dump(log, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("shadow: moved stale ct ->", rec["moved_to"], rec["problems"][:3], flush=True)
    return out


AV.shadow = shadow                                  # anyver's own steps and anyver2.prove look it up through the module


# ------------------------------------------------------------------ criteria 一.2: lookup caches (as evalec/ev6.py)
def caches(v):
    res = {}
    for name, rel in CACHE_ENGINES:
        p = Path("/root/work/commitmode_cache") / name / f"{v.full}.json"
        if not p.exists():
            subprocess.run(["python3", Path(rel).name, "engine", v.full], cwd=CT / Path(rel).parent, capture_output=True, text=True)
        d = json.load(open(p)) if p.exists() else {}
        res[name] = {"ok": d.get("ok"), "n": d.get("n", len(d.get("cands", []))), "secs": d.get("secs")}
        print("cache", name, res[name], flush=True)
    json.dump(res, open(v.out / "caches.json", "w"), indent=1)
    if not all(x["ok"] for x in res.values()):
        raise SystemExit("cache not ok")


# ------------------------------------------------------------------ G0 fixtures (criteria 二)
def g0():
    rows = []
    with tempfile.TemporaryDirectory(dir="/root/work") as t:
        t = Path(t)

        def fake(name):
            v = SimpleNamespace(full="f" * 40, r12="f" * 12, wv=t / name / "wv", out=t / name / "out")
            v.wv.mkdir(parents=True)
            v.out.mkdir(parents=True)
            return v

        def own(v):
            return not shadow_problems(v)

        # 1 no ct
        v = fake("c1")
        shadow(v)
        rows.append(("没有 ct → 新建、指向本轮", own(v) and not list(v.wv.glob("ct.stale_*")) and not (v.out / "shadow.json").exists()))
        # 2 own ct reused
        ino = (v.wv / "ct").stat().st_ino
        shadow(v)
        rows.append(("本轮自己的 ct → 原样复用", (v.wv / "ct").stat().st_ino == ino and not list(v.wv.glob("ct.stale_*"))))
        # 3 ct of another round
        v3 = fake("c3")
        other = SimpleNamespace(full=v3.full, r12=v3.r12, wv=v3.wv, out=t / "c3" / "other_round_out")
        other.out.mkdir()
        _shadow_orig(other)
        bad_before = bool(shadow_problems(v3))
        shadow(v3)
        st = list(v3.wv.glob("ct.stale_*"))
        rows.append(("别的轮次的 ct → 挪开、重建", bad_before and own(v3) and len(st) == 1
                     and os.readlink(st[0] / "task4_20261125" / "result.json") == str(other.out / "result.json")
                     and (v3.out / "shadow.json").exists()))
        # 4 one of the 7 links missing
        v4 = fake("c4")
        shadow(v4)
        (v4.wv / "ct" / "task4_20261125" / "t3" / "result.json").unlink()
        shadow(v4)
        rows.append(("缺 7 个链接之一 → 挪开、重建", own(v4) and len(list(v4.wv.glob("ct.stale_*"))) == 1))
        # 5 a top-level CT entry missing
        v5 = fake("c5")
        shadow(v5)
        name = next(e.name for e in sorted(CT.iterdir()) if e.name not in {k.split("/")[0] for k in AV.SHADOW})
        (v5.wv / "ct" / name).unlink()
        shadow(v5)
        rows.append((f"缺顶层条目（{name}）→ 挪开、重建", own(v5) and len(list(v5.wv.glob("ct.stale_*"))) == 1))
    # 6 patch in effect
    rows.append(("替换生效（anyver、anyver2 看到的都是新 shadow）", AV.shadow is shadow and A2.AV.shadow is shadow and A3.AV.shadow is shadow))
    ok = all(r[1] for r in rows)
    for r in rows:
        print("OK " if r[1] else "BAD", r[0])
    save("G0", {"pass": ok, "rows": [{"name": r[0], "ok": r[1]} for r in rows]})
    print("G0", ok)


# ------------------------------------------------------------------ G1b: official table vs a reference run (criteria 三)
KEY = ("engine", "file", "line", "func", "sig")


def g1b(r12, ref):
    new = A3.rows_of(HERE / "out" / r12 / "official" / "out" / "table.json")
    old = A3.rows_of(Path(ref))
    kn, ko = Counter(tuple(r.get(k) for k in KEY) for r in new), Counter(tuple(r.get(k) for k in KEY) for r in old)
    en, eo = Counter(r.get("engine") for r in new), Counter(r.get("engine") for r in old)
    strip = lambda r: {k: x for k, x in r.items() if k != "no"}  # noqa: E731
    by_key_old = {tuple(r.get(k) for k in KEY): strip(r) for r in old}
    other_diff = Counter()
    for r in new:
        o = by_key_old.get(tuple(r.get(k) for k in KEY))
        if o is not None:
            for k in set(o) | set(strip(r)):
                if o.get(k) != r.get(k):
                    other_diff[k] += 1
    res = {"rows": [len(new), len(old)], "by_engine_same": en == eo, "by_engine": [dict(en), dict(eo)],
           "keys_same": kn == ko, "only_new": [list(k) for k in (kn - ko)][:20], "only_ref": [list(k) for k in (ko - kn)][:20],
           "other_field_diffs": dict(other_diff), "ref": ref}
    res["pass"] = len(new) == len(old) and res["by_engine_same"] and res["keys_same"]
    save(f"G1b_{r12}", res)
    print(json.dumps(res, ensure_ascii=False)[:2000])


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "-":
        if a[1] == "g1b":
            g1b(a[2], a[3])
        else:
            {"g0": g0, "g3": AE.g3}[a[1]]()
        sys.exit(0)
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step == "bres":
        AV.bres(v, 12)
    else:
        {"caches": caches, "oldtable": A2.oldtable, "segA": A2.segA, "t3": AV.t3, "task4": AV.task4, "wire": A2.wire,
         "prove": A2.prove, "official": A2.official, "ecscore": AE.ecscore, "g2": A2.g2, "clean": A2.clean}[step](v)
    AV.log_time(v, step, t0)
