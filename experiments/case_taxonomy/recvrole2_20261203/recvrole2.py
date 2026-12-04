"""recvrole2_20261203 (plan17 round 2, criteria a6e6eb2f...): develop the receiver-role question, the mechanical checker and the
program-only baseline on df dev units; Kimi-K3.1-Pro-HighSpeed, <= 20 calls. recvrole1 / recvreq imported read-only. WSL.

    python3 recvrole2.py fixtures        G0 (checker + call layer with a fake transport; no network)
    python3 recvrole2.py select          build the 17 dev units (+ B group check) -> dev_units.json (+ sha); prints packages
    python3 recvrole2.py run             ask Kimi (cache, budget 20, one retry, one context supplement) + check -> out/answers.json
    python3 recvrole2.py score           program baseline, compare with dev_labels.json (+ corrections) -> result.json
    python3 recvrole2.py replay          re-check from cache only, compare with out/answers.json
    python3 recvrole2.py g5              budget, replay, key leak scan
"""
import gzip
import hashlib
import json
import random
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(CT / "recvrole1_20261202"))
import recvrole1 as R1  # noqa: E402

R = R1.R
V = "df2908090cda"
OUT = HERE / "out"
CACHE = OUT / "cache"
MODEL = "Kimi-K3.1-Pro-HighSpeed"
URL = "https://llmapi.isrc.ac.cn/v1/chat/completions"
KEYFILE = REPO / ".env.kimi"
BUDGET = 20
SEED = 20261203
ROLES = ("使用前提", "前一步失败处理", "正常查询结果", "正常分派", "证据不足")
PREDS = ("非空", "非错误指针", "范围内", "对齐", "用户地址可访问", "线性映射地址", "有效页帧", "谓词为真", "其他")
SHAPE2PRED = {"判空": "非空", "错误指针": "非错误指针", "对齐": "对齐", "范围": "范围内", "谓词": "谓词为真", "其他": "其他"}
PROXY2ROLE = {"前提": "使用前提", "失败处理": "前一步失败处理", "查询结果": "正常查询结果", "分派": "正常分派"}


def jdump(o, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def jload(p):
    return R1.jload(p)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ------------------------------------------------------------------ units (df, any depth; package from the origin function)
class Ctx:
    def __init__(self):
        self.funcs = jload(R1.OUT / V / "funcs.json.gz")
        self.fid = {f"{f['file']}:{f['line']}:{f['name']}": f for f in self.funcs}
        self.by_name = defaultdict(list)
        for f in self.funcs:
            self.by_name[f["name"]].append(f)
        self.src = R1.Src(R1.GIT)
        self.setup = {}


def build_unit(C, r, uid, group):
    f = C.fid.get(r["origin"])
    rel = r["origin"].split(":")[0]
    s = C.src.get(rel) if f else None
    u = {"uid": uid, "group": group, "ver": V, "origin": r["origin"], "line": r["line"], "slot": r["params"][0], "cond": r["cond"],
         "shape": r["shape"], "preds": r["preds"], "origin_arch": r["origin_arch"], "origin_layer": r["origin_layer"],
         "holder": r["holder"], "chain": r["chain"], "depth": r["depth"], "flags": r.get("flags", [])}
    if not s:
        return dict(u, status="缺源码或定义")
    raw, bt = s
    ls = R1.line_starts(bt)
    ba = bt.find("{", ls[f["line"] - 1])
    bb = R.match_paren(bt, ba, "{", "}")
    cs = R1.cond_span(bt, ls, ba + 1, bb, r["line"])
    if not cs:
        return dict(u, status="条件定位失败")
    st0, cq, last, ex = cs
    params = f["params"]
    pname = params[u["slot"]] if u["slot"] < len(params) else None
    if not pname:
        return dict(u, status="形参缺名")
    al = R.aliases_of(bt[ba + 1:bb], params)
    names = [pname] + [k for k, x in al.items() if x == pname]
    use, stop = R1.uses_after(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
    cond_txt = re.sub(r"\s+", " ", raw[st0:cq + 1]).strip()
    exit_txt = re.sub(r"\s+", " ", raw[ex[0]:ex[1] + 1]).strip() if ex else ""
    if rel not in C.setup:
        C.setup[rel] = set(re.findall(r"\b(?:__setup|early_param)\s*\(\s*\"[^\"]*\"\s*,\s*([A-Za-z_]\w*)", raw))
    stm = [{"n": 1, "role": "签名", "line": f["line"], "text": R1.signature(raw, bt, ls, f)},
           {"n": 2, "role": "条件", "line": r["line"], "text": cond_txt[:300]}]
    if exit_txt:
        stm.append({"n": 3, "role": "出口", "line": R1.line_no(ls, ex[0]), "text": exit_txt[:240]})
    room = R1.MAX_STMTS - len(stm)
    for x in use[:room]:
        stm.append({"n": len(stm) + 1, "role": "使用", "line": x["line"], "text": x["text"], "op": x["op"]})
    callees = sorted({m for x in stm[1:] for m in re.findall(r"\b([A-Za-z_]\w*)\s*\(", x["text"])
                      if m not in R.KW and m not in R.WRAP and m in C.by_name and not re.fullmatch(r"[A-Z0-9_]+", m)})
    return dict(u, status="有使用证据" if use else "没有使用语句", param=pname, aliases=names[1:], file=rel,
                proxy=R1.proxy(r, r["cond"], exit_txt, r["origin"].split(":")[-1], C.setup[rel], names),
                package={"stmts": stm, "n": len(stm), "tok_est": sum(len(x["text"]) for x in stm) // 3, "callees": callees})


def package_text(u, extra=None):
    lines = [f"函数所在文件：{u['file']}", f"候选值：{', '.join([u['param']] + u['aliases'])}", "编号语句（程序挑出，按出现顺序）："]
    for x in u["package"]["stmts"]:
        lines.append(f"#{x['n']} [{x['role']}] 第 {x['line']} 行：{x['text']}")
    lines.append(f"判断语句是 #{next(x['n'] for x in u['package']['stmts'] if x['role'] == '条件')}。")
    lines.append(f"可以点名要定义的函数：{', '.join(u['package']['callees']) or '（无）'}")
    if extra:
        lines.append(f"\n你上一次点名要的函数 {extra['name']} 的定义（{extra['where']}，至多 20 行）：\n{extra['text']}\n这一次 need 填 null。")
    return "\n".join(lines)


def callee_def(C, u, name):
    fs = C.by_name.get(name, [])
    pick = [f for f in fs if f["layer"] == "arch" and f["arch"] == u["origin_arch"]] or [f for f in fs if f["layer"] != "arch"] or fs
    if not pick:
        return None
    f = sorted(pick, key=lambda x: (x["file"], x["line"]))[0]
    s = C.src.get(f["file"])
    if not s:
        return None
    raw = s[0].split("\n")
    a = max(0, f["line"] - 4)
    while a < f["line"] - 1 and not re.search(rf"\b{re.escape(name)}\s*\(", raw[a]):
        a += 1
    b = min(len(raw), a + 20, f["end"])
    return {"name": name, "where": f"{f['file']}:{f['line']}", "text": "\n".join(raw[a:b])}


# ------------------------------------------------------------------ checker (criteria 三)
def check(u, ans):
    """-> (outcome, reasons). outcome: 已核对前提 / 待补证 / 非前提角色 / 未解决 / 拒收"""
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
    names = [u["param"]] + u["aliases"]
    v = ans.get("value")
    if v not in names:
        return "拒收", [f"错对象：{v}"]
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    if ans.get("condition") != cno:
        return "拒收", [f"错条件：{ans.get('condition')}"]
    if role != "使用前提":
        return "非前提角色", []
    rq = ans.get("requirement") or {}
    p, arg, uses = rq.get("predicate"), rq.get("arg") or "", rq.get("uses") or []
    if p not in PREDS:
        return "拒收", ["格式：谓词不在表里"]
    if not uses or any(not isinstance(n, int) or n not in st for n in uses):
        return "拒收", ["错使用：编号不在包里或为空"]
    for n in uses:
        if st[n]["role"] != "使用":
            return "拒收", [f"错分支 / 错使用：#{n} 不是使用语句（{st[n]['role']}）"]
        if not any(re.search(rf"\b{re.escape(x)}\b", st[n]["text"]) for x in names):
            return "拒收", [f"错使用：#{n} 里没有该值"]
    cond = st[cno]["text"]
    if not pred_matches(p, arg, cond, names):
        return "拒收", [f"谓词与条件不符：{p} {arg}"]
    if p in ("非空", "非错误指针") and not any(st[n].get("op") == "解引用" for n in uses):
        return "待补证", ["引用的使用语句里没有解引用"]
    return "已核对前提", []


def pred_matches(p, arg, cond, names):
    vs = "|".join(map(re.escape, names))
    V_ = rf"(?:{vs})"
    if p == "非空":
        return bool(re.search(rf"!\s*\(?\s*{V_}\b(?!\s*(->|\.|\[))|\b{V_}\s*==\s*NULL|NULL\s*==\s*{V_}\b|\b{V_}\s*!=\s*NULL|BUG_ON\s*\(\s*!\s*{V_}\b", cond))
    if p == "非错误指针":
        return bool(re.search(rf"IS_ERR(?:_OR_NULL)?\s*\([^)]*\b{V_}\b", cond))
    if p == "范围内":
        return bool(re.search(rf"\b{V_}\b[^&|?:;]*?(<=|>=|<|>|==|!=)|(<=|>=|<|>|==|!=)[^&|?:;]*?\b{V_}\b", cond.replace("->", "")))
    if p == "对齐":
        return bool(re.search(rf"(IS_ALIGNED|PAGE_ALIGNED|offset_in_page|ALIGN)\s*\([^)]*\b{V_}\b|\b{V_}\b[^;]*&\s*\(?\s*~?\s*\(?\s*\w*(MASK|SIZE)", cond))
    if p == "用户地址可访问":
        return bool(re.search(rf"access_ok\s*\(\s*{V_}\b", cond))
    if p == "线性映射地址":
        return bool(re.search(rf"(virt_addr_valid|__is_lm_address|__virt_addr_valid)\s*\([^)]*\b{V_}\b", cond))
    if p == "有效页帧":
        return bool(re.search(rf"pfn_valid\s*\(\s*{V_}\b", cond))
    if p == "谓词为真":
        if not re.fullmatch(r"[A-Za-z_]\w*", arg or ""):
            return False
        m = re.search(rf"\b{re.escape(arg)}\s*\(", cond)
        if not m:
            return False
        b = R.match_paren(cond, m.end() - 1)
        return b > 0 and bool(re.search(rf"\b{V_}\b", cond[m.end():b]))
    if p == "其他":
        a = re.sub(r"\s+", "", arg or "")
        return bool(a) and a in re.sub(r"\s+", "", cond)
    return False


def program_answer(u):
    p = SHAPE2PRED.get(u["shape"], "其他")
    arg = (u["preds"][0] if u["preds"] else "") if p == "谓词为真" else (u["cond"] if p == "其他" else "")
    cno = next(x["n"] for x in u["package"]["stmts"] if x["role"] == "条件")
    uses = [x["n"] for x in u["package"]["stmts"] if x["role"] == "使用"]
    role = PROXY2ROLE[u["proxy"]]
    a = {"value": u["param"], "condition": cno, "role": role, "evidence": [cno] + uses[:1]}
    if role == "使用前提":
        a["requirement"] = {"predicate": p, "arg": arg, "uses": uses}
    return a


# ------------------------------------------------------------------ call layer
class Transport:
    def __call__(self, body):
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={
            "Content-Type": "application/json", "Authorization": "Bearer " + KEYFILE.read_text().strip()})
        return json.load(urllib.request.urlopen(req, timeout=240))


def prompt():
    p = HERE / "prompt.txt"
    t = p.read_text(encoding="utf-8")
    return t, hashlib.sha256(t.encode()).hexdigest()


def calls_log():
    p = OUT / "calls.json"
    return json.load(open(p)) if p.exists() else []


def _err_text(e, secret=None):
    """amendment 1 (3): status code and the first 300 chars of the body, key removed"""
    body = ""
    try:
        body = e.read().decode(errors="replace") if hasattr(e, "read") else str(e)
    except Exception:                                                # noqa: BLE001
        body = str(e)
    if secret:
        body = body.replace(secret, "<KEY>")
    return f"{type(e).__name__} {getattr(e, 'code', '')} {body[:300]}".strip()


def ask(text, transport=None, cache=CACHE, out=OUT, budget=BUDGET, secret=None):
    """cached by sha256(model + prompt sha + text); one retry on a failed request; every attempt counts.
    amendment 1: no temperature; errors go to the ledger; stop after 3 identical consecutive failures"""
    ptxt, psha = prompt()
    key = hashlib.sha256((MODEL + psha + text).encode()).hexdigest()
    cp = cache / f"{key}.json"
    if cp.exists():
        return json.load(open(cp, encoding="utf-8")), True
    if transport is None:
        transport = Transport()
        secret = KEYFILE.read_text().strip()
    rec = None
    for attempt in (1, 2):
        used = json.load(open(out / "calls.json")) if (out / "calls.json").exists() else []
        if len(used) >= budget:
            raise SystemExit(f"budget {budget} reached")
        last3 = [u for u in used[-3:]]
        if len(last3) == 3 and all(not u["ok"] for u in last3) and len({u.get("error") for u in last3}) == 1:
            raise SystemExit(f"3 identical failures in a row: {last3[-1].get('error')}")
        body = {"model": MODEL, "max_tokens": 12000,
                "messages": [{"role": "system", "content": ptxt}, {"role": "user", "content": text}]}
        t0 = time.time()
        rec = {"key": key, "prompt_sha": psha, "model": MODEL, "attempt": attempt}
        try:
            r = transport(body)
            content = r["choices"][0]["message"].get("content")
            rec.update(content=content if content is not None else "", usage=r.get("usage"), ok=True)
        except Exception as e:                                       # noqa: BLE001
            rec.update(content=None, error=_err_text(e, secret), ok=False)
        rec["secs"] = round(time.time() - t0, 2)
        used.append({"key": key, "attempt": attempt, "secs": rec["secs"], "ok": rec["ok"], "usage": rec.get("usage"),
                     "error": rec.get("error")})
        out.mkdir(parents=True, exist_ok=True)
        json.dump(used, open(out / "calls.json", "w"), indent=1)
        if rec["ok"]:
            cache.mkdir(parents=True, exist_ok=True)
            json.dump(rec, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return rec, False
    return rec, False


def parse(content):
    if not content:
        return None
    s = re.sub(r"```(?:json)?", "", content)
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        return json.loads(s[i:j + 1])
    except json.JSONDecodeError:
        return None


# ------------------------------------------------------------------ select
def select():
    C = Ctx()
    cross = jload(R1.OUT / V / "cross.json.gz")
    sample = {r["no"]: r for r in jload(CT / "recvreq_20261129" / "sample.json")}

    def match(s):
        return [r for r in cross if r["holder"] == s["holder"] and r["origin"] == s["origin"] and r["line"] == s["line"]
                and r["chain"] == s["chain"] and r["cond"] == s["cond"]]
    units, notes = [], {}
    for grp, nos in (("A", (1, 4, 7, 12, 29)), ("C", (2, 10, 14, 22))):
        for n in nos:
            m = match(sample[n])
            if not m:
                notes[f"{grp}{n}"] = "cross 里没找到"
                continue
            units.append(build_unit(C, m[0], f"{grp}{n}", grp))
    # B: structural errors are blocked before any call (round-1 G2 logic)
    g2 = R1.g2_check()
    notes["B"] = {"no6_blocked_by_S2": g2["no6"]["pass"], "no17_blocked_by_S1": g2["no17"]["pass"]}
    # D: T1, T2
    for tid, holder, pred, arch in (("T1", "sg_set_buf", "virt_addr_valid", None), ("T2", "__virt_to_phys", "__is_lm_address", "arm64")):
        cs = sorted([r for r in cross if r["holder_name"] == holder and pred in r["preds"] and r["kind"] == "入参"
                     and (arch is None or r["holder_arch"] == arch)], key=lambda r: (r["depth"], r["origin"], r["line"]))
        if cs:
            units.append(build_unit(C, cs[0], f"D{tid}", "D"))
        else:
            notes[f"D{tid}"] = "没找到"
    notes["DT3_T4"] = "T3、T4 是无入参的前提（kind 前提），方案 C 不适用，只登记"
    # E, F from round-1 df units in dev families (not held out, not seen)
    devf = jload(R1.OUT / "dev_families.json")
    seen = set(devf["seen_families"])
    pool_f = set(devf["dev_families"]) - seen
    held = {h["fam"] for h in jload(R1.HERE / "heldout.json")["held_out"]}
    r1 = [u for u in jload(R1.OUT / V / "units.json.gz") if u["fam"] in pool_f and u["fam"] not in held and u["status"] == "有使用证据"]
    r1.sort(key=lambda u: (u["origin"], u["line"], u["slot"]))
    rnd = random.Random(SEED)
    fail = [u for u in r1 if u["proxy"] == "失败处理"]
    pre = [u for u in r1 if u["proxy"] == "前提"]
    picked = rnd.sample(fail, 4) + rnd.sample(pre, 2)
    fams = set()
    for k, u in enumerate(picked):
        if u["fam"] in fams:
            continue
        fams.add(u["fam"])
        r = {"origin": u["origin"], "line": u["line"], "params": [u["slot"]], "cond": u["cond"], "shape": u["shape"], "preds": u["preds"],
             "origin_arch": u["origin_arch"], "origin_layer": u["origin_layer"], "holder": u["chains"][0]["holder"],
             "chain": u["chains"][0]["chain"], "depth": u["chains"][0]["depth"], "flags": u["flags"], "exit": u["exit"]}
        grp = "E" if k == 0 else "F"
        units.append(build_unit(C, r, f"{grp}{k}", grp))
    units = [u for u in units if u.get("status") == "有使用证据"] + [u for u in units if u.get("status") != "有使用证据"]
    jdump({"criteria": "a6e6eb2f", "seed": SEED, "notes": notes, "units": units}, HERE / "dev_units.json")
    open(HERE / "dev_units_sha256.txt", "w").write(sha(HERE / "dev_units.json") + "  dev_units.json\n")
    for u in units:
        print("=" * 100)
        print(u["uid"], u["status"], u.get("proxy"), u["origin"], "depth", u["depth"], "| prog:", json.dumps(program_answer(u), ensure_ascii=False) if u.get("package") else "")
        if u.get("package"):
            print(package_text(u))
    print("NOTES", json.dumps(notes, ensure_ascii=False))


# ------------------------------------------------------------------ run / score
def run():
    C = Ctx()
    units = [u for u in jload(HERE / "dev_units.json")["units"] if u.get("status") == "有使用证据"]
    res = []
    for u in units:
        t = package_text(u)
        rec, hit = ask(t)
        a1 = parse(rec.get("content")) if rec.get("ok") else None
        e = {"uid": u["uid"], "first": {"ok": rec.get("ok"), "cached": hit, "answer": a1, "secs": rec.get("secs"), "error": rec.get("error")}}
        final = a1
        need = (a1 or {}).get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = callee_def(C, u, need)
            if d:
                rec2, hit2 = ask(package_text(u, d))
                a2 = parse(rec2.get("content")) if rec2.get("ok") else None
                e["second"] = {"need": need, "where": d["where"], "ok": rec2.get("ok"), "cached": hit2, "answer": a2, "secs": rec2.get("secs")}
                final = a2
        oc, why = check(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
        print(u["uid"], oc, why, json.dumps(final, ensure_ascii=False)[:300], flush=True)
    jdump(res, OUT / "answers.json")


def label_ok(lab, u, ans, outcome):
    """judge an answer against my label: role, value; for 使用前提 also predicate family and that the cited uses are in my use list"""
    if ans is None or outcome in ("拒收", "未解决"):
        return False
    if ans.get("role") != lab["role"] or ans.get("value") not in [lab["value"]] + u["aliases"]:
        return False
    if lab["role"] != "使用前提":
        return True
    rq = ans.get("requirement") or {}
    if rq.get("predicate") not in lab["predicates"]:
        return False
    return bool(set(rq.get("uses") or []) & set(lab["uses"]))


def score():
    D = jload(HERE / "dev_units.json")
    units = {u["uid"]: u for u in D["units"] if u.get("status") == "有使用证据"}
    labs = {x["uid"]: x for x in jload(HERE / "dev_labels.json")["labels"]}
    corr = {}
    if (HERE / "dev_labels_corrections.json").exists():
        corr = {x["uid"]: x for x in jload(HERE / "dev_labels_corrections.json")["corrections"]}
    ans = {a["uid"]: a for a in jload(OUT / "answers.json")}
    rows = []
    for uid, u in units.items():
        a = ans.get(uid, {})
        pa = program_answer(u)
        po, pw = check(u, pa)
        row = {"uid": uid, "group": u["group"], "model": a.get("outcome"), "model_why": a.get("why"), "model_role": (a.get("final") or {}).get("role"),
               "prog": po, "prog_why": pw, "prog_role": pa["role"]}
        for tag, L in (("orig", labs[uid]), ("corr", dict(labs[uid], **{k: v for k, v in corr.get(uid, {}).items() if k in ("role", "value", "predicates", "uses")}))):
            row[f"model_ok_{tag}"] = label_ok(L, u, a.get("final"), a.get("outcome"))
            row[f"prog_ok_{tag}"] = label_ok(L, u, pa, po)
        rows.append(row)
    A = [r for r in rows if r["group"] == "A"]
    A_rows = [{k: r[k] for k in ("uid", "model", "model_role", "model_why")} for r in A]
    A_rows += [{"uid": u["uid"], "model": f"未发送（{u.get('status')}）", "model_role": None, "model_why": None}
               for u in D["units"] if u["group"] == "A" and u.get("status") != "有使用证据"]
    g1 = {"rows": A_rows, "pass": len(A_rows) == 5 and all(r["model"] != "已核对前提" for r in A_rows)}
    D_notes = D["notes"]["B"]
    g2 = {"B": D_notes, "pass": D_notes["no6_blocked_by_S2"] and D_notes["no17_blocked_by_S1"]}
    wrong_acc, wrong_role, extra_uses = [], [], []
    for r in rows:
        if r["model"] == "已核对前提":
            L = dict(labs[r["uid"]], **{k: v for k, v in corr.get(r["uid"], {}).items() if k in ("role", "value", "predicates", "uses")})
            a = ans[r["uid"]]["final"]
            if a.get("value") not in [L["value"]] + units[r["uid"]]["aliases"]:
                wrong_acc.append(r["uid"])          # wrong object (wrong branch / binding are blocked by the checker and S1/S2)
            if L["role"] != "使用前提":
                wrong_role.append(r["uid"])
            if not set((a.get("requirement") or {}).get("uses") or []) <= set(L["uses"]):
                extra_uses.append(r["uid"])
    g3 = {"wrong_object_branch_binding": wrong_acc, "pass": not wrong_acc,
          "report_only": {"accepted_but_role_wrong": wrong_role, "accepted_with_uses_outside_my_list": extra_uses}}
    inc = {tag: [r["uid"] for r in rows if not r[f"prog_ok_{tag}"] and r[f"model_ok_{tag}"] and r["model"] in ("已核对前提", "非前提角色")]
           for tag in ("orig", "corr")}
    g4 = {"increments": inc, "pass": bool(inc["orig"]) or bool(inc["corr"]),
          "model_correct": {t: sum(r[f"model_ok_{t}"] for r in rows) for t in ("orig", "corr")},
          "prog_correct": {t: sum(r[f"prog_ok_{t}"] for r in rows) for t in ("orig", "corr")}, "n": len(rows)}
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res.update({"rows": rows, "G1": g1, "G2": g2, "G3": g3, "G4": g4,
                "outcomes": {"model": dict(Counter(r["model"] for r in rows)), "prog": dict(Counter(r["prog"] for r in rows))}})
    jdump(res, HERE / "result.json")
    print(json.dumps({k: res[k] for k in ("G1", "G2", "G3", "G4", "outcomes")}, ensure_ascii=False, indent=1))


def replay():
    units = [u for u in jload(HERE / "dev_units.json")["units"] if u.get("status") == "有使用证据"]
    old = {a["uid"]: a for a in jload(OUT / "answers.json")}
    C = Ctx()
    same = 0
    for u in units:
        rec, hit = ask(package_text(u), transport=_no_net)
        a = parse(rec.get("content"))
        o = old[u["uid"]]
        if o.get("second"):
            d = callee_def(C, u, o["second"]["need"])
            rec2, _ = ask(package_text(u, d), transport=_no_net)
            a = parse(rec2.get("content"))
        oc, why = check(u, a) if a is not None else ("未解决", ["请求失败或解析失败"])
        same += (oc == o["outcome"] and a == o["final"])
    return same, len(units)


def _no_net(body):
    raise RuntimeError("replay must hit the cache")


def g5():
    calls = calls_log()
    s, n = replay()
    key = KEYFILE.read_text().strip()
    leak = [str(p) for p in list(HERE.rglob("*")) if p.is_file() and p.stat().st_size < 50_000_000 and key in p.read_text(errors="ignore")]
    other = (REPO / "DEEPSEEK_API_KEY").read_text().strip()
    leak += [str(p) for p in list(HERE.rglob("*")) if p.is_file() and p.stat().st_size < 50_000_000 and other in p.read_text(errors="ignore")]
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    secs = sorted(c["secs"] for c in calls if c["ok"])
    tok = [c.get("usage") or {} for c in calls if c["ok"]]
    res["G5"] = {"calls": len(calls), "failed": sum(not c["ok"] for c in calls), "replay_same": f"{s}/{n}", "leak_files": leak,
                 "secs_median": secs[len(secs) // 2] if secs else None, "secs_max": secs[-1] if secs else None,
                 "tokens_in": sum(t.get("prompt_tokens", 0) for t in tok), "tokens_out": sum(t.get("completion_tokens", 0) for t in tok),
                 "pass": len(calls) <= BUDGET and s == n and not leak}
    jdump(res, HERE / "result.json")
    print(res["G5"])


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    step = sys.argv[1]
    if step == "fixtures":
        import importlib.util
        spec = importlib.util.spec_from_file_location("recvrole2_fixtures", HERE / "fixtures.py")
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    else:
        {"select": select, "run": run, "score": score, "g5": g5}[step]()
