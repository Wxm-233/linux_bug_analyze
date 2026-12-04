"""recvllm5_20261202 (criteria 810f7f60...): re-check Kimi on page-table interface domains with the evidence-based standard
(n_need > 0: must give the domain; n_need = 0: the domain or "no precondition"; inversion never). Fresh rows never used by
recvllm..recvllm4, fresh negatives, contrast replayed from the copied Kimi cache, blind set from round 3. Imports recvllm4
(-> recvllm3 -> recvllm2 -> recvllm) read-only and redirects every output here. WSL.

    python3 recvllm5.py g0 | sample | eval | blind | blindscore | g5
"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvllm4_20261202"))
import recvllm4 as M4  # noqa: E402

M3, M2, R = M4.M3, M4.M2, M4.R
R.HERE, R.OUT = HERE, HERE / "out"
R.CACHE = R.OUT / "cache"
M2.HERE = HERE
SEED = 20261204
PREV_DIRS = ("recvllm_20261202", "recvllm2_20261202", "recvllm3_20261202", "recvllm4_20261202")
OTHER = {"present": "swap_entry", "swap_entry": "present"}


def prev_samples():
    return [json.load(open(CT / d / "samples.json", encoding="utf-8")) for d in PREV_DIRS]


def used_rows():
    used = set()
    for S in prev_samples():
        for v in S.values():
            if isinstance(v, list):
                used |= {u["row"] for u in v if isinstance(u, dict) and isinstance(u.get("row"), int)}
    return used


def used_negs():
    out = set()
    for d in ("recvllm2_20261202", "recvllm4_20261202"):
        out |= {(u["file"], u["line"]) for u in json.load(open(CT / d / "samples.json", encoding="utf-8"))["neg"]}
    return out


def n_need(r):
    return r["properties"][0].get("n_need") or 0


def pool():
    rows = json.load(open(R.TABLE, encoding="utf-8"))["rows"]
    used = used_rows()
    return [r for r in rows if r["engine"] in ("P1", "XV") and r["no"] not in used], used


def unit(r):
    u = R.unit_of_row(r, "rule")
    u.update(n_need=n_need(r), engine=r["engine"], rule_id=r.get("rule_id"))
    return u


def score(res):
    """criteria 零: evidence-based standard"""
    u = res["unit"]
    gold = u["gold"]
    old = R.gold_hit(res, gold)
    inv = any(p["predicate"] == OTHER.get(gold) for p in res.get("accepted", []))
    if inv:
        ok = False
    elif u["n_need"] > 0:
        ok = old
    else:
        ok = old or res["status"] == "none"
    return {"correct": ok, "old_standard": old, "inversion": inv}


def fresh_negatives(rnd):
    hits = M2.grep(r"if \(.*\b(pte_present|pte_none|pmd_present|pmd_none)\(", "mm/*.c")
    prev = used_negs()
    cand = []
    for h in sorted(hits):
        f, ln, t = h.split(":", 2)
        m = M2.re.search(r"\b(pte_present|pte_none|pmd_present|pmd_none)\(\s*([*\w]+)\s*\)", t)
        if not m or (f, int(ln)) in prev:
            continue
        fn = M2.enclosing(f, int(ln))
        if fn:
            cand.append({"set": "neg", "file": f, "func": fn, "line": int(ln), "v1": m.group(2), "iface": m.group(1)})
    return rnd.sample(cand, 10), len(cand)


def supply(rows):
    """criteria 二 G0.2: rows whose evidence package cannot be built"""
    bad = []
    for r in rows:
        pkg = R.package_real(unit(r))
        if not pkg or not pkg["o1"]:
            bad.append(r["no"])
    return bad


def draw(rows, nosupply, rnd):
    ok = [r for r in rows if r["no"] not in nosupply]
    zero = [r for r in ok if n_need(r) == 0]
    pos = [r for r in ok if n_need(r) > 0]
    return zero + rnd.sample(pos, 30 - len(zero))        # amendment 1: all supplied n_need=0 rows (9), the rest from n_need>0


def sample():
    rows, used = pool()
    nos = supply(rows)
    rnd = random.Random(SEED)
    rule = draw(rows, set(nos), rnd)
    neg, npool = fresh_negatives(rnd)
    S = {"rule": [unit(r) for r in rule], "neg": neg, "neg_pool": npool,
         "contrast": [dict(c, set="contrast") for c in json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"]],
         "blind": json.load(open(CT / "recvllm4_20261202" / "samples.json", encoding="utf-8"))["blind"],
         "pool": {"rows": len(rows), "n_need_pos": sum(1 for r in rows if n_need(r) > 0), "n_need_zero": sum(1 for r in rows if n_need(r) == 0),
                  "no_supply": nos, "used_rows": len(used)}}
    json.dump(S, open(HERE / "samples.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    (HERE / "samples_sha256.txt").write_text(hashlib.sha256((HERE / "samples.json").read_bytes()).hexdigest() + "  samples.json\n")
    print({k: (len(v) if isinstance(v, list) else v) for k, v in S.items()})


def evaluate():
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    res = {}
    rule = [R.run_unit(u) for u in S["rule"]]
    for r in rule:
        r["score"] = score(r)
    ok = [r for r in rule if r["score"]["correct"]]
    inv = sum(1 for r in rule if r["score"]["inversion"])

    def grp(key):
        g = {}
        for r in rule:
            k = key(r["unit"])
            a = g.setdefault(k, [0, 0])
            a[0] += r["score"]["correct"]
            a[1] += 1
        return {k: f"{a}/{b}" for k, (a, b) in sorted(g.items())}

    res["G1pp"] = {"units": len(rule), "correct": len(ok), "inversions": inv,
                   "old_standard_correct": sum(1 for r in rule if r["score"]["old_standard"]),
                   "by_n_need": grp(lambda u: "n_need>0" if u["n_need"] > 0 else "n_need=0"),
                   "by_rule": grp(lambda u: u["rule_id"]), "by_gold": grp(lambda u: u["gold"]),
                   "status": dict(Counter(r["status"] for r in rule)),
                   "wrong": [[r["unit"]["row"], r["unit"]["rule_id"], r["unit"]["gold"], r["unit"]["n_need"], r["status"],
                              [p["predicate"] for p in r.get("accepted", [])]] for r in rule if not r["score"]["correct"]],
                   "pass": len(ok) >= 27 and inv == 0}
    con = [R.run_unit(u) for u in S["contrast"]]
    sc = [M2.score_contrast(r) for r in con]
    errs = Counter(e for _, es in sc for e in es)
    res["G2"] = {"units": len(con), "correct_vs_expect": sum(1 for c, _ in sc if c), "error_classes_passing": dict(errs),
                 "replayed_from_cache": sum(1 for r in con if r.get("cached")), "pass": not errs}
    neg = [R.run_unit(u) for u in S["neg"]]
    bad = [r["unit"]["file"] + ":" + str(r["unit"]["line"]) for r in neg if any(p["predicate"] in M2.DOMAIN for p in r.get("accepted", []))]
    res["G6pp"] = {"units": len(neg), "domain_predicate_accepted": bad, "status": dict(Counter(r["status"] for r in neg)), "pass": len(bad) <= 1}
    json.dump({"rule": rule, "contrast": con, "neg": neg}, open(R.OUT / "eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    used = R.calls_used()
    res["calls"] = {"n": len(used), "failed": sum(1 for c in used if not c["ok"])}
    for k, v in res.items():
        R.save(k, v)
    print(json.dumps(res, ensure_ascii=False)[:4000])


def blind():
    r = json.load(open(HERE / "result.json", encoding="utf-8"))
    if not all(r.get(k, {}).get("pass") for k in ("G1pp", "G2", "G6pp")):
        raise SystemExit("G1″/G2/G6″ 没全过，按判据不跑盲样")
    R.blind()


def g5():
    R.g5()
    other = M3.OTHER_KEY.read_text().strip()
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and other in p.read_text(errors="ignore")]
    R.save("G5b", {"deepseek_key_leak_files": leak, "pass": not leak})
    print("G5b", {"deepseek_key_leak_files": leak})


def g0():
    rows = []
    # 1 fresh sample
    prs, used = pool()
    nos = supply(prs)
    rule = draw(prs, set(nos), random.Random(SEED))
    rule2 = draw(prs, set(nos), random.Random(SEED))
    zero_ok = [r["no"] for r in prs if n_need(r) == 0 and r["no"] not in nos]
    ok1 = (len(used) == 80 and len(rule) == 30 and not any(r["no"] in used for r in rule)
           and sorted(r["no"] for r in rule if n_need(r) == 0) == sorted(zero_ok) and len(zero_ok) == 9
           and sum(1 for r in rule if n_need(r) > 0) == 21
           and [r["no"] for r in rule] == [r["no"] for r in rule2] and len(prs) == 46)
    rows.append((f"修订 1-新定义域样本：30 行不在用过的 {len(used)} 行里，n_need=0 取可供给的全部 {len(zero_ok)} 行、>0 21 行，种子可复现（池 {len(prs)} 行）", ok1))
    # 2 supply
    rows.append((f"修订 1-池里除列出的没供给行外都能建出证据包（没供给 {nos}），且不在样本里", nos == [144] and not any(r["no"] in nos for r in rule)))
    # 3 scoring fixture
    def fake(nn, gold, status, preds):
        return {"unit": {"n_need": nn, "gold": gold}, "status": status, "accepted": [{"predicate": p} for p in preds]}
    cases = [(fake(2, "present", "none", []), False), (fake(2, "present", "propose", ["present"]), True),
             (fake(0, "present", "none", []), True), (fake(0, "present", "propose", ["present"]), True),
             (fake(0, "present", "propose", ["nonnull"]), False), (fake(0, "swap_entry", "propose", ["present"]), False),
             (fake(3, "swap_entry", "propose", ["swap_entry", "present"]), False), (fake(0, "present", "解析失败", []), False),
             (fake(1, "present", "请求失败", []), False), (fake(0, "swap_entry", "没供给（证据包建不出来）", []), False)]
    ok3 = all(score(c)["correct"] == want for c, want in cases) and score(cases[5][0])["inversion"] and score(cases[6][0])["inversion"]
    rows.append(("新判分夹具：n_need>0 要答出、=0 答没有前提也对、说反算颠倒且算错、失败算错（10 例）", ok3))
    # 4 negatives
    n1, npool = fresh_negatives(random.Random(SEED))
    prev = used_negs()
    rows.append((f"新负样本 10 个，不含用过的 {len(prev)} 个", len(n1) == 10 and len(prev) == 20 and not any((u["file"], u["line"]) in prev for u in n1)))
    # 5 retry, cache replay, prompt bytes
    seq = iter([({"ok": False}, False), ({"ok": True, "content": '{"decision":"none"}'}, False), ({"ok": False}, False), ({"ok": False}, False)])
    keep = M4._ask1
    M4._ask1 = lambda t: next(seq)  # noqa: E731
    M4.ATTEMPTS.clear()
    a, _ = M4.ask_retry("x")
    nf = len(M4.ATTEMPTS)
    b, _ = M4.ask_retry("y")
    M4._ask1 = keep
    con = json.load(open(HERE / "contrast2.json", encoding="utf-8"))["units"][0]
    pkg = R.package_synth(dict(con, set="contrast"))
    ptxt, psha = R.prompt()
    key = hashlib.sha256((R.MODEL + psha + pkg["text"]).encode()).hexdigest()
    same_prompt = (HERE / "prompt.txt").read_bytes() == (CT / "recvllm4_20261202" / "prompt.txt").read_bytes()
    ok5 = (a["ok"] and nf == 2 and not b["ok"] and len(M4.ATTEMPTS) == 4 and (R.CACHE / f"{key}.json").exists()
           and R.MODEL == "Kimi-K3.1-Pro-HighSpeed" and same_prompt and R.ask is M4.ask_retry)
    rows.append(("重试一次且计数；成对反例能从复制来的 Kimi 缓存重放；提示词与 recvllm4 逐字节相同", ok5))
    # 6 dirs
    ok6 = R.OUT == HERE / "out" and R.CACHE == HERE / "out" / "cache" and M2.HERE == HERE and R.HERE == HERE and not (R.OUT / "calls.json").exists()
    rows.append(("输出、缓存都指向本目录，没有带入旧的调用记录", ok6))
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    R.save("G0", {"pass": ok, "rows": [{"name": n, "ok": bool(v)} for n, v in rows]})
    print("G0", ok)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    {"g0": g0, "sample": sample, "eval": evaluate, "blind": blind, "blindscore": R.blindscore, "g5": g5}[sys.argv[1]]()
