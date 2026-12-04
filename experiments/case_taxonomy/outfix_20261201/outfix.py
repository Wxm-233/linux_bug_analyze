"""outfix_20261201 (plan16 round 1, criteria f51510d5...): correct the official main table's template errors (C1 swap-entry text,
C2 lifted-interface text, C3 row 212 line) and add structured fields (sites, properties, path, dir_scan) plus a deliverable list.
Reads wsmain_20261201/out/{table.json,cards/} read-only and /root/repos/linux (df) read-only. No model calls, no builds. WSL.

    python3 outfix.py g0     -> result.json G0
    python3 outfix.py run    -> out/{table.json,table.md,cards/,deliverable.json,changes.json}, result.json G1
"""
import copy
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
SRC = Path("/root/repos/linux")
OLD = CT / "wsmain_20261201" / "out"
REV12 = "df2908090cda"

LOC = re.compile(r"((?:[\w.+-]+/)+[\w.+-]+\.(?:c|h|S)):(\d+)(?:\s+([A-Za-z_]\w*))?")
PRESENT_TXT = "它只对 present 项有定义"
SWAP_TXT = "它只对交换格式项（非 present、非空）有定义"
EA_SWAP = "期望：调用时页表项是交换格式项（非 present、非空）；实际：引擎没找到保证这一点的判断"
PRED = {"P1": "present", "ORD": "order_le_pagecache_max", "WT": "fits_width", "WS": "fits_width", "EC": "majority_consistent",
        "TLB": "flushed_after_change", "WK": "default_effect_all_paths", "CTX": "no_ipi_wait_in_context", "XA": "arch_assumption_holds"}
OP = {"ORD": "使用由页大小派生的阶数或大小", "EC": "使用接口处理后的页表项", "WT": "使用截断后的值", "WS": "使用截断后的值",
      "XA": "调用架构实现（实现里有断言）"}


# ------------------------------------------------------------------ helpers (G0-tested)
def locs(text):
    """every `file:line [func]` in a free-text field"""
    out = []
    for m in LOC.finditer(text or ""):
        d = {"file": m.group(1), "line": int(m.group(2)), "func": m.group(3)}
        if d not in out:
            out.append(d)
    return out


def body_range(lines, start):
    """1-based [open, close] line range of the brace block that starts at or after line `start`"""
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


def is_swap(prop):
    return "交换格式项" in prop


def outcome_of(no, content):
    if no in (116, 117):
        return "已证明满足"
    if "可达（" in content and "不可达" not in content:
        return "可能不满足"
    return "未知"


def src_lines(f, _c={}):
    if f not in _c:
        p = SRC / f
        _c[f] = p.read_text(errors="replace").split("\n") if p.exists() else []
    return _c[f]


# ------------------------------------------------------------------ per-row construction
def ev_sites(r):
    seen, out = set(), []
    for e in r["evidence"]:
        ff, fn = e["F"].split(" ", 1)[0].split(":")[0], e["F"].split(" ", 1)[1] if " " in e["F"] else None
        k = (ff, e["line"])
        if k not in seen:
            seen.add(k)
            out.append({"file": ff, "line": e["line"], "func": fn, "op": f"调用 {e['iface']}()", "quality": "调用行（边界记录）"})
    return out


def providers(r, card):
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


# ------------------------------------------------------------------ amendment 1: follow the lift chain layer by layer
ARCHDIR = {"riscv": "arch/riscv", "x86_64": "arch/x86", "arm64": "arch/arm64", "arm": "arch/arm", "powerpc": "arch/powerpc"}
MAXDEPTH = 10                                 # amendment 2 (was 4)
SKIP = {"if", "for", "while", "switch", "return", "sizeof", "typeof", "__typeof__", "likely", "unlikely", "defined",
        "READ_ONCE", "WRITE_ONCE", "BUILD_BUG_ON", "VM_BUG_ON", "VM_WARN_ON", "VM_WARN_ON_ONCE", "WARN_ON", "WARN_ON_ONCE", "BUG_ON",
        "asm", "__asm__", "__asm", "volatile", "__volatile__", "asm_volatile_goto"}   # amendment 2: inline asm is not a call


def split_args(s):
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
    """text[i] == '(' -> index of the matching ')'"""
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
    """('func'|'macro', params, body_lines [(lineno, text)]) for a definition at `line`, or None for a declaration"""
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
    plist = split_args(head[k + 1:e])
    params = [re.findall(r"[A-Za-z_]\w*", p)[-1] if re.findall(r"[A-Za-z_]\w*", p) else "" for p in plist]
    return "func", params, [(i, lines[i - 1]) for i in range(r[0], r[1] + 1)], plist


def calls_in(body):
    """[(callee, [args], lineno)] in a body given as [(lineno, text)]"""
    text, starts = "", []
    for ln, t in body:
        starts.append((len(text), ln))
        text += re.sub(r"//.*", "", t) + "\n"
    out = []
    for m in re.finditer(r"([A-Za-z_]\w*)\s*\(", text):
        if m.group(1) in SKIP:
            continue
        e = paren_span(text, m.end() - 1)
        if e is None:
            continue
        ln = max(l for off, l in starts if off <= m.start())
        out.append((m.group(1), split_args(text[m.end():e]), ln))
    return out


def has_var(arg, var):
    return bool(var) and re.search(r"(?<![\w.>])" + re.escape(var) + r"(?!\w)", arg) is not None


def git_resolver(name, build, _c={}):
    """definition sites of `name` for this build: its arch dir first, then generic dirs"""
    key = (name, build)
    if key in _c:
        return _c[key]
    out = []
    for group in ([ARCHDIR[build]], ["include", "mm", "lib", "kernel"]):
        p = subprocess.run(["git", "-C", str(SRC), "grep", "-n", "-E", r"(^|[^A-Za-z0-9_])" + name + r"\s*\(", "--", *group],
                           capture_output=True, text=True).stdout
        hits = []
        for l in p.splitlines():
            f, ln, t = l.split(":", 2)
            if re.match(r"\s*#\s*define\s+" + re.escape(name) + r"\(", t) or \
                    (re.match(r"[A-Za-z_]", t) and re.search(r"\b" + re.escape(name) + r"\s*\(", t) and not t.rstrip().endswith(";")
                     and not t.lstrip().startswith(("return", "if", "else"))):
                if def_shape(src_lines(f), int(ln), name):
                    hits.append((f, int(ln)))
        if hits:
            out = hits
            break
    _c[key] = out
    return out


MACRO_DESCEND = False
PT_TYPE = re.compile(r"\b(pte_t|pmd_t|pud_t|p4d_t|pgd_t)\b")


def trace(name, start, slot, inner, build, resolver, lines_of, depth=1, seen=None):
    """amendment 2: follow `name`'s parameter #slot down to a call of `inner`.
    returns (chain, status, reason); status: found | absent (fully explored, no call) | incomplete.
    chain = [(func, file, line), ..., ('<inner>', file, line_of_call)]"""
    seen = seen or set()
    if depth > MAXDEPTH:
        return None, "incomplete", f"超过 {MAXDEPTH} 层"
    if (name, build) in seen:
        return None, "absent", f"{name} 已在链上"
    cands = [start] if start and def_shape(lines_of(start[0]), start[1], name) else resolver(name, build)
    if not cands:
        return None, "incomplete", f"{name} 的定义没找到"
    sts, whys = [], []
    for f, ln in cands:                                       # amendment 2: every candidate, stubs skipped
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
            sts.append("absent")                              # the entry stops being a page-table entry here
            whys.append(f"{name}（{f}:{ln}）的形参 `{plist[slot].strip()}` 不是页表项类型")
            continue
        calls = calls_in(body)
        direct = [c for c in calls if c[0] == inner and any(has_var(a, var) for a in c[1])] or [c for c in calls if c[0] == inner]
        me = (name, f, ln)
        if direct:
            return [me, (inner, f, direct[0][2])], "found", None
        if kind == "macro" and depth > 1 and not MACRO_DESCEND:
            sts.append("absent")                              # amendment 2: a macro is only checked for a direct use
            whys.append(f"宏 {name}（{f}:{ln}）展开体里没有 {inner}")
            continue
        sub_st = []
        for callee, args, cl in calls:
            if callee == name:
                continue
            idx = next((i for i, a in enumerate(args) if has_var(a, var)), None)
            if idx is None:
                continue
            sub, st, r = trace(callee, None, idx, inner, build, resolver, lines_of, depth + 1, seen | {(name, build)})
            if sub:
                return [me] + sub, "found", None
            sub_st.append(st)
            whys.append(r)
        if not sub_st:
            whys.append(f"{name}（{f}:{ln}）里 {var} 没再传给别的函数")
        sts.append("incomplete" if "incomplete" in sub_st else "absent")
    st = "incomplete" if "incomplete" in sts else "absent"
    return None, st, "；".join(dict.fromkeys(w for w in whys if w))


def lift_fix(r, resolver=None, lines_of=None):
    """C2 (amendment 1): returns (new 依赖操作 text, [use sites], per-build chains) or (None, reason, chains)"""
    resolver, lines_of = resolver or git_resolver, lines_of or src_lines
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
        ch, status, why = trace(wrap, st, int(slot), inner, b, resolver, lines_of)
        chains[b] = {"chain": [list(x) for x in ch] if ch else None, "status": status, "reason": (why or "")[:600] or None}
    found = {b: c for b, c in chains.items() if c["chain"]}
    if not found:
        if all(c["status"] == "absent" for c in chains.values()):
            return None, (f"这几个构建（{'、'.join(chains)}）的实现都不调用 {inner}()：提升依据的是这些构建不走的实现，"
                          f"前提在这些构建上不成立"), chains
        return None, "所有构建都没追到：" + "；".join(f"{b} {c['status']} {c['reason']}" for b, c in chains.items()), chains
    dom = "交换格式项（非 present、非空）" if is_swap(r["prop"]) else "present 项"
    groups = {}
    for b, c in chains.items():
        key = " → ".join(f"{x[0]}（{x[1]}:{x[2]}）" for x in c["chain"][:-1]) + f" 在 {c['chain'][-1][1]}:{c['chain'][-1][2]} 调用 {inner}()" \
            if c["chain"] else (f"实现里不调用 {inner}()" if c["status"] == "absent" else f"没追完（{(c['reason'] or '')[:120]}）")
        groups.setdefault(key, []).append(b)
    text = (f"在 {r['file']}:{r['line']} {r['func']} 把 {var} 作第 {int(slot) + 1} 个参数传给包装 {wrap}()；"
            + "；".join(f"{'、'.join(bs)}：{k}" for k, bs in groups.items()) + f"；{inner}() 只对 {dom}有定义")
    uses = {}
    for b, c in found.items():
        last = c["chain"][-1]
        u = uses.setdefault((last[1], last[2]), {"file": last[1], "line": last[2], "func": c["chain"][-2][0], "op": f"调用 {inner}()",
                                                  "quality": f"源码定位（逐层追，{len(c['chain']) - 1} 层）", "builds": []})
        u["builds"].append(b)
    return text, list(uses.values()), chains


def fix_212(r):
    lines = src_lines(r["file"])
    start = next((i + 1 for i, l in enumerate(lines) if re.match(r"\s*\w[\w\s\*]*\b" + re.escape(r["func"]) + r"\s*\(", l)
                  and not l.rstrip().endswith(";")), None)
    if not start:
        return None
    return find_in_body(lines, start, r"VM_BUG_ON\s*\(.*_present\s*\(")


def build(rows, cards):
    out_rows, out_cards, changes, deliver = [], {}, [], []
    for r0 in rows:
        r, card = copy.deepcopy(r0), copy.deepcopy(cards[r0["no"]])
        no, eng = r["no"], r["engine"]
        use, why, chains = [], None, None
        # ---- corrections
        lifted_ok = False
        if eng == "XV" and r["rule_id"] == "XV-L":
            t, u, chains = lift_fix(r)
            if t:
                changes.append({"no": no, "fix": "C2", "field": "依赖操作.内容", "old": r["依赖操作"]["内容"], "new": t})
                r["依赖操作"]["内容"] = t
                use, lifted_ok = u, True
            else:
                why = u
        if eng == "XV" and not lifted_ok and is_swap(r["prop"]) and PRESENT_TXT in r["依赖操作"]["内容"]:
            t = r["依赖操作"]["内容"].replace(PRESENT_TXT, SWAP_TXT)
            changes.append({"no": no, "fix": "C1", "field": "依赖操作.内容", "old": r["依赖操作"]["内容"], "new": t})
            r["依赖操作"]["内容"] = t
        if eng == "XV" and is_swap(r["prop"]):
            ea = card["资源与性质"].get("expected_actual", "")
            if "是 present 项" in ea:
                changes.append({"no": no, "fix": "C1", "field": "card.资源与性质.expected_actual", "old": ea, "new": EA_SWAP})
                card["资源与性质"]["expected_actual"] = EA_SWAP
        if no == 212 and not r["line"]:
            ln = fix_212(r)
            if ln:
                changes.append({"no": no, "fix": "C3", "field": "line", "old": r["line"], "new": ln})
                r["line"] = ln
                old_rep = card["定位"]["report"]
                card["定位"]["report"] = f"{r['file']}:{ln} {r['func']}"
                changes.append({"no": no, "fix": "C3", "field": "card.定位.report", "old": old_rep, "new": card["定位"]["report"]})
        # ---- sites.use
        if eng in ("P1", "CTX") or (eng == "XV" and r["rule_id"] != "XV-L"):
            use = ev_sites(r)
        elif eng in ("WT", "WS", "ORD", "EC", "XA"):
            cons = card.get("定位", {}).get("consumers") or []
            src = locs("；".join(cons)) if eng in ("EC", "XA") and cons else locs(r["依赖操作"]["内容"])
            q = "任务单消费者" if eng in ("EC", "XA") and cons else "依赖操作文字"
            use = [dict(d, op=OP[eng], quality=q + ("；常量使用行，没核实它受页缓存上限约束" if eng == "ORD" else "")) for d in src]
            if not use:
                why = "没有公共消费者证据" if eng == "EC" else "依赖操作里没有可定位的使用行"
        elif eng in ("TLB", "WK"):
            why = r["依赖操作"]["内容"].split("；")[-1]
        r["sites"] = {"report": {"file": r["file"], "line": r["line"], "func": r["func"]}, "use": use, "use_missing": why if not use else None,
                      "provider": providers(r, card)}
        if chains is not None:
            r["sites"]["lift_chains"] = chains
        # ---- properties
        tag = r["要求的状态"]["来源"]
        kind = "类型模板" if tag.startswith("类型预定义") else "接收方用途" if tag.startswith("接收方用法") else \
            "架构效果" if tag.startswith("多数架构") else "其他"
        pred = ("swap_entry" if is_swap(r["prop"]) else "present") if eng == "XV" else PRED[eng]
        r["properties"] = [{"id": f"{no}.1", "text": r["prop"], "predicate": pred, "rank": 1, "n_support": None,
                            "sources": [{"kind": kind, "tag": tag, "rule": r["rule_id"]}]}]
        # ---- path / direction
        r["path"] = {"evidence_level": r["路径保护"]["状态"], "outcome": outcome_of(no, r["路径保护"]["内容"])}
        r["dir_scan"] = r["dir_expected"] if eng == "WS" else None
        card["候选性质"] = r["properties"]
        card["位置"] = r["sites"]
        ok = bool(use) and bool(r["resource"]) and bool(r["properties"])
        deliver.append({"no": no, "engine": eng, "deliverable": ok, "gap": None if ok else (why or "缺使用点")})
        out_rows.append(r)
        out_cards[no] = card
    return out_rows, out_cards, changes, deliver


# ------------------------------------------------------------------ G0 (criteria 二)
def g0():
    rows = []
    t = "累加 `fs/jbd2/journal.c:1075` freed；公共代码在 fs/proc/task_mmu.c:1748 clear_soft_dirty_pmd；mm/madvise.c:429 madvise_x 等 5 处；v7.3 1.6 万"
    got = locs(t)
    rows.append(("取 文件:行", [(d["file"], d["line"]) for d in got] ==
                 [("fs/jbd2/journal.c", 1075), ("fs/proc/task_mmu.c", 1748), ("mm/madvise.c", 429)] and got[1]["func"] == "clear_soft_dirty_pmd"))
    L1 = ["static inline bool w(struct v *vma, pmd_t pmd)", "{", "\treturn a(vma) && !pmd_soft_dirty(pmd);", "}"]
    L2 = ["static int w(pmd_t pmd) {", "\tif (x) {", "\t\ty = 1;", "\t}", "\treturn xpmd_soft_dirty(pmd);", "}",
          "int z(void) { return pmd_soft_dirty(p); }"]
    L3 = ["int w(pmd_t pmd) { return pmd_soft_dirty(pmd); }"]
    rows.append(("包装体里找内层调用", find_in_body(L1, 1, call_pat("pmd_soft_dirty")) == 3
                 and find_in_body(L2, 1, call_pat("pmd_soft_dirty")) is None and find_in_body(L3, 1, call_pat("pmd_soft_dirty")) == 1))
    rows.append(("交换格式判断", is_swap("调用 x() 时该项是非 present 且非空的交换格式项") and not is_swap("调用 x() 时该项是 present 项")))
    rows.append(("路径结论规则", outcome_of(116, "") == "已证明满足" and outcome_of(5, "可达性：可达（开机约 2 秒）") == "可能不满足"
                 and outcome_of(5, "可达性：不可达（x）") == "未知" and outcome_of(5, "补证层没证出") == "未知"))
    fake = {"no": 9, "engine": "XV", "rule_id": "XV-D", "prop": "调用 f() 时该项是非 present 且非空的交换格式项", "file": "a.c", "line": 3,
            "func": "g", "sig": "dom|f|pte", "resource": "页表项", "evidence": [], "dir_expected": "下行",
            "依赖操作": {"状态": "有", "内容": "在 a.c:3 g 调用 f()，" + PRESENT_TXT, "来源": "x"},
            "要求的状态": {"状态": "有", "内容": "p", "来源": "类型预定义（接口定义域）"}, "路径保护": {"状态": "部分", "内容": "补证层没证出"}}
    fc = {"资源与性质": {"expected_actual": "期望：调用时页表项是 present 项；实际：x"}, "定位": {}}
    nr, nc, ch, _ = build([fake], {9: fc})
    diff = {k for k in fake if nr[0][k] != fake[k]}
    rows.append(("改正只动声明的字段", diff == {"依赖操作"} and nr[0]["依赖操作"]["内容"].endswith(SWAP_TXT)
                 and nc[9]["资源与性质"]["expected_actual"] == EA_SWAP and len(ch) == 2))
    # amendment 1 fixtures: two layers, macro, declaration skipped, variable not passed down, depth limit
    FS = {
        "a.h": ["static inline int w(int vma, pte_t pte)", "{", "\tpte = mid(pte, vma);", "\treturn 0;", "}",
                "pte_t mid(pte_t p, int v);",
                "#define M(x) pte_mkold(x)", "static inline int w2(pte_t q)", "{", "\treturn M(q);", "}",
                "static inline int w3(pte_t q)", "{", "\treturn other(0) + pte_mkold(z);", "}"],
        "arch/riscv/b.c": ["pte_t mid(pte_t p, int v)", "{", "\treturn pte_mkold(p);", "}"],
        "d.h": ["int l1(pte_t a) { return l2(a); }", "int l2(pte_t a) { return l3(a); }", "int l3(pte_t a) { return l4(a); }",
                "int l4(pte_t a) { return l5(a); }", "int l5(pte_t a) { return pte_mkold(a); }"],
    }
    DEF = {("mid", "riscv"): [("arch/riscv/b.c", 1)], ("M", "riscv"): [("a.h", 7)],
           ("l2", "riscv"): [("d.h", 2)], ("l3", "riscv"): [("d.h", 3)], ("l4", "riscv"): [("d.h", 4)], ("l5", "riscv"): [("d.h", 5)]}
    res_f = lambda n, b: DEF.get((n, b), [])  # noqa: E731
    lo = FS.get
    c1, _, _ = trace("w", ("a.h", 1), 1, "pte_mkold", "riscv", res_f, lo)
    c2, _, _ = trace("w2", ("a.h", 8), 0, "pte_mkold", "riscv", res_f, lo)
    c3, _, w3 = trace("w3", ("a.h", 12), 0, "pte_mkold", "riscv", res_f, lo)
    c4, s4, w4 = trace("l1", ("d.h", 1), 0, "pte_mkold", "riscv", res_f, lo, depth=MAXDEPTH - 3)
    rows.append(("逐层追：两层（声明跳过找定义）", c1 == [("w", "a.h", 1), ("mid", "arch/riscv/b.c", 1), ("pte_mkold", "arch/riscv/b.c", 3)]))
    rows.append(("逐层追：经宏", c2 is not None and c2[1][0] == "M" and c2[-1][0] == "pte_mkold"))
    rows.append(("逐层追：变量没传下去时不进入（直接调用不带它也算找到）", c3 is not None and c3[-1][2] == 14))
    rows.append(("逐层追：超过层数停止，记为没追完", c4 is None and s4 == "incomplete" and "超过" in (w4 or "")))
    # amendment 2 fixtures: stub skipped, non page-table parameter stops, fully explored -> absent
    FS2 = {"g.h": ["static inline bool s(pmd_t *p)", "{", "\tBUILD_BUG();", "\treturn false;", "}"],
           "g.c": ["bool s(pmd_t *p)", "{", "\treturn t(p);", "}", "bool t(pmd_t *q)", "{", "\treturn bitop(1, (unsigned long *)q);", "}",
                   "bool bitop(int n, unsigned long *a)", "{", "\treturn pmd_mkold_like(a);", "}"],
           "h.c": ["bool t2(pmd_t *q)", "{", "\treturn pmd_mkold(*q);", "}"]}
    DEF2 = {("s", "riscv"): [("g.h", 1), ("g.c", 1)], ("t", "riscv"): [("g.c", 5)], ("bitop", "riscv"): [("g.c", 9)]}
    r2 = lambda n, b: DEF2.get((n, b), [])  # noqa: E731
    FS2["w.c"] = ["bool w5(pmd_t *p)", "{", "\treturn s(p);", "}"]
    c5, s5, w5 = trace("w5", ("w.c", 1), 0, "pmd_mkold", "riscv", r2, FS2.get)
    c6, s6, w6 = trace("s", None, 0, "pmd_mkold", "riscv", r2, FS2.get)
    rows.append(("修订 2：空壳跳过、非页表项形参不再往下、追完记为确认不调用",
                 c6 is None and s6 == "absent" and "空壳" in w6 and c5 is None and s5 == "absent" and "不是页表项类型" in w5))
    c7, s7, _ = trace("t2", ("h.c", 1), 0, "pmd_mkold", "riscv", r2, FS2.get)
    rows.append(("修订 2：直接调用仍判找到", c7 is not None and s7 == "found"))
    ok = all(x[1] for x in rows)
    for n, v in rows:
        print("OK " if v else "BAD", n)
    save("G0", {"pass": ok, "rows": [{"name": n, "ok": v} for n, v in rows]})
    print("G0", ok)


# ------------------------------------------------------------------ run + G1 (criteria 一, 三)
def git(*a):
    return subprocess.run(["git", "-C", str(SRC), *a], capture_output=True, text=True).stdout.strip()


def run():
    h0, d0 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    old = json.load(open(OLD / "table.json", encoding="utf-8"))
    rows = old["rows"]
    cards = {r["no"]: json.load(open(OLD / "cards" / f"{r['no']:05d}.json", encoding="utf-8")) for r in rows}
    new, ncards, changes, deliver = build(rows, cards)
    out = HERE / "out"
    (out / "cards").mkdir(parents=True, exist_ok=True)
    tab = {k: v for k, v in old.items() if k != "rows"}
    tab["note"] = old["note"] + "；outfix_20261201 改正 C1 交换格式文字、C2 接口提升文字、C3 第 212 行行号，加 sites/properties/path/dir_scan"
    tab["rows"] = new
    json.dump(tab, open(out / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for no, c in ncards.items():
        json.dump(c, open(out / "cards" / f"{no:05d}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(changes, open(out / "changes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(deliver, open(out / "deliverable.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    res = {}
    # G1a
    declared = {(c["no"], c["field"]) for c in changes if not c["field"].startswith("card.")}
    bad = []
    for a, b in zip(rows, new):
        for k in a:
            if a[k] != b[k]:
                f = "依赖操作.内容" if k == "依赖操作" else k
                if (a["no"], f) not in declared or (k == "依赖操作" and {x: y for x, y in a[k].items() if x != "内容"} !=
                                                    {x: y for x, y in b[k].items() if x != "内容"}):
                    bad.append([a["no"], k])
    res["G1a"] = {"rows": len(new), "same_keys_order": [r["row_key"] for r in rows] == [r["row_key"] for r in new],
                  "undeclared_diffs": bad, "pass": len(new) == 301 and not bad and [r["row_key"] for r in rows] == [r["row_key"] for r in new]}
    # G1b
    sw = [r for r in new if r["engine"] == "XV" and is_swap(r["prop"])]
    left = [r["no"] for r in sw if PRESENT_TXT in r["依赖操作"]["内容"] or "present 项有定义" in r["依赖操作"]["内容"].replace("非 present", "")]
    left_ea = [r["no"] for r in sw if "是 present 项" in ncards[r["no"]]["资源与性质"].get("expected_actual", "")]
    n_dep = len({c["no"] for c in changes if c["field"] == "依赖操作.内容" and c["no"] in {r["no"] for r in sw}})
    n_ea = sum(1 for c in changes if c["field"] == "card.资源与性质.expected_actual")
    res["G1b"] = {"swap_rows": len(sw), "dep_changed": n_dep, "ea_changed": n_ea, "left_dep": left, "left_ea": left_ea,
                  "pass": len(sw) == 24 and n_dep == 24 and n_ea == 24 and not left and not left_ea}
    # G1c
    lift = [r for r in new if r["rule_id"] == "XV-L"]
    miss = [[r["no"], r["sites"]["use_missing"]] for r in lift if not r["sites"]["use"]]
    chk, per = [], []
    for r in lift:
        inner = r["sig"].split("|")[2]
        for u in r["sites"]["use"]:
            chk.append(bool(re.search(call_pat(inner), src_lines(u["file"])[u["line"] - 1])))
        ch = r["sites"].get("lift_chains") or {}
        per.append({"no": r["no"], "found_builds": sorted(b for b, c in ch.items() if c["chain"]),
                    "depth": sorted({len(c["chain"]) - 1 for c in ch.values() if c["chain"]}),
                    "status": {b: c.get("status") for b, c in ch.items()},
                    "not_found": {b: (c["reason"] or "")[:200] for b, c in ch.items() if not c["chain"]}})
    absent_all = [m[0] for m in miss if all(c.get("status") == "absent"
                                            for c in (next(x for x in lift if x["no"] == m[0])["sites"].get("lift_chains") or {"_": {}}).values())]
    not_ok = [m for m in miss if m[0] not in absent_all]
    res["G1c"] = {"lift_rows": len(lift), "found": len(lift) - len(miss), "confirmed_absent_all_builds": absent_all, "not_ok": not_ok,
                  "line_has_call": all(chk), "per_row": per, "pass": len(lift) == 23 and not not_ok and all(chk)}
    # G1d
    r212 = next(r for r in new if r["no"] == 212)
    l212 = src_lines(r212["file"])[r212["line"] - 1] if r212["line"] else ""
    res["G1d"] = {"line": r212["line"], "src": l212.strip(), "pass": r212["line"] > 0 and "VM_BUG_ON(" in l212 and "pud_present(" in l212}
    # G1e
    oc = Counter(r["path"]["outcome"] for r in new)
    use_by = Counter(r["engine"] for r in new if r["sites"]["use"])
    nd = [d for d in deliver if not d["deliverable"]]
    res["G1e"] = {"outcome": dict(oc), "use_nonempty_by_engine": dict(use_by), "deliverable": len(new) - len(nd),
                  "gaps": Counter(d["gap"] for d in nd).most_common(), "gap_rows": [d["no"] for d in nd],
                  "pass": all(r.get("sites") and r["properties"] and r["properties"][0]["n_support"] is None and
                              r["path"]["outcome"] in ("已证明满足", "可能不满足", "未知", "不适用") for r in new)
                  and all(r["path"]["outcome"] == "已证明满足" for r in new if r["no"] in (116, 117))
                  and {169, 187, 200} <= {d["no"] for d in nd}}
    # G1f
    files = sorted(p.name for p in (out / "cards").glob("*.json"))
    cbad = []
    declared_c = {(c["no"], c["field"]) for c in changes if c["field"].startswith("card.")}
    for no, c in ncards.items():
        o = cards[no]
        for k in set(o) | set(c):
            if k in ("候选性质", "位置"):
                continue
            if o.get(k) != c.get(k):
                sub = {kk for kk in set(o[k]) | set(c[k]) if o[k].get(kk) != c[k].get(kk)} if isinstance(o.get(k), dict) else {None}
                if not all((no, f"card.{k}.{kk}") in declared_c for kk in sub):
                    cbad.append([no, k, sorted(map(str, sub))])
    res["G1f"] = {"cards": len(files), "names_match": files == sorted(f"{r['no']:05d}.json" for r in new), "undeclared": cbad,
                  "pass": len(files) == 301 and files == sorted(f"{r['no']:05d}.json" for r in new) and not cbad}
    h1, d1 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    res["G1g"] = {"head": [h0, h1], "status_lines": [d0, d1], "pass": h0 == h1 == REV12 and d0 == d1 == 0}
    res["G1_pass"] = all(res[k]["pass"] for k in ("G1a", "G1b", "G1c", "G1d", "G1e", "G1f", "G1g"))
    for k, v in res.items():
        save(k, v)
    write_md(out, new, res, changes)
    print(json.dumps(res, ensure_ascii=False)[:3500])


def write_md(out, rows, res, changes):
    L = ["# 正式主表（outfix_20261201：改正三处模板错误，加结构化字段）", "", f"共 {len(rows)} 行。改动 {len(changes)} 处（见 `changes.json`）。", "",
         "| 检查 | 行数 | 有使用点 | 可直接交付 | 路径：已证明满足 / 可能不满足 / 未知 |", "|---|---|---|---|---|"]
    dl = {d["no"]: d for d in json.load(open(out / "deliverable.json", encoding="utf-8"))}
    for e in sorted({r["engine"] for r in rows}):
        rs = [r for r in rows if r["engine"] == e]
        oc = Counter(r["path"]["outcome"] for r in rs)
        L.append(f"| {e} | {len(rs)} | {sum(1 for r in rs if r['sites']['use'])} | {sum(1 for r in rs if dl[r['no']]['deliverable'])} | "
                 f"{oc['已证明满足']} / {oc['可能不满足']} / {oc['未知']} |")
    L += ["", "## 有缺口的行", "", "| no | 检查 | 原因 |", "|---|---|---|"]
    for d in dl.values():
        if not d["deliverable"]:
            L.append(f"| {d['no']} | {d['engine']} | {d['gap']} |")
    (out / "table.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"g0": g0, "run": run}[sys.argv[1]]()
