"""Parameterized WS (32-bit truncation scan) table & card merger with tiered mode switch.

Converges wsmain_20261201 + wfix.tkey + taskcard.{ifstack,makefile_chain} into a
self-contained module with no hardcoded paths or cross-round imports.
Supports `--ws={none|lite|full}` and gracefully records missing WS scan archives.
"""
import copy
import os
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from . import textutil as TU

ALL_MODES = ("arm", "i386", "i386am", "arm32", "mips32", "ppc32", "rv32")
LITE_MODES = ("arm", "i386")
WS_MODES_BY_PROFILE = {
    "none": (),
    "lite": LITE_MODES,
    "full": ALL_MODES,
}

MODE_DESC = {
    "arm": "32 位 arm 开 LPAE（主线的 arm 构建，phys_addr_t 64 位）",
    "i386": "32 位 x86 defconfig，不开 PAE",
    "i386am": "32 位 x86 allmodconfig，不开 PAE",
    "arm32": "32 位 arm multi_v7_defconfig，不开 LPAE",
    "mips32": "mips malta_defconfig（MIPS32R2）",
    "ppc32": "powerpc pmac32_defconfig",
    "rv32": "32 位 riscv（带 MMU）",
}

DIRS = {
    "T-down": ("WS-down", "下行", "公共侧的值交给架构接口时被窄化"),
    "T-up": ("WS-up", "上行", "架构来源的值在公共侧被窄化"),
    "T-wb": ("WS-wb", "上行", "架构写回的字段比写入的值窄"),
}
SEMANTIC = {"比较", "下标", "累加", "位域写入"}
PROP = "在这些 32 位构建上，这个值跨过边界时放得下目标类型，高位不被截掉"
OK_IF = "能证明这个值放得下目标类型：常量或位数已知、在物理地址宽度以内、已有放得下的检查、只来自常量表、目标是 bool，或调用方传入的值都放得下"
LOOK = "观察这个值在提供端和使用端的位宽与符号：合法输入能否原样表示，转换或编解码之后有没有丢高位、变符号"


def tkey(t):
    return (t["F"], t["line"], t.get("col"), t["iface"], t["mode"], t.get("arg"))


def collect(tasks_by_mode, modes=ALL_MODES):
    """Group candidate tasks by `tkey`, preserving `modes` order."""
    g = defaultdict(list)
    for m in modes:
        for t in tasks_by_mode.get(m, ()):
            if t.get("verdict") == "候选":
                g[tkey(t)].append((m, t))
    return g


def cons_text(c):
    return f"{c.get('kind')} `{c.get('file')}:{c.get('line')}` {c.get('text') or c.get('why') or ''}".strip()


def make_row(rev, items):
    _m0, t0 = items[0]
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
        ev.append({
            "build": n.get("build", m), "mode": m, "unit": n.get("unit") or t.get("unit"),
            "F": t["F"], "line": t["line"], "col": t.get("col"), "kind": t["mode"],
            "iface": t["iface"], "arg": t.get("arg"), "bind": t.get("bind"),
            "src_type": n.get("src_type"), "dst_type": n.get("dst_type"),
            "src_text": n.get("src_text"), "target_kind": n.get("target_kind"),
            "guards": [], "config": [],
        })
        for c in n.get("consumers", []):
            s = cons_text(c)
            if s not in cons:
                cons.append(s)
        w = t.get("wide") or {}
        wb = w.get("build") or ("类型推断" if w.get("inferred") else "未定位")
        sides.append((
            m,
            f"{m}（{n.get('src_type')}，{n.get('src_bits')} 位 → {n.get('dst_type')}，{n.get('dst_bits')} 位）：窄化",
            wb,
            "也窄化" if w.get("narrow") else "不窄化",
            w.get("why", ""),
            bool(w.get("located")) and not w.get("inferred"),
        ))
    kinds = {c.get("kind") for _, t in items for c in (t.get("narrow") or {}).get("consumers", [])}
    reach = n0.get("reach") or {}
    return {
        "engine": "WS", "check": "类型或位宽失配", "prio": 2, "file": file, "line": t0["line"], "func": func,
        "arch": ",".join(m for m, _ in items),
        "sig": f"WS|{t0['mode']}|{iface}#{a}|{st}->{dt}",
        "resource": res, "prop": PROP, "ok_if": OK_IF, "verdict": "候选", "evidence": ev,
        "no": None, "cols_from": "wsmain：wfix_20261129 截断扫描候选任务（按 tkey 合并各模式）",
        "check_old": "类型一致性检查", "rule_id": rid,
        "row_key": f"{rev}|WS|{t0['mode']}|{iface}#{a}|{file}|{func}|{t0['line']}|{t0.get('col')}",
        "dir_measured": None, "dir_note": f"方向来自截断扫描的认定（{t0['mode']}），没有按边界记录两端另行核实",
        "case": case, "corr": "原文形态", "dir_expected": dexp, "dir_evidence": [], "check3": "资源格式不匹配",
        "依赖操作": {
            "状态": "有" if kinds & SEMANTIC else "部分",
            "内容": "；".join(cons) if cons else "扫描没有记下消费点",
            "来源": "wfix 消费点（窄侧构建）",
        },
        "要求的状态": {"状态": "有", "内容": PROP, "来源": "类型预定义（位宽）"},
        "各架构的处理": {
            "状态": "有" if all(s[5] for s in sides) else "部分",
            "内容": "；".join(f"{s[1]}；宽侧 {s[2]}：{s[3]}（{s[4]}）" for s in sides),
            "来源": "wfix 窄侧 + 宽侧（实测或类型推断）",
        },
        "路径保护": {
            "状态": "部分",
            "内容": f"放得下检查（fit_guard）、常量表、跨函数值域都没有证出；可达性：{reach.get('verdict')}（{reach.get('why')}）",
            "来源": "wfix 判定",
        },
    }


def build_rows(rev, tasks_by_mode, start_no, *, modes=ALL_MODES):
    g = collect(tasks_by_mode, modes=modes)
    rows = [make_row(rev, items) for items in g.values()]
    rows.sort(
        key=lambda r: (
            r["file"], r["line"], r["evidence"][0]["col"] or 0,
            r["evidence"][0]["iface"], r["evidence"][0]["arg"] or -1,
        )
    )
    for i, r in enumerate(rows):
        r["no"] = start_no + i
    return rows


# ------------------------------------------------------------------ self-contained card helpers
class SourceConfigHelper:
    """Self-contained ifstack & makefile_chain over any src_root (or git_rev)."""
    def __init__(self, src_root, *, git_rev=None):
        self.src_root = Path(src_root) if src_root else None
        self.git_rev = git_rev
        self._src = TU.SourceCache(src_root, git_rev=git_rev) if src_root else None
        self._mk = {}

    def _read_text(self, rel):
        if self._src is None:
            return None
        s = self._src.get(rel)
        return s[0] if s else None

    def ifstack(self, rel, ln):
        raw = self._read_text(rel)
        if raw is None:
            return []
        stripped = TU.blank(raw).splitlines()
        st = []
        for i, l in enumerate(stripped[:ln], 1):
            m = re.match(r"\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)", l)
            if not m:
                continue
            k, c = m.group(1), m.group(2).strip()
            if k in ("if", "ifdef", "ifndef"):
                st.append([k, c, i])
            elif k in ("elif", "else") and st:
                st[-1] = [k + "（接 " + st[-1][0] + " " + st[-1][1] + "）", c, i]
            elif k == "endif" and st:
                st.pop()
        return [
            {"cond": f"#{k} {c}".strip(), "line": i, "configs": sorted(set(re.findall(r"CONFIG_(\w+)", k + " " + c)))}
            for k, c, i in st if re.search(r"CONFIG_\w+", k + " " + c)
        ]

    def makefile_chain(self, rel):
        if rel in self._mk:
            return self._mk[rel]
        out = []
        if rel and rel.endswith(".c") and self.src_root is not None:
            d, name = os.path.dirname(rel), os.path.basename(rel)[:-2] + ".o"
            while d:
                for mk in ("Makefile", "Kbuild"):
                    txt = self._read_text(f"{d}/{mk}")
                    if txt is None:
                        continue
                    txt = txt.replace("\\\n", " ")
                    for l in txt.split("\n"):
                        if re.search(r"(^|[\s=])" + re.escape(name) + r"(\s|$)", l) and not l.lstrip().startswith("#"):
                            cs = re.findall(r"CONFIG_(\w+)", l)
                            out.append({"makefile": f"{d}/{mk}", "line": l.strip()[:120], "configs": sorted(set(cs))})
                name = os.path.basename(d) + "/"
                d = os.path.dirname(d)
            for mk in ("Makefile", "Kbuild"):
                txt = self._read_text(mk)
                if txt is None:
                    continue
                for l in txt.replace("\\\n", " ").split("\n"):
                    if re.search(r"(^|[\s=])" + re.escape(name) + r"(\s|$)", l) and not l.lstrip().startswith("#"):
                        out.append({"makefile": mk, "line": l.strip()[:120], "configs": sorted(set(re.findall(r"CONFIG_(\w+)", l)))})
        self._mk[rel] = out
        return out


def make_card(rev, r, helper=None):
    units = []
    for e in r["evidence"]:
        if e["unit"] and e["unit"] not in units:
            units.append(e["unit"])
    try:
        ifs = helper.ifstack(r["file"], r["line"]) if helper else []
    except Exception as ex:  # noqa: BLE001
        ifs = [{"error": str(ex)}]
    comp = [
        {"at": f"{r['file']}:{r['line']}", "unit": u, "ifs": ifs, "makefile": helper.makefile_chain(u) if helper else []}
        for u in units
    ]
    near = r["依赖操作"]["内容"].split("；") if r["依赖操作"]["状态"] != "缺" else []
    modes = r["arch"].split(",")
    return {
        "no": r["no"],
        "定位": {
            "rev": rev, "report": f"{r['file']}:{r['line']} {r['func']}", "engine": "WS",
            "consumers": [f"{r['file']}:{r['line']} {r['func']}"], "n_consumers": 1,
            "bindings": {e["mode"]: [e["bind"]] for e in r["evidence"] if e.get("bind")},
        },
        "资源与性质": {"resource": r["resource"], "property": r["prop"], "ok_if": r["ok_if"]},
        "触发配置": {"builds": [{"mode": m, "config": MODE_DESC[m]} for m in modes], "compile": comp},
        "到达路径": "需人工（本轮没有对 WS 行做调用图搜索）",
        "运行时开关": "需人工",
        "前置状态": "需人工",
        "观测点": {"n": len(near), "debug_configs": [], "near": near, "note": "截断后的值在哪里被用到（扫描的消费点）"},
        "差分对照": {
            "deviant": modes,
            "对照": [x.split("：")[0] for x in r["各架构的处理"]["内容"].split("；宽侧 ")[1:]],
            "bindings_differ": None, "note": "窄侧是这些 32 位构建；宽侧见“各架构的处理”",
        },
        "平台需求": f"需人工（提示：{'；'.join(MODE_DESC[m] for m in modes)}；要让这个值超过目标类型的位数）",
        "自动程度": {
            "定位": "自动", "资源与性质": "自动", "到达路径": "需人工",
            "触发配置": "自动（构建配置 + Makefile 链）", "运行时开关": "需人工",
            "前置状态": "需人工", "观测点": "半自动（扫描的消费点）",
            "差分对照": "自动", "平台需求": "需人工", "前置状态入口": "需人工",
        },
        "前置状态入口": "需人工",
        "分类": {
            "类别": r["check3"], "子情形": r["case"], "对应程度": r["corr"],
            "预期方向": r["dir_expected"], "实测方向": None, "方向说明": r["dir_note"],
            "方向证据": [], "规则": r["rule_id"], "行键": r["row_key"], "按类的观察要点": LOOK,
        },
    }


def merge_ws_into_table(
    base_table,
    base_cards,
    *,
    ws_profile="none",
    ws_dir=None,
    src_root=None,
    git_rev=None,
    rev=None,
    note_suffix=None,
):
    """Append WS rows & cards (per `ws_profile`: none|lite|full) without mutating `base_table`."""
    if ws_profile not in WS_MODES_BY_PROFILE:
        raise ValueError(f"invalid ws_profile: {ws_profile}")
    req_modes = WS_MODES_BY_PROFILE[ws_profile]
    rev = rev or base_table.get("rev") or "unknown"
    old_rows = copy.deepcopy(base_table["rows"])
    new_cards = copy.deepcopy(base_cards) if base_cards is not None else {}

    if not req_modes:
        status = {
            "ws_profile": ws_profile, "requested_modes": [], "present_modes": [], "missing_modes": [],
            "candidate_tasks": 0, "new_ws_rows": 0, "total_rows": len(old_rows),
        }
        return copy.deepcopy(base_table), new_cards, status

    tasks_by_mode = {}
    present_modes, missing_modes = [], []
    per_mode_counts = {}
    for m in req_modes:
        p = (Path(ws_dir) / m / "tasks.json.gz") if ws_dir else None
        if p and p.exists():
            ts = TU.jload(p)
            tasks_by_mode[m] = ts
            present_modes.append(m)
            per_mode_counts[m] = {"tasks": len(ts), "candidates": sum(1 for t in ts if t.get("verdict") == "候选")}
        else:
            missing_modes.append(m)

    if not present_modes:
        status = {
            "ws_profile": ws_profile, "requested_modes": list(req_modes),
            "present_modes": [], "missing_modes": missing_modes, "per_mode": per_mode_counts,
            "candidate_tasks": 0, "new_ws_rows": 0, "total_rows": len(old_rows),
            "note": "未找到该版本的 WS 扫描存档，已优雅跳过 WS 追加",
        }
        return copy.deepcopy(base_table), new_cards, status

    start_no = (max(r["no"] for r in old_rows) + 1) if old_rows else 1
    ws_rows = build_rows(rev, tasks_by_mode, start_no, modes=present_modes)
    helper = SourceConfigHelper(src_root, git_rev=git_rev) if src_root else None
    for r in ws_rows:
        new_cards[r["no"]] = make_card(rev, r, helper=helper)

    rows = [*old_rows, *ws_rows]
    tab = {k: copy.deepcopy(v) for k, v in base_table.items() if k != "rows"}
    if note_suffix is None:
        note_suffix = (
            f"；static_analyzer.ws_merge（ws={ws_profile}，可用模式={','.join(present_modes)}）"
            f"追加 {len(ws_rows)} 行 WS 截断候选"
        )
    tab["note"] = base_table.get("note", "") + note_suffix
    tab["ws_source"] = f"{ws_dir}/<mode>/tasks.json.gz"
    tab["rows"] = rows
    status = {
        "ws_profile": ws_profile,
        "requested_modes": list(req_modes),
        "present_modes": present_modes,
        "missing_modes": missing_modes,
        "per_mode": per_mode_counts,
        "candidate_tasks": sum(v["candidates"] for v in per_mode_counts.values()),
        "new_ws_rows": len(ws_rows),
        "total_rows": len(rows),
        "by_check": dict(Counter(r["check"] for r in rows)),
    }
    return tab, new_cards, status
