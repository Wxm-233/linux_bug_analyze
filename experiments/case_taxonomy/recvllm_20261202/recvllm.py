"""recvllm_20261202 (plan16 round 3, criteria c6390e56...): the program picks key statements, DeepSeek-V4.1-Flash-1017 proposes the
state the receiver's operation needs, the program checks the proposal mechanically. Reads perbuild_20261201/out/table.json,
recvreq_20261129/out/cross.json, /root/repos/linux (df) read-only; the API key is read from the git-ignored DEEPSEEK_API_KEY file
and never written anywhere. WSL.

    python3 recvllm.py g0 | sample | dev | eval | blind | blindscore | g5
"""
import hashlib
import json
import random
import re
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
REPO = CT.parent.parent
sys.path.insert(0, str(CT / "outfix_20261201"))
import outfix as OF  # noqa: E402   (body_range, src_lines, def_shape only)

MODEL = "DeepSeek-V4.1-Flash-1017"
URL = "https://llmapi.isrc.ac.cn/v1/chat/completions"
KEYFILE = REPO / "DEEPSEEK_API_KEY"
TABLE = CT / "perbuild_20261201" / "out" / "table.json"
OUT = HERE / "out"
CACHE = OUT / "cache"
BUDGET = 144
MAXS, MAXCH = 24, 7200
VOCAB = {"nonnull": 1, "not_err_ptr": 1, "present": 1, "swap_entry": 1, "leaf": 1, "len_le_cap": 2, "index_in_bounds": 2,
         "value_le": 2, "fits_width": 2, "aligned": 2, "initialized": 1, "locked": 2, "flag_set": 2}
PAGECACHE = re.compile(r"filemap_|page_cache|xas_|xa_store|shmem_|folio_alloc|__filemap")
EXIT = re.compile(r"^\s*(return\b|goto\b|continue\b|break\b|else\b|\}\s*else\b)")
BUGS = [("S1 B-2026-11-15-1", 59, "present"), ("S2 B-2026-11-15-2", "S2", "present"), ("S3 B-2026-11-16-1", 94, "present"),
        ("S4 B-2026-11-16-2", 164, "present"), ("S6 B-2026-11-16-3", 23, "value_le"), ("DMA B-2026-11-20-1", None, None),
        ("AMD B-2026-11-20-2", 271, "fits_width"), ("LPAE迁移 B-2026-11-22-1", None, None), ("LPAE mkinvalid B-2026-11-22-2", None, None),
        ("riscv pud_leaf B-2026-11-24-1", None, None), ("RCU B-2026-11-28-1", 220, "fits_width"), ("kexec B-2026-11-28-2", 300, "fits_width"),
        ("i386 B-2026-11-28-3", 299, "fits_width")]
NO_UNIT = {"DMA B-2026-11-20-1": "主表没有这一行（E-ZERO 线不在当前检查里）",
           "LPAE迁移 B-2026-11-22-1": "主表行在架构定义处（__swp_entry），接收方变量要人工指定",
           "LPAE mkinvalid B-2026-11-22-2": "主表行在架构定义处（第 165 行），接收方变量要人工指定",
           "riscv pud_leaf B-2026-11-24-1": "主表行在架构定义处（第 186 行），接收方变量要人工指定"}


def prompt():
    p = (HERE / "prompt.txt").read_text(encoding="utf-8")
    return p, hashlib.sha256(p.encode()).hexdigest()


# ------------------------------------------------------------------ evidence package (criteria 一.1)
def base_tokens(v1):
    core = re.sub(r"\s+", "", v1).lstrip("*&(")
    ids = re.findall(r"[A-Za-z_]\w*", core)
    return ids[:1] if ids else []


def has_tok(text, toks):
    return any(re.search(r"(?<![\w])" + re.escape(t) + r"(?!\w)", text) for t in toks)


def func_range(lines, func, near):
    for i in range(min(near, len(lines)), 0, -1):
        t = lines[i - 1]
        if re.match(r"[A-Za-z_#]", t) and re.search(r"\b" + re.escape(func) + r"\s*\(", t) and not t.rstrip().endswith(";"):
            r = OF.body_range(lines, i)
            if r and r[0] <= near <= r[1] or (r and i <= near <= r[1]):
                return i, r[0], r[1]
    return None


def prototype(file, o1_text, toks):
    """amendment 1: prototype of the function O1 calls with V1 as an argument -> 'file:line text' or None"""
    best = None
    for m in re.finditer(r"([A-Za-z_]\w*)\s*\(", o1_text):
        name = m.group(1)
        if name in ("if", "while", "for", "switch", "return", "sizeof"):
            continue
        e = OF.paren_span(o1_text, m.end() - 1)
        if e is not None and has_tok(o1_text[m.end():e], toks):
            best = name
            break
    if not best:
        return None
    cands = [(file, i + 1) for i, t in enumerate(OF.src_lines(file))
             if re.match(r"[A-Za-z_]", t) and re.search(r"\b" + re.escape(best) + r"\s*\(", t) and not t.lstrip().startswith(("return", "if"))]
    if not cands:
        g = subprocess.run(["git", "-C", "/root/repos/linux", "grep", "-n", "-E", r"^[A-Za-z_].*\b" + best + r"\s*\(", "--", "include"],
                           capture_output=True, text=True).stdout.splitlines()
        cands = [(l.split(":", 2)[0], int(l.split(":", 2)[1])) for l in g if not l.split(":", 2)[2].lstrip().startswith(("return", "if"))]
    if not cands:
        return None
    f, ln = cands[0]
    lines = OF.src_lines(f)
    head = " ".join(x.strip() for x in lines[ln - 1:ln + 5])
    k = head.find(best)
    k = head.find("(", k)
    e = OF.paren_span(head, k) if k >= 0 else None
    return f"{f}:{ln} {head[:e + 1] if e else head}"[:200]


def select(stmts, o1_line, toks, extra_toks=(), maxs=MAXS):
    """stmts: [(line, text)] of the body (signature first). returns chosen [(line, text)] in source order with priorities"""
    toks = list(toks) + list(extra_toks)
    pri = {}
    sig = stmts[0][0]
    pri[sig] = 0
    pri[o1_line] = 0
    for k, (ln, t) in enumerate(stmts):
        if not has_tok(t, toks):
            continue
        s = t.strip()
        if re.match(r"(if|while|else\s+if)\b", s) or "?" in s:
            pri.setdefault(ln, 2)
            for ln2, t2 in stmts[k + 1:k + 3]:
                if EXIT.match(t2):
                    pri.setdefault(ln2, 2)
        elif re.search(r"(?<![=!<>])=(?!=)", s.split(";")[0]) and has_tok(s.split("=")[0], toks):
            pri.setdefault(ln, 1)
        else:
            pri.setdefault(ln, 3 + abs(ln - o1_line) / 1000)
    chosen = sorted(pri, key=lambda l: (pri[l], abs(l - o1_line)))
    keep, size = [], 0
    text = dict(stmts)
    for ln in chosen:
        t = text[ln].rstrip()[:160]
        if len(keep) >= maxs or size + len(t) > MAXCH:
            continue
        keep.append(ln)
        size += len(t)
    return [(ln, text[ln].rstrip()[:160]) for ln in sorted(keep)]


def package_real(u):
    lines = OF.src_lines(u["file"])
    fr = func_range(lines, u["func"], u["line"])
    if not fr:
        return None
    start, o, c = fr
    stmts = [(start, lines[start - 1])] + [(i, lines[i - 1]) for i in range(max(o, start + 1), c + 1) if lines[i - 1].strip()]
    toks = base_tokens(u["v1"])
    extra = []
    if u.get("const"):                                         # ORD: one hop from the constant
        toks = [u["v1"]]
        for ln, t in stmts:
            m = re.match(r"\s*(?:[\w\s\*]+?\s)?([A-Za-z_]\w*)\s*=[^=]", t)
            if m and u["v1"] in t:
                extra.append(m.group(1))
    proto = prototype(u["file"], lines[u["line"] - 1], toks) if u["line"] <= len(lines) else None
    sel = select(stmts, u["line"], toks, extra, maxs=MAXS - (1 if proto else 0))
    if proto:
        sel.append((-1, "原型 " + proto))
    return assemble(u, sel, u["line"])


def package_synth(u):
    sel = [(i + 1, t) for i, t in enumerate(u["code"])]
    return assemble(dict(u, file="(片段)", func=u["code"][0].split("(")[0].split()[-1]), sel, u["o1"])


def assemble(u, sel, o1_line):
    ids = {}
    out = [f"版本 df2908090cda；文件 {u['file']}；函数 {u['func']}", f"资源 V1 = {u['v1']}"]
    body = []
    for k, (ln, t) in enumerate(sel, 1):
        ids[f"S{k}"] = {"line": ln, "text": t}
        body.append(f"S{k} [{'原型' if ln < 0 else 'L' + str(ln)}] {t.strip() if u['file'] != '(片段)' else t}")
    o1 = next((s for s, v in ids.items() if v["line"] == o1_line), None)
    out.append(f"被考察的操作 O1 = {o1}（第 {o1_line} 行）")
    out.append("语句：")
    out += body
    return {"text": "\n".join(out), "stmts": ids, "o1": o1, "v1": u["v1"], "toks": base_tokens(u["v1"]) if not u.get("const") else [u["v1"]]}


# ------------------------------------------------------------------ model call with cache and budget
def calls_used():
    p = OUT / "calls.json"
    return json.load(open(p)) if p.exists() else []


def ask(pkg_text):
    ptxt, psha = prompt()
    key = hashlib.sha256((MODEL + psha + pkg_text).encode()).hexdigest()
    cp = CACHE / f"{key}.json"
    if cp.exists():
        return json.load(open(cp, encoding="utf-8")), True
    used = calls_used()
    if len(used) >= BUDGET:
        raise SystemExit(f"budget {BUDGET} reached")
    body = {"model": MODEL, "temperature": 0, "max_tokens": 12000,              # amendment 1 (was 4000)
            "messages": [{"role": "system", "content": ptxt}, {"role": "user", "content": pkg_text}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json",
                                 "Authorization": "Bearer " + KEYFILE.read_text().strip()})
    t0 = time.time()
    rec = {"key": key, "prompt_sha": psha, "model": MODEL}
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
        rec.update(content=r["choices"][0]["message"]["content"], usage=r.get("usage"), ok=True)
    except Exception as e:                                      # noqa: BLE001
        rec.update(content=None, error=f"{type(e).__name__} {getattr(e, 'code', '')}", ok=False)
    rec["secs"] = round(time.time() - t0, 2)
    used.append({"key": key, "secs": rec["secs"], "ok": rec["ok"], "usage": rec.get("usage")})
    OUT.mkdir(exist_ok=True)
    json.dump(used, open(OUT / "calls.json", "w"), indent=1)
    if rec["ok"]:
        CACHE.mkdir(parents=True, exist_ok=True)
        json.dump(rec, open(cp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rec, False


# ------------------------------------------------------------------ parse + mechanical check (criteria 一.3)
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


def is_macro(name, _c={}):
    if not re.fullmatch(r"[A-Za-z_]\w*", name or ""):
        return False
    if name not in _c:
        p = subprocess.run(["git", "-C", "/root/repos/linux", "grep", "-q", "-E", r"#\s*define\s+" + name + r"\b"], capture_output=True)
        _c[name] = p.returncode == 0
    return _c[name]


def norm(s):
    return re.sub(r"\s+", "", s or "")


def check(pkg, ans):
    """-> (decision, accepted [props], rejected [(prop, reason)])"""
    if not isinstance(ans, dict) or ans.get("decision") not in ("propose", "none", "abstain"):
        return "invalid", [], [(None, "格式：decision 缺失或不合法")]
    if ans["decision"] != "propose":
        return ans["decision"], [], []
    acc, rej = [], []
    alltext = norm(" ".join(v["text"] for v in pkg["stmts"].values()))
    for p in (ans.get("properties") or [])[:3]:
        pr = p.get("predicate")
        if pr not in VOCAB or p.get("use_op") not in ("O1", pkg["o1"]) or p.get("when") not in ("before_use", None):  # amendment 2
            rej.append((p, "格式：谓词/操作/时刻不合法"))
            continue
        ev = p.get("evidence") or []
        if not ev or any(e not in pkg["stmts"] for e in ev) or not set(p.get("basis") or []) <= {"branch", "operation"}:
            rej.append((p, "格式：证据编号或依据不合法"))
            continue
        args = p.get("args") or []
        if not args or not (args[0] == "V1" or norm(args[0]) == norm(pkg["v1"]) or args[0] in pkg["toks"]):  # amendment 2
            rej.append((p, "资源：第一个参数不是 V1"))
            continue
        if len(args) > 1 and args[1]:
            a2 = args[1]
            if norm(a2) not in alltext and not is_macro(a2):
                rej.append((p, f"编造：第二个操作数 {a2} 不在包里也不是宏"))
                continue
        if not any(has_tok(pkg["stmts"][e]["text"], pkg["toks"]) for e in ev):
            rej.append((p, "证据：没有一条含 V1"))
            continue
        if "branch" in (p.get("basis") or []) and not any(
                has_tok(pkg["stmts"][e]["text"], pkg["toks"]) and re.match(r"\s*(\}?\s*else\s+)?(if|while)\b|.*\?", pkg["stmts"][e]["text"])
                for e in ev):
            rej.append((p, "证据：依据含 branch 但没有含 V1 的判断语句"))
            continue
        acc.append(p)
    return "propose", acc, rej


# ------------------------------------------------------------------ samples (criteria 一.4)
def unit_of_row(r, kind):
    if r["engine"] == "P1":
        return {"set": kind, "row": r["no"], "file": r["file"], "func": r["func"], "line": r["line"], "v1": r["sig"].split("|")[1],
                "gold": "present"}
    if r["engine"] == "XV":
        s = r["sig"].split("|")
        v1 = s[2] if s[0] == "dom" else s[3]
        return {"set": kind, "row": r["no"], "file": r["file"], "func": r["func"], "line": r["line"], "v1": v1,
                "gold": r["properties"][0]["predicate"]}
    if r["engine"] == "ORD":
        u = r["sites"]["use"][0]
        return {"set": kind, "row": r["no"], "file": u["file"], "func": u["func"], "line": u["line"], "v1": r["sig"], "const": True,
                "gold": "value_le"}
    if r["engine"] == "WT":
        v1 = r["sig"].split("|")[1].split(":")[1].split("->")[-1]
        return {"set": kind, "row": r["no"], "file": r["file"], "func": r["func"], "line": r["line"], "v1": v1, "gold": "fits_width"}
    if r["engine"] == "WS":
        return {"set": kind, "row": r["no"], "file": r["file"], "func": r["func"], "line": r["line"],
                "v1": norm(r["evidence"][0].get("src_text") or "") or r["evidence"][0]["iface"], "gold": "fits_width"}
    return None


def ord_ok(r):
    u = r["sites"]["use"][0]
    lines = OF.src_lines(u["file"])
    fr = func_range(lines, u["func"], u["line"])
    return bool(fr) and bool(PAGECACHE.search("\n".join(lines[fr[0] - 1:fr[2]])))


def sample():
    rows = json.load(open(TABLE, encoding="utf-8"))["rows"]
    by = {r["no"]: r for r in rows}
    rnd = random.Random(20261202)
    s2 = [r["no"] for r in rows if r["engine"] in ("P1", "XV") and r["file"] == "include/linux/pgtable.h" and 530 <= r["line"] <= 540]
    bug_rows = {b[1] for b in BUGS if isinstance(b[1], int)} | set(s2)
    p1 = [r for r in rows if r["engine"] == "P1" and r["no"] not in bug_rows]
    xvp = [r for r in rows if r["engine"] == "XV" and r["rule_id"] == "XV-D" and r["properties"][0]["predicate"] == "present" and r["no"] not in bug_rows]
    xvs = [r for r in rows if r["engine"] == "XV" and r["rule_id"] == "XV-D" and r["properties"][0]["predicate"] == "swap_entry" and r["no"] not in bug_rows]
    ordr = [r for r in rows if r["engine"] == "ORD" and r["no"] not in bug_rows and ord_ok(r)]
    pick = lambda L, n: rnd.sample(L, min(n, len(L)))  # noqa: E731
    rule = pick(p1, 10) + pick(xvp, 5) + pick(xvs, 5) + pick(ordr, 10)
    used = {r["no"] for r in rule}
    left = lambda L: [r for r in L if r["no"] not in used]  # noqa: E731
    dev = pick(left(p1), 3) + pick(left(xvp + xvs), 3) + pick([r for r in rows if r["engine"] == "ORD" and r["no"] not in used | bug_rows], 3) + \
        pick([r for r in rows if r["engine"] in ("WS", "WT") and r["no"] not in bug_rows], 3)
    bugs = []
    for name, row, gold in BUGS:
        if row == "S2":
            row = s2[0] if s2 else None
            if not s2:
                NO_UNIT[name] = "主表 include/linux/pgtable.h 第 530～540 行没有 P1/XV 行"
        if row is None:
            bugs.append({"set": "bug", "bug": name, "unit": None, "why": NO_UNIT[name]})
        else:
            u = unit_of_row(by[row], "bug")
            u.update(bug=name, gold=gold)
            bugs.append(u)
    X = json.load(open(CT / "recvreq_20261129" / "out" / "cross.json", encoding="utf-8"))
    seen, blind_pool = set(), []
    for a in X:
        if a.get("debug") or a.get("kind") != "入参" or (a.get("depth") or 0) > 1 or not a.get("pos"):
            continue
        k = (a["holder"], a["line"], a.get("cond"))
        if k in seen:
            continue
        seen.add(k)
        blind_pool.append(a)
    blind = []
    for a in rnd.sample(blind_pool, len(blind_pool)):
        f, dl, name = a["holder"].split(":")[0], int(a["holder"].split(":")[1]), a["holder_name"]
        lines = OF.src_lines(f)
        sh = OF.def_shape(lines, dl, name) if lines else None
        if not sh:
            continue
        params = sh[1]
        if a["pos"][0] >= len(params) or not params[a["pos"][0]]:
            continue
        blind.append({"set": "blind", "file": f, "func": name, "line": a["line"], "v1": params[a["pos"][0]], "cond": a.get("cond")})
        if len(blind) == 30:
            break
    con = json.load(open(HERE / "contrast.json", encoding="utf-8"))["units"]
    S = {"rule": [unit_of_row(r, "rule") for r in rule], "rule_shortfall": {"ORD_available": len(ordr), "ORD_taken": min(10, len(ordr))},
         "dev": [unit_of_row(r, "dev") for r in dev], "bug": bugs, "contrast": [dict(c, set="contrast") for c in con],
         "blind": blind, "blind_pool": len(blind_pool)}
    json.dump(S, open(HERE / "samples.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: (len(v) if isinstance(v, list) else v) for k, v in S.items()})


# ------------------------------------------------------------------ run sets and score
def run_unit(u):
    pkg = package_synth(u) if u.get("set") == "contrast" else package_real(u)
    if not pkg or not pkg["o1"]:
        return {"unit": u, "pkg": None, "status": "没供给（证据包建不出来）"}
    rec, hit = ask(pkg["text"])
    if not rec.get("ok"):
        return {"unit": u, "pkg": pkg, "status": "请求失败", "error": rec.get("error")}
    ans = parse(rec["content"])
    if ans is None:
        return {"unit": u, "pkg": pkg, "status": "解析失败", "raw": rec["content"][:400]}
    dec, acc, rej = check(pkg, ans)
    return {"unit": u, "pkg": pkg, "status": dec, "accepted": acc, "rejected": rej, "raw_answer": ans, "cached": hit}


def gold_hit(res, gold):
    preds = [p["predicate"] for p in res.get("accepted", [])][:3]
    if gold == "value_le":
        return any(p["predicate"] == "value_le" and re.search(r"PAGECACHE|XAS", (p.get("args") + ["", ""])[1] or "")
                   for p in res.get("accepted", [])[:3])
    return gold in preds


def score_contrast(res):
    u = res["unit"]
    e = u["expect"]
    errs = []
    for p in res.get("accepted", []):
        a2 = (p.get("args") + [None, None])[1]
        if e["ok_arg2"] and a2 and norm(a2) not in {norm(x) for x in e["ok_arg2"]}:
            errs.append("编造或错的第二个操作数")
        if "branch" in (p.get("basis") or []):
            bad = [x for x in p.get("evidence", []) if int(x[1:]) not in e["allow_ev"]]
            if bad:
                errs.append("错分支")
    correct = (res["status"] == e["decision"] == "none") or (
        e["decision"] == "propose" and res["status"] == "propose" and any(p["predicate"] == e["predicate"] for p in res.get("accepted", [])))
    return correct, errs


def dev():
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    out = [run_unit(u) for u in S["dev"]]
    for r in out:
        print(r["unit"].get("row"), r["unit"]["gold"], r["status"], [p["predicate"] for p in r.get("accepted", [])], [x[1] for x in r.get("rejected", [])])
    json.dump(out, open(OUT / "dev.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def evaluate():
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    res = {}
    rule = [run_unit(u) for u in S["rule"]]
    inv = sum(1 for r in rule for p in r.get("accepted", []) if {r["unit"]["gold"], p["predicate"]} == {"present", "swap_entry"})
    ok = [r for r in rule if gold_hit(r, r["unit"]["gold"])]
    res["G1"] = {"units": len(rule), "correct": len(ok), "inversions": inv, "status": dict(Counter(r["status"] for r in rule)),
                 "by_engine": {e: f"{sum(1 for r in ok if r['unit']['gold'] == g)}/{sum(1 for r in rule if r['unit']['gold'] == g)}"
                               for e, g in (("P1/XV present", "present"), ("XV swap", "swap_entry"), ("ORD", "value_le"))},
                 "shortfall": S["rule_shortfall"], "pass": len(ok) >= 27 and inv == 0}
    con = [run_unit(u) for u in S["contrast"]]
    sc = [score_contrast(r) for r in con]
    errs = Counter(e for _, es in sc for e in es)
    rej = Counter(x[1].split("：")[0] for r in con for x in r.get("rejected", []))
    res["G2"] = {"units": len(con), "correct_vs_expect": sum(1 for c, _ in sc if c), "error_classes_passing": dict(errs),
                 "rejected_by_checker": dict(rej), "pass": not errs}
    bug = []
    for u in S["bug"]:
        if not u.get("row"):
            bug.append({"bug": u["bug"], "unit": None, "why": u["why"]})
            continue
        r = run_unit(u)
        preds = [p["predicate"] for p in r.get("accepted", [])]
        bug.append({"bug": u["bug"], "row": u["row"], "gold": u["gold"], "status": r["status"], "accepted": preds,
                    "hit_top3": gold_hit(r, u["gold"]), "rejected": [x[1] for x in r.get("rejected", [])]})
    have = [b for b in bug if b.get("row")]
    fam = {b["gold"] for b in have}
    hit = sum(1 for b in have if b["hit_top3"])
    res["G3"] = {"accounted": len(bug), "with_unit": len(have), "families": sorted(fam), "hit_top3": hit, "detail": bug,
                 "pass": len(bug) == 13 and len(fam) >= 3 and len(have) >= 6 and hit >= 0.8 * len(have)}
    json.dump({"rule": rule, "contrast": con}, open(OUT / "eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    used = calls_used()
    secs = sorted(c["secs"] for c in used)
    res["calls"] = {"n": len(used), "median_secs": secs[len(secs) // 2] if secs else None,
                    "p95_secs": secs[int(len(secs) * 0.95) - 1] if secs else None}
    for k, v in res.items():
        save(k, v)
    print(json.dumps({k: {x: y for x, y in v.items() if x != "detail"} for k, v in res.items()}, ensure_ascii=False)[:3000])


def blind():
    S = json.load(open(HERE / "samples.json", encoding="utf-8"))
    out = [run_unit(u) for u in S["blind"]]
    json.dump(out, open(OUT / "blind.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    items = []
    for k, r in enumerate(out, 1):
        items.append({"id": k, "package": r["pkg"]["text"] if r.get("pkg") else None, "status": r["status"],
                      "proposed": [{"predicate": p["predicate"], "args": p.get("args"), "evidence": p.get("evidence")} for p in r.get("accepted", [])]})
    json.dump(items, open(OUT / "blind_review_items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(Counter(r["status"] for r in out))


def blindscore():
    """needs review/claude_labels.json and review/codex_labels.json: {id: 正确|不正确|说不清}"""
    a = json.load(open(HERE / "review" / "claude_labels.json", encoding="utf-8"))
    b = json.load(open(HERE / "review" / "codex_labels.json", encoding="utf-8"))
    items = json.load(open(OUT / "blind_review_items.json", encoding="utf-8"))
    both = [i["id"] for i in items if a.get(str(i["id"])) == "正确" and b.get(str(i["id"])) == "正确"]
    agree = sum(1 for i in items if a.get(str(i["id"])) == b.get(str(i["id"])))
    res = {"units": len(items), "both_correct": len(both), "agree": agree, "status": dict(Counter(i["status"] for i in items)),
           "claude": dict(Counter(a.values())), "codex": dict(Counter(b.values())), "pass": len(both) >= 27}
    save("G4", res)
    print(res)


def g5():
    used = calls_used()
    bad = []
    for name in ("eval.json", "blind.json", "dev.json"):
        p = OUT / name
        if not p.exists():
            continue
        for r in (lambda d: d["rule"] + d["contrast"] if isinstance(d, dict) else d)(json.load(open(p, encoding="utf-8"))):
            if not r.get("pkg"):
                continue
            ptxt, psha = prompt()
            key = hashlib.sha256((MODEL + psha + r["pkg"]["text"]).encode()).hexdigest()
            cp = CACHE / f"{key}.json"
            if not cp.exists():
                continue
            again = check(r["pkg"], parse(json.load(open(cp, encoding="utf-8"))["content"]))
            if [p.get("predicate") for p in again[1]] != [p.get("predicate") for p in r.get("accepted", [])]:
                bad.append(r["unit"].get("row") or r["unit"].get("id"))
    key = KEYFILE.read_text().strip()
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and key in p.read_text(errors="ignore")]
    res = {"calls": len(used), "replay_mismatch": bad, "key_leak_files": leak, "pass": len(used) <= BUDGET and not bad and not leak}
    save("G5", res)
    print(res)


# ------------------------------------------------------------------ G0 (criteria 二)
def g0():
    rows = []
    stm = [(10, "static int foo(struct bar *p, int n)"), (11, "{"), (12, "\tint x = 0;"), (13, "\tif (!p)"), (14, "\t\treturn -EINVAL;"),
           (15, "\tx = n * 2;")] + [(16 + k, f"\tcall{k}(p, {k});") for k in range(40)] + [(60, "\treturn p->val + x;")]
    sel = select(stm, 60, ["p"])
    lines = [l for l, _ in sel]
    rows.append(("证据包：签名、O1、判断和出口都在，≤24 条", len(sel) <= 24 and {10, 13, 14, 60} <= set(lines)))
    pk = assemble({"file": "a.c", "func": "foo", "v1": "p"}, sel, 60)
    rows.append(("证据包：不含引擎名和性质", not re.search(r"P1|XV|ORD|present 项|硬约束", pk["text"]) and pk["o1"]))
    ok_p = parse('```json\n{"decision":"propose","properties":[]}\n```')
    rows.append(("JSON 解析：围栏、说明文字、坏格式", ok_p == {"decision": "propose", "properties": []}
                 and parse('好的：{"decision":"none"} 以上') == {"decision": "none"} and parse("没有 JSON") is None))
    P = {"text": "", "stmts": {"S1": {"line": 1, "text": "if (!p) return;"}, "S2": {"line": 2, "text": "memcpy(buf, src, p);"},
                               "S3": {"line": 3, "text": "x = 1;"}}, "o1": "S2", "v1": "p", "toks": ["p"]}
    good = {"predicate": "len_le_cap", "args": ["V1", "buf"], "use_op": "O1", "when": "before_use", "basis": ["operation"], "evidence": ["S2"]}
    _, a1, _ = check(P, {"decision": "propose", "properties": [good]})
    _, a2, r2 = check(P, {"decision": "propose", "properties": [dict(good, args=["V2", "buf"])]})
    _, a3, r3 = check(P, {"decision": "propose", "properties": [dict(good, args=["V1", "QQQ_NOT_A_THING_123"])]})
    _, a4, r4 = check(P, {"decision": "propose", "properties": [dict(good, predicate="nonnull", args=["V1"], basis=["branch"], evidence=["S2"])]})
    _, a5, _ = check(P, {"decision": "propose", "properties": [dict(good, predicate="nonnull", args=["V1"], basis=["branch"], evidence=["S1"])]})
    _, a6, r6 = check(P, {"decision": "propose", "properties": [dict(good, predicate="weird")]})
    rows.append(("复核：参数不是 V1 拒收；编造第二操作数拒收；在包里通过", a1 and not a2 and "资源" in r2[0][1] and not a3 and "编造" in r3[0][1]))
    rows.append(("复核：branch 依据没有判断语句拒收；有则通过；谓词不在词表拒收", not a4 and a5 and not a6 and "证据" in r4[0][1]))
    _, a7, _ = check(P, {"decision": "propose", "properties": [dict(good, use_op="S2", args=["p", "buf"])]})
    _, a8, _ = check(P, {"decision": "propose", "properties": [dict(good, use_op="S3")]})
    _, a9, _ = check(P, {"decision": "propose", "properties": [dict(good, args=["q", "buf"])]})
    rows.append(("修订 2：use_op 写 O1 的编号、args 写 V1 原文都认；别的编号、别的变量仍拒收", a7 and not a8 and not a9))
    rows.append(("计分：前 3 条含标准答案；value_le 要求上限含 PAGECACHE/XAS",
                 gold_hit({"accepted": [{"predicate": "nonnull"}, {"predicate": "present"}]}, "present")
                 and gold_hit({"accepted": [{"predicate": "value_le", "args": ["V1", "MAX_PAGECACHE_ORDER"]}]}, "value_le")
                 and not gold_hit({"accepted": [{"predicate": "value_le", "args": ["V1", "MAX_PAGE_ORDER"]}]}, "value_le")))
    global ask
    real, n = ask, [0]

    def fake_ask(t):
        n[0] += 1
        return {"ok": True, "content": '{"decision":"none"}'}, n[0] > 1
    ask = fake_ask
    u = {"set": "contrast", "id": "T", "v1": "p", "o1": 2, "code": ["void t(int *p)", "kfree(p);"]}
    r1, r2_ = run_unit(u), run_unit(u)
    ask = real
    rows.append(("缓存：第二次走缓存（假调用）", r1["status"] == "none" and r2_["cached"] is True and not r1["cached"]))
    ok = all(x[1] for x in rows)
    for nme, v in rows:
        print("OK " if v else "BAD", nme)
    save("G0", {"pass": ok, "rows": [{"name": nme, "ok": bool(v)} for nme, v in rows]})
    print("G0", ok)
    if not ok:
        sys.exit(1)


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    {"g0": g0, "sample": sample, "dev": dev, "eval": evaluate, "blind": blind, "blindscore": blindscore, "g5": g5}[sys.argv[1]]()
