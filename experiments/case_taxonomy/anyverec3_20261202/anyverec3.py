"""anyverec3_20261202 (criteria 33c32a0a..., amendment 1: D2 why exemption, PYTHONHASHSEED=0): the any-version official entry carries the fields of the df main table (light: no WS,
no per-version call graph). anyverec2 (-> anyverec, anyver3/2/1) and cls2 / taskcard / widthchain / evid4 / outfix / perbuild /
pathall are imported read-only; only paths, version constants and the two `git grep` calls are replaced at run time. WSL.

    python3 anyverec3.py - g0
    python3 anyverec3.py - g3
    python3 anyverec3.py <rev> caches|oldtable|segA|bres|t3|task4|wire|prove|official|ecscore|g2|clean      (anyverec2 steps)
    python3 anyverec3.py <rev|df> cls2|cards|wchain|evid4|outfix|perbuild|pathall|final                     (new steps)
    python3 anyverec3.py df g1          df regression against pathall_20261202 (non-WS rows)
    python3 anyverec3.py <rev> g2check  6617-style end-to-end checks
"""
import copy
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "anyverec2_20261201"))
import anyverec2 as AR2  # noqa: E402

AE, A3, A2, AV = AR2.AE, AR2.A3, AR2.A2, AR2.AV
AE.HERE = AV.HERE = A3.HERE = AR2.HERE = HERE          # every Ver(...).out and g3.json now live in this round
for d in ("cls2_20261128", "taskcard3_20261125", "widthchain_20261128", "evid4_20261128", "outfix_20261201",
          "perbuild_20261201", "pathall_20261202", "orddom_20261116", "cls3wire_20261128"):
    sys.path.insert(0, str(CT / d))

DF = AV.DF
PROF = AV.PROF
TROOT = Path("/root/work/kbuild/trees")
PROBE_ROOT = Path("/root/work/perbuild_any")
MAIN = CT / "pathall_20261202" / "out"
NEW_STEPS = ("cls2", "cards", "wchain", "evid4", "outfix", "perbuild", "pathall", "final")
BUILDS5 = ("riscv", "x86_64", "arm64", "arm", "powerpc")       # perbuild order


# ------------------------------------------------------------------ version context (criteria 一, df regression mode)
def ctx(rev):
    if rev == "df":
        r12 = DF[:12]
        trees = {b: TROOT / f"{r12}_{b}_{PROF[b]}" for b in BUILDS5}
        return SimpleNamespace(full=DF, r12=r12, out=HERE / "out" / "df_regress", wv=Path("/root/work/task4"), trees=trees,
                               src=trees["riscv"] / "src", official=CT / "official_20261128" / "out",
                               task4=CT / "task4_20261125" / "out" / "table.json",
                               proved=CT / "p1xvprove_20261128" / "out" / "proved.json", probe=PROBE_ROOT / r12, mode="df回归")
    v = AV.Ver(rev)
    trees = {b: v.tree_of(b) for b in BUILDS5}
    return SimpleNamespace(full=v.full, r12=v.r12, out=v.out, wv=v.wv, trees=trees, src=v.src, official=v.out / "official" / "out",
                           task4=v.out / "out" / "table.json", proved=v.out / "p1xvprove" / "out" / "proved.json",
                           probe=PROBE_ROOT / v.r12, mode="任意版本")


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def jdump(obj, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def step_dir(c, name):
    d = c.out / "fields" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


# ------------------------------------------------------------------ git grep -> grep (criteria 一.5, 一.7)
def grep_like_git(root, args):
    """args = what follows `git -C root grep`: flags, pattern, `--`, pathspecs. Same output and order as git grep
    (path byte order, then line)."""
    a = list(args)
    dd = a.index("--") if "--" in a else len(a)
    head, specs = a[:dd], a[dd + 1:]
    flags = [x for x in head[:-1] if x.startswith("-")]
    pat = head[-1]
    globs = [s for s in specs if "*" in s]
    paths = [s for s in specs if "*" not in s] or ["."]
    cmd = ["grep", "-r", "-n"] + [f for f in flags if f != "-n"] + [f"--include={g}" for g in globs] + ["-e", pat, "--"] + paths
    p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace")
    hits = []
    for line in p.stdout.splitlines():
        m = re.match(r"(?:\./)?([^:]+):(\d+):(.*)$", line, re.S)
        if m:
            hits.append((m.group(1), int(m.group(2)), m.group(3)))
    hits.sort(key=lambda h: (h[0].encode(), h[1]))
    return "".join(f"{f}:{n}:{t}\n" for f, n, t in hits)


class GrepShim:
    """stands in for the `subprocess` module inside outfix / pathchk: `git -C <root> grep ...` becomes grep over <root>"""
    def __init__(self, root):
        self.root = str(root)

    def run(self, cmd, **kw):
        if isinstance(cmd, list) and len(cmd) > 3 and cmd[0] == "git" and cmd[1] == "-C" and cmd[3] == "grep":
            return SimpleNamespace(stdout=grep_like_git(self.root, cmd[4:]), stderr="", returncode=0)
        return subprocess.run(cmd, **kw)


# ------------------------------------------------------------------ 1 cls2
def s_cls2(c):
    import cls2 as C2
    t = jload(c.official / "table.json")
    rows = [C2.row2(r) for r in t["rows"]]
    tk = json.load(gzip.open(c.official / "tasks.json.gz", "rt", encoding="utf-8"))
    tk2 = []
    for x in tk:
        if x.get("check") in C2.MAP:
            y = dict(x, check3=x["check"])
            y["check"] = C2.MAP[x["check"]]
            tk2.append(y)
        else:
            tk2.append(dict(x))
    d = step_dir(c, "cls2")
    meta = {k: v for k, v in t.items() if k not in ("rows", "classification")}
    jdump(dict(meta, classification="两类（类型或位宽失配 / 资源状态失配），check3 保留三类（cls2_20261128）", rows=rows), d / "table.json")
    with gzip.open(d / "tasks.json.gz", "wt", encoding="utf-8") as fh:
        json.dump(tk2, fh, ensure_ascii=False)
    print("cls2", len(rows), dict(Counter(r["check"] for r in rows)))


# ------------------------------------------------------------------ 2 light task cards (taskcard 定位/资源与性质/前置状态/差分对照)
def ord_hz_of(full):
    import orddom as O
    _, sets = O.analyze(O.blobs_of(full))
    out = {}
    for s, bases in sets["S"].items():
        hz = [O.HZ[b] for b in bases if b in O.HZ]
        out[s] = {"M": sorted({x for h in hz for x in h["M"]}), "avail": sorted({x for h in hz for x in h["avail"]}), "bases": bases}
    return out


def ec_of(c):
    f, d, st = AE.ec_source(c.full, c.r12)
    if f is None:
        return {"devs": [], "builds": [], "status": st}
    ecd = json.load(open(f))
    devs = json.load(open(Path(d) / "deviations.json"))
    return {"devs": devs, "builds": sorted(ecd.get("builds") or {x["build"] for x in devs}), "status": st}


def light_card(row, recs, ec, ord_hz, rev):
    """taskcard.card + taskcard2.card2 (CTX) + taskcard3.fix_row / Recs, only the four sections that do not need the call graph"""
    import taskcard3 as T3
    T = T3.T
    row = T3.fix_row(row)
    recs_by_iface = T3.Recs(recs, row)
    eng, f, ln, fn, sig = row["engine"], row["file"], row["line"], row["func"], row["sig"]
    ev = row["evidence"]
    auto = {}
    if eng == "EC":
        cons = recs_by_iface.get(fn, [])
        consumers = sorted({(r["F"]["file"], r["F"]["name"], r["line"]) for r in cons})
    else:
        consumers = sorted({(e["F"].split(" ")[0].rsplit(":", 1)[0], e["F"].split(" ", 1)[1], e["line"]) for e in ev}) or [(f, fn, ln)]
    binds = defaultdict(set)
    for e in ev:
        binds[e["build"]].add(e["bind"])
    loc = {"rev": rev, "report": f"{f}:{ln} {fn}", "engine": eng, "consumers": [f"{a}:{cc} {b}" for a, b, cc in consumers[:30]],
           "n_consumers": len(consumers), "bindings": {b: sorted(v)[:2] for b, v in binds.items()}}
    auto["定位"] = "自动"
    res = {"resource": row.get("resource", ""), "property": row.get("prop", ""), "ok_if": row.get("ok_if", "")}
    devs = []
    if eng == "EC":
        dbs = re.search(r"构建 ([\w,]+)", sig)
        dbs = dbs.group(1).split(",") if dbs else []
        fam = sig.split("|")[1] if "|" in sig else ""
        devs = [d for d in ec["devs"] if d["key"].split("|")[0] == fam and d["build"] in dbs]
        devs = sorted(devs, key=lambda d: fn not in T.IDENT.findall(d["key"]))[:5]
        res["expected_actual"] = [{"key": d["key"], "多数": d.get("majority"), "偏离构建": d["build"], "偏离值": d.get("deviant_norm", d.get("deviant")),
                                   "截断": d.get("truncation"), "位数": d.get("nbits")} for d in devs]
        auto["资源与性质"] = "自动"
    elif eng == "ORD":
        srcs = [s for s in sig.split("|") if s]
        res["expected_actual"] = [{"来源": s, "期望": "阶数 ≤ MAX_PAGECACHE_ORDER", "违例组合": ord_hz.get(s, {}).get("M", [])} for s in srcs]
        auto["资源与性质"] = "自动"
    elif eng in ("P1", "XV"):
        res["expected_actual"] = "期望：调用时页表项是 present 项；实际：可能传入非 present 项（引擎判为未受保护）"
        auto["资源与性质"] = "自动"
    else:
        auto["资源与性质"] = "半自动（只有主表三列）"
    pre = {}
    if eng in ("P1", "XV"):
        parts = sig.split("|")
        A = parts[0] if eng == "P1" else parts[1] if parts[0] == "dom" else parts[2]
        lv = T.iface_level(A)
        pre = {"needs": f"调用 {A} 时页表项不 present", "kinds": [{"kind": k, "config": cf} for k, cf in T.NP_KINDS.get(lv or "", [])],
               "guards": sorted({g for e in ev for g in e["guards"]})[:6]}
        auto["前置状态"] = "半自动（按页表级别查表）" if pre["kinds"] else "需人工"
    elif eng == "EC":
        pre = {"needs": [d["key"] for d in devs[:3]],
               "note": "按偏离的输入组合构造页表项" + ("；偏离是截断：需要值超过偏离构建的编码位数" if any(d.get("truncation") for d in devs) else "")}
        auto["前置状态"] = "半自动（取偏离的输入组合）" if devs else "需人工"
    elif eng == "ORD":
        pre = {"needs": "页大小较大的配置，使阶数超过 MAX_PAGECACHE_ORDER",
               "combos": sorted({x for s in sig.split("|") for x in ord_hz.get(s, {}).get("M", [])})}
        auto["前置状态"] = "半自动"
    else:
        auto["前置状态"] = "需人工"
    if eng == "EC":
        dbs = re.search(r"构建 ([\w,]+)", sig)
        dbs = dbs.group(1).split(",") if dbs else []
        diff = {"deviant": dbs, "normal": [b for b in ec["builds"] if b not in dbs], "source": "EC 实现对照组"}
        auto["差分对照"] = "自动"
    elif eng == "ORD":
        bad = sorted({x for s in sig.split("|") for x in ord_hz.get(s, {}).get("M", [])})
        allc = sorted({x for s in sig.split("|") for x in ord_hz.get(s, {}).get("avail", [])})
        same_arch_ok = sorted({x for x in allc if x not in bad and x.split("-")[0] in {b.split("-")[0] for b in bad}})
        diff = {"deviant": bad, "normal": same_arch_ok, "source": "ORD 违例组合；正常取同架构的不违例组合"}
        auto["差分对照"] = "自动" if bad else "需人工"
    else:
        diff = {"deviant": "需人工（引擎不判断哪个架构出错）",
                "bindings_differ": len({tuple(sorted(v)) for v in binds.values()}) > 1, "bindings": {b: sorted(v)[:1] for b, v in binds.items()}}
        auto["差分对照"] = "需人工"
    if eng == "CTX":                                         # taskcard2 criteria 二.3
        arch = row.get("arch", "")
        b5 = {"riscv": "riscv", "arm64": "arm64", "x86": "x86_64", "arm": "arm", "powerpc": "powerpc"}
        diff = {"deviant": [b5.get(arch, arch)], "normal": [b for b in T.BUILDS if b != b5.get(arch, arch)],
                "source": "CTX 引擎：报告的架构有这个效果，其余架构的实现判为没有"}
        auto["差分对照"] = "自动"
    return {"no": row["no"], "定位": loc, "资源与性质": res, "前置状态": pre or "需人工", "差分对照": diff, "自动程度": auto,
            "说明": "轻量任务单（anyverec3）：只含不需要调用图的四节；触发配置、到达路径、运行时开关、观测点、前置状态入口、平台需求没有生成"}


def class_block(r):
    try:
        import wire as Wm
        obs = Wm.OBSERVE.get(r["check3"])
    except Exception:                                        # noqa: BLE001
        obs = None
    return {"类别": r["check"], "原三类": r["check3"], "子情形": r["case"], "对应程度": r["corr"], "预期方向": r["dir_expected"],
            "实测方向": r["dir_measured"], "方向说明": r["dir_note"], "方向证据": (r.get("dir_evidence") or [])[:3],
            "规则": r["rule_id"], "行键": r["row_key"], "按类的观察要点": obs}


def s_cards(c):
    import taskcard3 as T3
    T = T3.T
    rows = jload(step_dir(c, "cls2") / "table.json")["rows"]
    t4 = {r["no"]: r for r in jload(c.task4)["rows"]}
    recs = defaultdict(list)
    for b in T.BUILDS:
        for r in json.load(gzip.open(c.wv / f"rec_{b}.json.gz", "rt")):
            if r["kind"] in ("调用", "宏"):
                recs[r["iface"]].append(r)
    ec = ec_of(c)
    ord_hz = ord_hz_of(c.full)
    d = step_dir(c, "cards")
    cd = d / "cards"
    cd.mkdir(exist_ok=True)
    miss = []
    for r in rows:
        src_row = t4.get(r["no"])
        if src_row is None or (src_row["file"], src_row["line"], src_row["func"], src_row["engine"]) != (r["file"], r["line"], r["func"], r["engine"]):
            miss.append(r["no"])
            src_row = r                                       # official row (same evidence) when task4 has no such row
        card = light_card(src_row, recs, ec, ord_hz, c.full)
        card["分类"] = class_block(r)
        jdump(card, cd / f"{r['no']:05d}.json")
    jdump({"ec_status": ec["status"], "n_cards": len(rows), "not_from_task4": miss, "ord_sources": len(ord_hz)}, d / "cards_meta.json")
    print("cards", len(rows), "not_from_task4", miss[:10], "ec", ec["status"].get("state"))


# ------------------------------------------------------------------ 3 width chains (widthchain per-row, this version's records)
def s_wchain(c):
    import widthchain as WC
    WC.REC, WC.SRC, WC.REV = c.wv, c.src, c.full
    rows = jload(c.official / "table.json")["rows"]
    fmt = [r for r in rows if r["check"] == "资源格式不匹配"]
    B = {b: WC.Build(b) for b in (WC.NARROW,) + WC.WIDES}
    chains, ec = [], []
    for r in fmt:
        if r["engine"] == "EC":
            ec.append({"no": r["no"], "site": f'{r["file"]}:{r["line"]} {r["func"]}', "sig": r["sig"],
                       "evidence_builds": sorted({e.get("build") for e in r.get("evidence") or []}), "kept": True})
            continue
        f, ln, func, sig = r["file"], r["line"], r["func"], r["sig"]
        is_ret = "|return:" in sig
        out = {"no": r["no"], "site": f"{f}:{ln} {func}", "sig": sig}
        nb = B[WC.NARROW]
        if not nb.compiled(f, ln):
            out["narrow"] = {"located": False, "why": f"窄构建（{WC.NARROW}）未编入这一行（缺配置）"}
        else:
            out["narrow"] = WC.side_any(nb, f, ln, func, sig, is_ret)
        wb = next((b for b in WC.WIDES if B[b].compiled(f, ln)), None)
        if wb is None:
            out["wide"] = {"located": False, "why": "四个 64 位构建都未编入这一行"}
        else:
            out["wide"] = WC.side_any(B[wb], f, ln, func, sig, is_ret)
        v, why = WC.verdict(out["narrow"], out["wide"])
        out["verdict"], out["why"] = v, why
        sem = [x for x in out["narrow"].get("consumers", []) if x["kind"] in WC.SEMANTIC]
        out["observe"] = WC.OBSERVE.get(sem[0]["kind"]) if sem and v == "完整：候选" else None

        def same(sd):
            if not sd.get("located"):
                return True
            return all(x.get("build") == sd["build"] and x.get("unit") == sd["unit"] for x in sd.get("consumers", []))
        out["one_build_per_side"] = same(out["narrow"]) and same(out["wide"])
        chains.append(out)
        print("   ", r["no"], v, "|", why, flush=True)
    jdump({"rev": c.full, "narrow": WC.NARROW, "chains": chains, "ec_kept": ec}, step_dir(c, "wchain") / "chains.json")
    print("wchain", len(chains), dict(Counter(x["verdict"] for x in chains)))


# ------------------------------------------------------------------ 4 evid4
def s_evid4(c):
    import evid4 as E4
    E4.TABLE = step_dir(c, "cls2") / "table.json"
    E4.CARDS = step_dir(c, "cards") / "cards"
    E4.PROOF = c.proved
    E4.CHAINS = step_dir(c, "wchain") / "chains.json"
    t, rows = E4.build()
    jdump(dict(t, note=(t.get("note", "") + "；evid4_20261128 补四列：依赖操作、要求的状态、各架构的处理、路径保护"), rows=rows),
          step_dir(c, "evid4") / "table.json")
    print("evid4", len(rows), {col: dict(Counter(r[col]["状态"] for r in rows)) for col in E4.COLS})


# ------------------------------------------------------------------ 5 outfix
def outfix_mod(src):
    import outfix as OF
    OF.SRC = Path(src)
    OF.subprocess = GrepShim(src)
    OF.src_lines.__defaults__[0].clear()
    OF.git_resolver.__defaults__[0].clear()
    _fix = OF.fix_212
    OF.fix_212 = lambda r: _fix(r) if r["engine"] == "XA" else None        # criteria 一.5: C3 only for XA rows

    def outcome_of(no, content):                                           # criteria 一.5: no row numbers
        if "可达（" in content and "不可达" not in content:
            return "可能不满足"
        return "未知"
    OF.outcome_of = outcome_of
    return OF, _fix


def c3_generic(OF, fix, rows, cards, changes):
    """C3 for XA rows with line 0 other than the one outfix.build already handles (its row 212)"""
    for r in rows:
        if r["engine"] != "XA" or r["line"]:
            continue
        ln = fix(r)
        if not ln:
            continue
        no, card = r["no"], cards[r["no"]]
        changes.append({"no": no, "fix": "C3", "field": "line", "old": r["line"], "new": ln})
        r["line"] = ln
        r["sites"]["report"]["line"] = ln
        old_rep = card["定位"]["report"]
        card["定位"]["report"] = f"{r['file']}:{ln} {r['func']}"
        card["位置"] = r["sites"]
        changes.append({"no": no, "fix": "C3", "field": "card.定位.report", "old": old_rep, "new": card["定位"]["report"]})


def s_outfix(c):
    OF, fix = outfix_mod(c.src)
    rows = jload(step_dir(c, "evid4") / "table.json")
    cards = {r["no"]: jload(step_dir(c, "cards") / "cards" / f"{r['no']:05d}.json") for r in rows["rows"]}
    new, ncards, changes, deliver = OF.build(rows["rows"], cards)
    c3_generic(OF, fix, new, ncards, changes)
    d = step_dir(c, "outfix")
    meta = {k: v for k, v in rows.items() if k != "rows"}
    meta["note"] = rows.get("note", "") + "；outfix_20261201 改正 C1 交换格式文字、C2 接口提升文字、C3 行号，加 sites/properties/path/dir_scan"
    jdump(dict(meta, rows=new), d / "table.json")
    for no, card in ncards.items():
        jdump(card, d / "cards" / f"{no:05d}.json")
    jdump(changes, d / "changes.json")
    jdump(deliver, d / "deliverable.json")
    print("outfix", len(new), Counter(x["fix"] for x in changes), "deliverable", sum(x["deliverable"] for x in deliver))


# ------------------------------------------------------------------ 6 perbuild
SWAPOPS_INC, SWAP_INC = "#include <linux/swapops.h>", "#include <linux/swap.h>"


def add_swap_h(src):
    """amendment 2: older swapops.h does not include swap.h itself; insert it right before swapops.h"""
    lines = src.split("\n")
    if SWAP_INC in lines or SWAPOPS_INC not in lines:
        return src
    i = lines.index(SWAPOPS_INC)
    return "\n".join(lines[:i] + [SWAP_INC] + lines[i:])


FAILED_KINDS = {}                         # amendment 3: build -> iface__mod -> kinds without .ll


def split_probe(src):
    """amendment 3: one file per input kind = head + (#if / int probe__k / #endif) + foot, code unchanged"""
    lines = src.rstrip("\n").split("\n")
    idx = [i for i, l in enumerate(lines) if l.startswith("int probe__")]
    if not idx:
        return {}
    head, foot = lines[:idx[0] - 1], lines[idx[-1] + 2:]
    out = {}
    for i in idx:
        if not (lines[i - 1].startswith("#if ") and lines[i + 1] == "#endif"):
            raise ValueError("unexpected probe layout")
        k = re.match(r"int probe__(\w+)\(", lines[i]).group(1)
        out[k] = "\n".join(head + lines[i - 1:i + 2] + foot) + "\n"
    return out


def merge_parts(PB, m, parts):
    """amendment 3: read each kind's .ll with the original read_ir and merge; unavailable only when none compiled"""
    res, failed = {}, {}
    for name, fns in parts.items():
        iface, mod = name.split("__")
        got, ok_any = {}, False
        for fn in fns:
            ll = m / f"{fn}.ll"
            if ll.exists():
                ok_any = True
                got.update(PB.read_ir(ll.read_text(errors="replace")))
            else:
                failed.setdefault(name, []).append(fn.rsplit("__", 1)[1])
        res.setdefault(iface, {})[mod] = got if ok_any else "unavailable"
    return res, failed


def run_build_split(PB, build, ifaces):
    """amendment 3: perbuild.run_build with one probe file per input kind (same make command and flags)"""
    t = PB.TROOT / PB.TREES[build]
    m = PB.W / build
    PB.shutil.rmtree(m, ignore_errors=True)
    m.mkdir(parents=True)
    names, parts = [], {}
    for iface, dom in ifaces.items():
        for name, src in PB.probe_sources(iface, dom).items():
            for k, s in split_probe(src).items():
                fn = f"{name}__{k}"
                (m / f"{fn}.c").write_text(s)
                names.append(fn)
                parts.setdefault(name, []).append(fn)
            if not split_probe(src):
                parts.setdefault(name, [])
    (m / "Kbuild").write_text("obj-m := " + " ".join(f"{n}.o" for n in names) + "\nccflags-y += -Wno-missing-prototypes -Wno-error\n")
    cmd = ["make", "-C", str(t / "src"), f"O={t / 'out'}", f"ARCH={build}", "LLVM=1", f"M={m}", "-k", "-j8"] + [f"{n}.ll" for n in names]
    log = PB.subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    (m / "build.log").write_text(log.stdout + log.stderr)
    res, failed = merge_parts(PB, m, parts)
    FAILED_KINDS[build] = failed
    return build, res


def perbuild_mod(c):
    import perbuild as PB
    if not hasattr(PB, "_orig_probe_sources"):
        PB._orig_probe_sources = PB.probe_sources
        PB.probe_sources = lambda iface, dom: {n: add_swap_h(s) for n, s in PB._orig_probe_sources(iface, dom).items()}
        PB._orig_run_build = PB.run_build
        PB.run_build = lambda build, ifaces: run_build_split(PB, build, ifaces)
    PB.TREES = {b: c.trees[b].name for b in BUILDS5}
    PB.TROOT = c.trees["riscv"].parent
    PB.W = c.probe
    return PB


def s_perbuild(c):
    PB = perbuild_mod(c)
    t = jload(step_dir(c, "outfix") / "table.json")
    rows = t["rows"]
    ifaces = {}
    for r in rows:
        if r["engine"] in ("P1", "XV"):
            ifaces[PB.leaf_of(r)] = r["properties"][0]["predicate"]
    enc = {}
    with ThreadPoolExecutor(5) as ex:
        for b, res in ex.map(lambda b: PB.run_build(b, ifaces), PB.TREES):
            enc[b] = res
            print(b, "unavailable", sum(1 for v in res.values() for x in v.values() if x == "unavailable"), flush=True)
    d = step_dir(c, "perbuild")
    jdump({"ifaces": ifaces, "enc": enc, "trees": PB.TREES, "probe_dir": str(PB.W), "failed_kinds": FAILED_KINDS}, d / "encoding.json")
    print("failed_kinds", {b: sum(len(v) for v in FAILED_KINDS.get(b, {}).values()) for b in BUILDS5}, flush=True)
    new, changes = [], []
    for r in rows:
        if r["engine"] in ("P1", "XV"):
            n = PB.build_row(r, enc)
            for k in ("properties", "各架构的处理"):
                changes.append({"no": r["no"], "field": k, "old": r[k], "new": n[k]})
            new.append(n)
        else:
            new.append(r)
    jdump(dict({k: v for k, v in t.items() if k != "rows"},
               note=t["note"] + "；perbuild_20261201 给 P1、XV 行加逐构建处理（主构建配置探针）、架构效果候选性质和按架构数排序", rows=new),
          d / "table.json")
    jdump(changes, d / "changes.json")
    byno = {r["no"]: r for r in new}
    for p in sorted((step_dir(c, "outfix") / "cards").glob("*.json")):
        card = jload(p)
        r = byno[card["no"]]
        if r.get("per_build"):
            card["候选性质"] = r["properties"]
            card["逐构建处理"] = r["per_build"]
        jdump(card, d / "cards" / p.name)
    print("perbuild", Counter(x["verdict"] for r in new for x in r.get("per_build") or []))


# ------------------------------------------------------------------ 7 pathall
def pathall_mod(src):
    import pathall as PA
    PC = PA.PC
    PC.ROOT[0] = str(src)
    PC.GITMODE[0] = True
    PC.subprocess = GrepShim(src)
    PC.parsed.cache_clear()
    PC.callers_of.cache_clear()
    return PA, PC


def s_pathall(c):
    PA, PC = pathall_mod(c.src)
    t = jload(step_dir(c, "perbuild") / "table.json")
    rows = t["rows"]
    todo = [r for r in rows if r["engine"] in ("P1", "XV")]
    res = {r["no"]: PC.run_row(r) for r in todo}
    d = step_dir(c, "pathall")
    jdump(res, d / "verdicts.json")
    new, changes = [], []
    for r in rows:
        if r["no"] in res:
            n = copy.deepcopy(r)
            v = res[r["no"]]
            n["path"] = dict(r["path"], outcome=PA.outcome_of(v["verdict"]),
                             check={"verdict": v["verdict"], "per": [{k: p.get(k) for k in ("token", "need", "value", "verdict", "stop", "why")}
                                                                     | {"trail": [(x["func"], x["file"], x["depth"]) for x in p.get("trail", [])][:8]}
                                                                     for p in v.get("per", [])], "rules": "pathchk_20261129（规则未改，层数 3）"})
            changes.append({"no": r["no"], "old": r["path"].get("outcome"), "new": n["path"]["outcome"], "verdict": v["verdict"]})
            new.append(n)
        else:
            new.append(r)
    jdump(dict({k: v for k, v in t.items() if k != "rows"},
               note=t["note"] + "；pathall_20261202 给 P1、XV 行做逐路径判断（pathchk 规则），path.outcome 写回", rows=new), d / "table.json")
    jdump(changes, d / "changes.json")
    byno = {r["no"]: r for r in new}
    for p in sorted((step_dir(c, "perbuild") / "cards").glob("*.json")):
        card = jload(p)
        if card["no"] in res:
            card["路径结论"] = byno[card["no"]]["path"]
        jdump(card, d / "cards" / p.name)
    print("pathall", Counter(x["new"] for x in changes), Counter(v["verdict"].split("（")[0] for v in res.values()))


# ------------------------------------------------------------------ 8 final
def s_final(c):
    d = step_dir(c, "pathall")
    t = jload(d / "table.json")
    rows = t["rows"]
    t["note"] += f"；anyverec3_20261202 任意版本入口（{c.mode}，轻量：不含 WS 和调用图各节）"
    t["rev"] = t.get("rev") or c.full
    jdump(t, c.out / "table.json")
    cd = c.out / "cards"
    cd.mkdir(exist_ok=True)
    for p in sorted((d / "cards").glob("*.json")):
        (cd / p.name).write_bytes(p.read_bytes())
    pri = [r["no"] for r in rows if r["engine"] in ("P1", "XV") and r["path"]["outcome"] == "未找到保护"
           and (r["properties"][0].get("n_need") or 0) > 0]
    md = [f"# 主表（{c.full[:12]}，{len(rows)} 行，anyverec3 {c.mode}）", "",
          "| 原号 | 类 | 引擎 | 位置 | 函数 | 路径结论 | n_need | 各架构的处理 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        nn = r["properties"][0].get("n_need") if r.get("per_build") else None
        md.append(f"| {r['no']} | {r['check']} | {r['engine']} | `{r['file']}:{r['line']}` | `{r['func']}` | {r['path']['outcome']} | "
                  f"{'' if nn is None else nn} | {r['各架构的处理']['状态']} |")
    md += ["", f"优先清单（未找到保护且 n_need > 0，{len(pri)} 行）：{', '.join(map(str, pri))}", ""]
    (c.out / "table.md").write_text("\n".join(md), encoding="utf-8")
    jdump({"priority_rows": pri, "outcomes": dict(Counter(r["path"]["outcome"] for r in rows)),
           "by_engine": dict(Counter(r["engine"] for r in rows))}, c.out / "summary.json")
    print("final", len(rows), "priority", len(pri))


# ------------------------------------------------------------------ G0 (criteria 二)
def g0():
    rows = []
    # 1 caller lookup: grep shim == git grep (order too)
    with tempfile.TemporaryDirectory(dir="/root/work") as t:
        t = Path(t)
        files = {"mm/a.c": "int foo(int x);\nstatic int bar(void) { return foo(1) + foo_bar(2); }\n/* foo */\n",
                 "mm/b.h": "#define foo(x) (x)\nint myfoo(void);\n", "include/linux/c.h": "static inline int baz(void) { return foo(3); }\n",
                 "Documentation/foo.txt": "foo(1)\n", "lib/z.c": "void q(void) { foo (4); }\n", "lib/a.c": "int foo2 = foo(5);\n"}
        for k, v in files.items():
            (t / k).parent.mkdir(parents=True, exist_ok=True)
            (t / k).write_text(v)
        subprocess.run(["git", "init", "-q", str(t)], check=True)
        subprocess.run(["git", "-C", str(t), "add", "-A"], check=True)
        ok1 = True
        for args in (["-n", "-w", "foo", "--", "*.c", "*.h"], ["-n", "-E", r"(^|[^A-Za-z0-9_])foo\s*\(", "--", "mm", "lib"],
                     ["-n", "-E", r"(^|[^A-Za-z0-9_])baz\s*\(", "--", "include", "mm", "lib", "kernel"]):
            want = subprocess.run(["git", "-C", str(t), "grep", *args], capture_output=True, text=True).stdout
            got = GrepShim(t).run(["git", "-C", str(t), "grep", *args]).stdout
            ok1 = ok1 and want == got and bool(want)
        rows.append(("调用方/定义查找：grep 替换和 git grep 输出相同（含顺序）", ok1))
    # 2 definition resolver on df: grep over the df riscv tree src == git grep over /root/repos/linux
    c = ctx("df")
    import outfix as OF0
    names = ["pmd_mkold", "pte_mkyoung", "pmdp_test_and_clear_young", "ptep_get", "pmd_present", "pte_swp_exclusive",
             "set_pte_at", "pmd_trans_huge", "pud_leaf", "pte_mkuffd_wp"]
    want = {}
    for n in names:
        for b in ("riscv", "arm64"):
            want[(n, b)] = OF0.git_resolver(n, b)
    OF, _ = outfix_mod(c.src)
    got = {(n, b): OF.git_resolver(n, b) for n in names for b in ("riscv", "arm64")}
    rows.append(("定义查找：df 上 10 个接口 × 2 个构建，grep 版本与原 git_resolver 相同", got == want and sum(map(len, want.values())) > 0))
    # 3 outcome_of without row numbers
    rows.append(("outcome_of 不看行号", OF.outcome_of(116, "守卫：x") == "未知" and OF.outcome_of(5, "可达（真实路径）") == "可能不满足"
                 and OF.outcome_of(5, "不可达（x）；可达（y）") == "未知"))
    # 4 generic C3
    with tempfile.TemporaryDirectory(dir="/root/work") as t:
        t = Path(t)
        (t / "arch/x").mkdir(parents=True)
        (t / "arch/x/p.c").write_text("int other(void)\n{\n\treturn 0;\n}\n\npud_t pudp_huge_get_and_clear_full(struct vm_area_struct *vma,\n"
                                      "\t\tunsigned long addr, pud_t *pudp, int full)\n{\n\tpud_t pud;\n\n"
                                      "\tVM_BUG_ON((pud_present(*pudp) && !pud_devmap(*pudp)) ||\n\t\t  !pud_present(*pudp));\n\treturn pud;\n}\n")
        OFt, fix = outfix_mod(t)
        xa = {"engine": "XA", "file": "arch/x/p.c", "func": "pudp_huge_get_and_clear_full", "line": 0}
        ok4 = OFt.fix_212(xa) == 11 and OFt.fix_212(dict(xa, engine="TLB")) is None and fix(dict(xa, func="other")) is None
        rws = [dict(xa, no=7, sites={"report": {"file": xa["file"], "line": 0, "func": xa["func"]}})]
        cds = {7: {"定位": {"report": "arch/x/p.c:0 pudp_huge_get_and_clear_full"}}}
        ch = []
        c3_generic(OFt, fix, rws, cds, ch)
        ok4 = ok4 and rws[0]["line"] == 11 and rws[0]["sites"]["report"]["line"] == 11 and cds[7]["定位"]["report"].endswith(":11 pudp_huge_get_and_clear_full") \
            and [x["field"] for x in ch] == ["line", "card.定位.report"]
    rows.append(("C3 推广到 XA 行号为 0 的行；非 XA、找不到都不改", ok4))
    outfix_mod(c.src)
    # 5 light cards
    ev = [{"build": "riscv", "F": "mm/m.c:10 f", "line": 12, "iface": "pmd_dirty", "bind": "arch/riscv/x.h:3", "guards": ["g1"]},
          {"build": "arm64", "F": "mm/m.c:10 f", "line": 12, "iface": "pmd_dirty", "bind": "arch/arm64/y.h:4", "guards": ["g2"]}]
    base = {"no": 1, "file": "mm/m.c", "line": 12, "func": "f", "resource": "r", "prop": "p", "ok_if": "o", "evidence": ev}
    ecd = {"devs": [{"key": "PT|x|f", "build": "arm_lpae", "majority": 1, "deviant": 0}], "builds": ["arm", "arm_lpae", "x86_64"]}
    ordz = {"PMD_ORDER": {"M": ["arm64-64k"], "avail": ["arm64-4k", "arm64-64k"], "bases": ["PMD_ORDER"]}}
    recs = {"pmd_mkinvalid": [{"F": {"file": "mm/c.c", "name": "g"}, "line": 30}]}
    p1 = light_card(dict(base, engine="P1", sig="pmd_dirty|*pmd"), recs, ecd, ordz, "X")
    xv = light_card(dict(base, engine="XV", sig="dom|pte_swp_exclusive|pte"), recs, ecd, ordz, "X")
    ecc = light_card(dict(base, engine="EC", func="pmd_mkinvalid", sig="EC|PT|pmd_mkinvalid|true→false|pmd_present|组合 10|构建 arm_lpae",
                          evidence=[]), recs, ecd, ordz, "X")
    od = light_card(dict(base, engine="ORD", sig="PMD_ORDER|"), recs, ecd, ordz, "X")
    cx = light_card(dict(base, engine="CTX", arch="riscv", sig="riscv"), recs, ecd, ordz, "X")
    tl = light_card(dict(base, engine="TLB", sig="T1a|riscv", evidence=[]), recs, ecd, ordz, "X")
    ok5 = (p1["前置状态"]["guards"] == ["g1", "g2"] and p1["定位"]["consumers"] == ["mm/m.c:12 f"] and p1["差分对照"]["bindings_differ"]
           and xv["前置状态"]["needs"].startswith("调用 pte_swp_exclusive") and ecc["差分对照"]["deviant"] == ["arm_lpae"]
           and ecc["差分对照"]["normal"] == ["arm", "x86_64"] and ecc["定位"]["consumers"] == ["mm/c.c:30 g"]
           and od["差分对照"]["deviant"] == ["arm64-64k"] and od["差分对照"]["normal"] == ["arm64-4k"] and cx["差分对照"]["deviant"] == ["riscv"]
           and tl["定位"]["consumers"] == ["mm/m.c:12 f"] and tl["前置状态"] == "需人工" and p1["定位"]["rev"] == "X"
           and set(p1) >= {"定位", "资源与性质", "前置状态", "差分对照"} and "到达路径" not in p1)
    rows.append(("轻量任务单：6 种引擎四节的取值来源对", ok5))
    # 6 version parameters
    fake = SimpleNamespace(full="f" * 40, r12="f" * 12, trees={b: TROOT / f"{'f' * 12}_{b}_{PROF[b]}" for b in BUILDS5},
                           probe=PROBE_ROOT / ("f" * 12), src=TROOT / f"{'f' * 12}_riscv_wide2" / "src")
    PB = perbuild_mod(fake)
    PA, PC = pathall_mod(fake.src)
    ok6 = (all(PB.TREES[b].startswith("f" * 12) for b in BUILDS5) and list(PB.TREES) == list(BUILDS5) and str(PB.W).endswith("f" * 12)
           and PC.ROOT[0] == str(fake.src) and isinstance(PC.subprocess, GrepShim)
           and c.wv == Path("/root/work/task4") and all(c.trees[b].name.startswith("df2908090cda_") for b in BUILDS5)
           and str(c.probe) != "/root/work/perbuild")
    rows.append(("版本参数：假版本的构建树、探针目录、ROOT；df 回归用 task4 和 df 主构建树", ok6))
    # 7 entry order
    sh = (HERE / "batch.sh").read_text()
    m = re.search(r'STEPS="([^"]+)"', sh)
    st = m.group(1).split() if m else []
    ok7 = bool(st) and st[-len(NEW_STEPS):] == list(NEW_STEPS) and "clean" not in st and sh.index("for s in $STEPS") < sh.index("clean >") \
        and "fail $s" in sh and "exit 1" in sh.split("fail()")[1].split("\n")[0]
    rows.append(("入口：新步骤都在 clean 之前，失败就停不 clean", ok7))
    pos = sh.find("export PYTHONHASHSEED=0")
    rows.append(("修订 1：入口在任何步骤前导出 PYTHONHASHSEED=0", 0 < pos < sh.index("python3 anyverec3.py")))
    # 9 amendment 2
    import perbuild as PB0
    ok9a = PB0.probe_sources is not PB0._orig_probe_sources
    n9 = 0
    for iface, dom in (("pte_write", "present"), ("pmd_dirty", "present"), ("pte_swp_soft_dirty", "swap_entry"), ("pmd_swp_soft_dirty", "swap_entry")):
        new, old = PB0.probe_sources(iface, dom), PB0._orig_probe_sources(iface, dom)
        ok9a = ok9a and list(new) == list(old) and len(new) > 0
        for n in new:
            nl, ol = new[n].split("\n"), old[n].split("\n")
            i = nl.index(SWAPOPS_INC)
            ok9a = ok9a and nl[i - 1] == SWAP_INC and nl[:i - 1] + nl[i:] == ol and nl.count(SWAP_INC) == 1
            n9 += 1
    ok9a = ok9a and add_swap_h("a\n" + SWAP_INC + "\n" + SWAPOPS_INC) == "a\n" + SWAP_INC + "\n" + SWAPOPS_INC and add_swap_h("x\ny") == "x\ny"
    rows.append((f"修订 2-9a：探针源码 swap.h 紧挨在 swapops.h 前，去掉后与原模板相同（{n9} 个源文件）", ok9a))
    gp = sh.find("anyverec3.py $R g2pre")
    ok9b = 0 < gp < sh.index("$R clean >") and "fail g2pre" in sh[gp:sh.index("$R clean >")]
    rows.append(("修订 2-9b：g2pre 在 clean 前，失败走 fail", ok9b))
    fb = sh.find("need_build=")
    ok9c = 0 < fb < sh.index("$KB get") and "out/.config ] || need_build=1" in sh and 'if [ $need_build = 1 ]' in sh
    rows.append(("修订 2-9c：FROM 续跑时树缺失先构建", ok9c))
    # 10 amendment 3
    ok10a, nf = True, 0
    for iface, dom in (("pte_write", "present"), ("pmd_dirty", "present"), ("pte_swp_soft_dirty", "swap_entry"), ("pmd_swp_soft_dirty", "swap_entry"),
                       ("pte_wrprotect", "present"), ("pmd_pfn", "present")):
        for n, src in PB0.probe_sources(iface, dom).items():
            sp = split_probe(src)
            lines = src.rstrip("\n").split("\n")
            idx = [i for i, l in enumerate(lines) if l.startswith("int probe__")]
            head, foot = lines[:idx[0] - 1], lines[idx[-1] + 2:]
            body = [x for k in sp for x in sp[k].rstrip("\n").split("\n")[len(head):len(head) + 3]]
            ok10a = ok10a and len(sp) == len(idx) and head + body + foot == lines \
                and all(s.count("int probe__") == 1 and s.startswith("\n".join(head)) for s in sp.values())
            nf += len(sp)
    rows.append((f"修订 3-10a：拆分可原样拼回、每文件恰好一个探针（{nf} 个文件）", ok10a))
    with tempfile.TemporaryDirectory(dir="/root/work") as t:
        t = Path(t)
        ir = "define dso_local i32 @probe__{k}() #0 {{\nentry:\n  ret i32 {v}\n}}\n"
        (t / "pte_x__plain__swap.ll").write_text(ir.format(k="swap", v=1))
        (t / "pte_x__plain__mig_r.ll").write_text(ir.format(k="mig_r", v=0))
        parts = {"pte_x__plain": ["pte_x__plain__swap", "pte_x__plain__mig_r", "pte_x__plain__dexcl"],
                 "pte_x__uf": ["pte_x__uf__swap", "pte_x__uf__mig_r"]}
        res, failed = merge_parts(PB0, t, parts)
        ok10b = (res == {"pte_x": {"plain": {"swap": 1, "mig_r": 0}, "uf": "unavailable"}}
                 and failed == {"pte_x__plain": ["dexcl"], "pte_x__uf": ["swap", "mig_r"]})
    rows.append(("修订 3-10b：合并只取编出来的种类，缺的记 failed；全缺才 unavailable", ok10b))
    rows.append(("修订 3-10c：perbuild_mod 装上拆分版 run_build", PB0.run_build is not PB0._orig_run_build
                 and PB0.run_build.__code__.co_names.count("run_build_split") == 1))
    r6, r5, rx = g2_ref("6617da8fb565"), g2_ref("5c7388bcd59d"), g2_ref("000000000000")
    rows.append(("修订 4-11：G2b 参照表 6617 用 anyverec2、5c7388 用 evalec2、没跑过的版本无参照",
                 r6 is not None and r6.relative_to(CT).parts[0] == "anyverec2_20261201"
                 and r5 is not None and r5.relative_to(CT).parts[0] == "evalec2_20261130" and rx is None))
    ok = all(v for _, v in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    save("G0", {"pass": ok, "rows": [{"name": n, "ok": bool(v)} for n, v in rows]})
    print("G0", ok)
    if not ok:
        sys.exit(1)


# ------------------------------------------------------------------ G1 df regression (criteria 三)
CARD_SECTIONS = ("定位", "资源与性质", "前置状态", "差分对照")
D1_ROWS = (116, 117)                     # pathchk/mark: human-checked “路径保护”


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).exists() else None


def tree_state(c):
    return {b: {f: sha(t / "out" / f) for f in (".config", "vmlinux")} for b, t in c.trees.items()}


def git(*a):
    return subprocess.run(["git", "-C", "/root/repos/linux", *a], capture_output=True, text=True).stdout.strip()


def g1_run():
    """runs the eight steps in df mode with the environment checks around them"""
    c = ctx("df")
    st0, h0, d0 = tree_state(c), git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    for s in NEW_STEPS:
        t0 = time.time()
        STEP[s](c)
        print(f"== df {s} {round(time.time() - t0)}s", flush=True)
    st1, h1, d1 = tree_state(c), git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    jdump({"tree_state": [st0, st1], "head": [h0, h1], "status": [d0, d1]}, c.out / "env.json")


def no_why(path, no):
    """amendment 1: path without check.per[*].why (D2) and, for the D1 rows, without evidence_level"""
    p = copy.deepcopy(path)
    if no in D1_ROWS:
        p.pop("evidence_level", None)
    for x in (p.get("check") or {}).get("per", []):
        x.pop("why", None)
    return p


def g1():
    c = ctx("df")
    new = jload(c.out / "table.json")["rows"]
    main = [r for r in jload(MAIN / "table.json")["rows"] if r["engine"] != "WS"]
    res = {}
    res["G1a"] = {"rows": [len(new), len(main)], "pass": len(new) == len(main) == 223
                  and [(r["no"], r["row_key"]) for r in new] == [(r["no"], r["row_key"]) for r in main]}
    diffs, declared = [], []
    for a, b in zip(new, main):
        for k in sorted(set(a) | set(b)):
            if a.get(k) == b.get(k):
                continue
            if k == "path" and isinstance(a[k], dict) and isinstance(b[k], dict) and no_why(a[k], a["no"]) == no_why(b[k], a["no"]):
                if a["no"] in D1_ROWS and a[k].get("evidence_level") != b[k].get("evidence_level"):
                    declared.append([a["no"], "path.evidence_level", a[k].get("evidence_level"), b[k].get("evidence_level")])
                wa = [p.get("why") for p in (a[k].get("check") or {}).get("per", [])]
                wb = [p.get("why") for p in (b[k].get("check") or {}).get("per", [])]
                if wa != wb:                                   # amendment 1 D2
                    declared.append([a["no"], "D2 path.check.per.why", wa, wb])
                continue
            if k == "路径保护" and a["no"] in D1_ROWS:
                declared.append([a["no"], k, a[k]["状态"], b[k]["状态"]])
                continue
            sub = sorted(x for x in set(a[k]) | set(b[k]) if a[k].get(x) != b[k].get(x)) if isinstance(a.get(k), dict) and isinstance(b.get(k), dict) else None
            diffs.append({"no": a["no"], "engine": a["engine"], "field": k, "sub": sub, "new": str(a.get(k))[:400], "main": str(b.get(k))[:400]})
    res["G1b"] = {"undeclared": len(diffs), "by_field": dict(Counter(x["field"] for x in diffs)),
                  "by_engine": dict(Counter(x["engine"] for x in diffs)), "declared_D1": declared, "first": diffs[:30], "pass": not diffs}
    jdump(diffs, c.out / "g1_diffs.json")
    cdiff, cls_diff = [], []
    for r in new:
        a = jload(c.out / "cards" / f"{r['no']:05d}.json")
        b = jload(MAIN / "cards" / f"{r['no']:05d}.json")
        for s in CARD_SECTIONS:
            if a.get(s) != b.get(s):
                cdiff.append({"no": r["no"], "section": s, "sub": sorted(x for x in set(a[s]) | set(b[s]) if a[s].get(x) != b[s].get(x))
                              if isinstance(a.get(s), dict) and isinstance(b.get(s), dict) else None})
        ca, cb = dict(a.get("分类") or {}), dict(b.get("分类") or {})
        if ca != cb:
            cls_diff.append([r["no"], sorted(x for x in set(ca) | set(cb) if ca.get(x) != cb.get(x))])
    res["G1c"] = {"cards": len(new), "section_diffs": len(cdiff), "by_section": dict(Counter(x["section"] for x in cdiff)), "first": cdiff[:20],
                  "report_class_block_diffs": cls_diff[:10], "n_class_block_diffs": len(cls_diff), "pass": not cdiff}
    env = jload(c.out / "env.json")
    res["G1d"] = {**env, "pass": env["head"][0] == env["head"][1] == "df2908090cda" and env["status"] == [0, 0]
                  and env["tree_state"][0] == env["tree_state"][1]}
    res["G1_pass"] = all(res[k]["pass"] for k in ("G1a", "G1b", "G1c", "G1d"))
    for k, v in res.items():
        save(k, v)
    print(json.dumps({k: (v if k != "G1b" else {x: y for x, y in v.items() if x != "first"}) for k, v in res.items()}, ensure_ascii=False)[:4000])


# ------------------------------------------------------------------ G2 (criteria 四)
def g2_ref(r12):
    """amendment 4: the G2b reference official table (anyverec2 first, then evalec2; None when neither ran r12)."""
    for d in ("anyverec2_20261201", "evalec2_20261130"):
        p = CT / d / "out" / r12 / "official" / "out" / "table.json"
        if p.exists():
            return p
    return None


def g2(rev, pre=False):
    c = ctx(rev)
    res = {}
    times = jload(c.out / "times.json") if (c.out / "times.json").exists() else {}
    gone = [str(t) for t in c.trees.values() if t.exists()]
    res["G2a"] = {"steps_timed": times, "trees_left": gone, "clean": jload(c.out / "clean.json") if (c.out / "clean.json").exists() else None,
                  "pass": all(s in times for s in ("official",) + NEW_STEPS + ("clean",)) and not gone}
    ref = g2_ref(c.r12)                       # amendment 4: evalec2 when anyverec2 never ran this version
    KEY = ("engine", "file", "line", "func", "sig")
    a = jload(c.official / "table.json")["rows"]
    if ref is None:
        res["G2b"] = {"ref": "无参照", "rows": [len(a), None], "pass": False}
    else:
        b = jload(ref)["rows"]
        res["G2b"] = {"ref": str(ref.relative_to(CT)), "rows": [len(a), len(b)],
                      "by_engine_same": Counter(r["engine"] for r in a) == Counter(r["engine"] for r in b),
                      "keys_same": Counter(tuple(r.get(k) for k in KEY) for r in a) == Counter(tuple(r.get(k) for k in KEY) for r in b)}
        res["G2b"]["pass"] = len(a) == len(b) and res["G2b"]["by_engine_same"] and res["G2b"]["keys_same"]
    rows = jload(c.out / "table.json")["rows"]
    bad = []
    OUTC = {"已证明满足", "未找到保护", "可能不满足", "未知", "不适用"}
    for r in rows:
        why = []
        if r.get("check") not in ("类型或位宽失配", "资源状态失配") or not r.get("check3"):
            why.append("check")
        for col in ("依赖操作", "要求的状态", "各架构的处理", "路径保护"):
            x = r.get(col) or {}
            if x.get("状态") not in ("有", "部分", "缺") or not x.get("内容"):
                why.append(col)
        for k in ("sites", "properties", "path"):
            if not r.get(k):
                why.append(k)
        if "dir_scan" not in r:
            why.append("dir_scan")
        if (r.get("path") or {}).get("outcome") not in OUTC:
            why.append("path.outcome")
        if r["engine"] in ("P1", "XV"):
            pb = r.get("per_build") or []
            if len(pb) != 5 or any(x.get("verdict") not in ("实证", "未知", "不适用") or not x.get("why") for x in pb):
                why.append("per_build")
            if not r["path"].get("check"):
                why.append("path.check")
        if why:
            bad.append([r["no"], why])
    res["G2c"] = {"rows": len(rows), "bad": bad[:30], "n_bad": len(bad), "pass": not bad and len(rows) == len(a)}
    pv = [r for r in rows if r["engine"] in ("P1", "XV")]
    shi = {b: sum(1 for r in pv for x in r["per_build"] if x["build"] == b and x["verdict"] == "实证") for b in BUILDS5}
    ver = jload(step_dir(c, "pathall") / "verdicts.json")
    nofn = sorted(int(k) for k, v in ver.items() if v.get("stop") == "找不到函数")
    nocons = []
    for r in rows:
        card = jload(c.out / "cards" / f"{r['no']:05d}.json")
        if r.get("evidence") and not card["定位"]["consumers"]:
            nocons.append(r["no"])
    res["G2d"] = {"shizheng_per_build": shi, "pathchk_no_function": nofn, "n_pv": len(pv), "no_consumers_with_evidence": nocons,
                  "pass": all(v > 0 for v in shi.values()) and len(nofn) <= 0.1 * len(pv) and not nocons}
    if pre:                                   # amendment 2: G2b/c/d before clean, trees kept on failure
        pr = {k: res[k] for k in ("G2b", "G2c", "G2d")}
        pr["pass"] = all(v["pass"] for v in pr.values())
        save(f"G2pre_{c.r12}", pr)
        print(json.dumps(pr, ensure_ascii=False)[:3000])
        print("G2pre", pr["pass"])
        if not pr["pass"]:
            sys.exit(1)
        return
    g3 =jload(HERE / "g3.json") if (HERE / "g3.json").exists() else []
    last = g3[-1] if g3 else {}
    res["G2e"] = {"last_g3": last, "pass": bool(last.get("pass"))}
    res["G2_pass"] = all(res[k]["pass"] for k in ("G2a", "G2b", "G2c", "G2d", "G2e"))
    # report only
    main = {(r["engine"], PB_leaf(r)): r for r in jload(MAIN / "table.json")["rows"] if r["engine"] in ("P1", "XV")}
    same_if, diff_if = 0, []
    seen = set()
    for r in pv:
        k = (r["engine"], PB_leaf(r))
        if k in main and k not in seen:
            seen.add(k)
            va = {x["build"]: (x["verdict"], tuple(x.get("bad") or [])) for x in r["per_build"] if x["verdict"] == "实证"}
            vb = {x["build"]: (x["verdict"], tuple(x.get("bad") or [])) for x in main[k]["per_build"] if x["verdict"] == "实证"}
            common = set(va) & set(vb)
            if all(va[b] == vb[b] for b in common):
                same_if += 1
            else:
                diff_if.append([k[1], sorted(b for b in common if va[b] != vb[b])])
    outfix_ch = jload(step_dir(c, "outfix") / "changes.json")
    res["report"] = {"outcomes": dict(Counter(r["path"]["outcome"] for r in rows)),
                     "outcome_x_n_need": dict(Counter(f"{r['path']['outcome']}|n_need>0={(r['properties'][0].get('n_need') or 0) > 0}" for r in pv)),
                     "priority_rows": jload(c.out / "summary.json")["priority_rows"],
                     "per_build_verdicts": dict(Counter(x["verdict"] for r in pv for x in r["per_build"])),
                     "evidence_cols": {col: dict(Counter(r[col]["状态"] for r in rows)) for col in ("依赖操作", "要求的状态", "各架构的处理", "路径保护")},
                     "check": dict(Counter(r["check"] for r in rows)),
                     "c3": [x for x in outfix_ch if x["fix"] == "C3"], "outfix_fixes": dict(Counter(x["fix"] for x in outfix_ch)),
                     "vs_df_same_interface": {"same": same_if, "differ": diff_if}}
    for k, v in res.items():
        save(f"{k}_{c.r12}" if k.startswith("G2") or k == "report" else k, v)
    print(json.dumps(res, ensure_ascii=False)[:5000])


def PB_leaf(r):
    s = r["sig"].split("|")
    return s[0] if r["engine"] == "P1" else (s[1] if s[0] == "dom" else s[2])


def save(key, val):
    p = HERE / "result.json"
    r = jload(p) if p.exists() else {}
    r[key] = val
    jdump(r, p)


STEP = {"cls2": s_cls2, "cards": s_cards, "wchain": s_wchain, "evid4": s_evid4, "outfix": s_outfix, "perbuild": s_perbuild,
        "pathall": s_pathall, "final": s_final}

if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "-":
        {"g0": g0, "g3": AE.g3}[a[1]]()
        sys.exit(0)
    if a[0] == "df":
        {"g1run": g1_run, "g1": g1, **{k: (lambda f: (lambda: f(ctx("df"))))(f) for k, f in STEP.items()}}[a[1]]()
        sys.exit(0)
    if a[1] in ("g2check", "g2pre"):
        g2(a[0], pre=a[1] == "g2pre")
        sys.exit(0)
    v = AV.Ver(a[0])
    AV.CURRENT[0] = v
    t0 = time.time()
    step = a[1]
    if step in STEP:
        STEP[step](ctx(a[0]))
    elif step == "bres":
        AV.bres(v, 12)
    else:
        {"caches": AR2.caches, "oldtable": A2.oldtable, "segA": A2.segA, "t3": AV.t3, "task4": AV.task4, "wire": A2.wire,
         "prove": A2.prove, "official": A2.official, "ecscore": AE.ecscore, "g2": A2.g2, "clean": A2.clean}[step](v)
    AV.log_time(v, step, t0)
