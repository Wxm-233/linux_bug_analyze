"""pathchk_20261129: per-path sufficiency of guards for ORD and XV-L rows of the official table (criteria 98a1352c...).
Text level over df, no build, no LLM. Imports recvreq / recvchk read-only. WSL.

    python3 pathchk.py fixtures | run | g4
"""
import json
import os
import re
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvreq_20261129"))
sys.path.insert(0, str(CT / "recvchk_20261129"))
import recvreq as R   # noqa: E402
import recvchk as RC  # noqa: E402

GIT = R.GIT
DF = R.DF
TABLE = CT / "evid4_20261128" / "out" / "table.json"
OUT = HERE / "out"
ROOT = [str(GIT)]          # source root (fixtures override)
GITMODE = [True]
WRAP = {"unlikely", "likely", "WARN_ON", "WARN_ON_ONCE", "data_race", "READ_ONCE"}
LEVELS = ("pte", "pmd", "pud")
MAXORD = "MAX_PAGECACHE_ORDER"
REGRESS = {140: "B-2026-11-16-1", 152: "B-2026-11-15-2", 164: "B-2026-11-16-2", 23: "B-2026-11-16-3"}


# ------------------------------------------------------------------ parsing helpers
@lru_cache(maxsize=4096)
def parsed(rel):
    return RC.functions(ROOT[0], rel)


def func_at(rel, name, line):
    P = parsed(rel)
    if not P:
        return None, None
    best = None
    for f in P["funcs"]:
        if f["name"] != name:
            continue
        end = P["line_of"](f["boff"] + len(f["body"]))
        if f["line"] - 3 <= line <= end:
            return P, f
        best = best or f
    return P, best


def offsets_on_line(P, f, line, token):
    out = []
    for m in re.finditer(r"(?<![\w>.])" + re.escape(token) + r"\b", f["body"]):
        if P["line_of"](f["boff"] + m.start()) == line:
            out.append(m.start())
    return out


def stmt_range(body, r):
    """range [r, e] of the statement starting at r (block or single statement)"""
    while r < len(body) and body[r] in " \t\n":
        r += 1
    if r < len(body) and body[r] == "{":
        return r, R.match_paren(body, r, "{", "}")
    if body.startswith("if", r) and re.match(r"if\s*\(", body[r:]):
        a = body.index("(", r)
        b = R.match_paren(body, a)
        s, e = stmt_range(body, b + 1)
        k = e + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        if body.startswith("else", k) and not re.match(r"else\w", body[k:k + 5]):
            s2, e2 = stmt_range(body, k + 4)
            return r, e2
        return r, e
    e, d = r, 0
    while e < len(body):
        ch = body[e]
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif ch == ";" and d == 0:
            break
        e += 1
    return r, e


def if_stmts(body):
    out = []
    for m in re.finditer(r"\bif\s*\(", body):
        a = m.end() - 1
        b = R.match_paren(body, a)
        if b < 0:
            continue
        ts, te = stmt_range(body, b + 1)
        k = te + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        es = ee = None
        if body.startswith("else", k) and not re.match(r"else\w", body[k:k + 5]):
            es, ee = stmt_range(body, k + 4)
        out.append({"start": m.start(), "cond": body[a + 1:b], "then": (ts, te), "else": (es, ee) if es is not None else None})
    return out


def loops(body):
    out = []
    for m in re.finditer(r"\b(for|while)\s*\(", body):
        b = R.match_paren(body, m.end() - 1)
        if b < 0:
            continue
        k = b + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        if k < len(body) and body[k] == ";":
            continue
        s, e = stmt_range(body, b + 1)
        out.append((s, e))
    for m in re.finditer(r"\bdo\s*\{", body):
        e = R.match_paren(body, m.end() - 1, "{", "}")
        out.append((m.end() - 1, e))
    return out


def exits(text, inloop):
    t = text.strip()
    if t.startswith("{"):
        t = t[1:-1] if t.endswith("}") else t[1:]
    last = R.last_stmt(t) or t.strip()
    if re.match(r"(return\b|goto\s+\w+)", last):
        return True
    if inloop and re.match(r"(continue|break)\s*;", last):
        return True
    return False


def guards(body, u):
    """(cond, holds) pairs that dominate offset u: enclosing branches and earlier exiting ifs in an enclosing block"""
    iv = RC.brace_intervals(body)
    upath = RC.block_path(iv, u)
    lps = loops(body)
    out = []
    for s in if_stmts(body):
        ts, te = s["then"]
        if ts <= u <= te:
            out.append((s["cond"], True, s["start"], "包住（then）"))
            continue
        if s["else"] and s["else"][0] <= u <= s["else"][1]:
            out.append((s["cond"], False, s["start"], "包住（else）"))
            continue
        end = s["else"][1] if s["else"] else te
        if end < u and s["else"] is None and RC.block_path(iv, s["start"]) <= upath:
            inloop = any(a <= s["start"] and u <= b for a, b in lps)
            if exits(body[ts:te + 1], inloop):
                out.append((s["cond"], False, s["start"], "提前退出"))
    return out


# ------------------------------------------------------------------ condition logic
def strip(e):
    e = e.strip()
    for _ in range(8):
        while e.startswith("(") and R.match_paren(e, 0) == len(e) - 1:
            e = e[1:-1].strip()
        m = re.match(r"(\w+)\s*\(", e)
        if m and m.group(1) in WRAP and R.match_paren(e, m.end() - 1) == len(e) - 1:
            e = R.split_top(e[m.end():-1])[0].strip()
            continue
        break
    return e


def split_op(e, op):
    parts, d, cur, i = [], 0, 0, 0
    while i < len(e):
        ch = e[i]
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif d == 0 and e.startswith(op, i):
            parts.append(e[cur:i])
            i += len(op)
            cur = i
            continue
        i += 1
    parts.append(e[cur:])
    return [p.strip() for p in parts]


def literals(e, neg=False):
    """set of literal facts (atom_text, positive) that definitely hold when e (or !e if neg) holds"""
    e = strip(e)
    ors = split_op(e, "||")
    if len(ors) > 1:
        if not neg:
            sets = [literals(x, False) for x in ors]
            return set.intersection(*sets)
        return set().union(*[literals(x, True) for x in ors])
    ands = split_op(e, "&&")
    if len(ands) > 1:
        if not neg:
            return set().union(*[literals(x, False) for x in ands])
        sets = [literals(x, True) for x in ands]
        return set.intersection(*sets)
    if e.startswith("!") and not e.startswith("!="):
        return literals(e[1:], not neg)
    return {(re.sub(r"\s+", "", e), not neg)}


def norm(x):
    x = re.sub(r"\s+", "", x)
    for _ in range(3):
        x = re.sub(r"(?<![\w\)\]])\(([A-Za-z_][\w\.]*(?:->\w+)*)\)", r"\1", x)
    for _ in range(4):
        while x.startswith("(") and R.match_paren(x, 0) == len(x) - 1:
            x = x[1:-1]
        m = re.match(r"\((?:const)?(?:struct)?\w+\*?\)(.*)$", x)
        if m:
            x = m.group(1)
    return x


def aliases(body, u, v):
    """expressions denoting the same page-table value as v (before offset u)"""
    v = norm(v)
    al = {v}
    ptr = v[1:] if v.startswith("*") else None
    asg = list(re.finditer(r"([A-Za-z_][\w\.\->]*)\s*=(?!=)\s*([^;]+);", body[:u]))
    last_v = max([i for i, m in enumerate(asg) if norm(m.group(1)) == v], default=None)
    for i, m in enumerate(asg):
        lhs, rhs = norm(m.group(1)), norm(m.group(2))
        if lhs == v and i != last_v:
            continue                       # only the reaching (last) assignment to v counts
        mm = re.fullmatch(r"(?:ptep_get|pmdp_get|pudp_get|ptep_get_lockless|pmdp_get_lockless|READ_ONCE)\((.*)\)", rhs)
        src = None
        if mm:
            a = mm.group(1)
            src = a[1:] if a.startswith("*") else a
        elif rhs.startswith("*"):
            src = rhs[1:]
        if src is not None and ptr is not None and norm(src) == ptr:
            al.add(lhs)
        if lhs == v and src is not None:
            al.add("*" + norm(src))
    if ptr is not None:
        al.add("*" + ptr)
    return al


def atom_call(atom):
    m = re.fullmatch(r"(\w+)\((.*)\)", atom)
    if not m:
        return None, None
    args = R.split_top(m.group(2))
    return m.group(1), (norm(args[0]) if args else "")


def judge_pt(conds, al, need):
    """need: 'present' | 'swap'. returns (sufficient, related, why)"""
    lits = set()
    related, why = [], []
    for c, holds, off, kind in conds:
        L = literals(c, not holds)
        for atom, pos in L:
            fn, arg = atom_call(atom)
            if fn and arg in al:
                related.append((kind, c.strip()[:120], holds))
                lits.add((fn, arg, pos))
    for fn, arg, pos in lits:
        if need == "present" and pos and re.fullmatch(r"(pte|pmd|pud)_(present|trans_huge)", fn):
            return True, related, f"{fn}({arg})"
        if need == "swap" and pos and fn in ("is_swap_pte", "is_swap_pmd"):
            return True, related, f"{fn}({arg})"
    if need == "swap":
        for lvl in LEVELS:
            for arg in al:
                if (f"{lvl}_present", arg, False) in lits and (f"{lvl}_none", arg, False) in lits:
                    return True, related, f"!{lvl}_present && !{lvl}_none ({arg})"
    return False, related, None


def judge_ord(conds, body, u, v):
    """ORD: a comparison with MAX_PAGECACHE_ORDER over v (or a variable assigned from an expression with v) that bounds v"""
    vars_ = {v}
    for m in re.finditer(r"([A-Za-z_]\w*)\s*=(?!=)\s*([^;]+);", body[:u]):
        if re.search(r"\b" + re.escape(v) + r"\b", m.group(2)):
            vars_.add(m.group(1))
    related = []
    for m in re.finditer(r"\bBUILD_BUG_ON\s*\(", body[:u]):
        b = R.match_paren(body, m.end() - 1)
        c = body[m.end():b]
        if MAXORD in c and any(re.search(r"\b" + re.escape(x) + r"\b", c) for x in vars_) and re.search(r">", c):
            return True, related, "BUILD_BUG_ON(" + c.strip()[:80] + ")"
    for c, holds, off, kind in conds:
        for atom, pos in literals(c, not holds):
            mentions = any(re.search(r"\b" + re.escape(x) + r"\b", atom) for x in vars_)
            if mentions or "MAX_PAGE" in atom:
                related.append((kind, c.strip()[:120], holds))
            if not mentions or MAXORD not in atom:
                continue
            m = re.fullmatch(r"(.+?)(<=|>=|<|>)(.+)", atom)
            if not m:
                continue
            lhs, op, rhs = m.groups()
            if MAXORD in rhs:
                bounded = (op in ("<", "<=")) == pos       # v op MAX holds (pos) -> v<=MAX when op is < or <=
            elif MAXORD in lhs:
                bounded = (op in (">", ">=")) == pos
            else:
                continue
            if bounded:
                return True, related, ("" if pos else "!") + atom
    for m in re.finditer(r"([A-Za-z_]\w*)\s*=\s*min(?:_t)?\s*\(([^;]*)\)\s*;", body[:u]):
        if MAXORD in m.group(2) and m.group(1) in vars_:
            return True, related, "min(..., MAX_PAGECACHE_ORDER)"
    return False, related, None


# ------------------------------------------------------------------ callers
@lru_cache(maxsize=1024)
def callers_of(name, def_rel, is_static):
    if GITMODE[0]:
        r = subprocess.run(["git", "-C", ROOT[0], "grep", "-n", "-w", name, "--", "*.c", "*.h"], capture_output=True, text=True)
        hits = r.stdout.splitlines()
    else:
        hits = []
        for dp, _, fs in os.walk(ROOT[0]):
            for fn in fs:
                if fn.endswith((".c", ".h")):
                    p = os.path.join(dp, fn)
                    for i, ln in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
                        if re.search(r"\b" + re.escape(name) + r"\b", ln):
                            hits.append(f"{os.path.relpath(p, ROOT[0]).replace(os.sep, '/')}:{i}:{ln}")
    calls, taken = [], False
    for h in hits:
        rel, ln, text = h.split(":", 2)
        if R.layer_of(rel)[0] != "common":
            continue
        if is_static and rel != def_rel and not def_rel.endswith(".h"):
            continue
        P = parsed(rel)
        if not P:
            continue
        for f in P["funcs"]:
            if f["name"] == name and rel == def_rel:
                continue
            for off in offsets_on_line(P, f, int(ln), name):
                rest = f["body"][off + len(name):].lstrip()
                if rest.startswith("("):
                    calls.append((rel, f["name"], int(ln), off))
                else:
                    taken = True
        if not any(f for f in P["funcs"] if P["line_of"](f["boff"]) <= int(ln) <= P["line_of"](f["boff"] + len(f["body"]))):
            if re.search(r"[=,{]\s*&?\s*" + re.escape(name) + r"\s*[,}]", text):
                taken = True
    return calls, taken


# ------------------------------------------------------------------ one use point, recursively up the callers
def check(rel, fname, f, P, u, v, need, depth=0, seen=()):
    body = f["body"]
    conds = guards(body, u)
    if need != "ord":                     # criteria 二.2: a guard is void if v (or an alias variable) is reassigned after it
        names = {re.match(r"[A-Za-z_]\w*", a.lstrip("*")).group(0) for a in aliases(body, u, v) if re.match(r"\*?[A-Za-z_]", a)}
        conds = [c for c in conds if not any(re.search(r"(?<![\w>.])" + re.escape(n) + r"\s*=(?!=)", body[c[2]:u]) for n in names)]
    if need == "ord":
        ok, related, why = judge_ord(conds, body, u, v)
    else:
        al = aliases(body, u, v)
        ok, related, why = judge_pt(conds, al, need)
    here = {"func": fname, "file": rel, "depth": depth, "related": related[:6]}
    if ok:
        return {"verdict": "充分保护（本函数）" if depth == 0 else f"充分保护（调用方 {depth} 层）", "why": why, "trail": [here]}
    # go up?
    base = norm(v).lstrip("*")
    pmatch = re.match(r"([A-Za-z_]\w*)", base)
    param = pmatch.group(1) if pmatch else None
    if need != "ord" and param not in f["params"]:          # amendment 2 (1): an alias of v that is (derived from) a parameter
        for a in sorted(aliases(body, u, v)):
            m2 = re.match(r"\*?([A-Za-z_]\w*)", a)
            if m2 and m2.group(1) in f["params"] and not re.search(r"(?<![\w>.])" + re.escape(m2.group(1)) + r"\s*=(?!=)", body[:u]):
                v, param = a, m2.group(1)
                break
    upable = need == "ord" or (param in f["params"] and not any(re.search(r"(?<![\w>.])" + re.escape(param) + r"\s*=(?!=)", body[:u]) for _ in [0]))
    if depth >= 3 or not upable or (fname, rel) in seen:
        verdict = "守卫不充分" if related else "无保护"
        return {"verdict": verdict, "why": None, "trail": [here], "stop": "深度上限" if depth >= 3 else ("值不来自形参" if not upable else "递归")}
    is_static = bool(re.search(r"\bstatic\b", P["t"][max(0, f["boff"] - 400):f["boff"]].split(";")[-1].split("}")[-1]))
    calls, taken = callers_of(fname, rel, is_static)
    if taken or not calls:
        verdict = "守卫不充分" if related else "说不清"
        return {"verdict": verdict, "why": None, "trail": [here], "stop": "作为回调被取地址" if taken else "找不到调用处"}
    results = []
    for crel, cname, cln, coff in calls:
        CP, cf = func_at(crel, cname, cln)
        if cf is None:
            continue
        if need == "ord":
            v2 = v
        else:
            a = R.match_paren(cf["body"], cf["body"].index("(", coff))
            args = R.split_top(cf["body"][cf["body"].index("(", coff) + 1:a])
            idx = f["params"].index(param)
            if idx >= len(args):
                continue
            v2 = re.sub(r"(?<![\w>.])" + re.escape(param) + r"\b", lambda _m: "(" + args[idx] + ")", norm(v), count=1)
            v2 = norm(v2)
            if v2.startswith("*&"):
                v2 = v2[2:]
        results.append(check(crel, cname, cf, CP, coff, v2, need, depth + 1, seen + ((fname, rel),)))
    if not results:
        return {"verdict": "守卫不充分" if related else "说不清", "trail": [here], "stop": "调用处无法解析"}
    if all(r["verdict"].startswith("充分保护") for r in results):
        k = max(int(re.search(r"(\d+)", r["verdict"]).group(1)) if "调用方" in r["verdict"] else depth + 1 for r in results)
        return {"verdict": f"充分保护（调用方 {k} 层）", "why": [r.get("why") for r in results][:4], "trail": [here] + [t for r in results for t in r["trail"]][:8]}
    bad = [r for r in results if not r["verdict"].startswith("充分保护")]
    order = ["守卫不充分", "无保护", "说不清"]
    worst = sorted(bad, key=lambda r: order.index(r["verdict"]) if r["verdict"] in order else 9)[0]
    v_ = worst["verdict"] if not related else "守卫不充分"
    return {"verdict": v_, "why": None, "trail": [here] + worst["trail"][:6], "callers": len(results), "callers_ok": len(results) - len(bad)}


def row_task(r):
    if r["engine"] == "ORD":
        names = [x for x in r["sig"].split("|") if x]
        return [(n, "ord", n) for n in names]
    parts = r["sig"].split("|")          # lift|callee@pos|iface|value
    callee = parts[1].split("@")[0]
    iface, val = parts[2], parts[3]
    need = "swap" if re.match(r"(pte|pmd|pud)_swp_", iface) else "present"
    return [(callee, need, val)]


def run_row(r):
    P, f = func_at(r["file"], r["func"], r["line"])
    if f is None:
        return {"no": r["no"], "verdict": "说不清", "stop": "找不到函数"}
    per = []
    tasks = row_task(r)
    if r["engine"] == "ORD":              # amendment 1: ORD use points come from the row's evidence (this function only)
        lines = sorted({e["line"] for e in r.get("evidence", []) if e.get("F", "").endswith(" " + r["func"])})
        tasks = [(e_iface, "ord", e_iface, ln) for ln in lines for e_iface in sorted({e["iface"] for e in r["evidence"] if e["line"] == ln})]
    else:
        tasks = [t + (r["line"],) for t in tasks]
    for token, need, val, line in tasks:
        offs = offsets_on_line(P, f, line, token)
        if need == "ord":                 # amendment 1 (3): an occurrence inside a MAX_PAGECACHE_ORDER comparison / BUILD_BUG_ON is a guard
            gs = [(s["start"], s["then"][0]) for s in if_stmts(f["body"]) if MAXORD in s["cond"]]
            bb = [(m.start(), R.match_paren(f["body"], m.end() - 1)) for m in re.finditer(r"\bBUILD_BUG_ON\s*\(", f["body"])]
            offs = [o for o in offs if not any(a <= o <= b for a, b in gs + bb)]
            if not offs:
                continue
        if not offs:
            per.append({"token": token, "verdict": "说不清", "stop": "使用点没找到"})
            continue
        v = val
        if need != "ord":
            v = norm(val.replace("+i", "")) if val.endswith("+i") else val
        res = check(r["file"], r["func"], f, P, offs[0], v, need)
        per.append(dict(res, token=token, need=need, value=v, use_line=line))
    order = ["无保护", "守卫不充分", "说不清", "充分保护（本函数）"]
    worst = sorted(per, key=lambda x: order.index(x["verdict"]) if x["verdict"] in order else 3.5)[0]
    return {"no": r["no"], "engine": r["engine"], "rule_id": r["rule_id"], "file": r["file"], "line": r["line"], "func": r["func"],
            "sig": r["sig"], "verdict": worst["verdict"], "per": per}


def rows81():
    t = json.load(open(TABLE, encoding="utf-8"))
    rows = t["rows"] if isinstance(t, dict) else t
    return [r for r in rows if r["路径保护"]["状态"] == "部分" and (r["engine"] == "ORD" or r.get("rule_id") == "XV-L")]


def run():
    from collections import Counter
    t0 = time.time()
    rows = rows81()
    res = [run_row(r) for r in rows]
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "verdicts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dist = {}
    for e in ("ORD", "XV"):
        dist[e] = dict(Counter(x["verdict"] for x in res if x["engine"] == e))
    g1 = {str(n): {"bug": b, "verdict": next(x["verdict"] for x in res if x["no"] == n)} for n, b in REGRESS.items()}
    g1_pass = all(not v["verdict"].startswith("充分保护") for v in g1.values())
    summ = {"rows": len(res), "dist": dist, "G1": g1, "G1_pass": g1_pass, "secs": round(time.time() - t0)}
    json.dump(summ, open(OUT / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    for x in res:
        print(x["no"], x["engine"], x["func"], x["line"], x["sig"][:50], "=>", x["verdict"], "|",
              [(p.get("why"), p.get("stop"), [t["func"] for t in p.get("trail", [])][:4]) for p in x["per"]][:2])


def g4():
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    head = subprocess.run(["git", "-C", str(GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    res = {"check_frozen": True, "head": head[:12], "status_lines": len(st.splitlines()) if st else 0, "pass": head == DF and not st,
           "at": time.strftime("%F %T")}
    p = HERE / "g4.json"
    d = json.load(open(p)) if p.exists() else []
    d.append(res)
    json.dump(d, open(p, "w"), indent=1)
    print(res)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    step = sys.argv[1]
    if step == "fixtures":
        sys.path.insert(0, str(HERE))
        import fixtures as FX
        FX.main(sys.modules[__name__])
    else:
        {"run": run, "g4": g4}[step]()
