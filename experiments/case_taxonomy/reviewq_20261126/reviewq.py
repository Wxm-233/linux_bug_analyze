"""reviewq_20261126：聚簇、列账痕迹、三档分流、两榜、盲审包、记账。Windows Python 运行（源码经 wsl git show 取）。

    python reviewq.py cluster   -> clusters.json, traces.json（自动痕迹，待人工核对）
    python reviewq.py rank      -> 读 ledger_check.json，出 ledger_pre.json、lists.json、review/packets.md、review/items.json
    python reviewq.py account   -> 读 review/*.json 和 minutes，出 ledger.csv、account.json
判据：criteria.md（04d160d3…）+ criteria_amendment1.md（0dfb814a…）。
"""
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
TABLE = CT / "task4_20261125/out/table.json"
RESULT4 = CT / "task4_20261125/result.json"
REV = "df2908090cda"
SEED = 20261126
SRC_CACHE = Path(os.environ.get("RQ_SRC_CACHE", r"C:\Users\dell\AppData\Local\Temp\claude\9fd635bfbbb91193\be48be1b-d8fe-4968-a6ab-a275865de237\scratchpad\src"))
FAMILY = {"P1": "present 域", "XV": "present 域", "ORD": "ORD", "EC": "EC", "WT": "WT", "TLB": "TLB", "CTX": "CTX", "WK": "WK", "XA": "XA"}
PMD_MACROS = {"PMD_ORDER", "HPAGE_PMD_ORDER", "HPAGE_PMD_NR", "HPAGE_PUD_ORDER", "HPAGE_PUD_NR"}
SWAP_MACROS = {"SWAPFILE_CLUSTER", "SWAP_NR_ORDERS"}
# G1 九项回归：按（引擎，文件，函数集合）
G1 = [
    ("smaps", "P1", "fs/proc/task_mmu.c", {"smaps_pmd_entry"}),
    ("DAX", "P1", "mm/memory.c", {"insert_page_into_pte_locked"}),
    ("DAX", "XV", "mm/memory.c", {"insert_page_into_pte_locked"}),
    ("回收", "XV", "mm/rmap.c", {"folio_referenced_one"}),
    ("MGLRU", "XV", "mm/vmscan.c", {"lru_gen_look_around"}),
    ("shmem", "ORD", "mm/shmem.c", {"shmem_alloc_and_add_folio", "shmem_hpage_pmd_enabled", "shmem_init", "shmem_parse_huge", "shmem_writeout"}),
    ("arm LPAE __swp_entry", "EC", "arch/arm/include/asm/pgtable.h", {"__swp_entry"}),
    ("arm LPAE pmd_mkinvalid", "EC", "arch/arm/include/asm/pgtable-3level.h", {"pmd_mkinvalid"}),
    ("riscv pud_leaf", "EC", "arch/riscv/include/asm/pgtable-64.h", {"pud_leaf"}),
]
PRESENT_GUARD = re.compile(r"present|none|swp|marker|leaf|is_swap|softleaf", re.I)
ORD_GUARD = re.compile(r"MAX_PAGECACHE_ORDER|min\(|mapping_large_folio_support")
ORD_PC = re.compile(r"folio|mapping|page_cache|xa_|filemap")
NAME_PAT = re.compile(r"(review|adjud|judg|packet|items|notes)", re.I)
SKIP_DIRS = {"reviewq_20261126", "plan10_20261126", "evid_20261126", "__pycache__"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rows():
    return json.loads(TABLE.read_text(encoding="utf-8"))["rows"]


_SRC = {}


def source(path):
    if path in _SRC:
        return _SRC[path]
    cp = SRC_CACHE / (path.replace("/", "__"))
    if cp.exists():
        txt = cp.read_text(encoding="utf-8", errors="replace")
    else:
        r = subprocess.run(["wsl", "-u", "root", "--", "git", "-C", "/root/repos/linux", "show", f"{REV}:{path}"],
                           capture_output=True)
        txt = r.stdout.decode("utf-8", errors="replace")
        SRC_CACHE.mkdir(parents=True, exist_ok=True)
        cp.write_text(txt, encoding="utf-8")
    _SRC[path] = txt
    return txt


def line_text(path, n):
    ls = source(path).split("\n")
    return ls[n - 1] if 0 < n <= len(ls) else ""


def strip_lvl(x):
    return re.sub(r"^(pte|pmd|pud|p4d|pgd)_", "", x)


def key_of(r):
    e, fam, sig = r["engine"], FAMILY[r["engine"]], r["sig"]
    if fam == "present 域":
        return (fam, r["file"], r["func"])
    if e == "ORD":
        ms = set(sig.split("|"))
        mf = "PMD 阶" if ms & PMD_MACROS else ("交换簇" if ms & SWAP_MACROS else "其他")
        return (fam, mf, r["file"])
    if e == "EC":
        k = sig.split("|")  # EC|PT|writer|dir|observer|组合|构建
        writer, d = k[2], k[3]
        if d.startswith("截断"):
            return (fam, r["arch"], d)
        obs = k[4] if len(k) > 4 else ""
        if d in ("true→false", "false→true"):  # 修订 2：观察类在 cmd_cluster 里用并查集合并
            return (fam, r["arch"], "观察*", writer, obs, d)
        return (fam, r["arch"], "影响", strip_lvl(writer), strip_lvl(obs), d)
    if e == "WT":
        k = sig.split("|")
        if len(k) > 2 and k[1].startswith("arg:"):
            return (fam, k[1], k[2])
        return (fam, r["file"], r["func"])
    if e == "TLB":
        return (fam, sig, r["file"])
    if e == "CTX":
        k = sig.split("|")
        return (fam, k[0], r["arch"], k[3] if len(k) > 3 else "")
    return (fam, r["func"], r["arch"])  # WK, XA


def g1_of(r):
    for name, e, f, fs in G1:
        if r["engine"] == e and r["file"] == f and r["func"] in fs:
            return name
    return None


def builds_of(r):
    m = re.search(r"构建 ([^|]+)", r["sig"])
    bs = set(m.group(1).split(",")) if m else set()
    bs |= {ev["build"] for ev in r["evidence"]}
    return sorted(bs)


def factors(r):
    """判据四的 a/b/c，逐行。返回 (a, b, c, why)。c: True=守卫已定且无相关判断；False=有相关守卫或不可信。"""
    e, fam, sig, ev = r["engine"], FAMILY[r["engine"]], r["sig"], r["evidence"]
    calls = [x for x in ev if x["kind"] == "调用" and not x["F"].startswith("arch/") and x.get("line")]
    a = bool(calls) if e != "EC" else (len(ev) > 0 and bool(calls))
    why = []
    # b
    if fam == "present 域":
        b = r["verdict"] == "候选" and len([x for x in sig.split("|") if x]) >= 2
    elif e == "EC":
        k = sig.split("|")
        b = len(k) > 3 and (k[3].startswith("截断") or "→" in k[3]) and "构建" in sig
    elif e == "WT":
        k = sig.split("|")
        b = len(k) > 1 and k[1].split(":")[0] in ("assign", "return", "arg") and (
            bool(r["arch"]) or any(x["bind"].startswith("arch/") for x in ev))
    elif e == "ORD":
        ms = [x for x in sig.split("|") if x]
        lines = [line_text(r["file"], r["line"])] + [line_text(x["F"].split(":")[0], x["line"]) for x in ev]
        b = any(re.search(r"\w+\s*\([^;]*\b" + re.escape(m) + r"\b", L) or (re.search(r"\b" + re.escape(m) + r"\b", L) and ORD_PC.search(L))
                for m in ms for L in lines)
    else:
        b = r["verdict"] == "候选" and bool(sig)
    # c
    if fam == "present 域":
        if not calls:
            c = None
        else:
            gs = [g for x in calls for g in x["guards"]]
            c = not any(PRESENT_GUARD.search(g) for g in gs)
    elif e == "ORD":
        if not calls:
            c = None
        else:
            gs = [g for x in calls for g in x["guards"]]
            c = not any(ORD_GUARD.search(g) for g in gs)
    else:
        c = None
    return a, b, c


def tier(a, b, c):
    if a and b and c is True:
        return 1
    if a and b:
        return 2
    return 3


def material_files():
    out = []
    for root, dirs, fs in os.walk(CT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and "sealed" not in d.lower()]
        parts = Path(root).relative_to(CT).parts
        if any(p in ("tables", "out") for p in parts):
            continue
        for fn in fs:
            if "sealed" in fn.lower() or not fn.endswith((".json", ".md", ".txt", ".csv")):
                continue
            if fn.startswith("cards") or fn in ("inventory.csv", "queues.csv"):
                continue
            if fn == "README.md" or NAME_PAT.search(fn):
                out.append(Path(root) / fn)
    return out


def path_variants(f):
    v = {f}
    m = re.match(r"arch/[^/]+/include/(.+)", f)
    if m:
        v.add(m.group(1))
    return v


def cmd_cluster():
    R = rows()
    # 修订 2：EC 观察类并查集（同架构：写接口相同，或观察接口+方向相同；都保留层级前缀）
    obs = {r["no"]: key_of(r) for r in R if r["engine"] == "EC" and key_of(r)[2] == "观察*"}
    par = {n: n for n in obs}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    ns = sorted(obs)
    for i in ns:
        for j in ns:
            if i < j:
                ki, kj = obs[i], obs[j]
                if ki[1] == kj[1] and (ki[3] == kj[3] or (ki[4] == kj[4] and ki[5] == kj[5])):
                    par[find(j)] = find(i)
    grp = defaultdict(list)
    for n in ns:
        grp[find(n)].append(n)
    okey = {}
    for g, ms in grp.items():
        ws = sorted({obs[m][3] for m in ms})
        os_ = sorted({f"{obs[m][4]} {obs[m][5]}" for m in ms})
        for m in ms:
            okey[m] = ("EC", obs[m][1], "观察", "+".join(ws), "+".join(os_))
    cl = {}
    for r in R:
        k = okey.get(r["no"]) or key_of(r)
        c = cl.setdefault(json.dumps(k, ensure_ascii=False), {"key": list(k), "family": k[0], "rows": [], "g1": set(), "builds": set(),
                                                                "prop_empty": 0, "facts": []})
        c["rows"].append(r["no"])
        g = g1_of(r)
        if g:
            c["g1"].add(g)
        c["builds"] |= set(builds_of(r))
        c["prop_empty"] += 0 if r["prop"] else 1
        a, b, cc = factors(r)
        c["facts"].append({"no": r["no"], "a": a, "b": b, "c": cc, "tier": tier(a, b, cc)})
    # traces
    files = material_files()
    texts = []
    for p in files:
        try:
            texts.append((str(p.relative_to(CT)).replace("\\", "/"), p.read_text(encoding="utf-8", errors="ignore")))
        except Exception:
            pass
    byno = {r["no"]: r for r in R}
    out = []
    for i, (ks, c) in enumerate(sorted(cl.items(), key=lambda kv: min(kv[1]["rows"]))):
        tr = {}
        for no in c["rows"]:
            r = byno[no]
            fre = re.compile(r"\b" + re.escape(r["func"]) + r"\b")
            pv = path_variants(r["file"])
            for name, t in texts:
                if any(v in t for v in pv) and fre.search(t):
                    tr.setdefault(name, set()).add(no)
        strong = sorted(n for n in tr if not n.endswith("README.md"))
        weak = sorted(n for n in tr if n.endswith("README.md"))
        best = min(c["facts"], key=lambda f: (f["tier"], f["no"]))
        out.append({"cid": f"C{i + 1:03d}", "key": c["key"], "family": c["family"], "rows": sorted(c["rows"]), "min_no": min(c["rows"]),
                    "g1": sorted(c["g1"]), "builds": sorted(c["builds"]), "prop_empty": c["prop_empty"],
                    "a": best["a"], "b": best["b"], "c": best["c"], "tier": best["tier"], "facts": c["facts"],
                    "trace_strong": strong, "trace_weak": weak,
                    "trace": "回归" if c["g1"] else ("强" if strong else ("弱" if weak else "无"))})
    meta = {"table_sha256": sha(TABLE), "result4_sha256": sha(RESULT4), "material_files": len(files), "clusters": len(out),
            "rows": len(R)}
    (HERE / "clusters.json").write_text(json.dumps({"meta": meta, "clusters": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False))
    print(Counter(c["trace"] for c in out), Counter((c["family"], c["trace"]) for c in out))
    for c in out:
        print(c["cid"], c["trace"], "T%d" % c["tier"], c["family"], c["key"][1:], c["rows"][:8], "pe=%d" % c["prop_empty"],
              len(c["trace_strong"]), len(c["trace_weak"]))


VERD = re.compile(r"排除|误报|不用追|不是缺陷|合理的实现差异|输入覆盖|假象|噪声|可能|完整线索|确认|真实问题|未决|不追|无害|免报|exclude|likely|possible", re.I)


def cmd_traces():
    """把每簇的痕迹摘成 traces_report.md：每个痕迹文件取函数名出现处 ±220 字中带结论词的片段（至多 2 段）。"""
    C = json.loads((HERE / "clusters.json").read_text(encoding="utf-8"))["clusters"]
    byno = {r["no"]: r for r in rows()}
    out = ["# 痕迹摘录（自动生成，供人工核对；ledger_check.json 记核对结论）\n"]
    for c in C:
        if c["trace"] in ("无",):
            continue
        funcs = sorted({byno[n]["func"] for n in c["rows"]})
        out.append(f"\n## {c['cid']} {c['trace']} {c['family']} {' / '.join(map(str, c['key'][1:]))}  行 {c['rows']}\n")
        files = c["trace_strong"] + c["trace_weak"]
        shown = 0
        for fn in files:
            t = (CT / fn).read_text(encoding="utf-8", errors="ignore")
            segs = []
            for f in funcs:
                for m in re.finditer(r"\b" + re.escape(f) + r"\b", t):
                    s = t[max(0, m.start() - 220): m.end() + 220].replace("\n", " ")
                    if VERD.search(s):
                        segs.append(s)
                    if len(segs) >= 2:
                        break
                if len(segs) >= 2:
                    break
            if segs:
                out.append(f"- `{fn}`")
                for s in segs:
                    out.append(f"  > {s}")
                shown += 1
            if shown >= 3:
                break
        out.append(f"- 痕迹文件共 {len(files)} 个：{', '.join(files[:12])}{' …' if len(files) > 12 else ''}")
    (HERE / "traces_report.md").write_text("\n".join(out), encoding="utf-8")
    print(len(out))


def walk_objs(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from walk_objs(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk_objs(v)


def cmd_vindex():
    """从以前各轮的结构化裁定里取（文件，行，函数，最终结论，来源）。只读 adjudication / review / judgement 类 json。"""
    idx = []
    for p in material_files():
        if p.suffix != ".json" or p.name == "README.md":
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        rel = str(p.relative_to(CT)).replace("\\", "/")
        for o in walk_objs(d):
            fin = o.get("final") if isinstance(o.get("final"), str) else (o.get("verdict") if isinstance(o.get("verdict"), str) else None)
            if not fin:
                continue
            loc = o.get("loc") or o.get("id") or o.get("位置") or ""
            if not isinstance(loc, str):
                continue
            m = re.search(r"([\w./-]+\.[ch]):(\d+)", loc)
            m2 = re.match(r"(\w+):([\w./-]+\.[ch]):(\w+)", loc)  # evcard: ENG:file:func
            ent = {"src": rel, "final": fin, "loc": loc, "note": str(o.get("how") or o.get("why_category") or o.get("note") or o.get("reason") or "")[:160]}
            if m2:
                ent.update(file=m2.group(2), func=m2.group(3), line=None)
            elif m:
                ent.update(file=m.group(1), line=int(m.group(2)), func=None)
            else:
                continue
            idx.append(ent)
    (HERE / "verdict_index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(idx), Counter(e["src"].split("/")[0] for e in idx).most_common(40))


def func_span(path, func, line):
    """粗略找函数体行范围：报告行往上找函数名出现且以 { 结尾的定义行，往下找第一个列 0 的 }。"""
    ls = source(path).split("\n")
    s = None
    for i in range(min(line, len(ls)) - 1, max(0, line - 400), -1):
        if re.search(r"\b" + re.escape(func) + r"\s*\(", ls[i]) and not ls[i].rstrip().endswith(";"):
            s = i + 1
            break
    if s is None:
        return (line, line)
    e = line
    for j in range(line - 1, min(len(ls), line + 600)):
        if ls[j].startswith("}"):
            e = j + 1
            break
    return (s, e)


def cmd_vmatch():
    C = json.loads((HERE / "clusters.json").read_text(encoding="utf-8"))["clusters"]
    idx = json.loads((HERE / "verdict_index.json").read_text(encoding="utf-8"))
    byno = {r["no"]: r for r in rows()}
    out = {}
    for c in C:
        hits = []
        for n in c["rows"]:
            r = byno[n]
            s, e = func_span(r["file"], r["func"], r["line"]) if r["line"] else (0, 0)
            for x in idx:
                if x["file"] != r["file"]:
                    continue
                if (x["func"] and x["func"] == r["func"]) or (x["line"] and s <= x["line"] <= e):
                    hits.append((n, x["src"], x["loc"], x["final"], x["note"]))
        out[c["cid"]] = sorted(set(hits))
        fins = Counter(h[3] for h in out[c["cid"]])
        print(c["cid"], c["trace"], c["family"], c["key"][1:3], dict(fins))
    (HERE / "vmatch.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


BAD = re.compile(r"可能|完整线索|说不清|未决")
OKV = re.compile(r"不可能|排除")


def categorize(C, vm, man):
    cats = {}
    for c in C:
        cid = c["cid"]
        if cid in man:
            cats[cid] = (man[cid]["cat"], man[cid].get("src", ""), man[cid].get("why", ""))
            continue
        if c["g1"]:
            cats[cid] = ("回归", "task4 G1：" + "、".join(c["g1"]), "")
            continue
        hits = vm.get(cid, [])
        adj = [h for h in hits if "adjud" in h[1]] or hits
        fins = [h[3] for h in adj]
        srcs = sorted({h[1] for h in adj})
        if not fins:
            cats[cid] = ("未审", "", "无结构化裁定，也没有人工条目")
        elif any(BAD.search(f) and not f.startswith("不可能") for f in fins):
            cats[cid] = ("已审待新证据", "；".join(srcs), "裁定含：" + "、".join(sorted(set(fins))))
        elif all(OKV.search(f) for f in fins):
            cats[cid] = ("已审排除", "；".join(srcs), "、".join(sorted(set(fins))))
        else:
            cats[cid] = ("未审", "；".join(srcs), "裁定词无法归类：" + "、".join(sorted(set(fins))))
    return cats


def new_order(pool):
    out = []
    for t in (1, 2, 3):
        tier_c = sorted([c for c in pool if c["tier"] == t], key=lambda c: c["min_no"])
        fams, firsts, rest = [], [], []
        for c in tier_c:
            if c["family"] not in fams:
                fams.append(c["family"])
                firsts.append(c)
            else:
                rest.append(c)
        out += firsts + sorted(rest, key=lambda c: c["min_no"])
    return out


def snippet(path, line, before=18, after=12):
    ls = source(path).split("\n")
    s, e = max(1, line - before), min(len(ls), line + after)
    return "\n".join(f"{i:5d}{'>>' if i == line else '  '} {ls[i - 1]}" for i in range(s, e + 1))


def cmd_rank():
    D = json.loads((HERE / "clusters.json").read_text(encoding="utf-8"))
    C = D["clusters"]
    vm = json.loads((HERE / "vmatch.json").read_text(encoding="utf-8"))
    man = json.loads((HERE / "ledger_check.json").read_text(encoding="utf-8"))["manual"]
    cats = categorize(C, vm, man)
    byno = {r["no"]: r for r in rows()}
    for c in C:
        c["cat"], c["cat_src"], c["cat_why"] = cats[c["cid"]]
    pool = [c for c in C if c["cat"] == "未审"]
    nq = new_order(pool)[:12]
    bq = sorted(pool, key=lambda c: c["min_no"])[:12]
    inlist = {c["cid"] for c in nq} | {c["cid"] for c in bq}
    low = sorted([c for c in pool if c["tier"] == 3 and c["cid"] not in inlist], key=lambda c: c["cid"])
    rnd = random.Random(SEED)
    sample = rnd.sample(low, min(3, len(low)))
    uniq_new = [c["cid"] for c in nq if c["cid"] not in {x["cid"] for x in bq}]
    uniq_base = [c["cid"] for c in bq if c["cid"] not in {x["cid"] for x in nq}]
    lists = {"new": [c["cid"] for c in nq], "base": [c["cid"] for c in bq], "low_sample": [c["cid"] for c in sample],
             "unique_new": uniq_new, "unique_base": uniq_base,
             "distinguishable": not (len(uniq_new) < 4 and len(uniq_base) < 4), "pool": len(pool)}
    led = {"meta": {**D["meta"], "ledger_check_sha256": sha(HERE / "ledger_check.json"), "vmatch_sha256": sha(HERE / "vmatch.json")},
           "summary": {}, "clusters": C}
    sm = defaultdict(lambda: Counter())
    for c in C:
        sm[c["cat"]]["簇"] += 1
        sm[c["cat"]]["行"] += len(c["rows"])
        sm[c["cat"]]["prop_empty 行"] += c["prop_empty"]
        sm[c["cat"]]["重复发现行"] += len(c["rows"]) - 1
    led["summary"] = {k: dict(v) for k, v in sm.items()}
    (HERE / "ledger_pre.json").write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "lists.json").write_text(json.dumps(lists, ensure_ascii=False, indent=1), encoding="utf-8")
    # 盲审包：合并去重、打乱、中性编号
    allc = {c["cid"]: c for c in nq + bq + sample}
    order = sorted(allc)
    rnd2 = random.Random(SEED)
    rnd2.shuffle(order)
    items, md = [], ["# 审查包\n", "每一簇是静态分析器在 Linux df2908090cda（v7.3-rc2）上报出的一组候选。请判断它是不是真实缺陷。\n"]
    for i, cid in enumerate(order):
        qid = f"Q{i + 1:02d}"
        c = allc[cid]
        items.append({"qid": qid, "cid": cid})
        md.append(f"\n## {qid}\n")
        md.append(f"- 涉及构建：{', '.join(c['builds'])}")
        for n in c["rows"]:
            r = byno[n]
            md.append(f"- 候选：`{r['file']}:{r['line']}` 函数 `{r['func']}`，架构 `{r['arch'] or '-'}`，检查 `{r['check']}`，特征 `{r['sig']}`")
            md.append(f"  - 资源：{r['resource'] or '空'}；要观察的性质：{r['prop'] or '空'}；不算问题的情况：{r['ok_if'] or '空'}")
            for ev in r["evidence"][:5]:
                md.append(f"  - 证据：构建 {ev['build']}，{ev['F']} 第 {ev['line']} 行，{ev['kind']} `{ev['iface']}` → {ev['bind']}；守卫 {ev['guards'] or '[]'}；配置 {ev['config']}")
            md.append(f"\n```c\n// {r['file']}\n{snippet(r['file'], r['line'])}\n```")
    rev = HERE / "review"
    rev.mkdir(exist_ok=True)
    (rev / "packets.md").write_text("\n".join(md), encoding="utf-8")
    (rev / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(led["summary"], ensure_ascii=False))
    print(json.dumps(lists, ensure_ascii=False))
    for c in pool:
        print(c["cid"], "T%d" % c["tier"], c["a"], c["b"], c["c"], c["family"], c["key"][1:], c["rows"])


def adjudicate(a, b):
    if a == b:
        return a
    if {a, b} == {"确认", "完整待核线索"}:
        return "完整待核线索"
    return "未决"


def cmd_account():
    led = json.loads((HERE / "ledger_pre.json").read_text(encoding="utf-8"))
    lists = json.loads((HERE / "lists.json").read_text(encoding="utf-8"))
    items = {x["cid"]: x["qid"] for x in json.loads((HERE / "review/items.json").read_text(encoding="utf-8"))}
    cl = {x["qid"]: x for x in json.loads((HERE / "review/claude_review.json").read_text(encoding="utf-8"))["items"]}
    cx = {x["qid"]: x for x in json.loads((HERE / "review/codex_review.json").read_text(encoding="utf-8"))["items"]}
    C = {c["cid"]: c for c in led["clusters"]}
    adj = {}
    for cid, q in items.items():
        a, b = cl[q]["verdict"], cx[q]["verdict"]
        adj[cid] = {"qid": q, "claude": a, "codex": b, "final": adjudicate(a, b), "minutes": round(cl[q]["seconds"] / 60, 2),
                    "agree": a == b}
    acct = {}
    for L in ("new", "base"):
        cum, got, out = 0.0, Counter(), []
        reached = 0
        t_conf = None
        for i, cid in enumerate(lists[L], 1):
            m = adj[cid]["minutes"]
            if cum + m > 120:
                break
            cum += m
            reached = i
            got[adj[cid]["final"]] += 1
            if adj[cid]["final"] == "确认":
                t_conf = cum
            out.append({"rank": i, "cid": cid, "final": adj[cid]["final"], "cum_min": round(cum, 2)})
        acct[L] = {"reached": reached, "counts": dict(got), "minutes": round(cum, 2), "minutes_to_last_confirm": t_conf, "seq": out}
    nn, nb = acct["new"]["counts"].get("确认", 0), acct["base"]["counts"].get("确认", 0)
    if not lists["distinguishable"]:
        verdict = "可分辨性不足（两榜独有簇各不足 4 个），不判过线"
    elif nn >= nb + 1:
        verdict = "过线（新榜多 ≥1 个独立确认）"
    elif nn == nb > 0 and acct["new"]["minutes_to_last_confirm"] <= 0.75 * acct["base"]["minutes_to_last_confirm"]:
        verdict = "过线（确认数相同，人时少 ≥25%）"
    else:
        verdict = "未过线"
    res = {"adjudication": adj, "account": acct, "verdict": verdict,
           "agreement": f"{sum(x['agree'] for x in adj.values())}/{len(adj)}"}
    (HERE / "account.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    rk_new = {c: i + 1 for i, c in enumerate(lists["new"])}
    rk_base = {c: i + 1 for i, c in enumerate(lists["base"])}
    with open(HERE / "ledger.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["簇", "列账", "性质族", "簇键", "成员行", "prop_empty 行", "构建", "档", "a", "b", "c", "新榜名次", "基线名次", "抽查",
                    "审查编号", "Claude", "Codex", "裁定", "Claude 分钟", "列账依据", "列账说明"])
        for cid, c in C.items():
            a = adj.get(cid, {})
            w.writerow([cid, c["cat"], c["family"], " / ".join(map(str, c["key"][1:])), " ".join(map(str, c["rows"])), c["prop_empty"],
                        " ".join(c["builds"]), c["tier"], c["a"], c["b"], c["c"], rk_new.get(cid, ""), rk_base.get(cid, ""),
                        "是" if cid in lists["low_sample"] else "", a.get("qid", ""), a.get("claude", ""), a.get("codex", ""),
                        a.get("final", ""), a.get("minutes", ""), c["cat_src"], c["cat_why"]])
    print(json.dumps({k: v for k, v in res.items() if k != "adjudication"}, ensure_ascii=False, indent=1))
    for cid, a in adj.items():
        print(cid, a)


if __name__ == "__main__":
    {"cluster": cmd_cluster, "traces": cmd_traces, "vindex": cmd_vindex, "vmatch": cmd_vmatch, "rank": cmd_rank,
     "account": cmd_account}[sys.argv[1]]()
