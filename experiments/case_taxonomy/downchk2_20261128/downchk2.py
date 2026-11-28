"""downchk2 criteria 二/三: downchk with three ways to prove the requirement satisfied -- alias variables, combined guards (unit
propagation over clauses), and the reaching assignment for W2. downchk.py is imported read-only; only its judge() is replaced at
run time and its output directory is redirected here. WSL (selftest anywhere).

    python3 downchk2.py selftest    K0
    python3 downchk2.py run         K1, K2, K4 (+ downchk's G1/G2/G5 into this round's result.json)
    python3 downchk2.py packet      K3 material (excludes the 10 reviewed in downchk)
    python3 downchk2.py score       K3 agreement
"""
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OLD = CT / "downchk_20261128"
sys.path.insert(0, str(OLD))
import downchk as D  # noqa: E402

D.HERE = HERE                                     # outputs, result.json, review/ of this round
IDONLY = re.compile(r"^[A-Za-z_]\w*$")
PT_RHS = re.compile(r"^\s*(\*|(ptep_get|pmdp_get|pudp_get|p4dp_get|pgdp_get|READ_ONCE)\s*\()")


# ------------------------------------------------------------------ 1. alias variables
def assignments(f_body, v):
    """all `v = E;` (incl. declarations with an initializer); E without the trailing ';'"""
    out = []
    for m in re.finditer(r"(?<![\w.>])" + re.escape(v) + r"\s*=(?!=)\s*", f_body or ""):
        before = (f_body or "")[:m.start()].rstrip()
        if before.endswith(("->", ".")):
            continue
        end = D.match_semicolon(f_body, m.end()) if hasattr(D, "match_semicolon") else _semi(f_body, m.end())
        out.append((m.start(), f_body[m.end():end]))
    return out


def _semi(s, i):
    d = 0
    for j in range(i, len(s)):
        c = s[j]
        if c in "([{":
            d += 1
        elif c in ")]}":
            if d == 0:
                return j
            d -= 1
        elif c in ";," and d == 0:
            return j
    return len(s)


def expand_alias(facts, f_body):
    out = set(facts)
    for a, pol in list(facts):
        if not IDONLY.match(a):
            continue
        asg = assignments(f_body, a)
        if len(asg) != 1:
            continue
        e = asg[0][1]
        out.update(D.facts_true(e) if pol else D.facts_false(e))
    return out


# ------------------------------------------------------------------ 2. combined guards
def clause_of(cond, truth):
    """a guard that cannot be split into facts: cond false with top-level && -> at least one conjunct false;
    cond true with top-level || -> at least one disjunct true. -> list of literals or None"""
    e = D.norm(cond)
    parts = D.split_op(e, "&&" if not truth else "||")
    if len(parts) < 2:
        return None
    lits = []
    for p in parts:
        fs = D.facts_false(p) if not truth else D.facts_true(p)
        if len(fs) != 1:
            return None
        lits.append((D.norm(fs[0][0]), fs[0][1]))
    return lits


def propagate(facts, clauses):
    facts = set(facts)
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            if any(l in facts for l in cl):
                continue
            rest = [l for l in cl if (l[0], not l[1]) not in facts]
            if len(rest) == 1 and rest[0] not in facts:
                facts.add(rest[0])
                changed = True
    return facts


def guard_facts2(guards, f_body):
    facts, used, clauses = set(), [], []
    for g in guards or []:
        if g.get("reassigned"):
            continue
        k = g.get("kind", "")
        if k == "包住（then）":
            truth = True
        elif k in ("包住（else）", "提前返回"):
            truth = False
        else:
            continue
        fs = D.facts_true(g["cond"]) if truth else D.facts_false(g["cond"])
        facts.update((D.norm(a), p) for a, p in fs)
        cl = clause_of(g["cond"], truth)
        if cl:
            clauses.append(cl)
        used.append(f'{k}：{g["cond"]}')
    facts = expand_alias(facts, f_body)
    facts = propagate(facts, clauses)
    return D.with_implied(facts), used, clauses


# ------------------------------------------------------------------ 3. reaching assignment for W2
def witness2(atoms, f_body, call_line_text):
    if f_body is not None:
        fb = re.sub(r"\s+", "", f_body)
        cl = re.sub(r"\s+", "", call_line_text or "")
        for a, _ in atoms:
            if fb.count(a) - (cl.count(a) if cl else 0) > 0:
                return "W1", f"F 的函数体里另有对 `{a}` 的判断"
    for a, _ in atoms:
        m = D.PT_PRED.match(a)
        if not m:
            continue
        v = m.group(3)
        if D.PT_READ.match(v):
            return "W2", f"`{v}` 直接读自页表，可能处于任何状态（代理）"
        if f_body is None or not IDONLY.match(v):
            continue
        key = (call_line_text or "").strip()
        pos = f_body.find(key) if key else -1
        if pos < 0:
            continue                                     # call not located: no assignment-based W2 (criteria 二.3)
        before = [x for x in assignments(f_body, v) if x[0] < pos]
        if before and PT_RHS.match(before[-1][1]):
            return "W2", f"`{v}` 在调用点之前最近一次赋自页表读取（`{before[-1][1].strip()[:40]}`），可能处于任何状态（代理）"
    return None, None


def judge2(req_cond, mapping, guards, f_body, call_line_text):
    r = D.subst(req_cond, mapping)
    atoms = [(D.norm(a), p) for a, p in D.facts_false(r)]
    facts, used, clauses = guard_facts2(guards, f_body)
    if all(a in facts for a in atoms):
        return "满足（守卫）", "守卫证明了要求", {"R": atoms, "guards": used}
    w, why = witness2(atoms, f_body, call_line_text)
    if w:
        return "候选", why, {"R": atoms, "guards": used, "witness": w}
    return "未知", "没有证据说明调用点可能违反", {"R": atoms, "guards": used}


D.judge = judge2


# ------------------------------------------------------------------ K0
def selftest():
    g0 = D.selftest()                                   # downchk's 17 cases, now through judge2
    res = []

    def ok(name, cond, got):
        res.append({"case": name, "ok": bool(cond), "got": got})
    c = "!pmd_present(*pmdp)"
    body1 = "{ bool present; present = pmd_present(*pvmw->pmd); if (likely(present)) { x = g(vma, a, pvmw->pmd); } }"
    body2 = "{ bool present; present = pmd_present(*pvmw->pmd); present = other(); if (present) { x = g(vma, a, pvmw->pmd); } }"
    gd = [{"cond": "likely(present)", "kind": "包住（then）", "vars": ["present"], "reassigned": []}]
    v1 = judge2(c, {"pmdp": "pvmw->pmd"}, gd, body1, "x = g(vma, a, pvmw->pmd);")[0]
    v2 = judge2(c, {"pmdp": "pvmw->pmd"}, gd, body2, "x = g(vma, a, pvmw->pmd);")[0]
    ok("A1 别名一次赋值：判满足", v1 == "满足（守卫）", v1)
    ok("A2 别名两次赋值：不替换、不判满足", v2 != "满足（守卫）", v2)
    c2 = "!pte_present(pte)"
    g_both = [{"cond": "huge_pte_none(vmf.orig_pte)", "kind": "提前返回", "vars": ["vmf"], "reassigned": []},
              {"cond": "!pte_present(vmf.orig_pte) && !huge_pte_none(vmf.orig_pte)", "kind": "提前返回", "vars": ["vmf"], "reassigned": []}]
    v3 = judge2(c2, {"pte": "vmf.orig_pte"}, g_both, "{ }", "h(vmf.orig_pte);")[0]
    v4 = judge2(c2, {"pte": "vmf.orig_pte"}, g_both[1:], "{ }", "h(vmf.orig_pte);")[0]
    ok("C1 两条守卫组合：判满足", v3 == "满足（守卫）", v3)
    ok("C2 只有后一条：不判满足", v4 != "满足（守卫）", v4)
    c3 = "!(pmd_leaf(pmd))"
    b5 = "{ pmd_t pmd; pmd = pmdp_get(p); use(pmd); pmd = pfn_pmd(x, prot); set_pmd_at(mm, a, p, pmd); }"
    b6 = "{ pmd_t pmd; pmd = pfn_pmd(x, prot); use(pmd); pmd = pmdp_get(p); set_pmd_at(mm, a, p, pmd); }"
    w5 = witness2([("pmd_leaf(pmd)", False)], b5, "set_pmd_at(mm, a, p, pmd);")[0]
    w6 = witness2([("pmd_leaf(pmd)", False)], b6, "set_pmd_at(mm, a, p, pmd);")[0]
    ok("R1 最近一次赋值是构造：不算 W2", w5 is None, w5)
    ok("R2 最近一次赋值是页表读取：算 W2", w6 == "W2", w6)
    for x in res:
        print("K0", "OK " if x["ok"] else "BAD", x["case"], "" if x["ok"] else x["got"])
    k0 = {"downchk_G0": g0["pass"], "downchk_G0_passed": f'{g0["passed"]}/{g0["cases"]}', "new_cases": res,
          "pass": g0["pass"] and all(x["ok"] for x in res)}
    D.save("K0", k0)
    print("K0", "pass" if k0["pass"] else "FAIL", k0["downchk_G0_passed"], sum(x["ok"] for x in res), "/", len(res))


# ------------------------------------------------------------------ run + K1/K2
def key(c):
    return (c["build"], c["G"], c["assert_line"], c["site"], c.get("inner_site"), json.dumps(c.get("actual"), sort_keys=True))


def run():
    D.run()
    new = json.load(gzip.open(HERE / "out" / "chains.json.gz", "rt", encoding="utf-8"))
    old = json.load(gzip.open(OLD / "out" / "chains.json.gz", "rt", encoding="utf-8"))
    nk = {key(c): c for c in new}
    old_sat = [c for c in old if c["verdict"] == "满足（守卫）"]
    kept = [key(c) for c in old_sat if nk.get(key(c), {}).get("verdict") == "满足（守卫）"]
    k1 = {"old_total": len(old), "new_total": len(new), "old_satisfied": len(old_sat), "kept": len(kept),
          "pass": len(new) == len(old) and len(kept) == len(old_sat)}
    reviewed = json.load(open(OLD / "out" / "candidates.json", encoding="utf-8"))[:10]
    k2 = [{"cid": c["cid"], "site": c["site"], "old": "候选", "new": nk.get(key(c), {}).get("verdict"),
           "new_reason": nk.get(key(c), {}).get("reason")} for c in reviewed]
    trans = {}
    for c in old:
        n = nk.get(key(c))
        t = f'{c["verdict"]}→{n["verdict"] if n else "（不见了）"}'
        trans[t] = trans.get(t, 0) + 1
    D.save("K1", k1)
    D.save("K2", {"reviewed10": k2, "transitions": trans})
    print("K1", k1)
    print("K2 transitions", trans)
    for x in k2:
        print("K2", x["cid"], x["site"], x["new"], (x["new_reason"] or "")[:60])


def packet():
    cands = json.load(open(HERE / "out" / "candidates.json", encoding="utf-8"))
    reviewed = {key(c) for c in json.load(open(OLD / "out" / "candidates.json", encoding="utf-8"))[:10]}
    fresh = [c for c in cands if key(c) not in reviewed]
    sub = fresh[:10]
    keep = {c["cid"] for c in sub}
    full = cands
    json.dump(full, open(HERE / "out" / "candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    orig = D.json.load
    # reuse downchk.packet on the selected subset
    sel = [c for c in cands if c["cid"] in keep]
    tmp = HERE / "out" / "candidates_review.json"
    json.dump(sel, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    real = HERE / "out" / "candidates.json"
    data = real.read_bytes()
    real.write_bytes(tmp.read_bytes())
    try:
        D.packet()
    finally:
        real.write_bytes(data)
    print("fresh candidates", len(fresh), "reviewed now", len(sel), [c["cid"] for c in sel])


def score():
    D.score()


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "packet": packet, "score": score}[sys.argv[1]]()
