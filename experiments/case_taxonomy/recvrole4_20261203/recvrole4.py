"""recvrole4_20261203 (plan17 round 3 retest, criteria 6f22cf9b... + amendment 1 ab5f5922...): three fixes, new held-out set.
recvrole3 / recvrole2 / recvrole1 imported read-only; the functions that change are replaced at run time. WSL.

    python3 recvrole4.py fixtures     G0 (pure)
    python3 recvrole4.py regress      new checker on recvrole3's 30 old answers (0 calls)
    python3 recvrole4.py dev          new package + prompt on 10 old units (<= 10 calls) -> out_dev/
    python3 recvrole4.py draw         new held-out (seed 20261204) -> heldout.json (+ sha), units.json, review_items.{json,md}
    python3 recvrole4.py run          held-out (<= 40 calls; only after final_labels.json) -> out/
    python3 recvrole4.py score        gates
    python3 recvrole4.py g6 [clean]   budget, replay, key leak, parent source cleanup
"""
import hashlib
import json
import math
import random
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvrole3_20261203"))
import recvrole3 as R3  # noqa: E402

R2, R1 = R3.R2, R3.R1
R = R1.R
OUT, OUT_DEV = HERE / "out", HERE / "out_dev"
BUDGET, BUDGET_DEV = 40, 10
SEED = 20261204
MAX_TOK = 3000
SYN = {"用户地址可访问": ("access_ok", "__access_ok", "address_ok"),
       "线性映射地址": ("virt_addr_valid", "__virt_addr_valid", "__is_lm_address"),
       "有效页帧": ("pfn_valid",)}
_check2 = R2.check
_pred2 = R2.pred_matches


def jdump(o, p):
    R2.jdump(o, p)


def jload(p):
    return R1.jload(p)


# ------------------------------------------------------------------ prompt (new, frozen)
def prompt():
    t = (HERE / "prompt.txt").read_text(encoding="utf-8")
    return t, hashlib.sha256(t.encode()).hexdigest()


R2.prompt = prompt


# ------------------------------------------------------------------ fix 1: comments removed, no truncation
def strip_comments(s):
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            q, j = c, i + 1
            while j < n and s[j] != q:
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1])
            i = j + 1
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
            out.append(" ")
        else:
            out.append(c)
            i += 1
    return "".join(out)


def clean(s):
    return re.sub(r"\s+", " ", strip_comments(s)).strip()


def uses_after4(raw, bt, ls, body_a, body_b, start, exit_span, names):
    """recvrole1.uses_after with the same statement split and stop rule; text = whole statement, comments removed, not truncated"""
    out, stop = [], None
    pat = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b")
    i = start
    while i < body_b:
        if exit_span and exit_span[0] <= i < exit_span[1]:
            i = exit_span[1] + 1
            continue
        j = i
        while j < body_b and bt[j] not in ";{}":
            if bt[j] == "(":
                k = R.match_paren(bt, j)
                j = k if k > 0 else j
            j += 1
        s_b = bt[i:j + 1]
        m = pat.search(s_b)
        if m and s_b.strip():
            v = m.group(1)
            ln = R1.line_no(ls, i + len(s_b) - len(s_b.lstrip()))
            if R1.reassigned(s_b, v):
                stop = {"line": ln, "text": clean(raw[i:j + 1])[:160]}
                break
            out.append({"line": ln, "text": clean(raw[i:j + 1]), "op": R1.op_kind(s_b, re.escape(v)), "var": v})
        i = j + 1
    return out, stop


def build_pkg(C, a):
    """a: dict with origin, line, slot, chains; C: recvrole3.VCtx of a's version"""
    f = C.fid.get(a["origin"])
    rel = a["origin"].split(":")[0]
    s = C.src.get(rel) if f else None
    if not s:
        return None, "缺源码或定义"
    raw, bt = s
    ls = R1.line_starts(bt)
    ba = bt.find("{", ls[f["line"] - 1])
    bb = R.match_paren(bt, ba, "{", "}")
    cs = R1.cond_span(bt, ls, ba + 1, bb, a["line"])
    if not cs:
        return None, "条件定位失败"
    st0, cq, last, ex = cs
    params = f["params"]
    pname = params[a["slot"]] if a["slot"] < len(params) else None
    if not pname:
        return None, "形参缺名"
    al = R.aliases_of(bt[ba + 1:bb], params)
    names = [pname] + [k for k, x in al.items() if x == pname]
    use, stop = uses_after4(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
    stm = [{"n": 1, "role": "签名", "line": f["line"], "text": clean(R1.signature(raw, bt, ls, f))},
           {"n": 2, "role": "条件", "line": a["line"], "text": clean(raw[st0:cq + 1])}]
    if ex:
        stm.append({"n": 3, "role": "出口", "line": R1.line_no(ls, ex[0]), "text": clean(raw[ex[0]:ex[1] + 1])})
    for c in a.get("chains") or []:
        if c["depth"] == 1 and c.get("via_line"):
            hs = C.src.get(c["holder"].split(":")[0])
            if hs:
                hl = hs[0].split("\n")
                stm.append({"n": len(stm) + 1, "role": "调用者传值", "line": c["via_line"], "text": clean(hl[c["via_line"] - 1])})
            break
    room = R1.MAX_STMTS - len(stm)
    uses = use[:room]
    dropped = max(0, len(use) - room)
    while uses and (sum(len(x["text"]) for x in stm) + sum(len(x["text"]) for x in uses)) // 3 > MAX_TOK:
        uses.pop()
        dropped += 1
    for x in uses:
        stm.append({"n": len(stm) + 1, "role": "使用", "line": x["line"], "text": x["text"], "op": x["op"]})
    callees = sorted({m for x in stm[1:] for m in re.findall(r"\b([A-Za-z_]\w*)\s*\(", x["text"])
                      if m not in R.KW and m not in R.WRAP and m in C.by_name and not re.fullmatch(r"[A-Z0-9_]+", m)})
    pkg = {"stmts": stm, "n": len(stm), "tok_est": sum(len(x["text"]) for x in stm) // 3, "callees": callees, "dropped_uses": dropped}
    return {"package": pkg, "param": pname, "aliases": names[1:], "params": params, "use_stop": stop}, ("有使用证据" if uses else "没有使用语句")


# ------------------------------------------------------------------ fix 2 / 3: checker
def pred_matches4(p, arg, cond, names):
    if p in SYN:
        vs = "|".join(map(re.escape, names))
        fn = "|".join(map(re.escape, SYN[p]))
        if re.search(rf"\b({fn})\s*\([^;]*?\b(?:{vs})\b", cond):
            return True
    return _pred2(p, arg, cond, names)


R2.pred_matches = pred_matches4


def inner_cond(stmt):
    """`if (X)` / `BUG_ON(X)` / `WARN_ON_ONCE(X)` -> X with likely/unlikely/WARN wrappers stripped"""
    m = re.search(r"\(", stmt)
    if not m:
        return stmt
    b = R.match_paren(stmt, m.start())
    x = stmt[m.start() + 1:b] if b > 0 else stmt[m.start() + 1:]
    return R.strip_wrap(x).strip()


def split_top(x):
    """operands joined by && / || at depth 0 (outer parentheses peeled)"""
    x = x.strip()
    while x.startswith("(") and R.match_paren(x, 0) == len(x) - 1:
        x = x[1:-1].strip()
    ops, d, last, i = [], 0, 0, 0
    while i < len(x):
        c = x[i]
        if c in "([":
            d += 1
        elif c in ")]":
            d -= 1
        elif d == 0 and x.startswith(("&&", "||"), i):
            ops.append(x[last:i].strip())
            last = i + 2
            i += 1
        i += 1
    ops.append(x[last:].strip())
    return [o for o in ops if o]


def norm(s):
    s = re.sub(r"\s+", "", s or "")
    while s.startswith("(") and s.endswith(")") and R.match_paren(s, 0) == len(s) - 1:
        s = s[1:-1]
    return s


NULLCHK = r"(?:!\s*{x}\b(?!\s*(?:->|\.|\[|\())|\b{x}\s*==\s*NULL|NULL\s*==\s*\b{x}\b|\b{x}\s*!=\s*NULL)"


def only_call_arg(cond, v):
    """every occurrence of v in cond is inside the argument list of some call"""
    s = list(cond)
    for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", cond):
        if m.group(1) in R.KW or m.group(1) in R.WRAP:
            continue
        b = R.match_paren(cond, m.end() - 1)
        if b > 0:
            for k in range(m.end(), b):
                s[k] = " "
    blanked = "".join(s)
    return bool(re.search(rf"\b{re.escape(v)}\b", cond)) and not re.search(rf"\b{re.escape(v)}\b", blanked)


def check4(u, ans):
    o, why = _check2(u, ans)
    if o not in ("已核对前提", "待补证") or not isinstance(ans, dict) or ans.get("role") != "使用前提":
        return o, why
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    cond = inner_cond(next(x["text"] for x in u["package"]["stmts"] if x["n"] == cno))
    ops = split_top(cond)
    names = [u["param"]] + (u.get("aliases") or [])
    rq = ans.get("requirement") or {}
    p, arg = rq.get("predicate"), rq.get("arg") or ""
    v = ans.get("value")
    # C8
    if p == "其他":
        if len(ops) >= 2 and norm(arg) == norm(cond):
            return "拒收", ["C8：“其他”照抄了整个条件"]
        hit = [o for o in ops if norm(o) == norm(arg) or norm(o).lstrip("!") == norm(arg).lstrip("!")]
        if len(ops) >= 2 and not hit:
            return "拒收", ["C8：“其他”的 arg 不是条件里的一项"]
        op = hit[0] if hit else cond
    elif p == "谓词为真":
        hit = [o for o in ops if re.search(rf"\b{re.escape(arg)}\s*\(", o)]
        op = hit[0] if hit else cond
    else:
        op = None
    # C9
    if op is not None and not any(re.search(rf"\b{re.escape(x)}\b", op) for x in names):
        return "拒收", ["C9：值不在所引的那一项里"]
    # C10 (amendment 1: only another parameter's null check)
    if len(ops) >= 2:
        others = [x for x in (u.get("params") or []) if x not in names]
        nulled = [x for x in others for o in ops if re.fullmatch(NULLCHK.format(x=re.escape(x)), o.strip())]
        if nulled and all(only_call_arg(cond, x) for x in names if re.search(rf"\b{re.escape(x)}\b", cond)):
            return "拒收", [f"C10：值归错（条件判空的是另一个形参 {nulled[0]}）"]
    return o, why


R2.check = check4


_prog2 = R2.program_answer


def program_answer_new(u):
    a = _prog2(u)
    rq = a.get("requirement")
    if rq and rq.get("predicate") == "其他":
        cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
        cond = inner_cond(next(x["text"] for x in u["package"]["stmts"] if x["n"] == cno))
        names = [u["param"]] + (u.get("aliases") or [])
        op = next((o for o in split_top(cond) if any(re.search(rf"\b{re.escape(x)}\b", o) for x in names)), cond)
        rq["arg"] = op
    return a


R2.program_answer = program_answer_new


# ------------------------------------------------------------------ regression (0 calls)
def regress():
    units = json.load(open(R3.HERE / "units.json", encoding="utf-8"))
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    for u in units:
        f = ctx[u["ver"]].fid.get(u["origin"])
        u["params"] = f["params"] if f else []
    old = {a["uid"]: a for a in jload(R3.OUT / "answers.json")}
    rows = []
    for u in units:
        a = old[u["uid"]]
        o4, w4 = check4(u, a["final"]) if a["final"] is not None else ("未解决", [])
        rows.append({"uid": u["uid"], "old": a["outcome"], "new": o4, "why": w4, "changed": o4 != a["outcome"]})
    ch = [r for r in rows if r["changed"]]
    by = {r["uid"]: r for r in rows}
    res = {"H05_rejected_C10_or_C8": by["H05"]["new"] == "拒收", "H09_passes": by["H09"]["new"] == "已核对前提", "changed": ch}
    res["pass"] = res["H05_rejected_C10_or_C8"] and res["H09_passes"]
    jdump(res, HERE / "regress.json")
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------ dev (<= 10 calls)
def unit_from(C, a, uid, extra):
    r, st = build_pkg(C, a)
    if not r:
        return dict(uid=uid, status=st)
    u = dict(a, uid=uid, status=st, file=a["origin"].split(":")[0], **r, **extra)
    u["depth"] = min([c["depth"] for c in a.get("chains") or []] or [a.get("depth", 0)])
    return u


def dev():
    R1.export()
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    r3 = {u["uid"]: u for u in json.load(open(R3.HERE / "units.json", encoding="utf-8"))}
    r2 = {u["uid"]: u for u in jload(R2.HERE / "dev_units.json")["units"]}
    units = []
    for uid in ("H05", "H09", "H11", "H17"):
        x = r3[uid]
        units.append(unit_from(ctx[x["ver"]], x, "R3" + uid, {k: x[k] for k in ("shape", "preds", "proxy", "cond", "origin_arch", "origin_layer")}))
    for uid in ("A29", "C22", "DT1", "F1", "F2", "F4"):
        x = r2[uid]
        a = dict(x, chains=[{"holder": x["holder"], "chain": x["chain"], "depth": x["depth"]}])
        units.append(unit_from(ctx["df2908090cda"], a, "R2" + uid, {k: x[k] for k in ("shape", "preds", "proxy", "cond", "origin_arch", "origin_layer")}))
    res = []
    for u in units:
        if u.get("status") != "有使用证据":
            res.append({"uid": u["uid"], "status": u.get("status")})
            continue
        rec, hit = R2.ask(R2.package_text(u), cache=OUT_DEV / "cache", out=OUT_DEV, budget=BUDGET_DEV)
        a = R2.parse(rec.get("content")) if rec.get("ok") else None
        oc, why = check4(u, a) if a is not None else ("未解决", ["请求失败或解析失败"])
        res.append({"uid": u["uid"], "outcome": oc, "why": why, "answer": a, "secs": rec.get("secs"),
                    "prog": list(check4(u, R2.program_answer(u)))})
        print(u["uid"], oc, why, json.dumps(a, ensure_ascii=False)[:240], flush=True)
    jdump({"units": units, "answers": res}, OUT_DEV / "dev.json")


# ------------------------------------------------------------------ draw the new held-out
def fam_name(f):
    return f.split("::")[-1]


def draw():
    R1.export()
    devf = jload(R1.OUT / "dev_families.json")
    seen = set(devf["seen_families"])
    held1 = {h["fam"] for h in jload(R1.HERE / "heldout.json")["held_out"]}
    dev2 = {f"{u['origin'].split(':')[0]}::{u['origin'].split(':')[-1]}" for u in jload(R2.HERE / "dev_units.json")["units"]}
    excl_f = seen | held1 | dev2
    excl_n = {fam_name(f) for f in excl_f}
    pool = defaultdict(list)
    for v in R1.VERS:
        for u in jload(R1.OUT / v / "units.json.gz"):
            if u["status"] != "有使用证据" or u["fam"] in excl_f or fam_name(u["fam"]) in excl_n:
                continue
            pool[fam_name(u["fam"])].append(u)
    strata = defaultdict(list)
    for n, us in sorted(pool.items()):
        labs = Counter(u["proxy"] for u in us)
        strata["前提" if labs.get("前提", 0) * 2 >= sum(labs.values()) and labs.get("前提") else "非前提"].append(n)
    rnd = random.Random(SEED)
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    picked, skipped = [], []
    for lab in ("前提", "非前提"):
        names = sorted(strata[lab])
        rnd.shuffle(names)
        k = 0
        for n in names:
            if k == 15:
                break
            us = sorted([u for u in pool[n] if (u["proxy"] == "前提") == (lab == "前提")] or pool[n],
                        key=lambda u: (u["ver"], u["origin"], u["line"], u["slot"]))
            u = rnd.choice(us)
            x = unit_from(ctx[u["ver"]], u, f"N{len(picked) + 1:02d}",
                          {k2: u[k2] for k2 in ("shape", "preds", "proxy", "cond", "origin_arch", "origin_layer", "fam")})
            if x.get("status") != "有使用证据":
                skipped.append({"name": n, "why": x.get("status")})
                continue
            x["stratum"] = lab
            picked.append(x)
            k += 1
    held = [{"uid": u["uid"], "fam": u["fam"], "stratum": u["stratum"], "ver": u["ver"], "origin": u["origin"], "line": u["line"],
             "slot": u["slot"]} for u in picked]
    jdump({"criteria": "6f22cf9b+ab5f5922", "seed": SEED, "excluded_families": len(excl_f), "excluded_names": len(excl_n),
           "pool_names": len(pool), "strata": {k: len(v) for k, v in strata.items()}, "skipped": skipped, "held_out": held}, HERE / "heldout.json")
    open(HERE / "heldout_sha256.txt", "w").write(hashlib.sha256(open(HERE / "heldout.json", "rb").read()).hexdigest() + "  heldout.json\n")
    keep = ("uid", "fam", "stratum", "ver", "origin", "line", "slot", "param", "aliases", "params", "shape", "preds", "proxy", "cond", "file",
            "origin_arch", "origin_layer", "depth", "chains", "package")
    units = [{k: u.get(k) for k in keep} for u in picked]
    jdump(units, HERE / "units.json")
    # review material (same layout as recvrole3)
    items, md = [], []
    for u in units:
        C = ctx[u["ver"]]
        src = R3.origin_source(C, u)
        callers = []
        for c in u["chains"]:
            if c["depth"] >= 1 and c.get("via_line"):
                hs = C.src.get(c["holder"].split(":")[0])
                if hs:
                    callers.append({"holder": c["holder"], "line": c["via_line"], "text": hs[0].split("\n")[c["via_line"] - 1].strip()})
        it = {"uid": u["uid"], "version": u["ver"], "function": u["origin"], "value_candidates": [u["param"]] + (u["aliases"] or []),
              "package": R2.package_text(u), "source": src, "callers": callers[:3]}
        items.append(it)
        md.append(f"## {u['uid']}  {u['origin']}（版本 {u['ver']}）\n\n证据包（模型看到的就是这些）：\n\n```\n{it['package']}\n```\n")
        if src:
            md.append(f"函数源码（第 {src['from']}～{src['to']} 行{'，已截断' if src['truncated'] else ''}）：\n\n```c\n{src['text']}\n```\n")
        if callers:
            md.append("调用者（继承来的，只列一层）：\n\n" + "\n".join(f"- `{c['holder']}` 第 {c['line']} 行：`{c['text']}`" for c in callers[:3]) + "\n")
    jdump({"items": items}, HERE / "review_items.json")
    open(HERE / "review_items.md", "w", encoding="utf-8").write("\n".join(md))
    print("pool names", len(pool), {k: len(v) for k, v in strata.items()}, "picked", len(picked), Counter(u["stratum"] for u in units),
          Counter(u["ver"] for u in units), "skipped", len(skipped), "max tok", max(u["package"]["tok_est"] for u in units))


# ------------------------------------------------------------------ run / score / g6
def run():
    if not (HERE / "final_labels.json").exists():
        raise SystemExit("final_labels.json missing")
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    res = []
    for u in units:
        rec, hit = R2.ask(R2.package_text(u), cache=OUT / "cache", out=OUT, budget=BUDGET)
        a1 = R2.parse(rec.get("content")) if rec.get("ok") else None
        e = {"uid": u["uid"], "first": {"ok": rec.get("ok"), "cached": hit, "answer": a1, "secs": rec.get("secs"), "error": rec.get("error")}}
        final = a1
        need = a1.get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = R3.callee_def(ctx[u["ver"]], u, need)
            if d:
                rec2, hit2 = R2.ask(R2.package_text(u, d), cache=OUT / "cache", out=OUT, budget=BUDGET)
                a2 = R2.parse(rec2.get("content")) if rec2.get("ok") else None
                e["second"] = {"need": need, "where": d["where"], "ok": rec2.get("ok"), "answer": a2}
                final = a2
        oc, why = check4(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
        jdump(res, OUT / "answers.json")
        print(u["uid"], oc, why, json.dumps(final, ensure_ascii=False)[:240], flush=True)


def score():
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    labs = {x["uid"]: x for x in jload(HERE / "final_labels.json")["labels"]}
    ans = {a["uid"]: a for a in jload(OUT / "answers.json")}
    rows = R3.score_rows(units, labs, ans)
    g = R3.gates(units, rows)
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res.update(rows=rows, **g)
    res["outcomes"] = {"model": dict(Counter(r["model"] for r in rows)), "prog": dict(Counter(r["prog"] for r in rows))}
    jdump(res, HERE / "result.json")
    print(json.dumps({k: res[k] for k in ("G1", "G2", "G3", "G4", "G5", "outcomes")}, ensure_ascii=False, indent=1))


def g6(clean_src=False):
    calls = json.load(open(OUT / "calls.json")) if (OUT / "calls.json").exists() else []
    dcalls = json.load(open(OUT_DEV / "calls.json")) if (OUT_DEV / "calls.json").exists() else []
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    old = {a["uid"]: a for a in jload(OUT / "answers.json")}
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    same = 0
    for u in units:
        rec, _ = R2.ask(R2.package_text(u), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
        a = R2.parse(rec.get("content"))
        o = old[u["uid"]]
        if o.get("second"):
            d = R3.callee_def(ctx[u["ver"]], u, o["second"]["need"])
            rec2, _ = R2.ask(R2.package_text(u, d), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
            a = R2.parse(rec2.get("content"))
        oc, _ = check4(u, a) if a is not None else ("未解决", [])
        same += (oc == o["outcome"] and a == o["final"])
    if clean_src:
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
    res["G6"] = {"calls": len(calls), "dev_calls": len(dcalls), "failed": sum(not c["ok"] for c in calls), "replay_same": f"{same}/{len(units)}",
                 "leak_files": leak, "secs_median": secs[len(secs) // 2] if secs else None, "secs_max": secs[-1] if secs else None,
                 "tokens_in": sum(t.get("prompt_tokens", 0) for t in tok), "tokens_out": sum(t.get("completion_tokens", 0) for t in tok),
                 "parent_src_left": left,
                 "pass": len(calls) <= BUDGET and len(dcalls) <= BUDGET_DEV and same == len(units) and not leak and (not clean_src or not left)}
    jdump(res, HERE / "result.json")
    print(res["G6"])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "fixtures":
        import importlib.util
        spec = importlib.util.spec_from_file_location("recvrole4_fixtures", HERE / "fixtures.py")
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    elif a[0] == "g6":
        g6("clean" in a)
    else:
        {"regress": regress, "dev": dev, "draw": draw, "run": run, "score": score}[a[0]]()
