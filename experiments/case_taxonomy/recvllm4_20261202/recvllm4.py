"""recvllm4_20261202 (plan16 round 3 part 4, criteria 7dd56c62...): split gates. Kimi only for page-table interface domains and
receiver uses with explicit checks; ORD and truncation stay with the rules. Fresh domain sample and negatives, contrast replayed from
the copied Kimi cache, blind set from round 3. Imports recvllm3 (-> recvllm2 -> recvllm) read-only and redirects outputs here. WSL.

    python3 recvllm4.py g0 | sample | eval | blind | blindscore | g5
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvllm3_20261202"))
import recvllm3 as M3  # noqa: E402

M2, R = M3.M2, M3.R
R.HERE, R.OUT = HERE, HERE / "out"
R.CACHE = R.OUT / "cache"
M2.HERE = HERE
TABLE = CT / "perbuild_20261201" / "out" / "table.json"
PREV = json.load(open(CT / "recvllm2_20261202" / "samples.json", encoding="utf-8"))
_ask1 = R.ask
ATTEMPTS = []


def ask_retry(text):
    """criteria 零: one retry on a failed request; every attempt is counted by the underlying ask"""
    rec, hit = _ask1(text)
    ATTEMPTS.append(1)
    if not rec.get("ok"):
        rec, hit = _ask1(text)
        ATTEMPTS.append(2)
    return rec, hit


R.ask = ask_retry


def used_rows():
    return {u["row"] for k in ("rule", "dev") for u in PREV[k]} | {u.get("row") for u in PREV["bug"] if u.get("row")}


def fresh_negatives(rnd):
    hits = M2.grep(r"if \(.*\b(pte_present|pte_none|pmd_present|pmd_none)\(", "mm/*.c")
    prev = {(u["file"], u["line"]) for u in PREV["neg"]}
    pool = []
    for h in sorted(hits):
        f, ln, t = h.split(":", 2)
        m = M2.re.search(r"\b(pte_present|pte_none|pmd_present|pmd_none)\(\s*([*\w]+)\s*\)", t)
        if not m or (f, int(ln)) in prev:
            continue
        fn = M2.enclosing(f, int(ln))
        if fn:
            pool.append({"set": "neg", "file": f, "func": fn, "line": int(ln), "v1": m.group(2), "iface": m.group(1)})
    return rnd.sample(pool, 10), len(pool)


def sample():
    rnd = random.Random(20261203)
    rows = json.load(open(TABLE, encoding="utf-8"))["rows"]
    used = used_rows()
    p1 = [r for r in rows if r["engine"] == "P1" and r["no"] not in used]
    xvp = [r for r in rows if r["engine"] == "XV" and r["rule_id"] == "XV-D" and r["properties"][0]["predicate"] == "present" and r["no"] not in used]
    xvs = [r for r in rows if r["engine"] == "XV" and r["rule_id"] == "XV-D" and r["properties"][0]["predicate"] == "swap_entry" and r["no"] not in used]
    rule = rnd.sample(p1, 16) + rnd.sample(xvp, 4) + rnd.sample(xvs, 10)
    neg, npool = fresh_negatives(rnd)
    bug = [u for u in PREV["bug"] if u.get("row") in (59, 94, 164)]
    by = {r["no"]: r for r in rows}
    rule_side = {n: (by[n]["engine"], by[n]["file"], by[n]["func"]) if n in by else None for n in (23, 271, 220, 300, 299)}
    S = {"rule": [R.unit_of_row(r, "rule") for r in rule], "neg": neg, "neg_pool": npool,
         "contrast": [dict(c, set="contrast") for c in json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"]],
         "blind": PREV["blind"], "bug": bug, "rule_side_bug_rows": rule_side, "dev": [],
         "pool_sizes": {"P1": len(p1), "XV_present": len(xvp), "XV_swap": len(xvs)}}
    json.dump(S, open(HERE / "samples.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in S.items()})


def evaluate():
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    res = {}
    rule = [R.run_unit(u) for u in S["rule"]]
    ok = [r for r in rule if R.gold_hit(r, r["unit"]["gold"])]
    inv = sum(1 for r in rule for p in r.get("accepted", []) if {r["unit"]["gold"], p["predicate"]} == {"present", "swap_entry"})
    res["G1p"] = {"units": len(rule), "correct": len(ok), "inversions": inv,
                  "present": f"{sum(1 for r in ok if r['unit']['gold'] == 'present')}/{sum(1 for r in rule if r['unit']['gold'] == 'present')}",
                  "swap": f"{sum(1 for r in ok if r['unit']['gold'] == 'swap_entry')}/{sum(1 for r in rule if r['unit']['gold'] == 'swap_entry')}",
                  "status": {s: sum(1 for r in rule if r["status"] == s) for s in {r["status"] for r in rule}},
                  "pass": len(ok) >= 27 and inv == 0}
    con = [R.run_unit(u) for u in S["contrast"]]
    sc = [M2.score_contrast(r) for r in con]
    errs = {}
    for _, es in sc:
        for e in es:
            errs[e] = errs.get(e, 0) + 1
    res["G2"] = {"units": len(con), "correct_vs_expect": sum(1 for c, _ in sc if c), "error_classes_passing": errs,
                 "replayed_from_cache": sum(1 for r in con if r.get("cached")), "pass": not errs}
    neg = [R.run_unit(u) for u in S["neg"]]
    bad = [r["unit"]["file"] + ":" + str(r["unit"]["line"]) for r in neg if any(p["predicate"] in M2.DOMAIN for p in r.get("accepted", []))]
    res["G6p"] = {"units": len(neg), "domain_predicate_accepted": bad,
                  "status": {s: sum(1 for r in neg if r["status"] == s) for s in {r["status"] for r in neg}}, "pass": len(bad) <= 1}
    bug = []
    for u in S["bug"]:
        r = R.run_unit(u)
        bug.append({"bug": u["bug"], "row": u["row"], "status": r["status"], "accepted": [p["predicate"] for p in r.get("accepted", [])],
                    "hit_top3": R.gold_hit(r, u["gold"]), "cached": r.get("cached")})
    res["bugs_report"] = {"model_side": bug, "rule_side_rows": S["rule_side_bug_rows"], "note": "只报告，不作关口"}
    json.dump({"rule": rule, "contrast": con, "neg": neg}, open(R.OUT / "eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    used = R.calls_used()
    res["calls"] = {"n": len(used), "failed": sum(1 for c in used if not c["ok"])}
    for k, v in res.items():
        R.save(k, v)
    print(json.dumps(res, ensure_ascii=False)[:3000])


def blind():
    r = json.load(open(HERE / "result.json", encoding="utf-8"))
    if not all(r.get(k, {}).get("pass") for k in ("G1p", "G2", "G6p")):
        raise SystemExit("G1′/G2/G6′ 没全过，按判据不跑盲样")
    R.blind()


def g5():
    R.g5()
    other = M3.OTHER_KEY.read_text().strip()
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and other in p.read_text(errors="ignore")]
    R.save("G5b", {"deepseek_key_leak_files": leak, "pass": not leak})
    print("G5b", leak)


def g0():
    rows = []
    rnd = random.Random(20261203)
    rws = json.load(open(TABLE, encoding="utf-8"))["rows"]
    used = used_rows()
    rows.append(("新样本池不含前几轮用过的行", not any(r["no"] in used for r in rws if r["engine"] in ("P1", "XV") and r["no"] not in used)
                 and len(used) >= 40))
    n1, _ = fresh_negatives(random.Random(20261203))
    prev = {(u["file"], u["line"]) for u in PREV["neg"]}
    rows.append(("新负样本 10 个，不含上次的", len(n1) == 10 and not any((u["file"], u["line"]) in prev for u in n1)))
    seq = iter([({"ok": False}, False), ({"ok": True, "content": '{"decision":"none"}'}, False),
                ({"ok": False}, False), ({"ok": False}, False)])
    global _ask1
    keep = _ask1
    _ask1 = lambda t: next(seq)  # noqa: E731
    ATTEMPTS.clear()
    a, _ = ask_retry("x")
    n_first = len(ATTEMPTS)
    b, _ = ask_retry("y")
    _ask1 = keep
    rows.append(("重试：失败一次再试一次；两次都失败就记失败，不再试", a["ok"] and n_first == 2 and not b["ok"] and len(ATTEMPTS) == 4))
    con = json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"][0]
    pkg = R.package_synth(dict(con, set="contrast"))
    ptxt, psha = R.prompt()
    key = R.hashlib.sha256((R.MODEL + psha + pkg["text"]).encode()).hexdigest()
    rows.append(("成对反例能从复制来的 Kimi 缓存重放", (R.CACHE / f"{key}.json").exists() and R.MODEL == "Kimi-K3.1-Pro-HighSpeed"))
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    R.save("G0", {"pass": ok, "rows": [{"name": n, "ok": bool(v)} for n, v in rows]})
    print("G0", ok)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    {"g0": g0, "sample": sample, "eval": evaluate, "blind": blind, "blindscore": R.blindscore, "g5": g5}[sys.argv[1]]()
