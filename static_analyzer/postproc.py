"""Parameterized post-processing pipeline (cls2 -> evid4 -> outfix -> perbuild -> pathall -> priority).

Self-contained convergence of the post-processing stages without cross-round
monkey-patching, global mutable paths, or symlink shadow directories.
"""
import copy
import re
import shutil
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import textutil as TU

# ------------------------------------------------------------------ 1. cls2 (3-class -> 2-class)
S1 = "类型或位宽失配"
S2 = "资源状态失配"
CLASSES2 = (S1, S2)
CLASS_MAP = {"资源格式不匹配": S1, "资源检查缺失": S2, "资源更新缺失": S2}


def cls2_map_row(r):
    n = dict(r)
    n["check3"] = r["check"]
    n["check"] = CLASS_MAP.get(r["check"], r["check"])
    return n


def cls2_map_table(table):
    rows = [cls2_map_row(r) for r in table["rows"]]
    meta = {k: v for k, v in table.items() if k not in ("rows", "classification")}
    return dict(meta, classification="两类（类型或位宽失配 / 资源状态失配），check3 保留三类（cls2_20261128）", rows=rows)


# ------------------------------------------------------------------ 2. evid4 (four evidence columns)
EVID_COLS = ("依赖操作", "要求的状态", "各架构的处理", "路径保护")
SRC_OF = {
    "WT": "类型预定义（位宽）", "P1": "类型预定义（接口定义域）", "XV": "类型预定义（接口定义域）",
    "TLB": "类型预定义（刷新）", "CTX": "类型预定义（上下文）", "ORD": "接收方用法（页缓存上限）",
    "XA": "接收方用法（架构实现里的断言）", "EC": "多数架构", "WK": "多数架构（默认实现的效果）",
}
EVID_SEMANTIC = {"比较", "真值判断", "累加", "下标", "传出"}


def _col(state, text, src):
    return {"状态": state, "内容": text, "来源": src}


def _iface_of_evid4(r):
    p = r["sig"].split("|")
    return p[0] if r["engine"] == "P1" else (p[1] if len(p) > 1 else "")


def evid4_row(r, card, chain, proof_idx):
    e = r["engine"]
    cons = (card.get("定位") or {}).get("consumers") or []
    # 依赖操作
    if e == "WT":
        if chain is None:
            dep = _col("缺", "没有这一行的截断使用链", "widthchain")
        else:
            N = chain["narrow"]
            sem = [c for c in N.get("consumers", []) if c["kind"] in EVID_SEMANTIC]
            if chain["verdict"].startswith("完整") and (sem or chain["verdict"] == "完整：反证"):
                cs = sem or N.get("consumers", [])
                txt = "；".join(
                    f"{c['kind']} `{c['file']}:{c['line']}` {c.get('text') or c.get('why', '')}"
                    + (f"（{c['via']}）" if c.get("via") else "")
                    for c in cs[:3]
                )
                dep = _col("有", txt or chain["why"], "widthchain 窄构建（arm）")
            else:
                dep = _col("部分", f"断点：{chain['why']}", "widthchain")
    elif not cons:
        dep = _col("缺", "任务单没有消费点", "任务单 定位")
    else:
        where = "；".join(cons[:3]) + (f" 等 {len(cons)} 处" if len(cons) > 3 else "")
        ifc = _iface_of_evid4(r)
        if e in ("P1", "XV"):
            dep = _col("有", f"在 {where} 调用 {ifc or '该接口'}()，它只对 present 项有定义", "任务单 定位")
        elif e == "ORD":
            dep = _col("有", f"在 {where} 使用这个由页大小派生的阶数或大小（引擎要求它不超过页缓存上限）", "任务单 定位")
        elif e == "EC":
            dep = _col("有", f"公共代码在 {where} 使用这个接口处理后的页表项", "任务单 定位（EC 公共消费者）")
        elif e == "XA":
            dep = _col("有", f"公共调用方在 {where} 调用架构实现（实现里有断言）", "任务单 定位")
        elif e == "CTX":
            dep = _col("有", f"在 {where} 的上下文里调用架构钩子", "任务单 定位")
        elif e == "TLB":
            dep = _col("部分", f"改动发生在 {where}；改动后的映射在哪里被使用没有追", "任务单 定位")
        elif e == "WK":
            dep = _col("部分", f"在 {where} 调用覆盖实现；默认效果被谁依赖没有追", "任务单 定位")
        else:
            dep = _col("缺", f"引擎 {e} 没有规则", "—")

    # 要求的状态
    prop = r.get("prop") or ""
    req = _col("有" if prop else "缺", prop or "主表没有性质", SRC_OF.get(e, "—"))

    # 各架构的处理
    if e == "WT":
        if chain is None:
            horiz = _col("缺", "没有截断使用链", "widthchain")
        else:
            N, Wd = chain["narrow"], chain["wide"]
            if N.get("located") and Wd.get("located"):
                horiz = _col(
                    "有",
                    f"arm（32 位）：{N['src_type']} → {N['dst_type']}，{'窄化' if N.get('narrow') else '不窄化'}；"
                    f"{Wd['build']}：{Wd['src_type']} → {Wd['dst_type']}，{'窄化' if Wd.get('narrow') else '不窄化'}",
                    "widthchain 两侧",
                )
            else:
                miss = N.get("why") if not N.get("located") else Wd.get("why")
                horiz = _col("部分", f"只定位到一侧：{miss}", "widthchain")
    else:
        dif = card.get("差分对照")
        if isinstance(dif, dict):
            dv = dif.get("deviant")
            if isinstance(dv, list):
                horiz = _col("有", f"偏离：{', '.join(dv)}；正常：{', '.join(dif.get('normal') or [])}", f"任务单 差分对照（{dif.get('source', '')}）")
            else:
                b = dif.get("bindings") or {}
                bt = "；".join(f"{k}: {', '.join(v)}" for k, v in b.items())
                if dif.get("bindings_differ"):
                    horiz = _col("部分", f"各构建绑定的实现不同（{bt}）；没判断哪个架构出错", "任务单 差分对照")
                elif b:
                    horiz = _col("部分", f"各构建绑定同一实现（{bt}）；5 个构建里看不出差异", "任务单 差分对照")
                else:
                    horiz = _col("缺", "任务单没有差分对照", "任务单")
        else:
            horiz = _col("缺", "任务单没有差分对照", "任务单")

    # 路径保护
    gs = []
    for ev in r.get("evidence") or []:
        for x in ev.get("guards") or []:
            if x not in [y.split("：", 1)[-1] for y in gs]:
                gs.append(f"{ev.get('build')}：{x}")
    pre = card.get("前置状态")
    if isinstance(pre, dict):
        for x in pre.get("guards") or []:
            if x not in [y.split("：", 1)[-1] for y in gs]:
                gs.append(f"任务单：{x}")
    gl = "；".join(gs[:6]) + (f" 等 {len(gs)} 条" if len(gs) > 6 else "") if gs else "边界处没有记到守卫"
    if e in ("P1", "XV"):
        pf = proof_idx.get((e, r["file"], r["func"], r["line"], _iface_of_evid4(r)))
        if pf is not None:
            prot = _col("有", f"守卫：{gl}。补证层没证出：{pf['proof'].get('why', '')}", "边界证据守卫 + p1xvprove")
        else:
            prot = _col("部分", f"守卫：{gl}。不在补证范围（{r['sig'].split('|')[0]}）；充分性只按引擎规则判", "边界证据守卫")
    elif e == "WT" and chain is not None and chain["narrow"].get("located"):
        N = chain["narrow"]
        ub = N.get("upper_bound")
        rv = N.get("reach") or {}
        s = f"守卫：{gl}。可达性：{rv.get('verdict', '—')}（{rv.get('why', '')}）" + (f"；上界检查 {ub['file']}:{ub['line']}" if ub else "")
        prot = _col("有", s, "边界证据守卫 + widthchain")
    else:
        prot = _col("部分", f"守卫：{gl}。充分性只按引擎规则判（判为未受保护），没做路径或数值分析", "边界证据守卫 + 引擎规则")

    n = dict(r)
    n["依赖操作"] = dep
    n["要求的状态"] = req
    n["各架构的处理"] = horiz
    n["路径保护"] = prot
    return n


def evid4_enrich(rows, cards, proved_list, chains_list):
    proof_idx = {(x["engine"], x["key"][-4], x["key"][-3], x["key"][-2], x["key"][-1]): x for x in proved_list}
    chains_idx = {c["no"]: c for c in chains_list}
    return [evid4_row(r, cards[r["no"]], chains_idx.get(r["no"]), proof_idx) for r in rows]


# ------------------------------------------------------------------ 3. outfix (C1/C2/C3 + structured fields)
LOC_RE = re.compile(r"((?:[\w.+-]+/)+[\w.+-]+\.(?:c|h|S)):(\d+)(?:\s+([A-Za-z_]\w*))?")
PRESENT_TXT = "它只对 present 项有定义"
SWAP_TXT = "它只对交换格式项（非 present、非空）有定义"
EA_SWAP = "期望：调用时页表项是交换格式项（非 present、非空）；实际：引擎没找到保证这一点的判断"
PRED_MAP = {
    "P1": "present", "ORD": "order_le_pagecache_max", "WT": "fits_width", "WS": "fits_width",
    "EC": "majority_consistent", "TLB": "flushed_after_change", "WK": "default_effect_all_paths",
    "CTX": "no_ipi_wait_in_context", "XA": "arch_assumption_holds",
}
OP_MAP = {
    "ORD": "使用由页大小派生的阶数或大小", "EC": "使用接口处理后的页表项",
    "WT": "使用截断后的值", "WS": "使用截断后的值", "XA": "调用架构实现（实现里有断言）",
}
ARCHDIR_MAP = {"riscv": "arch/riscv", "x86_64": "arch/x86", "arm64": "arch/arm64", "arm": "arch/arm", "powerpc": "arch/powerpc"}
MAXDEPTH = 10
OUTFIX_SKIP = {
    "if", "for", "while", "switch", "return", "sizeof", "typeof", "__typeof__", "likely", "unlikely", "defined",
    "READ_ONCE", "WRITE_ONCE", "BUILD_BUG_ON", "VM_BUG_ON", "VM_WARN_ON", "VM_WARN_ON_ONCE", "WARN_ON", "WARN_ON_ONCE",
    "BUG_ON", "asm", "__asm__", "__asm", "volatile", "__volatile__", "asm_volatile_goto",
}
PT_TYPE = re.compile(r"\b(pte_t|pmd_t|pud_t|p4d_t|pgd_t)\b")


def extract_locs(text):
    out = []
    for m in LOC_RE.finditer(text or ""):
        d = {"file": m.group(1), "line": int(m.group(2)), "func": m.group(3)}
        if d not in out:
            out.append(d)
    return out


def body_range(lines, start):
    depth, opened = 0, None
    for i in range(start - 1, min(len(lines), start + 400)):
        s = re.sub(r"//.*|/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", "", lines[i])
        for ch in s:
            if ch == "{":
                depth += 1
                opened = opened or i + 1
            elif ch == "}" and opened:
                depth -= 1
                if depth == 0:
                    return opened, i + 1
        if opened is None and s.rstrip().endswith(";"):
            return None
    return None


def find_in_body(lines, start, pattern):
    r = body_range(lines, start)
    if not r:
        return None
    for i in range(r[0], r[1] + 1):
        if re.search(pattern, lines[i - 1]):
            return i
    return None


def call_pat(name):
    return r"(?<![\w])" + re.escape(name) + r"\s*\("


def is_swap_prop(prop):
    return "交换格式项" in prop


def outfix_outcome_of(no, content, proof_rows=(116, 117)):
    if no in proof_rows:
        return "已证明满足"
    if "可达（" in content and "不可达" not in content:
        return "可能不满足"
    return "未知"


def split_args_simple(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def paren_span(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return j
    return None


def def_shape(lines, line, name):
    if not lines or line < 1 or line > len(lines):
        return None
    t = lines[line - 1]
    m = re.match(r"\s*#\s*define\s+" + re.escape(name) + r"\(([^)]*)\)", t)
    if m:
        body, i = [], line
        while True:
            body.append((i, lines[i - 1]))
            if not lines[i - 1].rstrip().endswith("\\") or i >= len(lines):
                break
            i += 1
        return "macro", [p.strip() for p in m.group(1).split(",")], body, None
    r = body_range(lines, line)
    if not r:
        return None
    head = " ".join(lines[line - 1:r[0]])
    k = head.find(name)
    k = head.find("(", k)
    e = paren_span(head, k) if k >= 0 else None
    if e is None:
        return None
    plist = split_args_simple(head[k + 1:e])
    params = [re.findall(r"[A-Za-z_]\w*", p)[-1] if re.findall(r"[A-Za-z_]\w*", p) else "" for p in plist]
    return "func", params, [(i, lines[i - 1]) for i in range(r[0], r[1] + 1)], plist


def calls_in_body(body):
    text, starts = "", []
    for ln, t in body:
        starts.append((len(text), ln))
        text += re.sub(r"//.*", "", t) + "\n"
    out = []
    for m in re.finditer(r"([A-Za-z_]\w*)\s*\(", text):
        if m.group(1) in OUTFIX_SKIP:
            continue
        e = paren_span(text, m.end() - 1)
        if e is None:
            continue
        ln = max(l for off, l in starts if off <= m.start())
        out.append((m.group(1), split_args_simple(text[m.end():e]), ln))
    return out


def has_var(arg, var):
    return bool(var) and re.search(r"(?<![\w.>])" + re.escape(var) + r"(?!\w)", arg) is not None


def trace_lift(name, start, slot, inner, build, resolver, lines_of, depth=1, seen=None, macro_descend=False):
    seen = seen or set()
    if depth > MAXDEPTH:
        return None, "incomplete", f"超过 {MAXDEPTH} 层"
    if (name, build) in seen:
        return None, "absent", f"{name} 已在链上"
    cands = [start] if start and def_shape(lines_of(start[0]), start[1], name) else resolver(name, build)
    if not cands:
        return None, "incomplete", f"{name} 的定义没找到"
    sts, whys = [], []
    for f, ln in cands:
        shape = def_shape(lines_of(f) or [], ln, name) if (lines_of(f) or []) else None
        if not shape:
            sts.append("incomplete")
            whys.append(f"{name}（{f}:{ln}）不是定义")
            continue
        kind, params, body, plist = shape
        if any("BUILD_BUG(" in t for _, t in body):
            sts.append("absent")
            whys.append(f"{name}（{f}:{ln}）是 BUILD_BUG 空壳")
            continue
        var = params[slot] if slot < len(params) else None
        if not var:
            sts.append("incomplete")
            whys.append(f"{name}（{f}:{ln}）没有第 {slot + 1} 个参数")
            continue
        if plist is not None and depth > 1 and not PT_TYPE.search(plist[slot]):
            sts.append("absent")
            whys.append(f"{name}（{f}:{ln}）的形参 `{plist[slot].strip()}` 不是页表项类型")
            continue
        calls = calls_in_body(body)
        direct = [c for c in calls if c[0] == inner and any(has_var(a, var) for a in c[1])] or [c for c in calls if c[0] == inner]
        me = (name, f, ln)
        if direct:
            return [me, (inner, f, direct[0][2])], "found", None
        if kind == "macro" and depth > 1 and not macro_descend:
            sts.append("absent")
            whys.append(f"宏 {name}（{f}:{ln}）展开体里没有 {inner}")
            continue
        sub_st = []
        for callee, args, _cl in calls:
            if callee == name:
                continue
            idx = next((i for i, a in enumerate(args) if has_var(a, var)), None)
            if idx is None:
                continue
            sub, st, reason = trace_lift(callee, None, idx, inner, build, resolver, lines_of, depth + 1, seen | {(name, build)}, macro_descend)
            if sub:
                return [me] + sub, "found", None
            sub_st.append(st)
            whys.append(reason)
        if not sub_st:
            whys.append(f"{name}（{f}:{ln}）里 {var} 没再传给别的函数")
        sts.append("incomplete" if "incomplete" in sub_st else "absent")
    st = "incomplete" if "incomplete" in sts else "absent"
    return None, st, "；".join(dict.fromkeys(w for w in whys if w))


class OutfixContext:
    """Explicit per-source-tree resolver and line cache (no global state or git dependency)."""
    def __init__(self, src_root):
        self.src_root = Path(src_root)
        self._lines = {}
        self._defs = {}

    def lines_of(self, rel):
        if rel not in self._lines:
            p = self.src_root / rel
            self._lines[rel] = p.read_text(errors="replace").split("\n") if p.exists() else []
        return self._lines[rel]

    def resolve(self, name, build):
        key = (name, build)
        if key in self._defs:
            return self._defs[key]
        out = []
        for group in ([ARCHDIR_MAP[build]], ["include", "mm", "lib", "kernel"]):
            txt = TU.grep_like_git(self.src_root, ["-n", "-E", r"(^|[^A-Za-z0-9_])" + name + r"\s*\(", "--", *group])
            hits = []
            for l in txt.splitlines():
                f, ln, t = l.split(":", 2)
                if re.match(r"\s*#\s*define\s+" + re.escape(name) + r"\(", t) or (
                    re.match(r"[A-Za-z_]", t) and re.search(r"\b" + re.escape(name) + r"\s*\(", t)
                    and not t.rstrip().endswith(";") and not t.lstrip().startswith(("return", "if", "else"))
                ):
                    if def_shape(self.lines_of(f), int(ln), name):
                        hits.append((f, int(ln)))
            if hits:
                out = hits
                break
        self._defs[key] = out
        return out


def _ev_sites(r):
    seen, out = set(), []
    for e in r["evidence"]:
        ff = e["F"].split(" ", 1)[0].split(":")[0]
        fn = e["F"].split(" ", 1)[1] if " " in e["F"] else None
        k = (ff, e["line"])
        if k not in seen:
            seen.add(k)
            out.append({"file": ff, "line": e["line"], "func": fn, "op": f"调用 {e['iface']}()", "quality": "调用行（边界记录）"})
    return out


def _providers(r, card):
    out = {}
    for e in r["evidence"]:
        out.setdefault(e["build"], [])
        if e.get("bind") and e["bind"] not in out[e["build"]]:
            out[e["build"]].append(e["bind"])
    if not out:
        for b, v in (card.get("定位", {}).get("bindings") or {}).items():
            out[b] = list(v)
    if not out and r["engine"] == "EC":
        m = re.search(r"构建 (\S+)", r["sig"])
        out[m.group(1) if m else "?"] = [f"{r['file']}:{r['line']}"]
    return out


def lift_fix(r, resolver, lines_of):
    _, wrap_slot, inner, var = r["sig"].split("|")
    wrap, slot = wrap_slot.split("@")
    builds = {}
    for e in r["evidence"]:
        if e.get("iface") == wrap and e.get("bind") and e["build"] not in builds:
            f, l = e["bind"].split("（")[0].rsplit(":", 1)
            builds[e["build"]] = (f, int(l))
    if not builds:
        return None, "证据里没有包装的绑定", {}
    chains = {}
    for b, st in builds.items():
        ch, status, why = trace_lift(wrap, st, int(slot), inner, b, resolver, lines_of)
        chains[b] = {"chain": [list(x) for x in ch] if ch else None, "status": status, "reason": (why or "")[:600] or None}
    found = {b: c for b, c in chains.items() if c["chain"]}
    if not found:
        if all(c["status"] == "absent" for c in chains.values()):
            return None, (
                f"这几个构建（{'、'.join(chains)}）的实现都不调用 {inner}()：提升依据的是这些构建不走的实现，"
                f"前提在这些构建上不成立"
            ), chains
        return None, "所有构建都没追到：" + "；".join(f"{b} {c['status']} {c['reason']}" for b, c in chains.items()), chains
    dom = "交换格式项（非 present、非空）" if is_swap_prop(r["prop"]) else "present 项"
    groups = {}
    for b, c in chains.items():
        key = (
            " → ".join(f"{x[0]}（{x[1]}:{x[2]}）" for x in c["chain"][:-1]) + f" 在 {c['chain'][-1][1]}:{c['chain'][-1][2]} 调用 {inner}()"
            if c["chain"]
            else (f"实现里不调用 {inner}()" if c["status"] == "absent" else f"没追完（{(c['reason'] or '')[:120]}）")
        )
        groups.setdefault(key, []).append(b)
    text = (
        f"在 {r['file']}:{r['line']} {r['func']} 把 {var} 作第 {int(slot) + 1} 个参数传给包装 {wrap}()；"
        + "；".join(f"{'、'.join(bs)}：{k}" for k, bs in groups.items())
        + f"；{inner}() 只对 {dom}有定义"
    )
    uses = {}
    for b, c in found.items():
        last = c["chain"][-1]
        u = uses.setdefault((last[1], last[2]), {
            "file": last[1], "line": last[2], "func": c["chain"][-2][0], "op": f"调用 {inner}()",
            "quality": f"源码定位（逐层追，{len(c['chain']) - 1} 层）", "builds": [],
        })
        u["builds"].append(b)
    return text, list(uses.values()), chains


def fix_xa_line(r, lines_of):
    if r["engine"] != "XA":
        return None
    lines = lines_of(r["file"])
    start = next(
        (i + 1 for i, l in enumerate(lines)
         if re.match(r"\s*\w[\w\s\*]*\b" + re.escape(r["func"]) + r"\s*\(", l) and not l.rstrip().endswith(";")),
        None,
    )
    if not start:
        return None
    return find_in_body(lines, start, r"VM_BUG_ON\s*\(.*_present\s*\(")


def outfix_apply(rows, cards, src_root, *, proof_rows=(116, 117)):
    oc = OutfixContext(src_root)
    out_rows, out_cards, changes, deliver = [], {}, [], []
    for r0 in rows:
        r, card = copy.deepcopy(r0), copy.deepcopy(cards[r0["no"]])
        no, eng = r["no"], r["engine"]
        use, why, chains = [], None, None
        lifted_ok = False
        if eng == "XV" and r["rule_id"] == "XV-L":
            t, u, chains = lift_fix(r, oc.resolve, oc.lines_of)
            if t:
                changes.append({"no": no, "fix": "C2", "field": "依赖操作.内容", "old": r["依赖操作"]["内容"], "new": t})
                r["依赖操作"]["内容"] = t
                use, lifted_ok = u, True
            else:
                why = u
        if eng == "XV" and not lifted_ok and is_swap_prop(r["prop"]) and PRESENT_TXT in r["依赖操作"]["内容"]:
            t = r["依赖操作"]["内容"].replace(PRESENT_TXT, SWAP_TXT)
            changes.append({"no": no, "fix": "C1", "field": "依赖操作.内容", "old": r["依赖操作"]["内容"], "new": t})
            r["依赖操作"]["内容"] = t
        if eng == "XV" and is_swap_prop(r["prop"]):
            ea = card["资源与性质"].get("expected_actual", "")
            if "是 present 项" in ea:
                changes.append({"no": no, "fix": "C1", "field": "card.资源与性质.expected_actual", "old": ea, "new": EA_SWAP})
                card["资源与性质"]["expected_actual"] = EA_SWAP
        if eng == "XA" and not r["line"]:
            ln = fix_xa_line(r, oc.lines_of)
            if ln:
                changes.append({"no": no, "fix": "C3", "field": "line", "old": r["line"], "new": ln})
                r["line"] = ln
                old_rep = card["定位"]["report"]
                card["定位"]["report"] = f"{r['file']}:{ln} {r['func']}"
                changes.append({"no": no, "fix": "C3", "field": "card.定位.report", "old": old_rep, "new": card["定位"]["report"]})
        if eng in ("P1", "CTX") or (eng == "XV" and r["rule_id"] != "XV-L"):
            use = _ev_sites(r)
        elif eng in ("WT", "WS", "ORD", "EC", "XA"):
            cons = card.get("定位", {}).get("consumers") or []
            src = extract_locs("；".join(cons)) if eng in ("EC", "XA") and cons else extract_locs(r["依赖操作"]["内容"])
            q = "任务单消费者" if eng in ("EC", "XA") and cons else "依赖操作文字"
            use = [dict(d, op=OP_MAP[eng], quality=q + ("；常量使用行，没核实它受页缓存上限约束" if eng == "ORD" else "")) for d in src]
            if not use:
                why = "没有公共消费者证据" if eng == "EC" else "依赖操作里没有可定位的使用行"
        elif eng in ("TLB", "WK"):
            why = r["依赖操作"]["内容"].split("；")[-1]
        r["sites"] = {
            "report": {"file": r["file"], "line": r["line"], "func": r["func"]},
            "use": use,
            "use_missing": why if not use else None,
            "provider": _providers(r, card),
        }
        if chains is not None:
            r["sites"]["lift_chains"] = chains
        tag = r["要求的状态"]["来源"]
        kind = "类型模板" if tag.startswith("类型预定义") else "接收方用途" if tag.startswith("接收方用法") else (
            "架构效果" if tag.startswith("多数架构") else "其他"
        )
        pred = ("swap_entry" if is_swap_prop(r["prop"]) else "present") if eng == "XV" else PRED_MAP[eng]
        r["properties"] = [{
            "id": f"{no}.1", "text": r["prop"], "predicate": pred, "rank": 1, "n_support": None,
            "sources": [{"kind": kind, "tag": tag, "rule": r["rule_id"]}],
        }]
        r["path"] = {"evidence_level": r["路径保护"]["状态"], "outcome": outfix_outcome_of(no, r["路径保护"]["内容"], proof_rows=proof_rows)}
        r["dir_scan"] = r["dir_expected"] if eng == "WS" else None
        card["候选性质"] = r["properties"]
        card["位置"] = r["sites"]
        ok = bool(use) and bool(r["resource"]) and bool(r["properties"])
        deliver.append({"no": no, "engine": eng, "deliverable": ok, "gap": None if ok else (why or "缺使用点")})
        out_rows.append(r)
        out_cards[no] = card
    return out_rows, out_cards, changes, deliver


# ------------------------------------------------------------------ 4. perbuild (per-arch probes & voting)
BUILDS5 = ("riscv", "x86_64", "arm64", "arm", "powerpc")
P_PFN = "0x12345UL"
PTE_KINDS = {
    "swap": ("1", f"swp_entry_to_pte(swp_entry(0, {P_PFN}))"),
    "mig_r": ("IS_ENABLED(CONFIG_MIGRATION)", f"swp_entry_to_pte(make_readable_migration_entry({P_PFN}))"),
    "mig_re": ("IS_ENABLED(CONFIG_MIGRATION)", f"swp_entry_to_pte(make_readable_exclusive_migration_entry({P_PFN}))"),
    "mig_w": ("IS_ENABLED(CONFIG_MIGRATION)", f"swp_entry_to_pte(make_writable_migration_entry({P_PFN}))"),
    "dp_r": ("IS_ENABLED(CONFIG_DEVICE_PRIVATE)", f"swp_entry_to_pte(make_readable_device_private_entry({P_PFN}))"),
    "dp_w": ("IS_ENABLED(CONFIG_DEVICE_PRIVATE)", f"swp_entry_to_pte(make_writable_device_private_entry({P_PFN}))"),
    "dexcl": ("IS_ENABLED(CONFIG_DEVICE_PRIVATE)", f"swp_entry_to_pte(make_device_exclusive_entry({P_PFN}))"),
    "marker": ("1", "make_pte_marker(PTE_MARKER_UFFD_WP)"),
}
PMD_KINDS = {k: (c, e.replace("swp_entry_to_pte", "swp_entry_to_pmd")) for k, (c, e) in PTE_KINDS.items() if k.startswith(("mig", "dp"))}
PTE_MODS = {"plain": "", "sd": "pte_swp_mksoft_dirty", "ex": "pte_swp_mkexclusive", "uf": "pte_swp_mkuffd"}
PMD_MODS = {"plain": "", "sd": "pmd_swp_mksoft_dirty", "uf": "pmd_swp_mkuffd"}
HAS_PFN = {"mig_r", "mig_re", "mig_w", "dp_r", "dp_w", "dexcl"}
SWAP_OUT = {
    "pte": {
        "pres_k": ("1", f"pfn_pte({P_PFN}, PAGE_KERNEL)"),
        "pres_ro": ("defined(PAGE_READONLY)", f"pfn_pte({P_PFN}, PAGE_READONLY)"),
        "pres_kro": ("1", f"pfn_pte({P_PFN}, PAGE_KERNEL_RO)"),
        "none": ("1", "__pte(0)"),
    },
    "pmd": {
        "pres_k": ("1", f"pmd_mkhuge(pfn_pmd({P_PFN}, PAGE_KERNEL))"),
        "none": ("1", "__pmd(0)"),
    },
}
CATS = {
    "pres_k": "present 项", "pres_ro": "present 项", "pres_kro": "present 项", "none": "空项",
    "swap": "交换项", "mig_r": "迁移项", "mig_re": "迁移项", "mig_w": "迁移项",
    "dp_r": "device 项", "dp_w": "device 项", "dexcl": "device 项", "marker": "uffd 标记",
}


def is_modifier(iface):
    return bool(re.search(r"_mk|_clear_|wrprotect", iface))


def leaf_of(r):
    s = r["sig"].split("|")
    return s[0] if r["engine"] == "P1" else (s[1] if s[0] == "dom" else s[2])


def probe_sources(iface, domain, *, include_swap_h=True):
    level = iface.split("_")[0]
    out = {}
    if domain == "swap_entry":
        mods, kinds = {"plain": ""}, dict(SWAP_OUT[level])
    else:
        mods = PTE_MODS if level == "pte" else PMD_MODS
        kinds = PTE_KINDS if level == "pte" else PMD_KINDS
    for mod, mfun in mods.items():
        lines = ["#include <linux/mm.h>"]
        if include_swap_h:
            lines.append("#include <linux/swap.h>")
        lines += ["#include <linux/swapops.h>", "#include <linux/pgtable.h>"]
        if level == "pmd" and domain != "swap_entry":
            lines.append("#ifdef CONFIG_ARCH_HAS_PMD_SOFTLEAVES")
        n = 0
        for k, (cond, cons) in kinds.items():
            if is_modifier(iface):
                te = f"({level}_val({iface}(e)) != {level}_val(e))"
            elif iface.endswith("_pfn"):
                if k not in HAS_PFN:
                    continue
                te = f"({iface}(e) == {P_PFN})"
            else:
                te = f"!!{iface}(e)"
            built = f"{mfun}({cons})" if mfun else cons
            lines += [f"#if {cond}", f"int probe__{k}(void) {{ {level}_t e = {built}; return {te}; }}", "#endif"]
            n += 1
        if level == "pmd" and domain != "swap_entry":
            lines.append("#endif")
        if n:
            out[f"{iface}__{mod}"] = "\n".join(lines) + "\n"
    return out


def split_probe(src):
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


def read_ir(txt):
    got = {}
    for fm in re.finditer(r"define [^@]*@probe__(\w+)\(\)[^{]*\{\n(.*?)\n\}", txt, re.S):
        body = [
            l.strip() for l in fm.group(2).split("\n")
            if l.strip() and not re.match(r"(tail )?call void @(llvm\.dbg\.\w+|_mcount|__fentry__|mcount)\(", l.strip())
        ]
        mm = re.fullmatch(r"ret i32 (\d+)(, !dbg !\d+)?", body[-1]) if body else None
        got[fm.group(1)] = int(mm.group(1)) if (mm and len(body) == 2) else "unknown"
    return got


def merge_probe_parts(probe_dir, parts):
    probe_dir = Path(probe_dir)
    res, failed = {}, {}
    for name, fns in parts.items():
        iface, mod = name.split("__")
        got, ok_any = {}, False
        for fn in fns:
            ll = probe_dir / f"{fn}.ll"
            if ll.exists():
                ok_any = True
                got.update(read_ir(ll.read_text(errors="replace")))
            else:
                failed.setdefault(name, []).append(fn.rsplit("__", 1)[1])
        res.setdefault(iface, {})[mod] = got if ok_any else "unavailable"
    return res, failed


def run_build_probes(build, tree_dir, ifaces, probe_root, *, include_swap_h=True):
    t = Path(tree_dir)
    m = Path(probe_root) / build
    shutil.rmtree(m, ignore_errors=True)
    m.mkdir(parents=True)
    names, parts = [], {}
    for iface, dom in ifaces.items():
        for name, src in probe_sources(iface, dom, include_swap_h=include_swap_h).items():
            sp = split_probe(src)
            for k, s in sp.items():
                fn = f"{name}__{k}"
                (m / f"{fn}.c").write_text(s)
                names.append(fn)
                parts.setdefault(name, []).append(fn)
            if not sp:
                parts.setdefault(name, [])
    (m / "Kbuild").write_text("obj-m := " + " ".join(f"{n}.o" for n in names) + "\nccflags-y += -Wno-missing-prototypes -Wno-error\n")
    cmd = ["make", "-C", str(t / "src"), f"O={t / 'out'}", f"ARCH={build}", "LLVM=1", f"M={m}", "-k", "-j8"] + [f"{n}.ll" for n in names]
    log = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    (m / "build.log").write_text(log.stdout + log.stderr)
    res, failed = merge_probe_parts(m, parts)
    return build, res, failed


def run_all_probes(trees, ifaces, probe_root, *, include_swap_h=True):
    enc, failed_all = {}, {}
    with ThreadPoolExecutor(len(trees)) as ex:
        futs = [ex.submit(run_build_probes, b, trees[b], ifaces, probe_root, include_swap_h=include_swap_h) for b in trees]
        for f in futs:
            b, res, failed = f.result()
            enc[b] = res
            failed_all[b] = failed
    return enc, failed_all


def bad_of(iface, v):
    if v == "unknown":
        return None
    return (v == 0) if (iface.endswith("_pfn") and not is_modifier(iface)) else (v == 1)


def perbuild_cell(r, build, enc):
    iface = leaf_of(r)
    ev_builds = {e["build"] for e in r["evidence"]}
    ch = (r["sites"].get("lift_chains") or {}).get(build)
    base = {"build": build, "binding": r["sites"]["provider"].get(build), "iface": iface}
    if build not in ev_builds:
        return dict(base, verdict="不适用", why="这个构建没编入这个使用点")
    if ch and ch.get("status") == "absent":
        return dict(base, verdict="不适用", why=f"该构建的实现不调用 {iface}()（第 1 轮逐层追）")
    res = (enc.get(build) or {}).get(iface)
    if not res or all(x == "unavailable" for x in res.values()):
        return dict(base, verdict="未知", why="探针编不过（这个构建上没有该接口或输入构造）")
    bad, ok, unk, cats = [], [], [], {}
    for mod, kinds in res.items():
        if kinds == "unavailable":
            continue
        for k, v in kinds.items():
            b = bad_of(iface, v)
            (unk if b is None else bad if b else ok).append(f"{mod}/{k}")
            c = CATS.get(k, k)
            cats[c] = cats.get(c, False) or (b is not None)
    if not bad and not ok:
        return dict(base, verdict="未知", why="探针结果都不是常量", unknown=unk)
    missing = sorted(c for c, known in cats.items() if not known)
    why = ("对域外输入处理不当：" + "、".join(bad[:6]) + (" 等" if len(bad) > 6 else "")) if bad else "域外输入都读出 0 / 不改值"
    if missing:
        why += f"（证据不全：{'、'.join(missing)} 没有常量结果）"
    return dict(base, verdict="实证", bad=bad, ok=ok, unknown=unk, complete=not missing, missing_cats=missing, why=why)


def perbuild_votes(cells, arch_of=None):
    arch = {}
    for c in cells:
        if c["verdict"] != "实证":
            continue
        a = (arch_of or {}).get(c["build"], c["build"])
        bad0, full0 = arch.get(a, (False, True))
        arch[a] = (bad0 or bool(c["bad"]), full0 and c.get("complete", True))
    sup = sorted(a for a, (b, f) in arch.items() if not b and f)
    against = sorted(a for a, (b, f) in arch.items() if b)
    partial = sorted(a for a, (b, f) in arch.items() if not b and not f)
    return sup, against, partial


def rank_properties(props):
    hard = [p for p in props if p.get("hard")]
    rest = sorted([p for p in props if not p.get("hard")], key=lambda p: (p["n_support"] is None, -(p["n_support"] or 0), p["id"]))
    out = hard + rest
    for i, p in enumerate(out, 1):
        p["rank"] = i
    return out


def perbuild_row(r0, enc, builds=BUILDS5, arch_of=None):
    r = copy.deepcopy(r0)
    iface = leaf_of(r)
    cells = [perbuild_cell(r, b, enc) for b in builds]
    sup, against, partial = perbuild_votes(cells, arch_of=arch_of)
    unknown = sorted(c["build"] for c in cells if c["verdict"] == "未知")
    na = sorted(c["build"] for c in cells if c["verdict"] == "不适用")
    p1 = dict(r["properties"][0], hard=True, n_need=len(against), need_archs=against)
    dom = "交换格式项以外的项（present 项、空项）" if r["properties"][0]["predicate"] == "swap_entry" else "非 present 项（交换、迁移、device-private 等）"
    verb = "不改变它的值" if is_modifier(iface) else "读出 0"
    p2 = {
        "id": f"{r['no']}.2",
        "text": f"{iface}() 对{dom}{verb}（这个架构的实现自己挡住了域外输入）",
        "predicate": "tolerates_out_of_domain",
        "n_support": len(sup) if (sup or against) else None,
        "support_archs": sup,
        "against_archs": against,
        "partial_archs": partial,
        "unknown_archs": unknown,
        "na_archs": na,
        "rank": None,
        "sources": [{"kind": "架构效果", "tag": "perbuild 探针（主构建配置）", "rule": "PB"}],
    }
    r["properties"] = rank_properties([p1, p2])
    r["per_build"] = cells
    n_ev = len(sup) + len(against)
    parts = []
    if sup:
        parts.append(f"处理得当（域外输入{verb}）：{'、'.join(sup)}")
    for c in cells:
        if c["verdict"] == "实证" and c["bad"]:
            parts.append(f"处理不当：{c['build']}（{c['why'].split('：', 1)[1]}）")
    if partial:
        parts.append(f"证据不全、没发现处理不当（不投票）：{'、'.join(partial)}")
    if na:
        parts.append(f"不适用：{'、'.join(na)}")
    if unknown:
        parts.append(f"未知：{'、'.join(unknown)}")
    r["各架构的处理"] = {"状态": "有" if n_ev >= 2 else r0["各架构的处理"]["状态"], "内容": "；".join(parts), "来源": "perbuild 探针（主构建配置）"}
    return r


def perbuild_apply(rows, cards, enc, builds=BUILDS5):
    new_rows, new_cards = [], {}
    for r in rows:
        if r["engine"] in ("P1", "XV"):
            nr = perbuild_row(r, enc, builds=builds)
        else:
            nr = copy.deepcopy(r)
        new_rows.append(nr)
    byno = {r["no"]: r for r in new_rows}
    for no, c0 in cards.items():
        c = copy.deepcopy(c0)
        r = byno[no]
        if r.get("per_build"):
            c["候选性质"] = r["properties"]
            c["逐构建处理"] = r["per_build"]
        new_cards[no] = c
    return new_rows, new_cards


# ------------------------------------------------------------------ 5. pathall (per-path guard judgement)
PATH_WRAP = {"unlikely", "likely", "WARN_ON", "WARN_ON_ONCE", "data_race", "READ_ONCE"}
PATH_LEVELS = ("pte", "pmd", "pud")
MAXORD = "MAX_PAGECACHE_ORDER"
PATH_OUTCOME_MAP = {"无保护": "未找到保护", "守卫不充分": "未知", "说不清": "未知"}


def path_row_task(r):
    if r["engine"] == "P1":
        iface, val = r["sig"].split("|")[:2]
        return [(iface, "present", val)]
    if r["engine"] == "XV" and r.get("rule_id") == "XV-D":
        _, iface, val = r["sig"].split("|")[:3]
        return [(iface, "swap" if re.match(r"(pte|pmd|pud)_swp_", iface) else "present", val)]
    if r["engine"] == "ORD":
        names = [x for x in r["sig"].split("|") if x]
        return [(n, "ord", n) for n in names]
    parts = r["sig"].split("|")
    callee = parts[1].split("@")[0]
    iface, val = parts[2], parts[3]
    need = "swap" if re.match(r"(pte|pmd|pud)_swp_", iface) else "present"
    return [(callee, need, val)]


def path_outcome_of(verdict):
    return "已证明满足" if verdict.startswith("充分保护") else PATH_OUTCOME_MAP.get(verdict, "未知")


def _stmt_range(body, r):
    while r < len(body) and body[r] in " \t\n":
        r += 1
    if r < len(body) and body[r] == "{":
        return r, TU.match_paren(body, r, "{", "}")
    if body.startswith("if", r) and re.match(r"if\s*\(", body[r:]):
        a = body.index("(", r)
        b = TU.match_paren(body, a)
        _s, e = _stmt_range(body, b + 1)
        k = e + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        if body.startswith("else", k) and not re.match(r"else\w", body[k:k + 5]):
            _s2, e2 = _stmt_range(body, k + 4)
            return r, e2
        return r, e
    e, d = r, 0
    while e < len(body):
        ch = body[e]
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif ch == ";" and d == 0:
            break
        e += 1
    return r, e


def _if_stmts(body):
    out = []
    for m in re.finditer(r"\bif\s*\(", body):
        a = m.end() - 1
        b = TU.match_paren(body, a)
        if b < 0:
            continue
        ts, te = _stmt_range(body, b + 1)
        k = te + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        es = ee = None
        if body.startswith("else", k) and not re.match(r"else\w", body[k:k + 5]):
            es, ee = _stmt_range(body, k + 4)
        out.append({"start": m.start(), "cond": body[a + 1:b], "then": (ts, te), "else": (es, ee) if es is not None else None})
    return out


def _loops(body):
    out = []
    for m in re.finditer(r"\b(for|while)\s*\(", body):
        b = TU.match_paren(body, m.end() - 1)
        if b < 0:
            continue
        k = b + 1
        while k < len(body) and body[k] in " \t\n":
            k += 1
        if k < len(body) and body[k] == ";":
            continue
        s, e = _stmt_range(body, b + 1)
        out.append((s, e))
    for m in re.finditer(r"\bdo\s*\{", body):
        e = TU.match_paren(body, m.end() - 1, "{", "}")
        out.append((m.end() - 1, e))
    return out


def _exits(text, inloop):
    t = text.strip()
    if t.startswith("{"):
        t = t[1:-1] if t.endswith("}") else t[1:]
    last = TU.last_stmt(t) or t.strip()
    if re.match(r"(return\b|goto\s+\w+)", last):
        return True
    if inloop and re.match(r"(continue|break)\s*;", last):
        return True
    return False


def _guards(body, u):
    iv = TU.brace_intervals(body)
    upath = TU.block_path(iv, u)
    lps = _loops(body)
    out = []
    for s in _if_stmts(body):
        ts, te = s["then"]
        if ts <= u <= te:
            out.append((s["cond"], True, s["start"], "包住（then）"))
            continue
        if s["else"] and s["else"][0] <= u <= s["else"][1]:
            out.append((s["cond"], False, s["start"], "包住（else）"))
            continue
        end = s["else"][1] if s["else"] else te
        if end < u and s["else"] is None and TU.block_path(iv, s["start"]) <= upath:
            inloop = any(a <= s["start"] and u <= b for a, b in lps)
            if _exits(body[ts:te + 1], inloop):
                out.append((s["cond"], False, s["start"], "提前退出"))
    return out


def _strip_cond(e):
    e = e.strip()
    for _ in range(8):
        while e.startswith("(") and TU.match_paren(e, 0) == len(e) - 1:
            e = e[1:-1].strip()
        m = re.match(r"(\w+)\s*\(", e)
        if m and m.group(1) in PATH_WRAP and TU.match_paren(e, m.end() - 1) == len(e) - 1:
            e = TU.split_top(e[m.end():-1])[0].strip()
            continue
        break
    return e


def _split_op(e, op):
    parts, d, cur, i = [], 0, 0, 0
    while i < len(e):
        ch = e[i]
        if ch in "([{":
            d += 1
        elif ch in ")]}":
            d -= 1
        elif d == 0 and e.startswith(op, i):
            parts.append(e[cur:i])
            i += len(op)
            cur = i
            continue
        i += 1
    parts.append(e[cur:])
    return [p.strip() for p in parts]


def _literals(e, neg=False):
    e = _strip_cond(e)
    ors = _split_op(e, "||")
    if len(ors) > 1:
        if not neg:
            return set.intersection(*[_literals(x, False) for x in ors])
        return set().union(*[_literals(x, True) for x in ors])
    ands = _split_op(e, "&&")
    if len(ands) > 1:
        if not neg:
            return set().union(*[_literals(x, False) for x in ands])
        return set.intersection(*[_literals(x, True) for x in ands])
    if e.startswith("!") and not e.startswith("!="):
        return _literals(e[1:], not neg)
    return {(re.sub(r"\s+", "", e), not neg)}


def _norm_expr(x):
    x = re.sub(r"\s+", "", x)
    for _ in range(3):
        x = re.sub(r"(?<![\w\)\]])\(([A-Za-z_][\w\.]*(?:->\w+)*)\)", r"\1", x)
    for _ in range(4):
        while x.startswith("(") and TU.match_paren(x, 0) == len(x) - 1:
            x = x[1:-1]
        m = re.match(r"\((?:const)?(?:struct)?\w+\*?\)(.*)$", x)
        if m:
            x = m.group(1)
    return x


def _pt_aliases(body, u, v):
    v = _norm_expr(v)
    al = {v}
    ptr = v[1:] if v.startswith("*") else None
    asg = list(re.finditer(r"([A-Za-z_][\w\.\->]*)\s*=(?!=)\s*([^;]+);", body[:u]))
    last_v = max([i for i, m in enumerate(asg) if _norm_expr(m.group(1)) == v], default=None)
    for i, m in enumerate(asg):
        lhs, rhs = _norm_expr(m.group(1)), _norm_expr(m.group(2))
        if lhs == v and i != last_v:
            continue
        mm = re.fullmatch(r"(?:ptep_get|pmdp_get|pudp_get|ptep_get_lockless|pmdp_get_lockless|READ_ONCE)\((.*)\)", rhs)
        src = None
        if mm:
            a = mm.group(1)
            src = a[1:] if a.startswith("*") else a
        elif rhs.startswith("*"):
            src = rhs[1:]
        if src is not None and ptr is not None and _norm_expr(src) == ptr:
            al.add(lhs)
        if lhs == v and src is not None:
            al.add("*" + _norm_expr(src))
    if ptr is not None:
        al.add("*" + ptr)
    return al


def _atom_call(atom):
    m = re.fullmatch(r"(\w+)\((.*)\)", atom)
    if not m:
        return None, None
    args = TU.split_top(m.group(2))
    return m.group(1), (_norm_expr(args[0]) if args else "")


_SWAP_CTOR_RE = re.compile(r"^(?:swp_entry_to_(?:pte|pmd|pud)|softleaf_to_(?:pte|pmd))\s*\((.*)\)$")
_SWAP_MOD_RE = re.compile(r"^(?:pte|pmd|pud)_swp_(?:mk|clear)[A-Za-z0-9_]*\s*\((.*)\)$")
_PRESENT_MOD_RE = re.compile(
    r"^(?:pte|pmd|pud)_(?:mkwrite(?:_novma|_shstk)?|mkyoung|mkdirty|mkclean|mkold|wrprotect|mkspecial|"
    r"mkuffd(?:_wp)?|clear_uffd(?:_wp)?|mksoft_dirty|clear_soft_dirty)\s*\((.*)\)$"
)
_NULL_LITERALS = frozenset({"NULL", "0", "(void*)0", "(pte_t*)0", "(pmd_t*)0", "(pud_t*)0"})


def _norm_expr_v2(x):
    """Canonicalize C expressions including `*(&x) -> x` and `(&x)->f -> x.f`."""
    x = _norm_expr(x)
    for _ in range(6):
        prev = x
        # (&obj)->field  ->  obj.field
        x = re.sub(r"\(&([A-Za-z_][\w\.\->]*)\)->", r"\1.", x)
        # *(&obj)  ->  obj
        x = re.sub(r"\*\(&([A-Za-z_][\w\.\->]*)\)", r"\1", x)
        # *&obj  ->  obj
        if x.startswith("*&"):
            x = x[2:]
        x = _norm_expr(x)
        if x == prev:
            break
    return x


def _split_indexed_deref(v):
    """If `v` is `*base+idx`, `*(base+idx)`, or `base[idx]`, return `(base, idx)` else `(None, None)`."""
    m = re.fullmatch(r"\*\(?([A-Za-z_][\w\.\->]*)\+([A-Za-z_]\w*)\)?", v)
    if m:
        return m.group(1), m.group(2)
    m = re.fullmatch(r"([A-Za-z_][\w\.\->]*)\[([A-Za-z_]\w*)\]", v)
    if m:
        return m.group(1), m.group(2)
    return None, None


def _pt_aliases_v2(body, u, v):
    v = _norm_expr_v2(v)
    al = {v}
    base_ptr, idx_var = _split_indexed_deref(v)
    if base_ptr is not None:
        al.add(f"{base_ptr}[{idx_var}]")
        al.add(f"*({base_ptr}+{idx_var})")
        al.add(f"*{base_ptr}+{idx_var}")
    ptr = v[1:] if (v.startswith("*") and base_ptr is None) else None
    asg = list(re.finditer(r"([A-Za-z_][\w\.\->]*)\s*=(?!=)\s*([^;]+);", body[:u]))
    last_v = max([i for i, m in enumerate(asg) if _norm_expr_v2(m.group(1)) == v], default=None)
    for i, m in enumerate(asg):
        lhs, rhs = _norm_expr_v2(m.group(1)), _norm_expr_v2(m.group(2))
        if lhs == v and i != last_v:
            continue
        mm = re.fullmatch(r"(?:ptep_get|pmdp_get|pudp_get|ptep_get_lockless|pmdp_get_lockless|READ_ONCE)\((.*)\)", rhs)
        src = None
        if mm:
            a = _norm_expr_v2(mm.group(1))
            src = a[1:] if a.startswith("*") else a
        elif rhs.startswith("*"):
            src = rhs[1:]
        if src is not None and ptr is not None and _norm_expr_v2(src) == ptr:
            al.add(lhs)
        if base_ptr is not None:
            if (src is not None and _norm_expr_v2(src) in (f"{base_ptr}+{idx_var}", f"{base_ptr}[{idx_var}]")) or rhs == f"{base_ptr}[{idx_var}]":
                al.add(lhs)
        if lhs == v and src is not None:
            al.add("*" + _norm_expr_v2(src))
    if ptr is not None:
        al.add("*" + ptr)
    return al


def _alias_root_names(al):
    """Collect all variable identifier roots referenced in alias set `al` (including subscript indices)."""
    names = set()
    for a in al:
        base_ptr, idx_var = _split_indexed_deref(a)
        if base_ptr is not None:
            m1 = re.match(r"([A-Za-z_]\w*)", base_ptr)
            if m1:
                names.add(m1.group(1))
            if idx_var and re.fullmatch(r"[A-Za-z_]\w*", idx_var):
                names.add(idx_var)
        else:
            m = re.match(r"\*?([A-Za-z_]\w*)", a)
            if m:
                names.add(m.group(1))
    return names


def _judge_swap_ctor(body, u, al):
    """Prove `need == 'swap'` via dominating swap-entry constructor assignment before `u`."""
    iv = TU.brace_intervals(body)
    upath = TU.block_path(iv, u)
    proven = {}
    for m in re.finditer(r"(?<![\w>.*])([A-Za-z_][\w\.\->]*)\s*=(?!=)\s*([^;]+);", body[:u]):
        lhs = _norm_expr_v2(m.group(1))
        if lhs not in al:
            continue
        rhs_raw = m.group(2).strip()
        rhs = _norm_expr_v2(rhs_raw)
        dom = TU.block_path(iv, m.start()) <= upath
        mc = _SWAP_CTOR_RE.match(rhs)
        if dom and mc:
            inner = mc.group(1).strip()
            # Reject trivial zero/empty swap entry construction
            if inner not in ("0", "swp_entry(0,0)", "(swp_entry_t){0}"):
                proven[lhs] = f"构造后条件: {lhs} = {rhs_raw[:80]}"
            else:
                proven.pop(lhs, None)
            continue
        mm = _SWAP_MOD_RE.match(rhs)
        if mm and lhs in proven:
            first_arg = _norm_expr_v2(TU.split_top(mm.group(1))[0]) if mm.group(1).strip() else ""
            if first_arg == lhs:
                continue
        # Any other assignment (even in a sub-branch) conservatively invalidates proof
        proven.pop(lhs, None)
    if proven:
        k = sorted(proven)[0]
        return True, proven[k]
    return False, None


def _has_nonnull_guard(conds, param):
    """Check whether `conds` contains a dominating non-NULL guard on pointer parameter `param`."""
    for c, holds, _off, _kind in conds:
        for atom, pos in _literals(c, not holds):
            a = _norm_expr_v2(atom)
            if pos and a in (param, f"{param}!=NULL", f"NULL!={param}", f"{param}!=0", f"0!={param}"):
                return True
            if (not pos) and a in (f"{param}==NULL", f"NULL=={param}", f"{param}==0", f"0=={param}"):
                return True
    return False


def _pointee_mods_preserve(body, u, param, need):
    """Check whether all `*param = ...;` writes before `u` preserve `need` (present/swap)."""
    if need not in ("present", "swap"):
        return False
    pat = re.compile(r"\*\s*" + re.escape(param) + r"\s*=(?!=)\s*([^;]+);")
    mod_re = _PRESENT_MOD_RE if need == "present" else _SWAP_MOD_RE
    for m in pat.finditer(body[:u]):
        rhs = _norm_expr_v2(m.group(1))
        mm = mod_re.match(rhs)
        if not mm:
            return False
        first_arg = _norm_expr_v2(TU.split_top(mm.group(1))[0]) if mm.group(1).strip() else ""
        if first_arg != f"*{param}":
            return False
    return True


def _judge_pt(conds, al, need, *, body=None, u=None, path_mode="legacy"):
    lits, related = set(), []
    for c, holds, _off, kind in conds:
        for atom, pos in _literals(c, not holds):
            fn, arg = _atom_call(atom)
            if path_mode == "v2" and arg:
                arg = _norm_expr_v2(arg)
            if fn and arg in al:
                related.append((kind, c.strip()[:120], holds))
                lits.add((fn, arg, pos))
    for fn, arg, pos in sorted(lits):
        if need == "present" and pos and re.fullmatch(r"(pte|pmd|pud)_(present|trans_huge)", fn):
            return True, related, f"{fn}({arg})"
        if need == "swap" and pos and fn in ("is_swap_pte", "is_swap_pmd"):
            return True, related, f"{fn}({arg})"
    if need == "swap":
        for lvl in PATH_LEVELS:
            for arg in sorted(al):
                if (f"{lvl}_present", arg, False) in lits and (f"{lvl}_none", arg, False) in lits:
                    return True, related, f"!{lvl}_present && !{lvl}_none ({arg})"
        if path_mode == "v2" and body is not None and u is not None:
            ctor_ok, ctor_why = _judge_swap_ctor(body, u, al)
            if ctor_ok:
                return True, related, ctor_why
    return False, related, None


def _judge_ord(conds, body, u, v):
    vars_ = {v}
    for m in re.finditer(r"([A-Za-z_]\w*)\s*=(?!=)\s*([^;]+);", body[:u]):
        if re.search(r"\b" + re.escape(v) + r"\b", m.group(2)):
            vars_.add(m.group(1))
    related = []
    for m in re.finditer(r"\bBUILD_BUG_ON\s*\(", body[:u]):
        b = TU.match_paren(body, m.end() - 1)
        c = body[m.end():b]
        if MAXORD in c and any(re.search(r"\b" + re.escape(x) + r"\b", c) for x in vars_) and re.search(r">", c):
            return True, related, "BUILD_BUG_ON(" + c.strip()[:80] + ")"
    for c, holds, _off, kind in conds:
        for atom, pos in _literals(c, not holds):
            mentions = any(re.search(r"\b" + re.escape(x) + r"\b", atom) for x in vars_)
            if mentions or "MAX_PAGE" in atom:
                related.append((kind, c.strip()[:120], holds))
            if not mentions or MAXORD not in atom:
                continue
            m = re.fullmatch(r"(.+?)(<=|>=|<|>)(.+)", atom)
            if not m:
                continue
            lhs, op, rhs = m.groups()
            if MAXORD in rhs:
                bounded = (op in ("<", "<=")) == pos
            elif MAXORD in lhs:
                bounded = (op in (">", ">=")) == pos
            else:
                continue
            if bounded:
                return True, related, ("" if pos else "!") + atom
    for m in re.finditer(r"([A-Za-z_]\w*)\s*=\s*min(?:_t)?\s*\(([^;]*)\)\s*;", body[:u]):
        if MAXORD in m.group(2) and m.group(1) in vars_:
            return True, related, "min(..., MAX_PAGECACHE_ORDER)"
    return False, related, None


class PathChecker:
    """Per-source-tree path guard checker (no global caches or git grep dependency)."""
    def __init__(self, src_root, *, path_mode="legacy"):
        if path_mode not in ("legacy", "v2"):
            raise ValueError(f"Unsupported path_mode: {path_mode!r}")
        self.src_root = Path(src_root)
        self.path_mode = path_mode
        self._parsed = {}
        self._callers = {}

    def parsed(self, rel):
        if rel not in self._parsed:
            self._parsed[rel] = TU.parse_functions(self.src_root, rel)
        return self._parsed[rel]

    def func_at(self, rel, name, line):
        P = self.parsed(rel)
        if not P:
            return None, None
        best = None
        for f in P["funcs"]:
            if f["name"] != name:
                continue
            end = P["line_of"](f["boff"] + len(f["body"]))
            if f["line"] - 3 <= line <= end:
                return P, f
            best = best or f
        return P, best

    @staticmethod
    def offsets_on_line(P, f, line, token):
        out = []
        for m in re.finditer(r"(?<![\w>.])" + re.escape(token) + r"\b", f["body"]):
            if P["line_of"](f["boff"] + m.start()) == line:
                out.append(m.start())
        return out

    def callers_of(self, name, def_rel, is_static):
        key = (name, def_rel, is_static)
        if key in self._callers:
            return self._callers[key]
        hits = TU.grep_like_git(self.src_root, ["-n", "-w", name, "--", "*.c", "*.h"]).splitlines()
        calls, taken = [], False
        for h in hits:
            rel, ln, text = h.split(":", 2)
            if TU.layer_of(rel)[0] != "common":
                continue
            if is_static and rel != def_rel and not def_rel.endswith(".h"):
                continue
            P = self.parsed(rel)
            if not P:
                continue
            for f in P["funcs"]:
                if f["name"] == name and rel == def_rel:
                    continue
                for off in self.offsets_on_line(P, f, int(ln), name):
                    rest = f["body"][off + len(name):].lstrip()
                    if rest.startswith("("):
                        calls.append((rel, f["name"], int(ln), off))
                    else:
                        taken = True
            if not any(P["line_of"](f["boff"]) <= int(ln) <= P["line_of"](f["boff"] + len(f["body"])) for f in P["funcs"]):
                if re.search(r"[=,{]\s*&?\s*" + re.escape(name) + r"\s*[,}]", text):
                    taken = True
        self._callers[key] = (calls, taken)
        return calls, taken

    def check(self, rel, fname, f, P, u, v, need, depth=0, seen=(), require_nonnull=False):
        if self.path_mode == "v2":
            return self._check_v2(rel, fname, f, P, u, v, need, depth=depth, seen=seen, require_nonnull=require_nonnull)
        body = f["body"]
        conds = _guards(body, u)
        if need != "ord":
            names = {re.match(r"[A-Za-z_]\w*", a.lstrip("*")).group(0) for a in _pt_aliases(body, u, v) if re.match(r"\*?[A-Za-z_]", a)}
            conds = [c for c in conds if not any(re.search(r"(?<![\w>.])" + re.escape(n) + r"\s*=(?!=)", body[c[2]:u]) for n in names)]
        if need == "ord":
            ok, related, why = _judge_ord(conds, body, u, v)
        else:
            ok, related, why = _judge_pt(conds, _pt_aliases(body, u, v), need)
        here = {"func": fname, "file": rel, "depth": depth, "related": related[:6]}
        if ok:
            return {"verdict": "充分保护（本函数）" if depth == 0 else f"充分保护（调用方 {depth} 层）", "why": why, "trail": [here]}
        base = _norm_expr(v).lstrip("*")
        pmatch = re.match(r"([A-Za-z_]\w*)", base)
        param = pmatch.group(1) if pmatch else None
        if need != "ord" and param not in f["params"]:
            for a in sorted(_pt_aliases(body, u, v)):
                m2 = re.match(r"\*?([A-Za-z_]\w*)", a)
                if m2 and m2.group(1) in f["params"] and not re.search(r"(?<![\w>.])" + re.escape(m2.group(1)) + r"\s*=(?!=)", body[:u]):
                    v, param = a, m2.group(1)
                    break
        upable = need == "ord" or (
            param in f["params"] and not re.search(r"(?<![\w>.])" + re.escape(param) + r"\s*=(?!=)", body[:u])
        )
        if depth >= 3 or not upable or (fname, rel) in seen:
            verdict = "守卫不充分" if related else "无保护"
            return {"verdict": verdict, "why": None, "trail": [here], "stop": "深度上限" if depth >= 3 else ("值不来自形参" if not upable else "递归")}
        is_static = bool(re.search(r"\bstatic\b", P["t"][max(0, f["boff"] - 400):f["boff"]].split(";")[-1].split("}")[-1]))
        calls, taken = self.callers_of(fname, rel, is_static)
        if taken or not calls:
            verdict = "守卫不充分" if related else "说不清"
            return {"verdict": verdict, "why": None, "trail": [here], "stop": "作为回调被取地址" if taken else "找不到调用处"}
        results = []
        for crel, cname, cln, coff in calls:
            CP, cf = self.func_at(crel, cname, cln)
            if cf is None:
                continue
            if need == "ord":
                v2 = v
            else:
                open_p = cf["body"].index("(", coff)
                close_p = TU.match_paren(cf["body"], open_p)
                args = TU.split_top(cf["body"][open_p + 1:close_p])
                idx = f["params"].index(param)
                if idx >= len(args):
                    continue
                v2 = re.sub(r"(?<![\w>.])" + re.escape(param) + r"\b", lambda _m: "(" + args[idx] + ")", _norm_expr(v), count=1)
                v2 = _norm_expr(v2)
                if v2.startswith("*&"):
                    v2 = v2[2:]
            results.append(self.check(crel, cname, cf, CP, coff, v2, need, depth + 1, seen + ((fname, rel),)))
        if not results:
            return {"verdict": "守卫不充分" if related else "说不清", "trail": [here], "stop": "调用处无法解析"}
        if all(r["verdict"].startswith("充分保护") for r in results):
            k = max(int(re.search(r"(\d+)", r["verdict"]).group(1)) if "调用方" in r["verdict"] else depth + 1 for r in results)
            return {
                "verdict": f"充分保护（调用方 {k} 层）",
                "why": [r.get("why") for r in results][:4],
                "trail": [here] + [t for r in results for t in r["trail"]][:8],
            }
        bad = [r for r in results if not r["verdict"].startswith("充分保护")]
        order = ["守卫不充分", "无保护", "说不清"]
        worst = sorted(bad, key=lambda r: order.index(r["verdict"]) if r["verdict"] in order else 9)[0]
        v_ = worst["verdict"] if not related else "守卫不充分"
        return {"verdict": v_, "why": None, "trail": [here] + worst["trail"][:6], "callers": len(results), "callers_ok": len(results) - len(bad)}

    def _check_v2(self, rel, fname, f, P, u, v, need, depth=0, seen=(), require_nonnull=False):
        """Sound v2 path guard checker (Plan 20 Round 1: P1-P6)."""
        body = f["body"]
        v = _norm_expr_v2(v) if need != "ord" else v
        conds = _guards(body, u)
        al = _pt_aliases_v2(body, u, v) if need != "ord" else set()
        if need != "ord":
            names = _alias_root_names(al)
            conds = [
                c for c in conds
                if not any(
                    re.search(r"(?<![\w>.*])" + re.escape(n) + r"\s*(?:=(?!=)|\+\+|--|\+=|-=)", body[c[2]:u])
                    for n in names
                )
            ]
        if need == "ord":
            ok, related, why = _judge_ord(conds, body, u, v)
        else:
            ok, related, why = _judge_pt(conds, al, need, body=body, u=u, path_mode="v2")
        here = {"func": fname, "file": rel, "depth": depth, "related": related[:6]}
        if ok:
            return {
                "verdict": "充分保护（本函数）" if depth == 0 else f"充分保护（调用方 {depth} 层）",
                "why": why,
                "trail": [here],
                "search_complete": True,
                "skipped_callers": 0,
                "unreachable_null_callers": 0,
            }

        # Resolve traceable parameter
        base_ptr, _idx_var = _split_indexed_deref(v)
        base = base_ptr if base_ptr is not None else v.lstrip("*")
        pmatch = re.match(r"([A-Za-z_]\w*)", base)
        param = pmatch.group(1) if pmatch else None

        def _param_upable(cand_v, cand_p):
            if cand_p not in f["params"]:
                return False
            # Pointer or value variable itself reassigned?
            if re.search(r"(?<![\w>.*])" + re.escape(cand_p) + r"\s*(?:=(?!=)|\+\+|--|\+=|-=)", body[:u]):
                return False
            # If dereferencing `*cand_p`, ensure any `*cand_p = ...` write preserves `need`
            if cand_v == f"*{cand_p}" and re.search(r"\*\s*" + re.escape(cand_p) + r"\s*=(?!=)", body[:u]):
                return _pointee_mods_preserve(body, u, cand_p, need)
            return True

        if need != "ord" and not _param_upable(v, param):
            for a in sorted(al):
                a_base, _ = _split_indexed_deref(a)
                m2 = re.match(r"\*?([A-Za-z_]\w*)", a_base or a)
                if m2 and _param_upable(a, m2.group(1)):
                    v, param = a, m2.group(1)
                    break

        upable = (need == "ord") or _param_upable(v, param)
        if not upable:
            # Local origin (value not from an unmodified parameter) with no local guard -> genuine local unprotected path
            verdict = "守卫不充分" if related else "无保护"
            return {
                "verdict": verdict,
                "why": None,
                "trail": [here],
                "stop": "值不来自形参",
                "search_complete": True,
                "skipped_callers": 0,
                "unreachable_null_callers": 0,
            }
        if depth >= 3 or (fname, rel) in seen:
            # P6: search stopped while still traceable to parameter -> UNKNOWN, never "无保护"
            verdict = "守卫不充分" if related else "说不清"
            return {
                "verdict": verdict,
                "why": None,
                "trail": [here],
                "stop": "深度上限" if depth >= 3 else "递归",
                "search_complete": False,
                "skipped_callers": 0,
                "unreachable_null_callers": 0,
            }

        is_static = bool(re.search(r"\bstatic\b", P["t"][max(0, f["boff"] - 400):f["boff"]].split(";")[-1].split("}")[-1]))
        calls, taken = self.callers_of(fname, rel, is_static)
        if taken or not calls:
            verdict = "守卫不充分" if related else "说不清"
            return {
                "verdict": verdict,
                "why": None,
                "trail": [here],
                "stop": "作为回调被取地址" if taken else "找不到调用处",
                "search_complete": False,
                "skipped_callers": 0,
                "unreachable_null_callers": 0,
            }

        # P4: Check whether `param` is guarded non-NULL on this path (or inherited from callee)
        deref_param = (need != "ord" and param is not None and (v.startswith(f"*{param}") or f"{param}->" in v))
        nonnull_guarded = deref_param and (require_nonnull or _has_nonnull_guard(conds, param))

        results = []
        skipped_callers = 0
        unreachable_null_callers = 0
        for crel, cname, cln, coff in calls:
            CP, cf = self.func_at(crel, cname, cln)
            if cf is None:
                skipped_callers += 1
                continue
            if need == "ord":
                v2 = v
                arg_clean = None
            else:
                try:
                    open_p = cf["body"].index("(", coff)
                except ValueError:
                    skipped_callers += 1
                    continue
                close_p = TU.match_paren(cf["body"], open_p)
                if close_p < 0:
                    skipped_callers += 1
                    continue
                args = TU.split_top(cf["body"][open_p + 1:close_p])
                idx = f["params"].index(param)
                if idx >= len(args):
                    skipped_callers += 1
                    continue
                arg_clean = _norm_expr_v2(args[idx])
                if nonnull_guarded and arg_clean in _NULL_LITERALS:
                    unreachable_null_callers += 1
                    continue
                v2 = re.sub(
                    r"(?<![\w>.])" + re.escape(param) + r"\b",
                    lambda _m: "(" + args[idx] + ")",
                    v,
                    count=1,
                )
                v2 = _norm_expr_v2(v2)
            # Propagate nonnull_guarded only when caller passes a simple identifier straight through
            prop_nonnull = bool(nonnull_guarded and arg_clean and re.fullmatch(r"[A-Za-z_]\w*", arg_clean))
            results.append(
                self._check_v2(crel, cname, cf, CP, coff, v2, need, depth + 1, seen + ((fname, rel),), require_nonnull=prop_nonnull)
            )

        if not results:
            stop_msg = "部分调用处无法解析" if skipped_callers else "调用处无法解析"
            return {
                "verdict": "守卫不充分" if related else "说不清",
                "why": None,
                "trail": [here],
                "stop": stop_msg,
                "search_complete": False,
                "skipped_callers": skipped_callers,
                "unreachable_null_callers": unreachable_null_callers,
            }

        total_skipped = skipped_callers + sum(r.get("skipped_callers", 0) for r in results)
        total_unreach = unreachable_null_callers + sum(r.get("unreachable_null_callers", 0) for r in results)
        all_complete = (skipped_callers == 0) and all(r.get("search_complete", True) for r in results)

        if all(r["verdict"].startswith("充分保护") for r in results):
            if total_skipped > 0:
                # P6: NEVER claim full protection if any call site was skipped
                return {
                    "verdict": "守卫不充分" if related else "说不清",
                    "why": None,
                    "trail": [here] + [t for r in results for t in r["trail"]][:6],
                    "stop": "部分调用处无法解析",
                    "callers": len(results),
                    "callers_ok": len(results),
                    "search_complete": False,
                    "skipped_callers": total_skipped,
                    "unreachable_null_callers": total_unreach,
                }
            k = max(int(re.search(r"(\d+)", r["verdict"]).group(1)) if "调用方" in r["verdict"] else depth + 1 for r in results)
            return {
                "verdict": f"充分保护（调用方 {k} 层）",
                "why": [r.get("why") for r in results][:4],
                "trail": [here] + [t for r in results for t in r["trail"]][:8],
                "callers": len(results),
                "callers_ok": len(results),
                "search_complete": all_complete,
                "skipped_callers": 0,
                "unreachable_null_callers": total_unreach,
            }

        bad = [r for r in results if not r["verdict"].startswith("充分保护")]
        order = ["守卫不充分", "无保护", "说不清"]
        worst = sorted(bad, key=lambda r: order.index(r["verdict"]) if r["verdict"] in order else 9)[0]
        v_ = worst["verdict"] if not related else "守卫不充分"
        return {
            "verdict": v_,
            "why": None,
            "trail": [here] + worst["trail"][:6],
            "stop": worst.get("stop"),
            "callers": len(results),
            "callers_ok": len(results) - len(bad),
            "search_complete": all_complete,
            "skipped_callers": total_skipped,
            "unreachable_null_callers": total_unreach,
        }

    def run_row(self, r):
        P, f = self.func_at(r["file"], r["func"], r["line"])
        if f is None:
            return {"no": r["no"], "verdict": "说不清", "stop": "找不到函数"}
        per = []
        tasks = path_row_task(r)
        if r["engine"] == "ORD":
            lines = sorted({e["line"] for e in r.get("evidence", []) if e.get("F", "").endswith(" " + r["func"])})
            tasks = [(e_iface, "ord", e_iface, ln) for ln in lines for e_iface in sorted({e["iface"] for e in r["evidence"] if e["line"] == ln})]
        else:
            tasks = [t + (r["line"],) for t in tasks]
        for token, need, val, line in tasks:
            offs = self.offsets_on_line(P, f, line, token)
            if need == "ord":
                gs = [(s["start"], s["then"][0]) for s in _if_stmts(f["body"]) if MAXORD in s["cond"]]
                bb = [(m.start(), TU.match_paren(f["body"], m.end() - 1)) for m in re.finditer(r"\bBUILD_BUG_ON\s*\(", f["body"])]
                offs = [o for o in offs if not any(a <= o <= b for a, b in gs + bb)]
                if not offs:
                    continue
            if not offs:
                per.append({"token": token, "verdict": "说不清", "stop": "使用点没找到"})
                continue
            if self.path_mode == "v2":
                v = _norm_expr_v2(val) if need != "ord" else val
            else:
                v = _norm_expr(val.replace("+i", "")) if (need != "ord" and val.endswith("+i")) else val
            res = self.check(r["file"], r["func"], f, P, offs[0], v, need)
            per.append(dict(res, token=token, need=need, value=v, use_line=line))
        order = ["无保护", "守卫不充分", "说不清", "充分保护（本函数）"]
        worst = sorted(per, key=lambda x: order.index(x["verdict"]) if x["verdict"] in order else 3.5)[0]
        return {
            "no": r["no"], "engine": r["engine"], "rule_id": r["rule_id"], "file": r["file"],
            "line": r["line"], "func": r["func"], "sig": r["sig"], "verdict": worst["verdict"], "per": per,
        }


def pathall_apply(rows, cards, src_root, *, path_mode="legacy"):
    pc = PathChecker(src_root, path_mode=path_mode)
    todo = [r for r in rows if r["engine"] in ("P1", "XV")]
    verdicts = {r["no"]: pc.run_row(r) for r in todo}
    new_rows, new_cards = [], {}
    per_keys = ("token", "need", "value", "verdict", "stop", "why")
    if path_mode == "v2":
        per_keys = per_keys + ("search_complete", "skipped_callers", "unreachable_null_callers")
    rules_label = (
        "pathchk_v2（Plan 20 R1：跨调用规范化/下标等价/交换构造后条件/NULL不可达/健全停止原因，层数 3）"
        if path_mode == "v2"
        else "pathchk_20261129（规则未改，层数 3）"
    )
    for r in rows:
        if r["no"] in verdicts:
            n = copy.deepcopy(r)
            v = verdicts[r["no"]]
            n["path"] = dict(
                r["path"],
                outcome=path_outcome_of(v["verdict"]),
                check={
                    "verdict": v["verdict"],
                    "per": [
                        {k: p.get(k) for k in per_keys}
                        | {"trail": [[x["func"], x["file"], x["depth"]] for x in p.get("trail", [])][:8]}
                        for p in v.get("per", [])
                    ],
                    "rules": rules_label,
                },
            )
            new_rows.append(n)
        else:
            new_rows.append(copy.deepcopy(r))
    byno = {r["no"]: r for r in new_rows}
    for no, c0 in cards.items():
        c = copy.deepcopy(c0)
        if no in verdicts:
            c["路径结论"] = byno[no]["path"]
        new_cards[no] = c
    return new_rows, new_cards, verdicts


def priority_rows(rows):
    return sorted(
        r["no"] for r in rows
        if r["engine"] in ("P1", "XV")
        and (r.get("path") or {}).get("outcome") == "未找到保护"
        and ((r.get("properties") or [{}])[0].get("n_need") or 0) > 0
    )
