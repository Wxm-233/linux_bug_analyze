"""recvrole1_20261202 (plan17 round 1, criteria 70ce08eb...): supply and frozen held-out families for the receiver-role task (plan C).
recvreq_20261129 is imported read-only (rules unchanged). No model call, no kernel build. WSL.

    python3 recvrole1.py export            git archive the two parent versions -> /root/work/plan17/<rev12>/src
    python3 recvrole1.py extract <rev12>   recvreq build + analyse on that version -> out/<rev12>/{reqs.json.gz,cross.json.gz,g1.json}
    python3 recvrole1.py fixtures          G0
    python3 recvrole1.py units             anchors, use evidence, S1/S2, proxy labels, packages, families (all versions)
    python3 recvrole1.py freeze            seen families, held-out / dev split (seed 20261202), G1 G2 G3
    python3 recvrole1.py g4 [clean]        freeze check; with 'clean' delete the parent source copies first
"""
import gzip
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvreq_20261129"))
import recvreq as R  # noqa: E402

GIT = Path("/root/repos/linux")
DF = "df2908090cda368b01ff43709f51890076c56157"
VERS = ("df2908090cda", "6617da8fb565", "5c7388bcd59d")
WORK = Path("/root/work/plan17")
OUT = HERE / "out"
RECVREQ_SHA = "84d7921f3da3fbfac31f33e16a6ea925245fcad7fa430c7f95dd2f3fc6b30bb5"
MAX_STMTS, MAX_TOK = 12, 3000
SEED = 20261202


def root_of(v):
    return GIT if v == "df2908090cda" else WORK / v / "src"


def jdump(obj, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    if str(p).endswith(".gz"):
        with gzip.open(p, "wt", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False)
    else:
        json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def jload(p):
    if str(p).endswith(".gz"):
        return json.load(gzip.open(p, "rt", encoding="utf-8"))
    return json.load(open(p, encoding="utf-8"))


# ------------------------------------------------------------------ export / extract
def export():
    for v in VERS[1:]:
        d = WORK / v / "src"
        if (d / "Makefile").exists():
            print(v, "present")
            continue
        d.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        subprocess.run(f"git -C {GIT} archive {v} | tar -x -C {d}", shell=True, check=True)
        print(v, "exported", round(time.time() - t0), "s")


def extract(v):
    t0 = time.time()
    root = root_of(v)
    funcs, macros, calls_common, meta = R.build(root, v == "df2908090cda")
    meta.update(funcs=len(funcs), macros=len(macros), parse_secs=round(time.time() - t0))
    allreq, cross, _ = R.analyse(funcs, macros, calls_common)
    meta["total_secs"] = round(time.time() - t0)
    o = OUT / v
    jdump(allreq, o / "reqs.json.gz")
    jdump(cross, o / "cross.json.gz")
    # function extents for packages (file, name, line of '{', end, params, layer, arch)
    jdump([{k: f[k] for k in ("name", "file", "line", "end", "params", "layer", "arch", "static")} for f in funcs], o / "funcs.json.gz")
    g = R.g1_stats(allreq, cross, meta)
    jdump(g, o / "g1.json")
    print(v, json.dumps({k: g[k] for k in ("reqs_total", "cross_total", "cross_flags")}, ensure_ascii=False), meta)


# ------------------------------------------------------------------ source helpers
class Src:
    def __init__(self, root):
        self.root = root
        self.cache = {}

    def get(self, rel):
        if rel not in self.cache:
            try:
                raw = open(Path(self.root) / rel, encoding="utf-8", errors="replace").read()
            except OSError:
                raw = None
            self.cache[rel] = None if raw is None else (raw, R.blank(raw))
            if len(self.cache) > 400:
                self.cache.pop(next(iter(self.cache)))
        return self.cache[rel]


def line_starts(t):
    st = [0]
    for i, ch in enumerate(t):
        if ch == "\n":
            st.append(i + 1)
    return st


def stmt_end(t, i, lim):
    """from i, first ';' at bracket depth 0 (or lim)"""
    d = 0
    while i < lim:
        c = t[i]
        if c in "([{":
            d += 1
        elif c in ")]}":
            d -= 1
            if d < 0:
                return i
        elif c == ";" and d == 0:
            return i
        i += 1
    return lim


def cond_span(bt, ls, body_a, body_b, line):
    """locate the condition statement starting on `line` inside the body: returns (stmt_start, cond_close, stmt_last, exit_span)"""
    if line - 1 >= len(ls):
        return None
    a0 = max(ls[line - 1], body_a)
    seg_end = ls[line] if line < len(ls) else body_b
    m_if = re.compile(r"\bif\s*\(").search(bt, a0, min(seg_end + 200, body_b))
    m_as = R.ASSERT_RE.search(bt, a0, min(seg_end + 200, body_b))
    cand = [m for m in (m_if, m_as) if m and m.start() < seg_end]
    if not cand:
        return None
    m = min(cand, key=lambda x: x.start())
    p = m.end() - 1
    q = R.match_paren(bt, p)
    if q < 0:
        return None
    if m is m_if:
        r = q + 1
        while r < body_b and bt[r] in " \t\n":
            r += 1
        if r < body_b and bt[r] == "{":
            e = R.match_paren(bt, r, "{", "}")
            if e < 0:
                return None
        else:
            e = stmt_end(bt, r, body_b)
        return m.start(), q, e, (q + 1, e)
    e = stmt_end(bt, q + 1, body_b)
    return m.start(), q, e, None


OPS = (("解引用", lambda s, v: re.search(rf"\b{v}\s*->|\*\s*\(?\s*{v}\b|\b{v}\s*\[", s)),
       ("作返回值", lambda s, v: re.match(rf"\s*return\b[^;]*\b{v}\b", s)),
       ("作实参", lambda s, v: re.search(rf"\b[A-Za-z_]\w*\s*\([^;]*\b{v}\b", s)),
       ("赋给别处", lambda s, v: re.search(rf"[^=!<>]=(?!=)[^;]*\b{v}\b", s)),
       ("运算或比较", lambda s, v: True))


def op_kind(stmt, v):
    for name, f in OPS:
        if f(stmt, v):
            return name
    return "运算或比较"


def uses_after(raw, bt, ls, body_a, body_b, start, exit_span, names):
    """statements after `start` (not inside exit_span) that mention one of names; stop at a reassignment of the value"""
    out, stop = [], None
    pat = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b")
    i = start
    while i < body_b:
        if exit_span and exit_span[0] <= i < exit_span[1]:
            i = exit_span[1] + 1
            continue
        # statement unit: up to ';' or '{' or '}' at this level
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
            ln = line_no(ls, i + len(s_b) - len(s_b.lstrip()))
            if reassigned(s_b, v):
                stop = {"line": ln, "text": re.sub(r"\s+", " ", raw[i:j + 1]).strip()[:160]}
                break
            txt = re.sub(r"\s+", " ", raw[i:j + 1]).strip()
            out.append({"line": ln, "text": txt[:240], "op": op_kind(s_b, re.escape(v)), "var": v})
        i = j + 1
    return out, stop


def reassigned(stmt, v):
    """plain assignment to the variable itself (not a field, element or deref): `v = ...` / `v=...`; == and compound ops are not"""
    return bool(re.search(rf"(?:^|[;{{}}(,\s])(?<![.>*&\[]){re.escape(v)}\s*=(?!=)", stmt)) and \
        not re.search(rf"(->|\.)\s*{re.escape(v)}\s*=(?!=)", stmt)


def line_no(ls, off):
    lo, hi = 0, len(ls)
    while lo < hi:
        mid = (lo + hi) // 2
        if ls[mid] <= off:
            lo = mid + 1
        else:
            hi = mid
    return lo


def signature(raw, bt, ls, f):
    """lines before the '{' back to the one holding name("""
    ln = f["line"]
    lines = []
    for k in range(ln, max(0, ln - 6), -1):
        t = raw[ls[k - 1]:ls[k] if k < len(ls) else len(raw)].rstrip("\n")
        lines.insert(0, t.strip())
        if re.search(rf"\b{re.escape(f['name'])}\s*\(", bt[ls[k - 1]:ls[k] if k < len(ls) else len(bt)]):
            break
    s = " ".join(x for x in lines if x)
    return re.sub(r"\s*\{\s*$", "", s)[:300]


# ------------------------------------------------------------------ S1 / S2 / proxy
PRED_LIKE = re.compile(r"^(is_|has_|can_|__is_|may_|need_)|(_valid|_ok|_present|_empty|_none|_aligned|_allowed|_supported|_enabled)$|^access_ok$|^virt_addr_valid$")
DISPATCH = re.compile(r"\b(strcmp|strncmp|strstarts|memcmp|str_has_prefix|sysfs_streq|parse_\w*|\w*_parse\w*)\s*\(")
QUERY_NAME = re.compile(r"find|lookup|get|_to_|search")


def s1_ok(r, archdefs):
    """chain binding: arch nodes same arch as an arch holder; an arch holder cannot inherit through a generic name it overrides"""
    if r["depth"] == 0 or r["holder_layer"] != "arch":
        return True, None
    A = r["holder_arch"]
    if r["origin_layer"] == "arch" and r["origin_arch"] != A:
        return False, f"origin 属于 {r['origin_arch']}，holder 属于 {A}"
    on = r["origin"].split(":")[-1]
    if r["origin_layer"] != "arch" and (A, on) in archdefs:
        return False, f"{A} 自己定义了 {on}，不用公共 / 通用版"
    return True, None


def s2_ok(r, holder_defs, req_slots):
    """c flag: the lacking arch's same-name definition carries any requirement on the same slot -> equivalent check"""
    if "c" not in r["flags"]:
        return True, None
    eq = []
    for L in r.get("c_lack") or []:
        for d in holder_defs.get((r["holder_name"], L), []):
            if any(s in req_slots.get(d, set()) for s in r["pos"]):
                eq.append(L)
                break
    return (not eq), (f"缺的架构 {','.join(eq)} 同名定义对同一形参有要求（等价检查）" if eq else None)


def proxy(r, cond, exit_text, origin_name, setup_fns, pnames=()):
    """cond: recvreq's inner condition text (run1 bug: the raw `if (...)` text was passed, so `if` was taken as the call)"""
    c = R.strip_wrap(cond)
    m = re.match(r"\s*!?\s*\(?\s*([A-Za-z_]\w*)\s*\(", c)
    if DISPATCH.search(c) or origin_name in setup_fns:
        return "分派"
    if m and m.group(1) not in R.KW and m.group(1) not in R.WRAP and not PRED_LIKE.search(m.group(1)) \
            and not re.fullmatch(r"[A-Z0-9_]+", m.group(1)):
        b = R.match_paren(c, m.end() - 1)
        args = [R.strip_arg(x) for x in R.split_top(c[m.end():b])] if b > 0 else []
        if not pnames or any(re.search(rf"\b{re.escape(p)}\b", x) for x in args for p in pnames):
            return "失败处理"
    if exit_text and re.match(r"\s*return\s*(NULL|0|false)\s*;", exit_text) and QUERY_NAME.search(origin_name):
        return "查询结果"
    return "前提"


# ------------------------------------------------------------------ units
def build_units(v, seen=None):
    allreq = jload(OUT / v / "reqs.json.gz")
    cross = jload(OUT / v / "cross.json.gz")
    funcs = jload(OUT / v / "funcs.json.gz")
    fid = {f"{f['file']}:{f['line']}:{f['name']}": f for f in funcs}
    archdefs = {(f["arch"], f["name"]) for f in funcs if f["layer"] == "arch"}
    holder_defs = defaultdict(list)
    generic_defs = defaultdict(list)
    for f in funcs:
        d = f"{f['file']}:{f['line']}:{f['name']}"
        if f["layer"] == "arch":
            holder_defs[(f["name"], f["arch"])].append(d)
        elif f["layer"] == "generic":
            generic_defs[f["name"]].append(d)
    for (n, a) in list(holder_defs):
        pass
    for n, ds in generic_defs.items():
        for a in R.ARCHS:
            if (n, a) not in holder_defs:
                holder_defs[(n, a)] = list(ds)
    req_slots = defaultdict(set)
    for r in allreq:
        if r["kind"] == "入参":
            req_slots[r["holder"]].update(r["pos"])
    src = Src(root_of(v))
    setup_cache = {}
    stats = Counter()
    pool, dropped = [], []
    sub_nd = set()
    anchors = {}
    for r in cross:
        stats["cross"] += 1
        if r["kind"] != "入参" or r["depth"] > 1:
            continue
        stats["mother"] += 1
        if not r["debug"] and r["depth"] <= 1:
            stats["mother_nondebug"] += 1
            sub_nd.add((r["origin"], r["line"], tuple(r["params"])))
        ok1, why1 = s1_ok(r, archdefs)
        ok2, why2 = s2_ok(r, holder_defs, req_slots)
        flags = list(r["flags"])
        if not ok2:
            flags = [f for f in flags if f != "c"]
        if not ok1 or not flags:
            dropped.append({"holder": r["holder"], "origin": r["origin"], "line": r["line"], "cond": r["cond"], "flags": r["flags"],
                            "s1": why1, "s2": why2})
            stats["dropped_S1" if not ok1 else "dropped_S2"] += 1
            continue
        key = (r["origin"], r["line"], tuple(r["params"]))
        a = anchors.get(key)
        if a is None:
            a = anchors[key] = {"ver": v, "origin": r["origin"], "line": r["line"], "slot": r["params"][0], "cond": r["cond"],
                                "form": r["form"], "exit": r["exit"], "shape": r["shape"], "debug": r["debug"], "preds": r["preds"],
                                "origin_layer": r["origin_layer"], "origin_arch": r["origin_arch"], "chains": [], "flags": set(),
                                "s2_note": set()}
        a["flags"].update(flags)
        if why2:
            a["s2_note"].add(why2)
        a["debug"] = a["debug"] and r["debug"]
        a["chains"].append({"holder": r["holder"], "chain": r["chain"], "depth": r["depth"], "via_line": r.get("via_line"),
                            "flags": flags})
    stats["anchors"] = len(anchors)
    stats["anchors_nondebug_ref"] = len(sub_nd)
    units = []
    for key, a in anchors.items():
        f = fid.get(a["origin"])
        rel = a["origin"].split(":")[0]
        s = src.get(rel) if f else None
        u = dict(a, flags=sorted(a["flags"]), s2_note=sorted(a["s2_note"]), fam=f"{rel}::{a['origin'].split(':')[-1]}")
        if not s:
            u.update(use=[], status="缺源码或定义")
            units.append(u)
            continue
        raw, bt = s
        ls = line_starts(bt)
        ba = bt.find("{", ls[f["line"] - 1] if f["line"] - 1 < len(ls) else 0)
        bb = R.match_paren(bt, ba, "{", "}") if ba >= 0 else -1
        if ba < 0 or bb < 0:
            u.update(use=[], status="函数体定位失败")
            units.append(u)
            continue
        cs = cond_span(bt, ls, ba + 1, bb, a["line"])
        if not cs:
            u.update(use=[], status="条件定位失败")
            units.append(u)
            continue
        st0, cq, last, ex = cs
        params = f["params"]
        pname = params[a["slot"]] if a["slot"] < len(params) else None
        if not pname:
            u.update(use=[], status="形参缺名")
            units.append(u)
            continue
        al = R.aliases_of(bt[ba + 1:bb], params)
        names = [pname] + [k for k, x in al.items() if x == pname]
        use, stop = uses_after(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
        cond_txt = re.sub(r"\s+", " ", raw[st0:cq + 1]).strip()
        exit_txt = re.sub(r"\s+", " ", raw[ex[0]:ex[1] + 1]).strip() if ex else ""
        if rel not in setup_cache:
            setup_cache[rel] = set(re.findall(r"\b(?:__setup|early_param)\s*\(\s*\"[^\"]*\"\s*,\s*([A-Za-z_]\w*)", raw))
        sig = signature(raw, bt, ls, f)
        stm = [{"n": 1, "role": "签名", "line": f["line"], "text": sig},
               {"n": 2, "role": "条件", "line": a["line"], "text": cond_txt[:300]}]
        if exit_txt:
            stm.append({"n": 3, "role": "出口", "line": line_no(ls, ex[0]), "text": exit_txt[:240]})
        for c in a["chains"]:
            if c["depth"] == 1 and c.get("via_line"):
                hrel = c["holder"].split(":")[0]
                hs = src.get(hrel)
                if hs:
                    hls = line_starts(hs[0])
                    vl = c["via_line"]
                    t = hs[0][hls[vl - 1]:hls[vl] if vl < len(hls) else len(hs[0])].strip()
                    stm.append({"n": len(stm) + 1, "role": "调用者传值", "line": vl, "file": hrel, "text": t[:240], "holder": c["holder"]})
                break
        room = MAX_STMTS - len(stm)
        for x in use[:room]:
            stm.append({"n": len(stm) + 1, "role": "使用", "line": x["line"], "text": x["text"], "op": x["op"]})
        tok = sum(len(x["text"]) for x in stm) // 3
        u.update(param=pname, aliases=names[1:], use=use, use_stop=stop, use_n=len(use), cond_text=cond_txt, exit_text=exit_txt,
                 proxy=proxy(a, a["cond"], exit_txt, a["origin"].split(":")[-1], setup_cache[rel], names),
                 package={"stmts": stm, "tok_est": tok, "n": len(stm), "truncated_uses": max(0, len(use) - room)},
                 status="有使用证据" if use else "没有使用语句")
        units.append(u)
    for u in units:
        stats["status:" + u["status"]] += 1
    return units, dropped, stats


def units():
    allst = {}
    for v in VERS:
        us, dr, st = build_units(v)
        jdump(us, OUT / v / "units.json.gz")
        jdump(dr, OUT / v / "dropped.json")
        ops = Counter(x["op"] for u in us for x in u.get("use", []))
        st = dict(st, ops=dict(ops), proxy=dict(Counter(u.get("proxy") for u in us if u["status"] == "有使用证据")),
                  pkg_n=dict(Counter(min(u["package"]["n"], 12) for u in us if u.get("package"))),
                  pkg_tok_max=max([u["package"]["tok_est"] for u in us if u.get("package")] or [0]),
                  families=len({u["fam"] for u in us}))
        allst[v] = st
        print(v, json.dumps(st, ensure_ascii=False))
    jdump(allst, OUT / "units_stats.json")


# ------------------------------------------------------------------ seen families, freeze, gates
def seen_names():
    rq = CT / "recvreq_20261129"
    names, items = set(), []
    for p in (rq / "out/run2/sample.json", rq / "out/run3/sample.json", rq / "sample.json"):
        for r in jload(p):
            items.append(r)
            names.add(r["holder"].split(":")[-1])
            names.update(r.get("chain") or [])
            names.add(r["origin"].split(":")[-1])
    for t in R.TARGETS:
        names.update(t["holders"])
    for r in jload(CT / "recvchk_20261129" / "review_all_A.json"):
        names.add(r["func"])
        names.add(r["callee"])
        names.update(r["req"].get("chain") or [])
        names.add(r["req"]["origin"].split(":")[-1])
    return names, items


def freeze():
    allu = {v: jload(OUT / v / "units.json.gz") for v in VERS}
    seen, _ = seen_names()
    fams = defaultdict(list)
    for v, us in allu.items():
        for u in us:
            fams[u["fam"]].append(u)
    fam_seen = {f for f, us in fams.items() if f.split("::")[1] in seen or any(set(c["chain"]) & seen for u in us for c in u["chains"])}

    def eligible_unit(u):
        p = u.get("package")
        return u["status"] == "有使用证据" and p and p["n"] <= MAX_STMTS and p["tok_est"] <= MAX_TOK

    elig = {f: [u for u in us if eligible_unit(u)] for f, us in fams.items() if f not in fam_seen}
    elig = {f: us for f, us in elig.items() if us}
    strata = defaultdict(list)
    for f, us in sorted(elig.items()):
        labs = Counter(u["proxy"] for u in us)
        lab = "前提" if labs.get("前提", 0) >= sum(labs.values()) - labs.get("前提", 0) and labs.get("前提") else "非前提"
        strata[lab].append(f)
    rnd = random.Random(SEED)
    held = []
    for lab, k in (("前提", 15), ("非前提", 15)):
        fs = sorted(strata[lab])
        pick = rnd.sample(fs, min(k, len(fs)))
        for f in pick:
            us = sorted(elig[f], key=lambda u: (u["ver"], u["origin"], u["line"], u["slot"]))
            if lab == "非前提":
                us = [u for u in us if u["proxy"] != "前提"] or us
            else:
                us = [u for u in us if u["proxy"] == "前提"] or us
            u = rnd.choice(us)
            held.append({"fam": f, "stratum": lab, "unit": {k2: u[k2] for k2 in ("ver", "origin", "line", "slot", "param", "cond", "flags",
                                                                               "proxy", "chains", "debug", "package", "use_n", "exit_text")}})
    held_f = {h["fam"] for h in held}
    dev_f = (set(elig) - held_f) | fam_seen
    jdump({"seed": SEED, "criteria": "70ce08eb", "held_out": held}, HERE / "heldout.json")
    sha = hashlib.sha256(open(HERE / "heldout.json", "rb").read()).hexdigest()
    open(HERE / "heldout_sha256.txt", "w").write(sha + "  heldout.json\n")
    jdump({"dev_families": sorted(dev_f), "seen_families": sorted(fam_seen)}, OUT / "dev_families.json")
    # G1
    n_pre, n_non = len(strata["前提"]), len(strata["非前提"])
    g1 = {"eligible_families": len(elig), "eligible_pre": n_pre, "eligible_nonpre": n_non, "families_total": len(fams),
          "families_seen": len(fam_seen), "pass": len(elig) >= 60 and n_pre >= 15 and n_non >= 15,
          "per_version_units": {v: Counter(u["status"] for u in us) for v, us in allu.items()},
          "proxy_eligible_units": dict(Counter(u["proxy"] for us in elig.values() for u in us))}
    # G2 (df): the two structural errors of recvreq 1c and T1..T4
    g2 = g2_check()
    # G3
    g3 = {"held": len(held), "held_by_stratum": dict(Counter(h["stratum"] for h in held)),
          "held_x_dev": len(held_f & dev_f), "held_x_seen": len(held_f & fam_seen),
          "all_use_and_within_limits": all(h["unit"]["use_n"] > 0 and h["unit"]["package"]["n"] <= MAX_STMTS
                                           and h["unit"]["package"]["tok_est"] <= MAX_TOK for h in held),
          "heldout_sha256": sha}
    g3["pass"] = g3["held"] == 30 and g3["held_x_dev"] == 0 and g3["held_x_seen"] == 0 and g3["all_use_and_within_limits"]
    res = {"G1": g1, "G2": g2, "G3": g3}
    p = HERE / "result.json"
    old = jload(p) if p.exists() else {}
    old.update(res)
    jdump(old, p)
    print(json.dumps(res, ensure_ascii=False, default=str, indent=1)[:6000])


def g2_check():
    v = "df2908090cda"
    allreq = jload(OUT / v / "reqs.json.gz")
    cross = jload(OUT / v / "cross.json.gz")
    funcs = jload(OUT / v / "funcs.json.gz")
    archdefs = {(f["arch"], f["name"]) for f in funcs if f["layer"] == "arch"}
    holder_defs = defaultdict(list)
    for f in funcs:
        if f["layer"] == "arch":
            holder_defs[(f["name"], f["arch"])].append(f"{f['file']}:{f['line']}:{f['name']}")
    for f in funcs:
        if f["layer"] == "generic":
            for a in R.ARCHS:
                if (f["name"], a) not in holder_defs:
                    holder_defs[(f["name"], a)].append(f"{f['file']}:{f['line']}:{f['name']}")
    req_slots = defaultdict(set)
    for r in allreq:
        if r["kind"] == "入参":
            req_slots[r["holder"]].update(r["pos"])
    sample = {r["no"]: r for r in jload(CT / "recvreq_20261129" / "sample.json")}

    def match(s):
        return [r for r in cross if r["holder"] == s["holder"] and r["origin"] == s["origin"] and r["line"] == s["line"]
                and r["chain"] == s["chain"] and r["cond"] == s["cond"]]
    out = {}
    m6 = match(sample[6])
    out["no6"] = {"found": len(m6), "s2": [s2_ok(r, holder_defs, req_slots) for r in m6], "flags": [r["flags"] for r in m6]}
    out["no6"]["pass"] = bool(m6) and all(not ok for ok, _ in out["no6"]["s2"])
    m17 = match(sample[17])
    out["no17"] = {"found": len(m17), "s1": [s1_ok(r, archdefs) for r in m17]}
    out["no17"]["pass"] = bool(m17) and all(not ok for ok, _ in out["no17"]["s1"])
    tg = []
    for t in R.TARGETS:
        cs = [r for r in cross if r["holder_name"] in t["holders"] and t["pred"] in r["preds"] and r["kind"] == t["kind"]
              and (t["arch"] is None or r["holder_arch"] == t["arch"])]
        keep = []
        for r in cs:
            ok1, _ = s1_ok(r, archdefs)
            ok2, _ = s2_ok(r, holder_defs, req_slots)
            fl = [f for f in r["flags"] if ok2 or f != "c"]
            if ok1 and t["flag"] in fl:
                keep.append(r["holder"])
        tg.append({"id": t["id"], "in_cross": len(cs), "kept_with_flag": len(keep), "ok": bool(keep)})
    out["targets"] = tg
    out["pass"] = out["no6"]["pass"] and out["no17"]["pass"] and all(x["ok"] for x in tg)
    return out


def g4(clean=False):
    if clean:
        for v in VERS[1:]:
            d = WORK / v / "src"
            if d.exists():
                shutil.rmtree(d)
    head = subprocess.run(["git", "-C", str(GIT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(GIT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
    sha = hashlib.sha256(open(CT / "recvreq_20261129" / "recvreq.py", "rb").read()).hexdigest()
    res = {"head": head[:12], "clean_tree": not st, "recvreq_sha_same": sha == RECVREQ_SHA,
           "parent_src_left": [v for v in VERS[1:] if (WORK / v / "src").exists()], "at": time.strftime("%F %T")}
    res["pass"] = head == DF and not st and res["recvreq_sha_same"] and (not clean or not res["parent_src_left"])
    p = HERE / "result.json"
    old = jload(p) if p.exists() else {}
    old.setdefault("G4", []).append(res)
    jdump(old, p)
    print(res)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "export":
        export()
    elif a[0] == "extract":
        extract(a[1])
    elif a[0] == "fixtures":
        import importlib.util
        spec = importlib.util.spec_from_file_location("recvrole1_fixtures", HERE / "fixtures.py")   # not recvreq's fixtures.py
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    elif a[0] == "units":
        units()
    elif a[0] == "freeze":
        freeze()
    elif a[0] == "g4":
        g4("clean" in a)
