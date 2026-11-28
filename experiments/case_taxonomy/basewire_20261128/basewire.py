"""basewire_20261128 (plan12 round 1): reproduce the official outputs on df, make the proof layer's wrapper proof per build and
complete over callers, locate the four truncation cases, inventory what leaving df needs. WSL (cases also on Windows).

    python3 basewire.py selftest   R0
    python3 basewire.py run        R1, R2, R5  -> out/base, out/official_base, out/new, out/official
    python3 basewire.py cases      R3          -> out/cases.json
    python3 basewire.py port       R4          -> out/portability.json
"""
import gzip
import importlib.util
import json
import os
import pickle
import re
import subprocess
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
sys.path.insert(0, str(CT / "p1xvprove_20261128"))
import p1xvprove as P  # noqa: E402   (imports downchk2 / downchk; their HERE is redirected below before anything is written)

D2, D = P.D2, P.D
REC = Path("/root/work/task4")
SRC = Path("/root/repos/linux")
ORIG_JUDGE = P.judge_task


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def redirect(sub):
    d = OUT / sub
    d.mkdir(parents=True, exist_ok=True)
    P.HERE = D.HERE = D2.HERE = d
    return d


def load_official():
    spec = importlib.util.spec_from_file_location("official_build", CT / "official_20261128" / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ caller completeness (criteria 二.2)
def strip_cc(t):
    """comments and string / char literals -> spaces, newlines kept (offsets unchanged)"""
    out, i, n = list(t), 0, len(t)
    while i < n:
        c = t[i]
        if c == "/" and i + 1 < n and t[i + 1] == "/":
            j = t.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif c == "/" and i + 1 < n and t[i + 1] == "*":
            j = t.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and t[j] != c and t[j] != "\n":
                j += 2 if t[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


def _match_paren(s, p):
    d = 0
    for k in range(p, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return k
    return -1


def occurrences(fn, text):
    """-> [(line, col, kind, note)] kind: decl | call | macro | other ; positions in comments / strings are gone"""
    s = strip_cc(text)
    lines = text.split("\n")
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln) + 1)
    braces = [(m.start(), 1 if m.group() == "{" else -1) for m in re.finditer(r"[{}]", s)]
    out = []
    for m in re.finditer(r"(?<![\w$])" + re.escape(fn) + r"(?![\w$])", s):
        p = m.start()
        lo, hi = 0, len(starts) - 1
        while lo < hi - 1:
            mid = (lo + hi) // 2
            if starts[mid] <= p:
                lo = mid
            else:
                hi = mid
        ln, col = lo + 1, p - starts[lo] + 1
        h = lo                                                   # macro context: head of the backslash chain starts with '#'
        while h > 0 and lines[h - 1].rstrip().endswith("\\"):
            h -= 1
        if lines[h].lstrip().startswith("#"):
            out.append((ln, col, "macro", "出现在预处理行或宏定义里"))
            continue
        depth = sum(d for q, d in braces if q < p)
        q = m.end()
        while q < len(s) and s[q] in " \t\n":
            q += 1
        follows_paren = q < len(s) and s[q] == "("
        if depth <= 0:
            if follows_paren:
                e = _match_paren(s, q)
                r = e + 1
                while 0 < r < len(s) and s[r] in " \t\n":
                    r += 1
                if e > 0 and r < len(s) and (s[r] in "{;" or re.match(r"[A-Za-z_]", s[r])):
                    out.append((ln, col, "decl", ""))
                    continue
            out.append((ln, col, "other", "文件级的非声明出现（如导出、赋给函数指针）"))
        elif follows_paren:
            out.append((ln, col, "call", ""))
        else:
            out.append((ln, col, "other", "取地址或作函数指针"))
    return out


def complete(fn, files, compiled, asm_units, okmap):
    """files {path: text}; compiled(path, line) -> True / False / None (file not in this build); asm_units: assembled files of
    the build; okmap {(path, line): [proved bools of the matching wrapper records]} -> (complete, reasons)"""
    why = []
    for path, text in sorted(files.items()):
        if path.endswith(".S"):
            if path in asm_units:
                why.append(f"{path}：汇编文件里出现")
            continue
        for ln, col, kind, note in occurrences(fn, text):
            c = compiled(path, ln)
            if not c:
                continue
            if kind == "decl":
                continue
            if kind == "call":
                oks = okmap.get((path, ln))
                if not oks:
                    why.append(f"{path}:{ln} 调用没有外层记录")
                elif not all(oks):
                    why.append(f"{path}:{ln} 外层记录证不出")
                continue
            why.append(f"{path}:{ln} {note}")
    return (not why), why


class Build:
    """lazy access to one build's line maps and assembled units"""
    _cache = {}

    def __init__(self, b):
        meta = pickle.load(gzip.open(REC / f"lines_{b}.pkl.gz", "rb"))
        self.files = meta["files"]
        self.bm = {}
        cc = json.load(open(REC / f"cc_{b}.json"))
        self.asm = set()
        for e in cc:
            f = e["file"]
            for pre in (str(SRC) + "/",):
                if f.startswith(pre):
                    f = f[len(pre):]
            if f.endswith(".S"):
                self.asm.add(f)

    @classmethod
    def get(cls, b):
        if b not in cls._cache:
            cls._cache[b] = Build(b)
        return cls._cache[b]

    def compiled(self, path, ln):
        if path not in self.files:
            return None
        if path not in self.bm:
            self.bm[path] = zlib.decompress(self.files[path])
        bm = self.bm[path]
        return ln < len(bm) and bm[ln] == 1


_GREP = {}


def files_naming(fn):
    if fn not in _GREP:
        r = subprocess.run(["git", "-C", str(SRC), "grep", "-lw", fn, "--", "*.c", "*.h", "*.S"], capture_output=True, text=True)
        _GREP[fn] = {p: (SRC / p).read_text(errors="replace") for p in r.stdout.split()}
    return _GREP[fn]


COMPLETENESS_LOG = []


def judge_task_new(engine, key, idx, wraps, mutate=None):
    """p1xvprove.judge_task with criteria 二.2: wrapper records of r's own build, and every caller of fn in that build covered"""
    if engine == "P1":
        f, fn, ln, iface = key
    else:
        _, f, fn, ln, iface = key
    req = P.requirement(engine, iface)
    if req[0] is None:
        return {"proved": False, "why": req[1]}
    recs = idx.get((f, fn, ln, iface), [])
    if not recs:
        return {"proved": False, "why": "没有边界记录"}
    caps, used_all = [], []
    for r in recs:
        a1 = next((x for x in r.get("resources", []) if x.get("role") == "入参1"), None)
        arg = P.arg_of(r)
        if arg is None:
            return {"proved": False, "why": "实参缺失或被截断"}
        rq, arg = P.lift_level(iface, req, arg)
        fdef = P.fn_of(r["F"])
        fb = fdef["body"] if fdef else None
        if mutate:
            oc, nc, ol, nl = mutate
            fb = fb.replace(ol, nl) if fb else fb
            rg = [dict(g, cond=g["cond"].replace(oc, nc)) if oc in g["cond"] else g for g in r.get("guards") or []]
            guards = P.guards_for(dict(r, guards=rg), fdef, fb)
        else:
            guards = P.guards_for(r, fdef)
        ok, cap, used = P.prove(P.atoms_of(*rq, arg), guards, fb)
        if ok:
            caps.append(cap)
            used_all.append(used)
            continue
        if str(a1.get("origin", "")).startswith("F 的形参"):
            b = r["build"]
            outs, okmap, wused = [], defaultdict(list), []
            for w in wraps.get(fn, []):
                if w.get("build") != b:                                  # criteria 二.2: same build only
                    continue
                for e in w.get("wrapper", []):
                    if e.get("G") != iface or e.get("def") != r["bind"]["def"]:
                        continue
                    j = next((int(k.split("形参")[1]) for k, v in e.get("param_to_arg", {}).items() if v == "G 实参1"), None)
                    acts = w.get("actuals", [])
                    if j is None or j > len(acts) or not acts[j - 1] or len(acts[j - 1]) >= D.EXPR_CAP:
                        outs.append(False)
                        okmap[(w["F"]["file"], w["line"])].append(False)
                        continue
                    wfn = P.fn_of(w["F"])
                    o_ok, _, o_used = P.prove(P.atoms_of(*rq, acts[j - 1]), P.guards_for(w, wfn), wfn["body"] if wfn else None)
                    outs.append(o_ok)
                    okmap[(w["F"]["file"], w["line"])].append(o_ok)
                    if o_ok:
                        wused.append([f'外层 {w["F"]["file"]}:{w["line"]} {w["F"]["name"]}（{b}）'] + o_used)
            if outs and all(outs):
                B = Build.get(b)
                comp, why = complete(fn, files_naming(fn), B.compiled, B.asm, okmap)
                COMPLETENESS_LOG.append({"engine": engine, "key": key, "build": b, "wrapper": fn, "complete": comp, "why": why,
                                         "callers": sorted(f"{p}:{l}" for p, l in okmap)})
                if comp:
                    caps.append("包装")
                    used_all += wused
                    continue
                return {"proved": False, "why": "包装：调用方不完整（" + "；".join(why[:3]) + "）"}
        return {"proved": False, "why": "证不出"}
    return {"proved": True, "caps": sorted(set(caps)), "guards": used_all[:3], "records": len(recs)}


# ------------------------------------------------------------------ R0
def selftest():
    redirect("selftest")
    P.selftest()
    p1 = json.load(open(OUT / "selftest" / "result.json", encoding="utf-8"))
    p1ok = all(v.get("pass", True) for k, v in p1.items() if isinstance(v, dict) and k in ("G0", "K0"))
    hdr = ("static inline bool wr(struct vm_area_struct *vma,\n"
           "\t\t\t pte_t pte)\n{\n\treturn pte_uffd(pte);\n}\n")
    one = "int f(void)\n{\n\tif (wr(v, p))\n\t\treturn 1;\n\treturn 0;\n}\n"
    two = one + "int g(void)\n{\n\treturn wr(v, q);\n}\n"
    addr = one + "static bool (*hook)(struct vm_area_struct *, pte_t) = wr;\n"
    mac = one + "#define CALL_WR(v, p) \\\n\twr(v, p)\n"
    cmt = one + "/* wr() is called from f only */\n// wr(x)\nstatic const char *s = \"wr(\";\n"
    proto = "bool wr(struct vm_area_struct *vma, pte_t pte);\n" + one
    off = one + "#if 0\nint h(void)\n{\n\treturn wr(v, r);\n}\n#endif\n"

    def comp(files, okmap, dead=()):
        def compiled(p, ln):
            return (p, ln) not in dead
        return complete("wr", files, compiled, set(), okmap)
    ok1 = {("a.c", 3): [True]}
    cases = [
        ("只有一个直接调用且外层证出 → 完整", comp({"w.h": hdr, "a.c": one}, ok1)[0] is True),
        ("两个调用、一个没有外层记录 → 不完整", comp({"w.h": hdr, "a.c": two}, ok1)[0] is False),
        ("两个调用都有外层且都证出 → 完整", comp({"w.h": hdr, "a.c": two}, {("a.c", 3): [True], ("a.c", 9): [True]})[0] is True),
        ("外层记录证不出 → 不完整", comp({"w.h": hdr, "a.c": one}, {("a.c", 3): [False]})[0] is False),
        ("取地址 → 不完整", comp({"w.h": hdr, "a.c": addr}, ok1)[0] is False),
        ("宏定义里 → 不完整", comp({"w.h": hdr, "a.c": mac}, ok1)[0] is False),
        ("注释和字符串里 → 忽略", comp({"w.h": hdr, "a.c": cmt}, ok1)[0] is True),
        ("文件级原型 → 忽略", comp({"w.h": hdr, "a.c": proto}, {("a.c", 4): [True]})[0] is True),
        ("没编入的行 → 忽略", comp({"w.h": hdr, "a.c": off}, ok1, dead={("a.c", 10)})[0] is True),
        ("没编入的行若编入 → 不完整（对照）", comp({"w.h": hdr, "a.c": off}, ok1)[0] is False),
        ("外层记录来自别的构建 → 不算数（okmap 为空）", comp({"w.h": hdr, "a.c": one}, {})[0] is False),
        ("汇编文件里出现且编入 → 不完整", complete("wr", {"w.h": hdr, "a.c": one, "x.S": "\tbl wr\n"}, lambda p, l: True, {"x.S"}, ok1)[0] is False),
    ]
    res = {"p1xvprove_selftest": p1ok, "cases": [{"case": c, "ok": ok} for c, ok in cases]}
    res["pass"] = p1ok and all(ok for _, ok in cases)
    save("R0", res)
    print("R0", json.dumps(res, ensure_ascii=False))


# ------------------------------------------------------------------ R1 / R2 / R5
def _load(p):
    return json.load(gzip.open(p, "rt", encoding="utf-8")) if str(p).endswith(".gz") else json.load(open(p, encoding="utf-8"))


def _same(a, b):
    return _load(a) == _load(b)


def run():
    head = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    sys.path.insert(0, str(CT / "scan3_20261119"))
    import scan3 as S3
    S3.check_frozen()
    save("R5", {"src_is_df": head == D.REV, "frozen": True, "pass": head == D.REV})
    up = {p: __import__("hashlib").sha256((CT / p).read_bytes()).hexdigest() for p in (
        "cls3wire_20261128/out/table.json", "cls3wire_20261128/out/tasks_cls.json.gz", "evid_20261126/out/tasks.json.gz")}
    # R1: the original code, outputs redirected here
    P.judge_task = ORIG_JUDGE
    d = redirect("base")
    P.run()
    PO, OO = CT / "p1xvprove_20261128" / "out", CT / "official_20261128" / "out"
    cmp1 = {n: _same(d / "out" / n, PO / n) for n in ("proved.json", "tasks_after.json.gz", "table.json")}
    OB = load_official()
    OB.PROVE, OB.HERE = d / "out", OUT / "official_base"
    OB.HERE.mkdir(parents=True, exist_ok=True)
    OB.main()
    cmp2 = {n: _same(OB.HERE / "out" / n, OO / n) for n in ("table.json", "tasks.json.gz", "removed.json")}
    r1 = {"upstream_sha256": up, "p1xvprove": cmp1, "official": cmp2, "pass": all(cmp1.values()) and all(cmp2.values())}
    save("R1", r1)
    print("R1", json.dumps(r1, ensure_ascii=False))
    if not r1["pass"]:
        raise SystemExit("R1 failed: stop at wiring")
    # R2: the per-build, caller-complete wrapper proof
    P.judge_task = judge_task_new
    n = redirect("new")
    P.run()
    base = {json.dumps([x["engine"], x["key"]], ensure_ascii=False): x for x in _load(d / "out" / "proved.json")}
    new = {json.dumps([x["engine"], x["key"]], ensure_ascii=False): x for x in _load(n / "out" / "proved.json")}
    changed = [{"task": k, "base": base[k]["proof"], "new": new[k]["proof"]} for k in base
               if base[k]["proof"]["proved"] != new[k]["proof"]["proved"]]
    capd = Counter(c for x in new.values() if x["proof"]["proved"] for c in x["proof"]["caps"])
    rk = json.load(open(n / "result.json", encoding="utf-8"))
    r2 = {"proved_base": sum(x["proof"]["proved"] for x in base.values()), "proved_new": sum(x["proof"]["proved"] for x in new.values()),
          "changed": changed, "caps_new": dict(capd), "completeness_checks": COMPLETENESS_LOG,
          "K1": rk["K1"]["pass"], "K2": rk["K2"]["pass"], "K2_keep": rk["K2"]["keep_proved"], "K2_break": rk["K2"]["break_proved"],
          "rows_removed_new": rk["K3"]["main_table_rows_removed"]}
    OB2 = load_official()
    OB2.PROVE, OB2.HERE = n / "out", OUT / "official"
    OB2.HERE.mkdir(parents=True, exist_ok=True)
    try:
        OB2.main()
        r2["official_rebuilt"] = True
        r2["official_same_as_current"] = {x: _same(OB2.HERE / "out" / x, OO / x) for x in ("table.json", "tasks.json.gz", "removed.json")}
    except SystemExit as ex:
        r2["official_rebuilt"] = False
        r2["official_gate"] = str(ex)
    r2["pass"] = r2["K1"] and r2["K2"]
    save("R2", r2)
    print("R2", json.dumps({k: v for k, v in r2.items() if k != "completeness_checks"}, ensure_ascii=False)[:3000])
    for c in COMPLETENESS_LOG:
        print("   ", json.dumps(c, ensure_ascii=False)[:600])


# ------------------------------------------------------------------ R3
def cases():
    off = json.load(open(CT / "official_20261128" / "out" / "table.json", encoding="utf-8"))["rows"]
    cmpt = json.load(open(CT / "task4_20261125" / "out" / "compare_table.json", encoding="utf-8"))
    cmpt = cmpt if isinstance(cmpt, list) else [r for v in cmpt.values() for r in v]          # six_engines + round3_engines
    fmt = [r for r in off if r["check"] == "资源格式不匹配"]
    split = defaultdict(list)
    for r in fmt:
        split[r["rule_id"]].append(r["no"])

    def rows(pred, tab):
        return [r for r in tab if pred(r)]

    def brief(r, where):
        return {"where": where, "no": r.get("no"), "engine": r.get("engine"), "rule_id": r.get("rule_id"), "site": f'{r["file"]}:{r["line"]} {r["func"]}',
                "sig": r.get("sig"), "why": r.get("why"), "step": r.get("step"),
                "evidence_builds": sorted({e.get("build") for e in r.get("evidence", []) or []})}
    out = {}
    rcu = rows(lambda r: r["func"] == "rcu_do_batch" and r["engine"] == "WT", off)
    out["RCU tlimit（B-2026-11-28-1）"] = {"expected": "旧命中，要补链", "official": [brief(r, "正式表") for r in rcu],
                                          "located": bool(rcu)}
    amd_o = rows(lambda r: r["func"] == "amd_get_mmconfig_range", off)
    amd_c = rows(lambda r: r.get("func") == "amd_get_mmconfig_range", cmpt)
    out["AMD MMCONFIG（B-2026-11-20-2）"] = {"expected": "边界漏点", "official": [brief(r, "正式表") for r in amd_o],
                                             "compare": [brief(r, "对照表") for r in amd_c], "located": bool(amd_c) and not amd_o}
    lp = rows(lambda r: r["engine"] == "EC" and r["func"] == "__swp_entry" and r["file"].startswith("arch/arm/"), off)
    out["arm LPAE 交换项 pfn（B-2026-11-22-1）"] = {"expected": "EC 保留", "official": [brief(r, "正式表") for r in lp], "located": bool(lp)}
    bpf = rows(lambda r: r["engine"] == "WT" and "u64_stats_add" in r["sig"], off)
    out["BPF u64_stats_add duration（待核）"] = {"expected": "待核", "official": [brief(r, "正式表") for r in bpf], "located": bool(bpf)}
    res = {"format_rows": {k: v for k, v in sorted(split.items())}, "format_total": len(fmt),
           "split_as_expected": len(split.get("WT-A", [])) + len(split.get("WT-B", [])) + len(split.get("WT-C", [])) == 8 and len(split.get("EC-TR", [])) == 4,
           "cases": out}
    res["pass"] = all(v["located"] for v in out.values()) and sum(len(v) for v in split.values()) == len(fmt)
    OUT.mkdir(exist_ok=True)
    json.dump(res, open(OUT / "cases.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    save("R3", {"pass": res["pass"], "split": res["format_rows"], "split_as_expected": res["split_as_expected"],
                "located": {k: v["located"] for k, v in out.items()}})
    print("R3", json.dumps(res, ensure_ascii=False)[:4000])


# ------------------------------------------------------------------ R4
CHAIN = ["layerbound_20261124", "widebuild_20261125", "bres_20261125", "covgap_20261125", "task3_20261125", "task4_20261125",
         "evid_20261126", "cls3_20261128", "cls3wire_20261128", "downchk_20261128", "downchk2_20261128", "p1xvprove_20261128",
         "official_20261128", "drive_20261125"]
HARD = re.compile(r"df2908090cda\w*|/root/work/[\w./-]+|/root/repos/linux")


def port():
    hard = []
    for d in CHAIN:
        for p in sorted((CT / d).glob("*")):
            if p.suffix not in (".py", ".sh"):
                continue
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                for m in HARD.finditer(line):
                    tok = m.group()
                    kind = "版本" if tok.startswith("df29") else ("源码树" if tok == "/root/repos/linux" else "固定工作目录")
                    hard.append({"file": f"{d}/{p.name}", "line": i, "token": tok, "kind": kind, "text": line.strip()[:160]})
    by_file = Counter(h["file"] for h in hard)
    # parent versions of the analysis set
    sys.path.insert(0, str(CT / "drive_20261125"))
    import drive as DR
    S3, M = DR.S3, DR.S3.M
    ev = json.load(open(CT / "cls3wire_20261128" / "eval" / "eval_analysis.json", encoding="utf-8"))["rows"]
    revs = []
    for r in ev:
        for v in r["versions"]:
            if v not in revs:
                revs.append(v)
    extra = [v for v in ("65e4fd942f72", "6617da8fb565") if v not in revs]   # non-df versions with old-engine caches (drive T2/T3)
    reg = json.load(open("/root/work/kbuild/registry.json"))
    trees = os.listdir("/root/work/kbuild/trees")
    task4_rev = json.load(gzip.open(REC / "rec_riscv.json.gz", "rt"))[0]["rev"]
    WIDE = {"riscv": "wide2", "arm64": "widemte2", "x86_64": "wide2", "arm": "widearm2", "powerpc": "wide2"}
    inv = []
    for v in revs + extra:
        try:
            full = M.full(v)
        except Exception as ex:              # noqa: BLE001
            inv.append({"rev": v, "error": str(ex)})
            continue
        st = {}
        st["五个宽构建的构建树"] = {a: (f"{v[:12]}_{a}_{p}" in trees) for a, p in WIDE.items()}
        st["kbuild 镜像"] = sorted(k for k in reg if k.startswith(v[:12]))
        st["编译清单 / 行图 / 边界记录"] = "有" if task4_rev == full else "无（/root/work/task4 只有 df；可由五个宽构建树生成）"
        eng = {}
        for e, _, path, _ in S3.rev_jobs(full):
            eng[e] = DR.verify(path, full)[0]
        eng["EC"] = DR.verify(DR.EC_DIR / f"{full}.json", full)[0]
        st["旧引擎缓存"] = eng
        st["补证"] = "有" if full == D.REV else "无（p1xvprove 读 /root/work/task4 和 evid 的 df 任务）"
        trees_ok = all(st["五个宽构建的构建树"].values())
        e2e = trees_ok and task4_rev == full and all(x == "通过" for x in eng.values())
        inv.append({"rev": v, "full": full, "in_eval": v in revs, "stages": st, "e2e_ready": e2e,
                    "missing": [k for k, ok in (("构建树", trees_ok), ("边界记录", task4_rev == full),
                                                ("旧引擎缓存", all(x == "通过" for x in eng.values())), ("补证", full == D.REV)) if not ok]})
    res = {"hardcoded": hard, "hardcoded_by_file": dict(by_file), "versions": inv,
           "e2e_list": [x["rev"] for x in inv if x.get("e2e_ready")],
           "pairing_list": [x["rev"] for x in inv if x.get("e2e_ready") and x.get("in_eval")]}
    json.dump(res, open(OUT / "portability.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    save("R4", {"pass": True, "hardcoded": len(hard), "files": len(by_file), "versions": len(inv),
                "e2e_list": res["e2e_list"], "pairing_list": res["pairing_list"]})
    print("R4 hardcoded", len(hard), "in", len(by_file), "files")
    for f, c in by_file.most_common():
        print("   ", c, f)
    for x in inv:
        print("   ", x["rev"], x.get("in_eval"), x.get("missing"), json.dumps(x.get("stages", {}).get("旧引擎缓存"), ensure_ascii=False))
    print("e2e", res["e2e_list"], "pairing", res["pairing_list"])


if __name__ == "__main__":
    {"selftest": selftest, "run": run, "cases": cases, "port": port}[sys.argv[1]]()
