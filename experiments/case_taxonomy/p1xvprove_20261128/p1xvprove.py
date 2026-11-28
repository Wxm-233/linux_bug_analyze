"""p1xvprove criteria 二/三: a proof layer over P1 and XV dom tasks judged 候选 / 未知 -- the requirement is proved from the
boundary records' guards with downchk2's reasoning (single guards, alias variables, clauses, leaf->present, is_swap_* ->
non-present non-none) plus one wrapper level. Engines are not changed; a proof only moves a task towards 满足.
WSL (selftest anywhere).

    python3 p1xvprove.py selftest   K0
    python3 p1xvprove.py run        K1, K2, K3, K5 -> out/
    python3 p1xvprove.py packet     K4 material -> review/
    python3 p1xvprove.py score      K4 agreement
"""
import gzip
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "downchk2_20261128"))
import downchk2 as D2  # noqa: E402   (imports downchk as D2.D; nothing of theirs is run or written)

D = D2.D
D.HERE = D2.HERE = HERE                          # downchk/downchk2 helpers write result.json here, never into their own rounds
REC = Path("/root/work/task4")
BUILDS = D.BUILDS
XV_TABLE = json.load(open(CT / "xvdom_20261116" / "table2.json", encoding="utf-8"))["table"]
XV_OLD = {"pte_mkuffd_wp": "pte_mkuffd", "pte_clear_uffd_wp": "pte_clear_uffd", "pmd_mkuffd_wp": "pmd_mkuffd",
          "pmd_clear_uffd_wp": "pmd_clear_uffd"}                     # as outfmt.XV_OLD
LEVEL = re.compile(r"^(pte|pmd|pud|p4d)_")
SWAPP = re.compile(r"^is_swap_(pte|pmd)\((.*)\)$")
CONF_ROWS = (59, 60, 93, 94, 140, 152, 153, 164)


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


# ------------------------------------------------------------------ criteria 二.2: requirement
def requirement(engine, iface):
    m = LEVEL.match(iface)
    if engine == "P1":
        return ("present", m.group(1)) if m else (None, "接口前缀不明")
    g = (XV_TABLE.get(iface) or XV_TABLE.get(XV_OLD.get(iface, "")) or {}).get("group")
    if g is None or not m:
        return None, "接口组不明"
    return ("present" if g in ("R", "MG") else "swap"), m.group(1)


def atoms_of(req, X, arg):
    a = D.norm(arg)
    if req == "present":
        return [(f"{X}_present({a})", True)]
    return [(f"{X}_present({a})", False), (f"{X}_none({a})", False)]


def extra(facts):
    out = set(facts)
    for a, pol in facts:
        m = SWAPP.match(a)
        if m and pol:
            out.add((f"{m.group(1)}_present({m.group(2)})", False))
            out.add((f"{m.group(1)}_none({m.group(2)})", False))
    return out


def contradictory(facts):
    return any((a, not p) in facts for a, p in facts)


def prove(atoms, guards, fbody):
    """-> (proved, capability, guards_used); contradictory facts never prove anything"""
    full0, _, _ = D2.guard_facts2(guards, fbody)
    if contradictory(extra(full0)):
        return False, None, ["守卫矛盾"]
    base, used = D.guard_facts(guards)
    base = extra(base)
    if all(a in base for a in atoms):
        return True, "单条守卫", used
    ali = extra(D.with_implied(D2.expand_alias(base, fbody)))
    if all(a in ali for a in atoms):
        return True, "别名", used
    full, used2, _ = D2.guard_facts2(guards, fbody)
    full = extra(full)
    if all(a in full for a in atoms):
        return True, "组合", used2
    return False, None, used2


# ------------------------------------------------------------------ K0
def selftest():
    D2.selftest()
    k0p = json.load(open(D2.HERE / "result.json", encoding="utf-8")).get("K0", {}).get("pass")
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})
    ok("P1 要求的生成", requirement("P1", "pmd_dirty") == ("present", "pmd") and atoms_of("present", "pmd", "*pmd") ==
       [("pmd_present(*pmd)", True)], requirement("P1", "pmd_dirty"))
    req = requirement("XV", "pte_swp_soft_dirty")
    a = atoms_of(*req, "pte")
    g1 = [{"cond": "pte_present(pte)", "kind": "提前返回", "vars": ["pte"], "reassigned": []}]
    g2 = g1 + [{"cond": "pte_none(pte)", "kind": "提前返回", "vars": ["pte"], "reassigned": []}]
    ok("XV 的 S 组两个原子都要证", req[0] == "swap" and not prove(a, g1, "{}")[0] and prove(a, g2, "{}")[0], req)
    g3 = [{"cond": "is_swap_pte(pte)", "kind": "包住（then）", "vars": ["pte"], "reassigned": []}]
    ok("is_swap_pte 蕴含不在位、非空", prove(a, g3, "{}")[0], prove(a, g3, "{}"))
    ap = atoms_of("present", "pmd", "pmd")
    g4 = [{"cond": "pmd_present(pmd) == 0", "kind": "提前返回", "vars": ["pmd"], "reassigned": []}]
    ok("== 0 等价写法判满足", prove(ap, g4, "{}")[0], prove(ap, g4, "{}"))
    g5 = [{"cond": "!pmd_present(other)", "kind": "提前返回", "vars": ["other"], "reassigned": []}]
    ok("守卫在别的变量上不判满足", not prove(ap, g5, "{}")[0], prove(ap, g5, "{}"))
    # wrapper level: inner F gets pmd as its parameter; outer call site with / without a guard
    outer_ok = [{"cond": "!pmd_present(*pmdp)", "kind": "提前返回", "vars": ["pmdp"], "reassigned": []}]
    p_in = prove(atoms_of("present", "pmd", "*pmdp"), outer_ok, "{}")[0]
    p_out = prove(atoms_of("present", "pmd", "*pmdp"), [], "{}")[0]
    ok("包装一层：外层有守卫判满足、没有不判满足", p_in and not p_out, (p_in, p_out))
    def tg(b):
        return [(g["kind"], g["cond"].strip()) for g in text_guards(b, b.find("CALL"))]
    ok("T1 文本守卫：then", tg("{ if (a) { CALL; } }") == [("包住（then）", "a")], tg("{ if (a) { CALL; } }"))
    ok("T2 文本守卫：else", tg("{ if (a) { y(); } else { CALL; } }") == [("包住（else）", "a")], tg("{ if (a) { y(); } else { CALL; } }"))
    ok("T3 文本守卫：提前返回", tg("{ if (!p) return 0; CALL; }") == [("提前返回", "!p")], tg("{ if (!p) return 0; CALL; }"))
    ok("T4 不包住调用点的 if 不提取", tg("{ for (;;) { if (q) break; } CALL; }") == [], tg("{ for (;;) { if (q) break; } CALL; }"))
    ok("T5 守卫后重新赋值作废", tg("{ if (!p) return 0; p = g(); CALL; }") == [], tg("{ if (!p) return 0; p = g(); CALL; }"))
    ok("O1 origin 取变量名", arg_of({"resources": [{"role": "入参1", "expr": "", "origin": "局部变量 pte（值来自 ptep_get()）"}]}) == "pte",
       arg_of({"resources": [{"role": "入参1", "expr": "", "origin": "局部变量 pte（值来自 ptep_get()）"}]}))
    ok("O2 pmd_uffd(pmd) 对 pte_uffd 改层级", lift_level("pte_uffd", ("present", "pte"), "pmd_uffd(pmd)") == (("present", "pmd"), "pmd"),
       lift_level("pte_uffd", ("present", "pte"), "pmd_uffd(pmd)"))
    fx = {"body": "{\n\tif (pmd_trans_huge(*pmdp)) {\n\t\tx();\n\t} else if (pmd_leaf(*pmdp))\n\t\ty();\n}", "start_line": 10}
    rr = {"guards": [], "line": 13, "col": len("\t} else if (") + 1}
    gs = [(g["kind"], g["cond"]) for g in guards_for(rr, fx)]
    ok("T6 列号定位：else if 条件里的调用算在 else 分支", gs == [("包住（else）", "pmd_trans_huge(*pmdp)")], gs)
    fy = {"body": "{\n\tif (pmd_present(pmd))\n\t\treturn 0;\n\tpmd = pmd_mkold(pmd);\n}", "start_line": 1}
    gy = [(g["kind"], g["cond"]) for g in guards_for({"guards": [], "line": 4, "col": len("\tpmd = ") + 1}, fy)]
    ok("T8 同一行左边的赋值不算重新赋值", gy == [("提前返回", "pmd_present(pmd)")], gy)
    gc = [{"cond": "pmd_trans_huge(*pmdp)", "kind": "包住（then）", "vars": [], "reassigned": []},
          {"cond": "pmd_trans_huge(*pmdp)", "kind": "包住（else）", "vars": [], "reassigned": []}]
    ok("T7 守卫矛盾不算证出", not prove(atoms_of("present", "pmd", "*pmdp"), gc, "{}")[0], prove(atoms_of("present", "pmd", "*pmdp"), gc, "{}"))
    for x in res:
        print("K0", "OK " if x["ok"] else "BAD", x["case"], "" if x["ok"] else x["got"])
    k0 = {"downchk2_K0": k0p, "new": res, "pass": bool(k0p) and all(x["ok"] for x in res)}
    save("K0", k0)
    print("K0", "pass" if k0["pass"] else "FAIL", sum(x["ok"] for x in res), "/", len(res))


# ------------------------------------------------------------------ amendment 2: the object under check
ORIGIN = re.compile(r"^(?:局部变量|F 的形参|字段) ([A-Za-z_]\w*)")


def arg_of(r):
    """-> expr or None (amendment 2.1: empty expr -> variable name from origin)"""
    a1 = next((x for x in r.get("resources", []) if x.get("role") == "入参1"), None)
    if a1 is None:
        return None
    e = a1.get("expr") or ""
    if e:
        return None if len(e) >= D.EXPR_CAP else e
    m = ORIGIN.match(str(a1.get("origin", "")))
    return m.group(1) if m else None


def lift_level(iface, req, arg):
    """amendment 2.2: arg `Y_suffix(v)` for interface `pte_suffix` -> object v at level Y"""
    if req[0] is None or not iface.startswith("pte_"):
        return req, arg
    suf = iface[4:]
    m = re.match(r"^(pmd|pud)_" + re.escape(suf) + r"\((.*)\)$", D.norm(arg))
    if m and D.match(D.norm(arg), len(m.group(1)) + 1 + len(suf)) == len(D.norm(arg)) - 1:
        return (req[0], m.group(1)), m.group(2)
    return req, arg


# ------------------------------------------------------------------ amendment 1: guards from the source text of F
def _ws(b, k):
    while k < len(b) and b[k].isspace():
        k += 1
    return k


def _kw(b, k, w):
    return b.startswith(w, k) and not (k + len(w) < len(b) and (b[k + len(w)].isalnum() or b[k + len(w)] == "_"))


def stmt_end(b, k):
    """index of the last character of the statement starting at k"""
    k = _ws(b, k)
    if k >= len(b):
        return len(b) - 1
    if b[k] == "{":
        e = D.match(b, k, "{", "}")
        return e if e >= 0 else len(b) - 1
    for w in ("if", "for", "while", "switch"):
        if _kw(b, k, w):
            op = b.find("(", k)
            cp = D.match(b, op) if op >= 0 else -1
            if cp < 0:
                return len(b) - 1
            e = stmt_end(b, cp + 1)
            if w == "if":
                j = _ws(b, e + 1)
                if _kw(b, j, "else"):
                    return stmt_end(b, j + 4)
            return e
    if _kw(b, k, "do"):
        e = stmt_end(b, k + 2)
        j = b.find(";", e)
        return j if j >= 0 else len(b) - 1
    d = 0
    for j in range(k, len(b)):
        c = b[j]
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
            if d < 0:
                return j - 1
        elif c == ";" and d == 0:
            return j
    return len(b) - 1


def block_of(b, p):
    d = 0
    for i in range(p - 1, -1, -1):
        c = b[i]
        if c == "}":
            d += 1
        elif c == "{":
            if d == 0:
                e = D.match(b, i, "{", "}")
                return i, (e if e >= 0 else len(b) - 1)
            d -= 1
    return 0, len(b) - 1


EXIT = re.compile(r"^(return|goto|break|continue)\b")


def _last_stmt(t):
    t = t.strip()
    if t.startswith("{") and t.endswith("}"):
        t = t[1:-1].strip()
    segs, d, cur = [], 0, ""
    for c in t:
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
        cur += c
        if d == 0 and c in ";}":
            segs.append(cur.strip())
            cur = ""
    segs = [x for x in segs if x]
    return segs[-1] if segs else ""


def _vars(cond):
    out = set()
    for m in D.IDENT.finditer(cond):
        w = m.group(0)
        after = cond[m.end():].lstrip()
        before = cond[:m.start()].rstrip()
        if after.startswith("(") or before.endswith(("->", ".")) or w in D.KEYW or w.isupper():
            continue
        out.add(w)
    return out


def _reassigned(b, a, z, vs):
    seg = b[a:z]
    return [v for v in vs if D.reassigned_before(seg, len(seg), v)]


def text_guards(b, call_off, reassign_end=None):
    """reassign_end: where the reassignment window stops (the call's line start), so `v = f(v)` on the call line does not count"""
    reassign_end = call_off if reassign_end is None else min(reassign_end, call_off)
    out = []
    for m in re.finditer(r"\bif\s*\(", b):
        if m.start() >= call_off:
            break
        op = m.end() - 1
        cp = D.match(b, op)
        if cp < 0 or cp >= call_off:
            continue
        cond = b[op + 1:cp]
        k = _ws(b, cp + 1)
        te = stmt_end(b, k)
        j = _ws(b, te + 1)
        has_else = _kw(b, j, "else")
        k2 = _ws(b, j + 4) if has_else else None
        ee = stmt_end(b, k2) if has_else else te
        g = None
        if k <= call_off <= te:
            g, end = {"cond": cond, "kind": "包住（then）"}, cp
        elif has_else and k2 <= call_off <= ee:
            g, end = {"cond": cond, "kind": "包住（else）"}, te
        elif ee < call_off:
            bs, be = block_of(b, m.start())
            if bs < call_off <= be and EXIT.match(_last_stmt(b[k:te + 1])):
                g, end = {"cond": cond, "kind": "提前返回"}, ee
        if g is None:
            continue
        vs = _vars(cond)
        if _reassigned(b, end + 1, max(reassign_end, end + 1), vs):
            continue
        out.append(dict(g, vars=sorted(vs), reassigned=[], src="文本"))
    return out


def call_offset(fn, line):
    b = fn["body"]
    n = line - fn["start_line"]
    if n < 0:
        return -1
    pos = 0
    for _ in range(n):
        pos = b.find("\n", pos) + 1
        if pos == 0:
            return -1
    return pos


# ------------------------------------------------------------------ run
def fn_of(F):
    t = D.src_text(F["file"])
    return D.func_in_text(t, F["start"], F["name"]) if t else None


def fbody_of(F):
    fn = fn_of(F)
    return fn["body"] if fn else None


def guards_for(r, fn, body=None):
    """amendment 1: record guards plus guards from the source text of F"""
    g = list(r.get("guards") or [])
    if fn is not None:
        b = body if body is not None else fn["body"]
        off = call_offset(dict(fn, body=b), r["line"])
        if off >= 0:
            line_off = off
            off += max(int(r.get("col") or 1) - 1, 0)          # the call's own column, not the line start
            g += text_guards(b, off, line_off)
    return g


def load():
    idx, wraps = defaultdict(list), defaultdict(list)
    for b in BUILDS:
        for r in json.load(gzip.open(REC / f"rec_{b}.json.gz", "rt")):
            if r["kind"] in ("调用", "宏"):
                idx[(r["F"]["file"], r["F"]["name"], r["line"], r["iface"])].append(r)
            elif r["kind"] == "包装一层":
                wraps[r["iface"]].append(r)
    return idx, wraps


def judge_task(engine, key, idx, wraps, mutate=None):
    """-> dict(proved, why, caps, sites); mutate: (old_cond, new_cond, old_line, new_line) applied to guards and F body"""
    if engine == "P1":
        f, fn, ln, iface = key
    else:
        _, f, fn, ln, iface = key
    req = requirement(engine, iface)
    if req[0] is None:
        return {"proved": False, "why": req[1]}
    recs = idx.get((f, fn, ln, iface), [])
    if not recs:
        return {"proved": False, "why": "没有边界记录"}
    caps, used_all = [], []
    for r in recs:
        a1 = next((x for x in r.get("resources", []) if x.get("role") == "入参1"), None)
        arg = arg_of(r)
        if arg is None:
            return {"proved": False, "why": "实参缺失或被截断"}
        rq, arg = lift_level(iface, req, arg)
        fdef = fn_of(r["F"])
        fb = fdef["body"] if fdef else None
        if mutate:
            oc, nc, ol, nl = mutate
            fb = fb.replace(ol, nl) if fb else fb
            rg = [dict(g, cond=g["cond"].replace(oc, nc)) if oc in g["cond"] else g for g in r.get("guards") or []]
            guards = guards_for(dict(r, guards=rg), fdef, fb)
        else:
            guards = guards_for(r, fdef)
        ok, cap, used = prove(atoms_of(*rq, arg), guards, fb)
        if ok:
            caps.append(cap)
            used_all.append(used)
            continue
        if str(a1.get("origin", "")).startswith("F 的形参"):
            outs = []
            for w in wraps.get(fn, []):
                for e in w.get("wrapper", []):
                    if e.get("G") != iface or e.get("def") != r["bind"]["def"]:
                        continue
                    j = next((int(k.split("形参")[1]) for k, v in e.get("param_to_arg", {}).items() if v == "G 实参1"), None)
                    acts = w.get("actuals", [])
                    if j is None or j > len(acts) or not acts[j - 1] or len(acts[j - 1]) >= D.EXPR_CAP:
                        outs.append(False)
                        continue
                    wfn = fn_of(w["F"])
                    o_ok, _, o_used = prove(atoms_of(*rq, acts[j - 1]), guards_for(w, wfn), wfn["body"] if wfn else None)
                    outs.append(o_ok)
                    if o_ok:
                        used_all.append([f'外层 {w["F"]["file"]}:{w["line"]} {w["F"]["name"]}'] + o_used)
            if outs and all(outs):
                caps.append("包装")
                continue
        return {"proved": False, "why": "证不出"}
    return {"proved": True, "caps": sorted(set(caps)), "guards": used_all[:3], "records": len(recs)}


def diff_sub(a, b):
    """the replaced substring between two lines: strip the common prefix and suffix, then widen to a whole call/negation"""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    ao, bo = a[i:len(a) - j], b[i:len(b) - j]
    # widen to the full guard expression between "(" ... ")" of the if
    m = re.search(r"if\s*\((.*)\)", a)
    n = re.search(r"if\s*\((.*)\)", b)
    if m and n:
        return m.group(1).strip(), n.group(1).strip()
    return ao, bo


def run():
    head = subprocess.run(["git", "-C", str(D.SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    save("K5", {"src_is_df": head == D.REV, "frozen": True, "pass": head == D.REV})
    tasks = json.load(gzip.open(CT / "evid_20261126" / "out" / "tasks.json.gz", "rt", encoding="utf-8"))
    idx, wraps = load()
    scope = [t for t in tasks if (t["engine"] == "P1" or (t["engine"] == "XV" and t["key"][0] == "dom")) and t["class"] in ("候选", "未知")]
    out, after = [], []
    for t in scope:
        j = judge_task(t["engine"], t["key"], idx, wraps)
        out.append(dict(t, proof=j))
    pk = {json.dumps(x["key"], ensure_ascii=False): x for x in out}
    for t in tasks:
        x = pk.get(json.dumps(t["key"], ensure_ascii=False)) if t["engine"] in ("P1", "XV") else None
        if x is not None and x["engine"] == t["engine"] and x["proof"]["proved"]:
            after.append(dict(t, old_class=t["class"], **{"class": "有证据满足（补证）"}, proof=x["proof"]))
        else:
            after.append(t)
    # K1
    tab = json.load(open(CT / "cls3wire_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    proved_keys = {(x["engine"], *(x["key"][-4:])) for x in out if x["proof"]["proved"]}

    def row_key(r):
        p = r["sig"].split("|")
        iface = p[0] if r["engine"] == "P1" else (p[1] if len(p) > 1 else "")
        return (r["engine"], r["file"], r["func"], r["line"], iface)
    conf = [{"no": r["no"], "engine": r["engine"], "site": f'{r["file"]}:{r["line"]}', "proved": row_key(r) in proved_keys}
            for r in tab if r["no"] in CONF_ROWS]
    k1 = {"rows": conf, "pass": len(conf) == len(CONF_ROWS) and not any(c["proved"] for c in conf)}
    # K3
    eff = Counter((x["engine"], x["class"], "证出" if x["proof"]["proved"] else x["proof"]["why"]) for x in out)
    capc = Counter((x["engine"], x["class"], c) for x in out if x["proof"]["proved"] for c in x["proof"]["caps"])
    gone = [r for r in tab if r["engine"] in ("P1", "XV") and r["sig"].split("|")[0] != "lift" and row_key(r) in proved_keys]
    new_tab = [dict(r) for r in tab if r not in gone]
    (HERE / "out").mkdir(exist_ok=True)
    json.dump(out, open(HERE / "out" / "proved.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with gzip.open(HERE / "out" / "tasks_after.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(after, fh, ensure_ascii=False)
    json.dump({"rev": D.REV, "note": "cls3wire 主表去掉补证证出的 P1/XV 行之后的视图；正式主表未替换",
               "removed": [r["no"] for r in gone], "rows": new_tab},
              open(HERE / "out" / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    k3 = {"scope": {f"{a}|{b}": n for (a, b), n in Counter((x["engine"], x["class"]) for x in out).items()},
          "outcome": {f"{a}|{b}|{c}": n for (a, b, c), n in sorted(eff.items())},
          "by_capability": {f"{a}|{b}|{c}": n for (a, b, c), n in sorted(capc.items())},
          "main_table_rows_removed": [r["no"] for r in gone], "main_table_after": len(new_tab),
          "not_in_scope": {"XV lift 候选": sum(1 for t in tasks if t["engine"] == "XV" and t["key"][0] == "lift" and t["class"] == "候选"),
                           "启发式过滤": sum(1 for t in tasks if t["engine"] in ("P1", "XV") and t["class"] == "启发式过滤")}}
    # K2 mutreg simulation
    muts = json.load(open(CT / "mutreg_20261126" / "mutants.json", encoding="utf-8"))["mutants"]
    mres = []
    for m in muts:
        if m.get("fam") != "P1" or m.get("kind") not in ("break", "keep"):
            continue
        key = [m["file"], m["func"], m["c"], m["A"]]
        oc, nc = diff_sub(m["old"], m["new"])
        base = judge_task("P1", key, idx, wraps)
        mut = judge_task("P1", key, idx, wraps, (oc, nc, m["old"].strip(), m["new"].strip()))
        mres.append({"id": m["id"], "kind": m["kind"], "batch": m["batch"], "base": base["proved"], "mutant": mut["proved"],
                     "why": mut.get("why"), "caps": mut.get("caps")})
    keep = [x for x in mres if x["kind"] == "keep"]
    brk = [x for x in mres if x["kind"] == "break"]
    p1_miss = {"P1-dev-01-break", "P1-acc-10-break"}
    k2 = {"rows": mres, "keep_proved": f'{sum(x["mutant"] for x in keep)}/{len(keep)}',
          "break_proved": sorted(x["id"] for x in brk if x["mutant"]), "base_vs_keep_same": all(
              x["base"] == next(y["mutant"] for y in keep if y["id"][:-5] == x["id"][:-5]) for x in keep),
          "pass": all(x["mutant"] for x in keep) and {x["id"] for x in brk if x["mutant"]} <= p1_miss and
          all(x["base"] for x in keep)}
    save("K1", k1)
    save("K2", k2)
    save("K3", k3)
    print("K1", json.dumps(k1, ensure_ascii=False))
    print("K2", json.dumps({k: v for k, v in k2.items() if k != "rows"}, ensure_ascii=False))
    for x in mres:
        print("   ", x)
    print("K3", json.dumps(k3, ensure_ascii=False))


# ------------------------------------------------------------------ K4
def excerpt(F, line, before=25, after=3):
    t = D.src_text(F["file"])
    if t is None:
        return ""
    L = t.split("\n")
    a = max(F["start"] - 1, line - 1 - before)
    return "\n".join(f"{i + 1:5d}  {L[i]}" for i in range(a, min(len(L), line + after)))


def packet():
    out = json.load(open(HERE / "out" / "proved.json", encoding="utf-8"))
    idx, _ = load()
    rnd = random.Random(20261128)
    pc = [x for x in out if x["proof"]["proved"] and x["class"] == "候选"]
    pu = [x for x in out if x["proof"]["proved"] and x["class"] == "未知"]
    sel = (pc if len(pc) <= 10 else rnd.sample(pc, 10)) + (pu if len(pu) <= 10 else rnd.sample(pu, 10))
    items = []
    for i, x in enumerate(sel, 1):
        k = x["key"][-4:]
        r = idx[(k[0], k[1], k[2], k[3])][0]
        req, X = requirement(x["engine"], k[3])
        (req, X), arg = lift_level(k[3], (req, X), arg_of(r))
        need = f"{X}_present({arg}) 为真" if req == "present" else f"{X}_present({arg}) 为假，且 {X}_none({arg}) 为假（是交换格式的项）"
        items.append({"id": f"Q{i:02d}", "位置": f"{k[0]}:{k[2]}，函数 {k[1]}()", "接口": k[3], "要求": f"调用 {k[3]}() 时，{need}",
                      "源码": excerpt(r["F"], k[2]), "分析器用到的判断": x["proof"]["guards"], "_orig": x["class"],
                      "_caps": x["proof"]["caps"]})
    (HERE / "review").mkdir(exist_ok=True)
    json.dump([{k: v for k, v in it.items() if not k.startswith("_")} for it in items],
              open(HERE / "review" / "items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({it["id"]: {"orig": it["_orig"], "caps": it["_caps"]} for it in items},
              open(HERE / "review_key.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("packet", len(items), "候选", len([i for i in items if i["_orig"] == "候选"]), "未知", len([i for i in items if i["_orig"] == "未知"]),
          "of proved 候选", len(pc), "未知", len(pu))


def score():
    mine = {x["id"]: x for x in json.load(open(HERE / "claude_labels.json", encoding="utf-8"))}
    cx = {x["id"]: x for x in json.load(open(HERE / "review" / "codex_answers.json", encoding="utf-8"))}
    key = json.load(open(HERE / "review_key.json", encoding="utf-8"))
    rows = [{"id": i, "orig": key[i]["orig"], "claude": mine.get(i, {}).get("label"), "codex": cx.get(i, {}).get("label"),
             "codex_reason": cx.get(i, {}).get("reason")} for i in key]
    bad = [r for r in rows if "不成立" in (r["claude"] or "") or "不成立" in (r["codex"] or "")]
    unclear = [r for r in rows if "说不清" in (r["claude"] or "") or "说不清" in (r["codex"] or "")]
    k4 = {"n": len(rows), "agree": sum(r["claude"] == r["codex"] for r in rows), "flagged_wrong": bad, "unclear": [r["id"] for r in unclear],
          "rows": rows, "pass_pending_check": not bad}
    save("K4", k4)
    print("K4", json.dumps({k: v for k, v in k4.items() if k != "rows"}, ensure_ascii=False))


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "packet": packet, "score": score}[sys.argv[1]]()
