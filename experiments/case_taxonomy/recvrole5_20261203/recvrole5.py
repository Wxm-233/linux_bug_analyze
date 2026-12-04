"""recvrole5_20261203 (plan17 round 3 re-test, criteria d06ac426...): the model judges only the role; the depending uses are picked
by the program with a path check. recvrole4/3/2/1 imported read-only; changed functions replaced at run time. WSL.

    python3 recvrole5.py fixtures     G0 (pure)
    python3 recvrole5.py pathreg      path check on recvrole4's 30 held-out units vs the reviewers' uses (0 calls)
    python3 recvrole5.py dev          new prompt on 10 old units (<= 10 calls) -> out_dev/
    python3 recvrole5.py draw         new held-out (seed 20261205) -> heldout.json (+ sha), units.json, review_items.{json,md}
    python3 recvrole5.py run          held-out (<= 40 calls; only after final_labels.json) -> out/
    python3 recvrole5.py score        gates
    python3 recvrole5.py g6 [clean]   budget, replay, key leak, parent source cleanup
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
sys.path.insert(0, str(CT / "recvrole4_20261203"))
import recvrole4 as R4  # noqa: E402   (this import also applies recvrole4's run-time replacements to recvrole2)

R3, R2, R1 = R4.R3, R4.R2, R4.R1
R = R1.R
OUT, OUT_DEV = HERE / "out", HERE / "out_dev"
BUDGET, BUDGET_DEV = 40, 10
SEED = 20261205
ROLES = R2.ROLES


def jdump(o, p):
    R2.jdump(o, p)


def jload(p):
    return R1.jload(p)


# ------------------------------------------------------------------ prompt (role only)
def prompt():
    t = (HERE / "prompt.txt").read_text(encoding="utf-8")
    return t, hashlib.sha256(t.encode()).hexdigest()


R2.prompt = prompt


# ------------------------------------------------------------------ fix: range predicate no longer strips '->' (recorded; unused here)
def pred_range_fixed(cond, names):
    vs = "|".join(map(re.escape, names))
    return bool(re.search(rf"\b(?:{vs})\b[^&|?:;]*?(<=|>=|<|>|==|!=)|(<=|>=|<|>|==|!=)[^&|?:;]*?\b(?:{vs})\b", cond))


# ------------------------------------------------------------------ alias: declarations with several type words
_aliases_old = R.aliases_of
DECL = re.compile(r"(?:^|[;{}])\s*((?:[A-Za-z_]\w*\s*\**\s+)+)\**\s*([A-Za-z_]\w*)\s*=\s*([^;=][^;]*);")


def aliases_of5(body, params):
    al = dict(_aliases_old(body, params))
    for m in DECL.finditer(body):
        words = m.group(1).split()
        if any(w.strip("*") in ("return", "if", "else", "case", "goto") for w in words):
            continue
        rhs = R.strip_arg(m.group(3))
        if rhs in params and m.group(2) not in params:
            al.setdefault(m.group(2), rhs)
    return al


R.aliases_of = aliases_of5


# ------------------------------------------------------------------ path check (criteria 一.2)
EXIT_LAST = re.compile(r"(return\b|goto\s+\w+|continue\b|BUG\s*\(|panic\s*\()")
LABEL = re.compile(r"\b(case\b[^:;]*|default\s*):(?!:)")


def blocks_of(bt, a, b):
    """all {} pairs inside [a, b]"""
    st, out = [], []
    for i in range(a, b + 1):
        c = bt[i]
        if c == "{":
            st.append(i)
        elif c == "}" and st:
            out.append((st.pop(), i))
    return out


def block_exits(bt, blk):
    s = (R.last_stmt(bt[blk[0] + 1:blk[1]]) or "").strip()
    return bool(EXIT_LAST.match(s))


def is_switch(bt, blk):
    return bool(re.search(r"\bswitch\s*\([^{}]*\)\s*$", bt[max(0, blk[0] - 200):blk[0]]))


def case_labels(bt, blk, blocks):
    """positions of case/default labels at the top level of a switch body"""
    inner = [x for x in blocks if blk[0] < x[0] and x[1] < blk[1]]
    out = []
    for m in LABEL.finditer(bt, blk[0] + 1, blk[1]):
        if not any(x[0] < m.start() < x[1] for x in inner):
            out.append(m.start())
    return out


def region(labels, p):
    r = [x for x in labels if x <= p]
    return r[-1] if r else -1


def else_span(bt, blk, lim):
    """if blk is a then-branch followed by `else`, the span of the whole else part"""
    i = blk[1] + 1
    while i < lim and bt[i] in " \t\n":
        i += 1
    if not bt.startswith("else", i) or (i + 4 < lim and (bt[i + 4].isalnum() or bt[i + 4] == "_")):
        return None
    a = i
    i += 4
    while i < lim and bt[i] in " \t\n":
        i += 1
    if bt.startswith("if", i):
        j = bt.find("(", i)
        q = R.match_paren(bt, j)
        k = q + 1
        while k < lim and bt[k] in " \t\n":
            k += 1
        if k < lim and bt[k] == "{":
            e = R.match_paren(bt, k, "{", "}")
            nxt = else_span(bt, (k, e), lim)
            return (a, nxt[1] if nxt else e)
        e = R1.stmt_end(bt, k, lim)
        return (a, e)
    if i < lim and bt[i] == "{":
        return (a, R.match_paren(bt, i, "{", "}"))
    return (a, R1.stmt_end(bt, i, lim))


def on_path(bt, body, cond_pos, cond_last, exit_span, p):
    """criteria 一.2: is the statement at p on the continuing path after the condition?"""
    ba, bb = body
    if p <= cond_last or (exit_span and exit_span[0] <= p <= exit_span[1]):
        return False
    blocks = blocks_of(bt, ba, bb)
    encl = sorted([x for x in blocks if x[0] < cond_pos < x[1]], key=lambda x: x[1] - x[0])
    child = None
    for B in encl:
        if B[0] < p < B[1]:
            if is_switch(bt, B):
                labs = case_labels(bt, B, blocks)
                if region(labs, cond_pos) != region(labs, p):
                    return False
            if child is not None:
                es = else_span(bt, child, B[1])
                if es and es[0] <= p <= es[1]:
                    return False
            return True
        if is_switch(bt, B):
            labs = case_labels(bt, B, blocks)
            r0 = region(labs, cond_pos)
            nxt = [x for x in labs if x > r0]
            seg_end = nxt[0] if nxt else B[1]
            last = (R.last_stmt(bt[r0:seg_end]) or "").strip() if r0 >= 0 else ""
            if EXIT_LAST.match(last):
                return False
        elif block_exits(bt, B):
            return False
        child = B
    return False


# ------------------------------------------------------------------ package with path flags (recvrole4.build_pkg + positions)
def uses_after5(raw, bt, ls, body_a, body_b, start, exit_span, names):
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
            p0 = i + len(s_b) - len(s_b.lstrip())
            ln = R1.line_no(ls, p0)
            if R1.reassigned(s_b, v):
                stop = {"line": ln, "text": R4.clean(raw[i:j + 1])[:160]}
                break
            out.append({"line": ln, "text": R4.clean(raw[i:j + 1]), "op": R1.op_kind(s_b, re.escape(v)), "var": v, "pos": p0})
        i = j + 1
    return out, stop


def build_pkg5(C, a):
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
    use, stop = uses_after5(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
    for x in use:
        x["on_path"] = on_path(bt, (ba, bb), st0, last, ex, x["pos"])
    stm = [{"n": 1, "role": "签名", "line": f["line"], "text": R4.clean(R1.signature(raw, bt, ls, f))},
           {"n": 2, "role": "条件", "line": a["line"], "text": R4.clean(raw[st0:cq + 1])}]
    if ex:
        stm.append({"n": 3, "role": "出口", "line": R1.line_no(ls, ex[0]), "text": R4.clean(raw[ex[0]:ex[1] + 1])})
    for c in a.get("chains") or []:
        if c["depth"] == 1 and c.get("via_line"):
            hs = C.src.get(c["holder"].split(":")[0])
            if hs:
                stm.append({"n": len(stm) + 1, "role": "调用者传值", "line": c["via_line"], "text": R4.clean(hs[0].split("\n")[c["via_line"] - 1])})
            break
    room = R1.MAX_STMTS - len(stm)
    uses = use[:room]
    dropped = max(0, len(use) - room)
    while uses and (sum(len(x["text"]) for x in stm) + sum(len(x["text"]) for x in uses)) // 3 > R4.MAX_TOK:
        uses.pop()
        dropped += 1
    for x in uses:
        stm.append({"n": len(stm) + 1, "role": "使用", "line": x["line"], "text": x["text"], "op": x["op"], "on_path": x["on_path"]})
    callees = sorted({m for x in stm[1:] for m in re.findall(r"\b([A-Za-z_]\w*)\s*\(", x["text"])
                      if m not in R.KW and m not in R.WRAP and m in C.by_name and not re.fullmatch(r"[A-Z0-9_]+", m)})
    pkg = {"stmts": stm, "n": len(stm), "tok_est": sum(len(x["text"]) for x in stm) // 3, "callees": callees, "dropped_uses": dropped,
           "on_path_uses": [x["n"] for x in stm if x.get("on_path")]}
    return {"package": pkg, "param": pname, "aliases": names[1:], "params": params, "use_stop": stop}, ("有使用证据" if uses else "没有使用语句")


def unit_from(C, a, uid, extra):
    r, st = build_pkg5(C, a)
    if not r:
        return dict(uid=uid, status=st)
    u = dict(a, uid=uid, status=st, file=a["origin"].split(":")[0], **r, **extra)
    u["depth"] = min([c["depth"] for c in a.get("chains") or []] or [a.get("depth", 0)])
    return u


def package_text(u, extra=None):
    """recvrole2.package_text, but the on_path flag is never shown to the model"""
    return R2.package_text(u, extra)


# ------------------------------------------------------------------ checker (role only)
def check5(u, ans):
    if not isinstance(ans, dict):
        return "拒收", ["格式：不是 JSON 对象"]
    st = {x["n"]: x for x in u["package"]["stmts"]}
    role = ans.get("role")
    if role not in ROLES or "value" not in ans or "condition" not in ans:
        return "拒收", ["格式：字段或角色不对"]
    ev = ans.get("evidence") or []
    if not isinstance(ev, list) or any(not isinstance(e, int) or e not in st for e in ev):
        return "拒收", ["格式：证据编号不在包里"]
    if role == "证据不足":
        return "未解决", []
    names = [u["param"]] + (u.get("aliases") or [])
    if ans.get("value") not in names:
        return "拒收", [f"错对象：{ans.get('value')}"]
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    if ans.get("condition") != cno:
        return "拒收", [f"错条件：{ans.get('condition')}"]
    cond = R4.inner_cond(st[cno]["text"])
    ops = R4.split_top(cond)
    if len(ops) >= 2:
        others = [x for x in (u.get("params") or []) if x not in names]
        nulled = [x for x in others for o in ops if re.fullmatch(R4.NULLCHK.format(x=re.escape(x)), o.strip())]
        if nulled and all(R4.only_call_arg(cond, x) for x in names if re.search(rf"\b{re.escape(x)}\b", cond)):
            return "拒收", [f"C10：值归错（条件判空的是另一个形参 {nulled[0]}）"]
    if role != "使用前提":
        return "非前提角色", []
    if not u["package"].get("on_path_uses"):
        return "待补证", ["路径检查没挑出继续路径上的使用语句"]
    return "已核对前提", []


def program_answer5(u):
    role = R2.PROXY2ROLE[u["proxy"]]
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    return {"value": u["param"], "condition": cno, "role": role, "evidence": [cno]}


def correct5(lab, u, ans, outcome):
    if lab["role"] == "不能裁定" or ans is None or outcome in ("拒收", "未解决"):
        return False
    return ans.get("role") == lab["role"] and ans.get("value") in [lab["value"]] + (u.get("aliases") or [])


# ------------------------------------------------------------------ path regression on recvrole4's held-out (0 calls)
def pathreg():
    R1.export()
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    units4 = json.load(open(R4.HERE / "units.json", encoding="utf-8"))
    labs4 = {x["uid"]: x for x in jload(R4.HERE / "final_labels.json")["labels"]}
    rev = {}
    for f in ("claude_labels.json", "codex_labels.json"):
        for x in jload(R4.HERE / f)["labels"]:
            rev.setdefault(x["uid"], set()).update(x.get("uses") or [])
    rows, tp, fp, fn = [], 0, 0, 0
    for u4 in units4:
        line_of = {x["n"]: x["line"] for x in u4["package"]["stmts"]}
        gold = {line_of[n] for n in rev.get(u4["uid"], set()) if n in line_of}
        u5 = unit_from(ctx[u4["ver"]], u4, u4["uid"], {})
        if u5.get("status") not in ("有使用证据", "没有使用语句"):
            rows.append({"uid": u4["uid"], "status": u5.get("status")})
            continue
        sel = {x["line"] for x in u5["package"]["stmts"] if x.get("on_path")}
        allu = {x["line"] for x in u5["package"]["stmts"] if x["role"] == "使用"}
        if labs4[u4["uid"]]["role"] == "使用前提":
            tp += len(sel & gold)
            fp += len(sel - gold)
            fn += len(gold - sel)
        rows.append({"uid": u4["uid"], "label_role": labs4[u4["uid"]]["role"], "uses_all": sorted(allu), "on_path": sorted(sel),
                     "reviewers": sorted(gold), "aliases": u5["aliases"]})
    by = {r["uid"]: r for r in rows}
    res = {"N06_none": by["N06"]["on_path"] == [], "precision_on_premise": round(tp / (tp + fp), 3) if tp + fp else None,
           "coverage_on_premise": round(tp / (tp + fn), 3) if tp + fn else None, "tp": tp, "fp": fp, "fn": fn, "rows": rows}
    jdump(res, HERE / "pathreg.json")
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False))
    for r in rows:
        print(r)


# ------------------------------------------------------------------ dev (<= 10 calls)
def dev():
    R1.export()
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    u4 = {u["uid"]: u for u in json.load(open(R4.HERE / "units.json", encoding="utf-8"))}
    u3 = {u["uid"]: u for u in json.load(open(R3.HERE / "units.json", encoding="utf-8"))}
    units = []
    for src, ids in ((u4, ("N04", "N06", "N07", "N08", "N10", "N26")), (u3, ("H05", "H17", "H26", "H29"))):
        for uid in ids:
            x = src[uid]
            units.append(unit_from(ctx[x["ver"]], x, uid, {k: x[k] for k in ("shape", "preds", "proxy", "cond", "origin_arch", "origin_layer")}))
    res = []
    for u in units:
        rec, hit = R2.ask(package_text(u), cache=OUT_DEV / "cache", out=OUT_DEV, budget=BUDGET_DEV)
        a = R2.parse(rec.get("content")) if rec.get("ok") else None
        oc, why = check5(u, a) if a is not None else ("未解决", ["请求失败或解析失败"])
        res.append({"uid": u["uid"], "outcome": oc, "why": why, "answer": a, "on_path_uses": u["package"]["on_path_uses"],
                    "prog": list(check5(u, program_answer5(u)))})
        print(u["uid"], oc, why, u["package"]["on_path_uses"], json.dumps(a, ensure_ascii=False)[:220], flush=True)
    jdump({"units": units, "answers": res}, OUT_DEV / "dev.json")


# ------------------------------------------------------------------ draw
def draw():
    R1.export()
    devf = jload(R1.OUT / "dev_families.json")
    seen = set(devf["seen_families"])
    held1 = {h["fam"] for h in jload(R1.HERE / "heldout.json")["held_out"]}
    dev2 = {f"{u['origin'].split(':')[0]}::{u['origin'].split(':')[-1]}" for u in jload(R2.HERE / "dev_units.json")["units"]}
    held4 = {u["fam"] for u in json.load(open(R4.HERE / "units.json", encoding="utf-8"))}
    excl_f = seen | held1 | dev2 | held4
    excl_n = {R4.fam_name(f) for f in excl_f}
    pool = defaultdict(list)
    for v in R1.VERS:
        for u in jload(R1.OUT / v / "units.json.gz"):
            if u["status"] != "有使用证据" or u["fam"] in excl_f or R4.fam_name(u["fam"]) in excl_n:
                continue
            pool[R4.fam_name(u["fam"])].append(u)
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
            x = unit_from(ctx[u["ver"]], u, f"M{len(picked) + 1:02d}",
                          {k2: u[k2] for k2 in ("shape", "preds", "proxy", "cond", "origin_arch", "origin_layer", "fam")})
            if x.get("status") != "有使用证据":
                skipped.append({"name": n, "why": x.get("status")})
                continue
            x["stratum"] = lab
            picked.append(x)
            k += 1
    held = [{"uid": u["uid"], "fam": u["fam"], "stratum": u["stratum"], "ver": u["ver"], "origin": u["origin"], "line": u["line"],
             "slot": u["slot"]} for u in picked]
    jdump({"criteria": "d06ac426", "seed": SEED, "excluded_families": len(excl_f), "excluded_names": len(excl_n), "pool_names": len(pool),
           "strata": {k: len(v) for k, v in strata.items()}, "skipped": skipped, "held_out": held}, HERE / "heldout.json")
    open(HERE / "heldout_sha256.txt", "w").write(hashlib.sha256(open(HERE / "heldout.json", "rb").read()).hexdigest() + "  heldout.json\n")
    keep = ("uid", "fam", "stratum", "ver", "origin", "line", "slot", "param", "aliases", "params", "shape", "preds", "proxy", "cond", "file",
            "origin_arch", "origin_layer", "depth", "chains", "package")
    units = [{k: u.get(k) for k in keep} for u in picked]
    jdump(units, HERE / "units.json")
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
              "package": package_text(u), "source": src, "callers": callers[:3]}
        items.append(it)
        md.append(f"## {u['uid']}  {u['origin']}（版本 {u['ver']}）\n\n证据包（模型看到的就是这些）：\n\n```\n{it['package']}\n```\n")
        if src:
            md.append(f"函数源码（第 {src['from']}～{src['to']} 行{'，已截断' if src['truncated'] else ''}）：\n\n```c\n{src['text']}\n```\n")
        if callers:
            md.append("调用者（继承来的，只列一层）：\n\n" + "\n".join(f"- `{c['holder']}` 第 {c['line']} 行：`{c['text']}`" for c in callers[:3]) + "\n")
    jdump({"items": items}, HERE / "review_items.json")
    open(HERE / "review_items.md", "w", encoding="utf-8").write("\n".join(md))
    print("pool names", len(pool), {k: len(v) for k, v in strata.items()}, "picked", len(picked), Counter(u["stratum"] for u in units),
          Counter(u["ver"] for u in units), "skipped", len(skipped), "max tok", max(u["package"]["tok_est"] for u in units),
          "units without on-path use", sum(not u["package"]["on_path_uses"] for u in units))


# ------------------------------------------------------------------ run / score / g6
def run():
    if not (HERE / "final_labels.json").exists():
        raise SystemExit("final_labels.json missing")
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    res = []
    for u in units:
        rec, hit = R2.ask(package_text(u), cache=OUT / "cache", out=OUT, budget=BUDGET)
        a1 = R2.parse(rec.get("content")) if rec.get("ok") else None
        e = {"uid": u["uid"], "first": {"ok": rec.get("ok"), "cached": hit, "answer": a1, "secs": rec.get("secs"), "error": rec.get("error")}}
        final = a1
        need = a1.get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = R3.callee_def(ctx[u["ver"]], u, need)
            if d:
                rec2, hit2 = R2.ask(package_text(u, d), cache=OUT / "cache", out=OUT, budget=BUDGET)
                a2 = R2.parse(rec2.get("content")) if rec2.get("ok") else None
                e["second"] = {"need": need, "where": d["where"], "ok": rec2.get("ok"), "answer": a2}
                final = a2
        oc, why = check5(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
        jdump(res, OUT / "answers.json")
        print(u["uid"], oc, why, json.dumps(final, ensure_ascii=False)[:220], flush=True)


def gates5(units, labs, ans):
    U = {u["uid"]: u for u in units}
    rows = []
    for u in units:
        L, a = labs[u["uid"]], ans.get(u["uid"], {})
        pa = program_answer5(u)
        po, _ = check5(u, pa)
        rows.append({"uid": u["uid"], "label_role": L["role"], "label_value": L["value"], "decidable": L["role"] != "不能裁定",
                     "model": a.get("outcome"), "model_role": (a.get("final") or {}).get("role"), "model_value": (a.get("final") or {}).get("value"),
                     "model_ok": correct5(L, u, a.get("final"), a.get("outcome")), "prog": po, "prog_role": pa["role"],
                     "prog_ok": correct5(L, u, pa, po), "on_path_uses": u["package"]["on_path_uses"]})
    du = [r for r in rows if r["decidable"]]
    need = math.ceil(0.9 * len(du))
    g1 = {"decidable": len(du), "correct": sum(r["model_ok"] for r in du), "need": need, "pass": bool(du) and sum(r["model_ok"] for r in du) >= need}
    fix = [r["uid"] for r in du if r["model_ok"] and not r["prog_ok"]]
    brk = [r["uid"] for r in du if r["prog_ok"] and not r["model_ok"]]
    g2 = {"corrections": fix, "new_errors": brk, "net": len(fix) - len(brk), "pass": len(fix) - len(brk) >= 3,
          "prog_correct": sum(r["prog_ok"] for r in du)}
    acc = [r for r in rows if r["model"] == "已核对前提"]
    good = [r for r in acc if r["label_role"] == "使用前提" and r["model_value"] in [r["label_value"]] + (U[r["uid"]]["aliases"] or [])]
    g3 = {"accepted": len(acc), "accepted_correct": len(good), "precision": round(len(good) / len(acc), 3) if acc else None,
          "accepted_wrong": [r["uid"] for r in acc if r not in good], "pass": len(acc) >= 10 and len(good) / len(acc) >= 0.9}
    pre = [r for r in du if r["label_role"] == "使用前提"]
    g4 = {"premise_units": len(pre), "model_correct": sum(r["model_ok"] for r in pre), "prog_correct": sum(r["prog_ok"] for r in pre)}
    g4["pass"] = len(pre) >= 10 and g4["model_correct"] >= g4["prog_correct"]
    wo = [r["uid"] for r in acc if r["model_value"] not in [r["label_value"]] + (U[r["uid"]]["aliases"] or [])]
    g5 = {"accepted_wrong_object": wo, "pass": not wo}
    return rows, {"G1": g1, "G2": g2, "G3": g3, "G4": g4, "G5": g5}


def score():
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    labs = {x["uid"]: x for x in jload(HERE / "final_labels.json")["labels"]}
    ans = {a["uid"]: a for a in jload(OUT / "answers.json")}
    rows, g = gates5(units, labs, ans)
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res.update(rows=rows, **g)
    res["outcomes"] = {"model": dict(Counter(r["model"] for r in rows)), "prog": dict(Counter(r["prog"] for r in rows))}
    # report only: path check vs the reviewers' uses on units labelled 使用前提
    rev = defaultdict(set)
    for f in ("claude_labels.json", "codex_labels.json"):
        for x in jload(HERE / f)["labels"]:
            rev[x["uid"]].update(x.get("uses") or [])
    tp = fp = fn = 0
    for u in units:
        if labs[u["uid"]]["role"] != "使用前提":
            continue
        sel, gold = set(u["package"]["on_path_uses"]), rev[u["uid"]]
        tp, fp, fn = tp + len(sel & gold), fp + len(sel - gold), fn + len(gold - sel)
    res["path_check_report"] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                                "coverage": round(tp / (tp + fn), 3) if tp + fn else None}
    jdump(res, HERE / "result.json")
    print(json.dumps({k: res[k] for k in ("G1", "G2", "G3", "G4", "G5", "outcomes", "path_check_report")}, ensure_ascii=False, indent=1))


def g6(clean_src=False):
    calls = json.load(open(OUT / "calls.json")) if (OUT / "calls.json").exists() else []
    dcalls = json.load(open(OUT_DEV / "calls.json")) if (OUT_DEV / "calls.json").exists() else []
    units = json.load(open(HERE / "units.json", encoding="utf-8"))
    old = {a["uid"]: a for a in jload(OUT / "answers.json")}
    ctx = {v: R3.VCtx(v) for v in R1.VERS}
    same = 0
    for u in units:
        rec, _ = R2.ask(package_text(u), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
        a = R2.parse(rec.get("content"))
        o = old[u["uid"]]
        if o.get("second"):
            d = R3.callee_def(ctx[u["ver"]], u, o["second"]["need"])
            rec2, _ = R2.ask(package_text(u, d), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
            a = R2.parse(rec2.get("content"))
        oc, _ = check5(u, a) if a is not None else ("未解决", [])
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
        spec = importlib.util.spec_from_file_location("recvrole5_fixtures", HERE / "fixtures.py")
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    elif a[0] == "g6":
        g6("clean" in a)
    else:
        {"pathreg": pathreg, "dev": dev, "draw": draw, "run": run, "score": score}[a[0]]()
