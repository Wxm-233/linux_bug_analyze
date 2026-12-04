"""recvrole3_20261203 (plan17 round 3, criteria 17f5f4bb...): held-out blind test of the receiver-role question.
recvrole2 (question, prompt a9199c8c..., checker, program baseline, call layer with amendment 1) and recvrole1 imported read-only. WSL.

    python3 recvrole3.py fixtures      G0
    python3 recvrole3.py prepare       export parents, enrich the 30 held-out units, write review_items.json / review_items.md
    python3 recvrole3.py run           ask Kimi (budget 40) + check -> out/answers.json        (only after final_labels.json exists)
    python3 recvrole3.py score         G1..G5 against final_labels.json
    python3 recvrole3.py g6 [clean]    budget, replay, key leak; with 'clean' delete the parent source copies
"""
import hashlib
import json
import math
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvrole2_20261203"))
import recvrole2 as R2  # noqa: E402

R1 = R2.R1
R = R1.R
OUT = HERE / "out"
CACHE = OUT / "cache"
BUDGET = 40
HELD_SHA = "eb2c4b4e4460cc3ac63526109255977bdc73d7fbf4aa219ee6704afdba826ca7"
PAIRS = (("write_mem", "read_mem"), ("kvm_vm_ioctl_irq_line", "kvm_vm_ioctl_irq_line"))


def jdump(o, p):
    R2.jdump(o, p)


def jload(p):
    return R1.jload(p)


# ------------------------------------------------------------------ units
class VCtx:
    """per-version function table and source (same lookup rules as recvrole2.Ctx)"""
    def __init__(self, v):
        self.v = v
        self.funcs = jload(R1.OUT / v / "funcs.json.gz")
        self.by_name = defaultdict(list)
        for f in self.funcs:
            self.by_name[f["name"]].append(f)
        self.fid = {f"{f['file']}:{f['line']}:{f['name']}": f for f in self.funcs}
        self.src = R1.Src(R1.root_of(v))


def load_units(ctx=None):
    held = jload(R1.HERE / "heldout.json")["held_out"]
    full = {}
    for v in R1.VERS:
        for u in jload(R1.OUT / v / "units.json.gz"):
            full[(v, u["origin"], u["line"], u["slot"])] = u
    ctx = ctx or {}
    units = []
    for i, h in enumerate(held, 1):
        x = h["unit"]
        f = full.get((x["ver"], x["origin"], x["line"], x["slot"]))
        C = ctx.get(x["ver"])
        stm = x["package"]["stmts"]
        callees = []
        if C:
            callees = sorted({m for s in stm[1:] for m in re.findall(r"\b([A-Za-z_]\w*)\s*\(", s["text"])
                              if m not in R.KW and m not in R.WRAP and m in C.by_name and not re.fullmatch(r"[A-Z0-9_]+", m)})
        units.append({"uid": f"H{i:02d}", "fam": h["fam"], "stratum": h["stratum"], "ver": x["ver"], "origin": x["origin"],
                      "line": x["line"], "slot": x["slot"], "param": x["param"], "cond": x["cond"], "chains": x["chains"],
                      "aliases": (f or {}).get("aliases"), "shape": (f or {}).get("shape"), "preds": (f or {}).get("preds"),
                      "proxy": x["proxy"], "file": x["origin"].split(":")[0], "origin_arch": (f or {}).get("origin_arch"),
                      "origin_layer": (f or {}).get("origin_layer"), "depth": min(c["depth"] for c in x["chains"]),
                      "package": {"stmts": stm, "n": len(stm), "callees": callees}, "found_full": f is not None})
    return units


def groups(units):
    """near-duplicate pairs merged (criteria 三); returns list of lists of uids"""
    name = {u["uid"]: u["origin"].split(":")[-1] for u in units}
    used, out = set(), []
    for a, b in PAIRS:
        ua = [u["uid"] for u in units if name[u["uid"]] == a and u["uid"] not in used]
        ub = [u["uid"] for u in units if name[u["uid"]] == b and u["uid"] not in used and u["uid"] not in ua[:1]]
        if ua and ub:
            g = [ua[0], ub[0]]
            used.update(g)
            out.append(g)
    out += [[u["uid"]] for u in units if u["uid"] not in used]
    return out


# ------------------------------------------------------------------ prepare (review material)
def origin_source(C, u, max_lines=120):
    f = C.fid.get(u["origin"])
    s = C.src.get(u["file"])
    if not f or not s:
        return None
    raw = s[0].split("\n")
    a = max(0, f["line"] - 6)
    while a < f["line"] - 1 and not re.search(rf"\b{re.escape(u['origin'].split(':')[-1])}\s*\(", raw[a]):
        a += 1
    b = min(len(raw), f["end"], a + max_lines)
    return {"from": a + 1, "to": b, "text": "\n".join(f"{n + 1:5d}  {raw[n]}" for n in range(a, b)),
            "truncated": f["end"] > a + max_lines}


def prepare():
    R1.export()
    ctx = {v: VCtx(v) for v in R1.VERS}
    units = load_units(ctx)
    items, md = [], []
    for u in units:
        C = ctx[u["ver"]]
        src = origin_source(C, u)
        callers = []
        for c in u["chains"]:
            if c["depth"] >= 1 and c.get("via_line"):
                hs = C.src.get(c["holder"].split(":")[0])
                if hs:
                    ln = c["via_line"]
                    callers.append({"holder": c["holder"], "line": ln, "text": hs[0].split("\n")[ln - 1].strip()})
        it = {"uid": u["uid"], "version": u["ver"], "function": u["origin"], "value_candidates": [u["param"]] + (u["aliases"] or []),
              "package": R2.package_text(u), "source": src, "callers": callers[:3]}
        items.append(it)
        md.append(f"## {u['uid']}  {u['origin']}（版本 {u['ver']}）\n\n证据包（模型看到的就是这些）：\n\n```\n{it['package']}\n```\n")
        if src:
            md.append(f"函数源码（第 {src['from']}～{src['to']} 行{'，已截断' if src['truncated'] else ''}）：\n\n```c\n{src['text']}\n```\n")
        if callers:
            md.append("调用者（继承来的，只列一层）：\n\n" + "\n".join(f"- `{c['holder']}` 第 {c['line']} 行：`{c['text']}`" for c in callers[:3]) + "\n")
    jdump({"criteria": "17f5f4bb", "items": items}, HERE / "review_items.json")
    open(HERE / "review_items.md", "w", encoding="utf-8").write("\n".join(md))
    jdump(units, HERE / "units.json")
    g = groups(units)
    print("units", len(units), "found_full", sum(u["found_full"] for u in units), "groups", len(g), [x for x in g if len(x) > 1])
    print("missing source", [u["uid"] for u, it in zip(units, items) if not it["source"]])


# ------------------------------------------------------------------ run
def run():
    if not (HERE / "final_labels.json").exists():
        raise SystemExit("final_labels.json missing: labels must be frozen before any model call")
    ctx = {v: VCtx(v) for v in R1.VERS}
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    res = []
    for u in units:
        C = ctx[u["ver"]]
        rec, hit = R2.ask(R2.package_text(u), cache=CACHE, out=OUT, budget=BUDGET)
        a1 = R2.parse(rec.get("content")) if rec.get("ok") else None
        e = {"uid": u["uid"], "first": {"ok": rec.get("ok"), "cached": hit, "answer": a1, "secs": rec.get("secs"), "error": rec.get("error")}}
        final = a1
        need = a1.get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = callee_def(C, u, need)
            if d:
                rec2, hit2 = R2.ask(R2.package_text(u, d), cache=CACHE, out=OUT, budget=BUDGET)
                a2 = R2.parse(rec2.get("content")) if rec2.get("ok") else None
                e["second"] = {"need": need, "where": d["where"], "ok": rec2.get("ok"), "cached": hit2, "answer": a2}
                final = a2
        oc, why = R2.check(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
        jdump(res, OUT / "answers.json")
        print(u["uid"], oc, why, json.dumps(final, ensure_ascii=False)[:260], flush=True)


def callee_def(C, u, name):
    """recvrole2.callee_def with the per-version table"""
    class Shim:
        pass
    S = Shim()
    S.by_name, S.src = C.by_name, C.src
    return R2.callee_def(S, u, name)


# ------------------------------------------------------------------ score
def correct(lab, u, ans, outcome):
    if lab["role"] == "不能裁定" or ans is None or outcome in ("拒收", "未解决"):
        return False
    if ans.get("role") != lab["role"] or ans.get("value") not in [lab["value"]] + (u["aliases"] or []):
        return False
    if lab["role"] != "使用前提":
        return True
    rq = ans.get("requirement") or {}
    us = set(rq.get("uses") or [])
    return rq.get("predicate") in lab["predicates"] and bool(us) and us <= set(lab["uses"])


def score_rows(units, labs, ans):
    rows = []
    for u in units:
        L = labs[u["uid"]]
        a = ans.get(u["uid"], {})
        pa = R2.program_answer(u)
        po, pw = R2.check(u, pa)
        rows.append({"uid": u["uid"], "label_role": L["role"], "model": a.get("outcome"), "model_role": (a.get("final") or {}).get("role"),
                     "model_ok": correct(L, u, a.get("final"), a.get("outcome")), "prog": po, "prog_role": pa["role"],
                     "prog_ok": correct(L, u, pa, po), "decidable": L["role"] != "不能裁定",
                     "model_value": (a.get("final") or {}).get("value"), "label_value": L["value"]})
    return rows


def gates(units, rows):
    by = {r["uid"]: r for r in rows}
    gs = groups(units)
    dec = [g for g in gs if all(by[x]["decidable"] for x in g)]
    g_ok = sum(all(by[x]["model_ok"] for x in g) for g in dec)
    need = math.ceil(0.9 * len(dec))
    du = [r for r in rows if r["decidable"]]
    g1 = {"groups_decidable": len(dec), "groups_correct": g_ok, "need": need, "pass": len(dec) > 0 and g_ok >= need,
          "units_decidable": len(du), "units_correct": sum(r["model_ok"] for r in du)}
    fix = [r["uid"] for r in du if r["model_ok"] and not r["prog_ok"]]
    brk = [r["uid"] for r in du if r["prog_ok"] and not r["model_ok"]]
    g2 = {"corrections": fix, "new_errors": brk, "net": len(fix) - len(brk), "pass": len(fix) - len(brk) >= 3,
          "prog_units_correct": sum(r["prog_ok"] for r in du)}
    acc = [r for r in rows if r["model"] == "已核对前提"]
    acc_ok = [r for r in acc if r["model_ok"]]
    g3 = {"accepted": len(acc), "accepted_correct": len(acc_ok), "precision": round(len(acc_ok) / len(acc), 3) if acc else None,
          "pass": len(acc) >= 10 and len(acc_ok) / len(acc) >= 0.9, "accepted_wrong": [r["uid"] for r in acc if not r["model_ok"]]}
    pre = [r for r in du if r["label_role"] == "使用前提"]
    g4 = {"premise_units": len(pre), "model_correct": sum(r["model_ok"] for r in pre), "prog_correct": sum(r["prog_ok"] for r in pre)}
    g4["pass"] = len(pre) >= 10 and g4["model_correct"] >= g4["prog_correct"]
    wo = [r["uid"] for r in acc if r["model_value"] not in [r["label_value"]] + (next(u for u in units if u["uid"] == r["uid"])["aliases"] or [])]
    g5 = {"accepted_wrong_object": wo, "pass": not wo}
    return {"G1": g1, "G2": g2, "G3": g3, "G4": g4, "G5": g5}


def score():
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    labs = {x["uid"]: x for x in jload(HERE / "final_labels.json")["labels"]}
    ans = {a["uid"]: a for a in jload(OUT / "answers.json")}
    rows = score_rows(units, labs, ans)
    g = gates(units, rows)
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res.update(rows=rows, **g)
    res["outcomes"] = {"model": dict(Counter(r["model"] for r in rows)), "prog": dict(Counter(r["prog"] for r in rows))}
    jdump(res, HERE / "result.json")
    print(json.dumps({k: res[k] for k in ("G1", "G2", "G3", "G4", "G5", "outcomes")}, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------ g6
def g6(clean=False):
    calls = json.load(open(OUT / "calls.json")) if (OUT / "calls.json").exists() else []
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    old = {a["uid"]: a for a in jload(OUT / "answers.json")}
    ctx = {v: VCtx(v) for v in R1.VERS}
    same = 0
    for u in units:
        rec, _ = R2.ask(R2.package_text(u), transport=R2._no_net, cache=CACHE, out=OUT, budget=BUDGET)
        a = R2.parse(rec.get("content"))
        o = old[u["uid"]]
        if o.get("second"):
            d = callee_def(ctx[u["ver"]], u, o["second"]["need"])
            rec2, _ = R2.ask(R2.package_text(u, d), transport=R2._no_net, cache=CACHE, out=OUT, budget=BUDGET)
            a = R2.parse(rec2.get("content"))
        oc, _ = R2.check(u, a) if a is not None else ("未解决", [])
        same += (oc == o["outcome"] and a == o["final"])
    if clean:
        for v in R1.VERS[1:]:
            d = R1.WORK / v / "src"
            if d.exists():
                shutil.rmtree(d)
    keys = [R2.KEYFILE.read_text().strip(), (R2.REPO / "DEEPSEEK_API_KEY").read_text().strip()]
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and any(k in p.read_text(errors="ignore") for k in keys)]
    secs = sorted(c["secs"] for c in calls if c["ok"])
    tok = [c.get("usage") or {} for c in calls if c["ok"]]
    left = [v for v in R1.VERS[1:] if (R1.WORK / v / "src").exists()]
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res["G6"] = {"calls": len(calls), "failed": sum(not c["ok"] for c in calls), "replay_same": f"{same}/{len(units)}", "leak_files": leak,
                 "secs_median": secs[len(secs) // 2] if secs else None, "secs_max": secs[-1] if secs else None,
                 "tokens_in": sum(t.get("prompt_tokens", 0) for t in tok), "tokens_out": sum(t.get("completion_tokens", 0) for t in tok),
                 "parent_src_left": left, "pass": len(calls) <= BUDGET and same == len(units) and not leak and (not clean or not left)}
    jdump(res, HERE / "result.json")
    print(res["G6"])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "fixtures":
        import importlib.util
        spec = importlib.util.spec_from_file_location("recvrole3_fixtures", HERE / "fixtures.py")
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    elif a[0] == "g6":
        g6("clean" in a)
    else:
        {"prepare": prepare, "run": run, "score": score}[a[0]]()
