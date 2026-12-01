"""wsmain_20261201: put the truncation scan (wfix_20261129, 7 modes) into the official main table as a tenth check, WS
(criteria cc8f2595...). Reads pathchk_20261129/out/table.json, cls2_20261128/out/cards/ and wfix_20261129/out/<mode>/tasks.json.gz
read-only; imports wfix.tkey and taskcard.makefile_chain / ifstack read-only. Writes only under wsmain_20261201/. WSL.

    python3 wsmain.py g0      -> result.json G0
    python3 wsmain.py run     -> out/table.json, out/table.md, out/cards/, result.json G1
"""
import gzip
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OLD_TABLE = CT / "pathchk_20261129" / "out" / "table.json"
OLD_CARDS = CT / "cls2_20261128" / "out" / "cards"
WFIX = CT / "wfix_20261129"
MODES = ("arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32")
MODE_DESC = {
    "arm": "32 位 arm 开 LPAE（主线的 arm 构建，phys_addr_t 64 位）",
    "i386": "32 位 x86 defconfig，不开 PAE",
    "i386am": "32 位 x86 allmodconfig，不开 PAE",
    "arm32": "32 位 arm multi_v7_defconfig，不开 LPAE",
    "mips32": "mips malta_defconfig（MIPS32R2）",
    "ppc32": "powerpc pmac32_defconfig",
    "rv32": "32 位 riscv（带 MMU）",
}
DIRS = {"T-down": ("WS-down", "下行", "公共侧的值交给架构接口时被窄化"),
        "T-up": ("WS-up", "上行", "架构来源的值在公共侧被窄化"),
        "T-wb": ("WS-wb", "上行", "架构写回的字段比写入的值窄")}
SEMANTIC = {"比较", "下标", "累加"}
PROP = "在这些 32 位构建上，这个值跨过边界时放得下目标类型，高位不被截掉"
OK_IF = "能证明这个值放得下目标类型：常量或位数已知、在物理地址宽度以内、已有放得下的检查、只来自常量表、目标是 bool，或调用方传入的值都放得下"
LOOK = "观察这个值在提供端和使用端的位宽与符号：合法输入能否原样表示，转换或编解码之后有没有丢高位、变符号"

sys.path.insert(0, str(WFIX))
import wfix  # noqa: E402   (tkey only)
sys.path.insert(0, str(CT / "taskcard_20261125"))
import taskcard as TC  # noqa: E402   (makefile_chain / ifstack only)

tkey = wfix.tkey


# ------------------------------------------------------------------ rows (criteria 一.1, 一.2)
def collect(tasks_by_mode):
    """tkey -> [(mode, task)] for every 候选 task, modes in MODES order"""
    g = defaultdict(list)
    for m in MODES:
        for t in tasks_by_mode.get(m, []):
            if t.get("verdict") == "候选":
                g[tkey(t)].append((m, t))
    return g


def cons_text(c):
    return f"{c.get('kind')} `{c.get('file')}:{c.get('line')}` {c.get('text') or c.get('why') or ''}".strip()


def make_row(rev, items):
    m0, t0 = items[0]
    n0 = t0.get("narrow") or {}
    file, func = t0["F"].split(":", 1)
    rid, dexp, case = DIRS[t0["mode"]]
    arg = t0.get("arg")
    a = "-" if arg is None else arg
    st, dt, txt = n0.get("src_type"), n0.get("dst_type"), n0.get("src_text") or ""
    iface = t0["iface"]
    if t0["mode"] == "T-down":
        res = f"作为第 {arg} 个实参传给 `{iface}()` 的值 `{txt}`（{st} → {dt}）"
    elif t0["mode"] == "T-up":
        res = f"`{iface}()` 返回、在公共侧放进更窄类型的值 `{txt}`（{st} → {dt}）"
    else:
        res = f"`{iface}()` 经指针写回的字段 `{txt}`（{st} → {dt}）"
    ev, cons, sides = [], [], []
    for m, t in items:
        n = t.get("narrow") or {}
        ev.append({"build": n.get("build", m), "mode": m, "unit": n.get("unit") or t.get("unit"), "F": t["F"], "line": t["line"],
                   "col": t.get("col"), "kind": t["mode"], "iface": t["iface"], "arg": t.get("arg"), "bind": t.get("bind"),
                   "src_type": n.get("src_type"), "dst_type": n.get("dst_type"), "src_text": n.get("src_text"),
                   "target_kind": n.get("target_kind"), "guards": [], "config": []})
        for c in n.get("consumers", []):
            s = cons_text(c)
            if s not in cons:
                cons.append(s)
        w = t.get("wide") or {}
        wb = w.get("build") or ("类型推断" if w.get("inferred") else "未定位")
        sides.append((m, f"{m}（{n.get('src_type')}，{n.get('src_bits')} 位 → {n.get('dst_type')}，{n.get('dst_bits')} 位）：窄化", wb,
                      "也窄化" if w.get("narrow") else "不窄化", w.get("why", ""), bool(w.get("located")) and not w.get("inferred")))
    kinds = {c.get("kind") for _, t in items for c in (t.get("narrow") or {}).get("consumers", [])}
    reach = (n0.get("reach") or {})
    row = {
        "engine": "WS", "check": "类型或位宽失配", "prio": 2, "file": file, "line": t0["line"], "func": func,
        "arch": ",".join(m for m, _ in items),
        "sig": f"WS|{t0['mode']}|{iface}#{a}|{st}->{dt}",
        "resource": res, "prop": PROP, "ok_if": OK_IF, "verdict": "候选", "evidence": ev,
        "no": None, "cols_from": "wsmain：wfix_20261129 截断扫描候选任务（按 tkey 合并各模式）",
        "check_old": "类型一致性检查", "rule_id": rid,
        "row_key": f"{rev}|WS|{t0['mode']}|{iface}#{a}|{file}|{func}|{t0['line']}|{t0.get('col')}",
        "dir_measured": None, "dir_note": f"方向来自截断扫描的认定（{t0['mode']}），没有按边界记录两端另行核实",
        "case": case, "corr": "原文形态", "dir_expected": dexp, "dir_evidence": [], "check3": "资源格式不匹配",
        "依赖操作": {"状态": "有" if kinds & SEMANTIC else "部分",
                   "内容": "；".join(cons) if cons else "扫描没有记下消费点",
                   "来源": "wfix 消费点（窄侧构建）"},
        "要求的状态": {"状态": "有", "内容": PROP, "来源": "类型预定义（位宽）"},
        "各架构的处理": {"状态": "有" if all(s[5] for s in sides) else "部分",
                     "内容": "；".join(f"{s[1]}；宽侧 {s[2]}：{s[3]}（{s[4]}）" for s in sides),
                     "来源": "wfix 窄侧 + 宽侧（实测或类型推断）"},
        "路径保护": {"状态": "部分",
                   "内容": f"放得下检查（fit_guard）、常量表、跨函数值域都没有证出；可达性：{reach.get('verdict')}（{reach.get('why')}）",
                   "来源": "wfix 判定"},
    }
    return row


def build_rows(rev, tasks_by_mode, start_no):
    g = collect(tasks_by_mode)
    rows = [make_row(rev, items) for items in g.values()]
    rows.sort(key=lambda r: (r["file"], r["line"], r["evidence"][0]["col"] or 0, r["evidence"][0]["iface"], r["evidence"][0]["arg"] or -1))
    for i, r in enumerate(rows):
        r["no"] = start_no + i
    return rows


# ------------------------------------------------------------------ cards (criteria 一.3)
def make_card(rev, r):
    units = []
    for e in r["evidence"]:
        if e["unit"] and e["unit"] not in units:
            units.append(e["unit"])
    try:
        ifs = TC.ifstack(r["file"], r["line"])
    except Exception as ex:                                   # noqa: BLE001
        ifs = [{"error": str(ex)}]
    comp = [{"at": f"{r['file']}:{r['line']}", "unit": u, "ifs": ifs, "makefile": TC.makefile_chain(u)} for u in units]
    near = r["依赖操作"]["内容"].split("；") if r["依赖操作"]["状态"] != "缺" else []
    modes = r["arch"].split(",")
    return {
        "no": r["no"],
        "定位": {"rev": rev, "report": f"{r['file']}:{r['line']} {r['func']}", "engine": "WS",
               "consumers": [f"{r['file']}:{r['line']} {r['func']}"], "n_consumers": 1,
               "bindings": {e["mode"]: [e["bind"]] for e in r["evidence"] if e.get("bind")}},
        "资源与性质": {"resource": r["resource"], "property": r["prop"], "ok_if": r["ok_if"]},
        "触发配置": {"builds": [{"mode": m, "config": MODE_DESC[m]} for m in modes], "compile": comp},
        "到达路径": "需人工（本轮没有对 WS 行做调用图搜索）",
        "运行时开关": "需人工",
        "前置状态": "需人工",
        "观测点": {"n": len(near), "debug_configs": [], "near": near, "note": "截断后的值在哪里被用到（扫描的消费点）"},
        "差分对照": {"deviant": modes, "对照": [x.split("：")[0] for x in r["各架构的处理"]["内容"].split("；宽侧 ")[1:]],
                 "bindings_differ": None, "note": "窄侧是这些 32 位构建；宽侧见“各架构的处理”"},
        "平台需求": f"需人工（提示：{'；'.join(MODE_DESC[m] for m in modes)}；要让这个值超过目标类型的位数）",
        "自动程度": {"定位": "自动", "资源与性质": "自动", "到达路径": "需人工", "触发配置": "自动（构建配置 + Makefile 链）",
                 "运行时开关": "需人工", "前置状态": "需人工", "观测点": "半自动（扫描的消费点）", "差分对照": "自动",
                 "平台需求": "需人工", "前置状态入口": "需人工"},
        "前置状态入口": "需人工",
        "分类": {"类别": r["check3"], "子情形": r["case"], "对应程度": r["corr"], "预期方向": r["dir_expected"], "实测方向": None,
               "方向说明": r["dir_note"], "方向证据": [], "规则": r["rule_id"], "行键": r["row_key"], "按类的观察要点": LOOK},
    }


# ------------------------------------------------------------------ G0 (criteria 二)
def fake(F, line, iface, mode, arg, verdict="候选", cons=("传出",), wide_loc=True, build="i386", src_bits=64):
    return {"F": F, "line": line, "col": 3, "iface": iface, "mode": mode, "arg": arg, "verdict": verdict, "unit": F.split(":")[0],
            "narrow": {"build": build, "unit": F.split(":")[0], "src_type": "u64", "src_bits": src_bits, "dst_type": "u32", "dst_bits": 32,
                       "src_text": "x", "target_kind": "param", "reach": {"verdict": "可达性待证", "why": "只有类型上界"},
                       "consumers": [{"kind": k, "file": "a.c", "line": line, "text": k} for k in cons]},
            "wide": {"located": wide_loc, "build": "x86_64" if wide_loc else None, "narrow": False, "why": "不窄化" if wide_loc else "没编入"}}


def g0():
    old_keys = set(json.load(open(OLD_TABLE, encoding="utf-8"))["rows"][0])
    T = {"i386": [fake("a.c:f", 10, "ioremap", "T-down", 0), fake("a.c:f", 10, "ioremap", "T-down", 1),
                  fake("b.c:g", 5, "get", "T-up", None, cons=("比较",)), fake("c.c:h", 7, "rd", "T-wb", None, wide_loc=False),
                  fake("d.c:k", 9, "x", "T-down", 0, verdict="反证")],
         "i386am": [fake("a.c:f", 10, "ioremap", "T-down", 0)]}
    rows = build_rows("REV", T, 1000)
    by = {(r["file"], r["evidence"][0]["arg"]): r for r in rows}
    checks = [
        ("同一 tkey 两个模式 → 一行，arch 两个，evidence 两条",
         by[("a.c", 0)]["arch"] == "i386,i386am" and len(by[("a.c", 0)]["evidence"]) == 2),
        ("同一位置实参号不同 → 两行", ("a.c", 1) in by and by[("a.c", 1)]["arch"] == "i386"),
        ("三个方向的 rule_id / dir_expected / case",
         (by[("a.c", 0)]["rule_id"], by[("a.c", 0)]["dir_expected"]) == ("WS-down", "下行")
         and (by[("b.c", None)]["rule_id"], by[("b.c", None)]["dir_expected"], by[("b.c", None)]["case"]) == ("WS-up", "上行", DIRS["T-up"][2])
         and (by[("c.c", None)]["rule_id"], by[("c.c", None)]["dir_expected"]) == ("WS-wb", "上行")),
        ("只有传出 → 依赖操作部分；有比较 → 有",
         by[("a.c", 0)]["依赖操作"]["状态"] == "部分" and by[("b.c", None)]["依赖操作"]["状态"] == "有"),
        ("宽侧没定位 → 各架构的处理部分", by[("c.c", None)]["各架构的处理"]["状态"] == "部分"
         and by[("a.c", 0)]["各架构的处理"]["状态"] == "有"),
        ("非候选不出行", not any(r["file"] == "d.c" for r in rows) and len(rows) == 4),
        ("键集合和原表行相同", all(set(r) == old_keys for r in rows)),
        ("no 连续", [r["no"] for r in rows] == list(range(1000, 1004))),
    ]
    with tempfile.TemporaryDirectory() as d:                   # card on a fake row must build (makefile_chain on a missing file is empty)
        c = make_card("REV", rows[0])
        old_card_keys = set(json.load(open(OLD_CARDS / "00220.json", encoding="utf-8")))
        checks.append(("任务单键集合和原任务单相同", set(c) == old_card_keys))
    ok = all(x[1] for x in checks)
    for n, v in checks:
        print("OK " if v else "BAD", n)
    save("G0", {"pass": ok, "rows": [{"name": n, "ok": v} for n, v in checks]})
    print("G0", ok)


# ------------------------------------------------------------------ run + G1 (criteria 一, 三)
def git(*a):
    return subprocess.run(["git", "-C", "/root/repos/linux", *a], capture_output=True, text=True).stdout.strip()


def run():
    head0, dirty0 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    old = json.load(open(OLD_TABLE, encoding="utf-8"))
    rev = old["rev"]
    tasks = {m: json.load(gzip.open(WFIX / "out" / m / "tasks.json.gz", "rt", encoding="utf-8")) for m in MODES}
    cand = sum(1 for m in MODES for t in tasks[m] if t.get("verdict") == "候选")
    uniq = len({tkey(t) for m in MODES for t in tasks[m] if t.get("verdict") == "候选"})
    start = max(r["no"] for r in old["rows"]) + 1
    new = build_rows(rev, tasks, start)
    rows = [*old["rows"], *new]
    out = HERE / "out"
    (out / "cards").mkdir(parents=True, exist_ok=True)
    tab = {k: v for k, v in old.items() if k != "rows"}
    tab["note"] = old["note"] + "；wsmain_20261201 在后面追加第十个检查 WS（截断扫描 wfix_20261129 的 7 种 32 位构建，候选按位置合并，优先级二）"
    tab["ws_source"] = "wfix_20261129/out/<mode>/tasks.json.gz"
    tab["rows"] = rows
    json.dump(tab, open(out / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # cards
    for p in sorted(OLD_CARDS.glob("*.json")):
        shutil.copyfile(p, out / "cards" / p.name)
    for r in new:
        json.dump(make_card(rev, r), open(out / "cards" / f"{r['no']:05d}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ---- gates
    res = {}
    res["G1a"] = {"pass": rows[:len(old["rows"])] == old["rows"] and len(old["rows"]) == 223}
    nos = [r["no"] for r in new]
    res["G1b"] = {"candidate_tasks": cand, "unique_tkey": uniq, "new_rows": len(new),
                  "pass": len(new) == uniq == 78 and all(r["engine"] == "WS" and r["check"] == "类型或位宽失配" and r["verdict"] == "候选" for r in new)
                  and nos == list(range(start, start + len(new))) and not set(nos) & {r["no"] for r in old["rows"]}
                  and len({r["row_key"] for r in rows}) == len(rows)}
    reg = json.load(open(CT / "wscan_20261128" / "result.json", encoding="utf-8"))["G3"]["cases"]
    hit = []
    for c in reg:
        f, fn = c["F"].split(":", 1)
        n = [r["no"] for r in new if r["file"] == f and r["func"] == fn and c["mode"] in r["arch"].split(",")]
        hit.append({"mode": c["mode"], "F": c["F"], "rows": n})
    res["G1c"] = {"cases": hit, "pass": all(h["rows"] for h in hit) and len(hit) == 8}
    by = Counter((r["check"], r["engine"]) for r in rows)
    cls = Counter(r["check"] for r in rows)
    res["G1d"] = {"by_check": dict(cls), "by_check_engine": {f"{k[0]}|{k[1]}": v for k, v in sorted(by.items())},
                  "pass": cls["类型或位宽失配"] == 12 + len(new) and cls["资源状态失配"] == 211}
    same = all((out / "cards" / p.name).read_bytes() == p.read_bytes() for p in OLD_CARDS.glob("*.json"))
    ck = set(json.load(open(OLD_CARDS / "00220.json", encoding="utf-8")))
    newc = [out / "cards" / f"{r['no']:05d}.json" for r in new]
    res["G1e"] = {"old_cards": len(list(OLD_CARDS.glob("*.json"))), "old_identical": same, "new_cards": sum(p.exists() for p in newc),
                  "pass": same and all(p.exists() and set(json.load(open(p, encoding="utf-8"))) == ck for p in newc)}
    oldpos = {(r["file"], r["line"], r["func"]): r["no"] for r in old["rows"]}
    ov = [[r["no"], oldpos[(r["file"], r["line"], r["func"])]] for r in new if (r["file"], r["line"], r["func"]) in oldpos]
    res["G1f"] = {"overlaps": ov, "n": len(ov)}
    head1, dirty1 = git("rev-parse", "HEAD")[:12], len(git("status", "--porcelain").splitlines())
    res["G1g"] = {"head": [head0, head1], "status_lines": [dirty0, dirty1], "pass": head0 == head1 == rev[:12] and dirty0 == dirty1 == 0}
    res["G1_pass"] = all(res[k]["pass"] for k in ("G1a", "G1b", "G1c", "G1d", "G1e", "G1g"))
    for k, v in res.items():
        save(k, v)
    write_md(out, rows, new, res)
    print(json.dumps({k: (v if k == "G1_pass" else {x: y for x, y in v.items() if x != "cases"}) for k, v in res.items()},
                     ensure_ascii=False)[:3000])


def write_md(out, rows, new, res):
    L = ["# 正式主表（wsmain_20261201：原 223 行 + WS 截断扫描）", "",
         f"共 {len(rows)} 行；WS 新增 {len(new)} 行（`no` {new[0]['no']}～{new[-1]['no']}，优先级二）。", "",
         "| 类别 | 引擎 | 行数 |", "|---|---|---|"]
    for k, v in sorted(Counter((r["check"], r["engine"]) for r in rows).items()):
        L.append(f"| {k[0]} | {k[1]} | {v} |")
    L += ["", "## WS 新行", "", "| no | 方向 | 文件:行 | 函数 | 接口 | 类型 | 构建 | 依赖操作 |", "|---|---|---|---|---|---|---|---|"]
    for r in new:
        e = r["evidence"][0]
        L.append(f"| {r['no']} | {r['dir_expected']}（{e['kind']}） | {r['file']}:{r['line']} | {r['func']} | {e['iface']} | "
                 f"{e['src_type']} → {e['dst_type']} | {r['arch']} | {r['依赖操作']['状态']} |")
    (out / "table.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def save(key, val):
    p = HERE / "result.json"
    r = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    r[key] = val
    json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    {"g0": g0, "run": run}[sys.argv[1]]()
