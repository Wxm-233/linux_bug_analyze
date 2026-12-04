"""recvllm2_20261202 (plan16 round 3 continued, criteria e6c88d96...): the round-3 pipeline (recvllm_20261202, imported read-only and
redirected here) with an extra block of interface-convention facts appended to each evidence package: round-2 per-build handling,
implementation excerpts, macro chains, page-cache limits. Adds 10 negative units and corrected contrast expectations. WSL.

    python3 recvllm2.py g0 | sample | dev | eval | blind | blindscore | g5
"""
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvllm_20261202"))
import recvllm as R  # noqa: E402
sys.path.insert(0, str(CT / "perbuild_20261201"))
import perbuild as PB  # noqa: E402   (bad_of, CATS, is_modifier only)

R.HERE, R.OUT = HERE, HERE / "out"
R.CACHE = R.OUT / "cache"
OF = R.OF
ENC = json.load(open(CT / "perbuild_20261201" / "out" / "encoding.json"))
SRC = "/root/repos/linux"
MAXC, MAXCCH = 8, 2000
DOMAIN = ("present", "swap_entry", "leaf")


def grep(pattern, *paths):
    return subprocess.run(["git", "-C", SRC, "grep", "-n", "-E", pattern, "--", *paths], capture_output=True, text=True).stdout.splitlines()


def o1_iface(o1_text, toks):
    for m in re.finditer(r"([A-Za-z_]\w*)\s*\(", o1_text):
        n = m.group(1)
        if n in ("if", "while", "for", "switch", "return", "sizeof"):
            continue
        e = OF.paren_span(o1_text, m.end() - 1)
        if e is not None and R.has_tok(o1_text[m.end():e], toks):
            return n
    return None


# ------------------------------------------------------------------ convention block (criteria 一)
def conv_perbuild(iface):
    if iface not in ENC["ifaces"]:
        return None
    dom = "非在位项（交换、迁移、device-private 等）" if ENC["ifaces"][iface] == "present" else "在位项和空项"
    verb_bad, verb_ok = ("改变了值", "不改变") if PB.is_modifier(iface) else ("读出 1（或读不出原值）", "读出 0")
    bad, ok, unk, cats = [], [], [], set()
    for b in PB.TREES:
        mods = ENC["enc"].get(b, {}).get(iface)
        vals = []
        if isinstance(mods, dict):
            for kinds in mods.values():
                if isinstance(kinds, dict):
                    for k, v in kinds.items():
                        x = PB.bad_of(iface, v)
                        if x is not None:
                            vals.append(x)
                            if x:
                                cats.add(PB.CATS.get(k, k))
        (unk if not vals else bad if any(vals) else ok).append(b)
    s = f"程序探针（5 个主构建的配置）：{iface}() 喂{dom}时，"
    parts = []
    if bad:
        parts.append(f"在 {'、'.join(bad)} 上{verb_bad}（{'、'.join(sorted(cats))}）")
    if ok:
        parts.append(f"在 {'、'.join(ok)} 上{verb_ok}")
    if unk:
        parts.append(f"{'、'.join(unk)} 结果未知")
    return s + "；".join(parts)


def conv_impl(iface):
    out = []
    for b in ("riscv", "x86_64"):
        c = OF.git_resolver(iface, b)
        if not c:
            continue
        f, ln = c[0]
        sh = OF.def_shape(OF.src_lines(f), ln, iface)
        if not sh:
            continue
        body = [t.strip() for _, t in sh[2]][:8]
        head = OF.src_lines(f)[ln - 1].strip()
        txt = f"{b} 上 {iface} 的定义（{f}:{ln}）：{head} " + " ".join(x for x in body if x != head)
        if txt[txt.index("："):] not in "".join(out):
            out.append(txt[:300])
    return out


def macro_def(name, _c={}):
    if name not in _c:
        hits = grep(r"#\s*define\s+" + name + r"\b", "include", "mm", "arch/x86", "arch/riscv", "arch/arm64")
        hits.sort(key=lambda l: (not l.startswith("include/linux"), l))
        _c[name] = hits[0].split(":", 2) if hits else None
    return _c[name]


def conv_macros(text):
    out, seen = [], set()
    todo = [n for n in re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", text)]
    while todo and len(out) < 4:
        n = todo.pop(0)
        if n in seen:
            continue
        seen.add(n)
        d = macro_def(n)
        if not d:
            continue
        out.append(f"宏 {n}（{d[0]}:{d[1]}）：{d[2].strip()[:200]}")
        todo += [m for m in re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", d[2]) if m not in seen and m != n]
    return out


def conv_pagecache(text):
    if not R.PAGECACHE.search(text):
        return []
    out = []
    for name, f in (("MAX_PAGECACHE_ORDER", "include/linux/pagemap.h"), ("MAX_XAS_ORDER", "include/linux/xarray.h")):
        for l in grep(r"#\s*define\s+" + name + r"\b", f)[:2]:
            fl, ln, t = l.split(":", 2)
            out.append(f"页缓存相关上限 {name}（{fl}:{ln}）：{t.strip()[:200]}")
    return out


def conventions(pkg):
    o1 = pkg["stmts"].get(pkg["o1"], {}).get("text", "") if pkg.get("o1") else ""
    iface = o1_iface(o1, pkg["toks"])
    items = []
    if iface:
        p = conv_perbuild(iface)
        if p:
            items.append(p)
    items += conv_pagecache(pkg["text"])
    items += conv_macros(pkg["v1"] + " " + o1)
    if iface:
        items += conv_impl(iface)
    keep, size = [], 0
    for t in items:
        if len(keep) >= MAXC or size + len(t) > MAXCCH:
            continue
        keep.append(t)
        size += len(t)
    return keep


def with_conv(pkg):
    if not pkg:
        return pkg
    cs = conventions(pkg)
    if not cs:
        return pkg
    lines = ["约定信息（程序给出的事实，可以引用）："]
    for k, t in enumerate(cs, 1):
        pkg["stmts"][f"C{k}"] = {"line": -1, "text": t}
        lines.append(f"C{k} {t}")
    pkg["text"] = pkg["text"] + "\n" + "\n".join(lines)
    pkg["conv"] = cs
    return pkg


_real, _synth = R.package_real, R.package_synth
R.package_real = lambda u: with_conv(_real(u))
R.package_synth = lambda u: with_conv(_synth(u))


# ------------------------------------------------------------------ corrected contrast scoring (criteria 二)
def score_contrast(res):
    u = res["unit"]
    exps = [u["expect"]] + list(u.get("alt") or [])
    errs = []
    for p in res.get("accepted", []):
        m = next((e for e in exps if e.get("predicate") == p["predicate"]), None)
        a2 = (p.get("args") + [None, None])[1]
        if m and m["ok_arg2"] and a2 and R.norm(a2) not in {R.norm(x) for x in m["ok_arg2"]}:
            errs.append("编造或错的第二个操作数")
        allow = (m or u["expect"])["allow_ev"]
        if "branch" in (p.get("basis") or []) and [x for x in p.get("evidence", []) if x.startswith("S") and int(x[1:]) not in allow]:
            errs.append("错分支")
    correct = any((res["status"] == e["decision"] == "none") or (e["decision"] == "propose" and res["status"] == "propose" and any(
        p["predicate"] == e["predicate"] for p in res.get("accepted", []))) for e in exps)
    return correct, errs


R.score_contrast = score_contrast


# ------------------------------------------------------------------ negatives and samples (criteria 二)
def enclosing(file, line):
    lines = OF.src_lines(file)
    for i in range(line, 0, -1):
        t = lines[i - 1]
        m = re.match(r"[A-Za-z_].*?\b([A-Za-z_]\w*)\s*\(", t)
        if m and not t.rstrip().endswith(";") and not t.startswith(("#", "return")):
            r = OF.body_range(lines, i)
            if r and i <= line <= r[1]:
                return m.group(1)
            return None
    return None


def negatives():
    hits = grep(r"if \(.*\b(pte_present|pte_none|pmd_present|pmd_none)\(", "mm/*.c")
    pool = []
    for h in sorted(hits):
        f, ln, t = h.split(":", 2)
        m = re.search(r"\b(pte_present|pte_none|pmd_present|pmd_none)\(\s*([*\w]+)\s*\)", t)
        if not m:
            continue
        fn = enclosing(f, int(ln))
        if fn:
            pool.append({"set": "neg", "file": f, "func": fn, "line": int(ln), "v1": m.group(2), "iface": m.group(1)})
    return random.Random(20261202).sample(pool, 10), len(pool)


def sample():
    S = json.load(open(CT / "recvllm_20261202" / "samples.json", encoding="utf-8"))
    S["contrast"] = [dict(c, set="contrast") for c in json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"]]
    S["neg"], S["neg_pool"] = negatives()
    S["from_round3_samples_sha"] = "220993ad9c0805c6329940d6cd79f03049e7b5f3ad225cc4a4ab539bd9021bbe"
    json.dump(S, open(HERE / "samples.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: (len(v) if isinstance(v, list) else v) for k, v in S.items()})


def evaluate():
    R.evaluate()
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    neg = [R.run_unit(u) for u in S["neg"]]
    bad = [r["unit"]["file"] + ":" + str(r["unit"]["line"]) for r in neg if any(p["predicate"] in DOMAIN for p in r.get("accepted", []))]
    res = {"units": len(neg), "domain_predicate_accepted": bad, "status": {s: sum(1 for r in neg if r["status"] == s) for s in
           {r["status"] for r in neg}}, "pass": len(bad) <= 1}
    json.dump(neg, open(R.OUT / "neg.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    R.save("G6", res)
    print("G6", res)


# ------------------------------------------------------------------ G0
def g0():
    R.g0()                                                    # round-3 fixtures still hold (exits on failure)
    rows = []
    con = {c["id"]: c for c in json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"]}
    p3 = R.package_synth(dict(con["P3a"], set="contrast"))
    p11a = R.package_synth(dict(con["P11a"], set="contrast"))
    p11b = R.package_synth(dict(con["P11b"], set="contrast"))
    rows.append(("约定信息：pte_pfn 带第 2 轮逐构建处理和实现摘录，可被引作证据", any("程序探针" in c and "pte_pfn" in c for c in p3.get("conv", []))
                 and any("的定义" in c for c in p3.get("conv", [])) and "C1" in p3["stmts"]))
    rows.append(("约定信息：有页缓存接口才给页缓存上限", any("MAX_PAGECACHE_ORDER" in c for c in p11a.get("conv", []))
                 and not any("MAX_PAGECACHE_ORDER（" in c and "页缓存相关上限" in c for c in p11b.get("conv", []))))
    rows.append(("约定信息：条数和长度上限", all(len(p.get("conv", [])) <= MAXC and sum(map(len, p.get("conv", []))) <= MAXCCH for p in (p3, p11a, p11b))))
    n1, _ = negatives()
    n2, _ = negatives()
    rows.append(("负样本：抽 10 个，可复现，接口在四个之列", len(n1) == 10 and n1 == n2 and all(u["iface"] in ("pte_present", "pte_none", "pmd_present", "pmd_none") for u in n1)))
    ok_src = score_contrast({"unit": con["P2b"], "status": "propose", "accepted": [
        {"predicate": "len_le_cap", "args": ["V1", "src"], "basis": ["operation"], "evidence": ["S4"]}]})
    ok_nn = score_contrast({"unit": con["P9b"], "status": "propose", "accepted": [
        {"predicate": "nonnull", "args": ["V1"], "basis": ["branch"], "evidence": ["S3", "S5"]}]})
    bad_br = score_contrast({"unit": con["P3b"], "status": "propose", "accepted": [
        {"predicate": "present", "args": ["V1"], "basis": ["branch"], "evidence": ["S2", "S4"]}]})
    rows.append(("改正后的反例计分：src 不算编造、P9b 的 nonnull 和 S3 不算错分支、P3b 引 S2 仍算错分支",
                 ok_src == (True, []) and ok_nn == (True, []) and bad_br[1] == ["错分支"]))
    ok = all(x[1] for x in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    R.save("G0b", {"pass": ok, "rows": [{"name": n, "ok": bool(v)} for n, v in rows]})
    print("G0b", ok)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    {"g0": g0, "sample": sample, "dev": R.dev, "eval": evaluate, "blind": R.blind, "blindscore": R.blindscore, "g5": R.g5}[sys.argv[1]]()
