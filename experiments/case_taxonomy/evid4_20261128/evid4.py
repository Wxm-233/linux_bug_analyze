"""evid4_20261128 (plan14 round 2): give every official main-table row the four pieces of evidence the new Design asks for --
dependent operation, required state (+ its source), per-architecture handling, path protection (+ who judged sufficiency).
Mechanical, from existing outputs only. Windows Python.
    python evid4.py run       G1..G3 -> out/
    python evid4.py spot      G4 -> out/spotcheck.md
"""
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
OUT = HERE / "out"
TABLE = CT / "cls2_20261128" / "out" / "table.json"
CARDS = CT / "cls2_20261128" / "out" / "cards"
PROOF = CT / "p1xvprove_20261128" / "out" / "proved.json"
CHAINS = CT / "widthchain_20261128" / "out" / "chains.json"
COLS = ("依赖操作", "要求的状态", "各架构的处理", "路径保护")
SRC_OF = {"WT": "类型预定义（位宽）", "P1": "类型预定义（接口定义域）", "XV": "类型预定义（接口定义域）", "TLB": "类型预定义（刷新）",
          "CTX": "类型预定义（上下文）", "ORD": "接收方用法（页缓存上限）", "XA": "接收方用法（架构实现里的断言）",
          "EC": "多数架构", "WK": "多数架构（默认实现的效果）"}
SEMANTIC = {"比较", "真值判断", "累加", "下标", "传出"}


def save(k, v):
    p = HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d[k] = v
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


def col(state, text, src):
    return {"状态": state, "内容": text, "来源": src}


def iface_of(r):
    p = r["sig"].split("|")
    return p[0] if r["engine"] == "P1" else (p[1] if len(p) > 1 else "")


def dep_op(r, card, chain):
    e = r["engine"]
    cons = (card.get("定位") or {}).get("consumers") or []
    if e == "WT":
        if chain is None:
            return col("缺", "没有这一行的截断使用链", "widthchain")
        N = chain["narrow"]
        sem = [c for c in N.get("consumers", []) if c["kind"] in SEMANTIC]
        if chain["verdict"].startswith("完整") and (sem or chain["verdict"] == "完整：反证"):
            cs = sem or N.get("consumers", [])
            txt = "；".join(f"{c['kind']} `{c['file']}:{c['line']}` {c.get('text') or c.get('why', '')}"
                           + (f"（{c['via']}）" if c.get("via") else "") for c in cs[:3])
            return col("有", txt or chain["why"], "widthchain 窄构建（arm）")
        return col("部分", f"断点：{chain['why']}", "widthchain")
    if not cons:
        return col("缺", "任务单没有消费点", "任务单 定位")
    where = "；".join(cons[:3]) + (f" 等 {len(cons)} 处" if len(cons) > 3 else "")
    ifc = iface_of(r)
    if e in ("P1", "XV"):
        return col("有", f"在 {where} 调用 {ifc or '该接口'}()，它只对 present 项有定义", "任务单 定位")
    if e == "ORD":
        return col("有", f"在 {where} 使用这个由页大小派生的阶数或大小（引擎要求它不超过页缓存上限）", "任务单 定位")
    if e == "EC":
        return col("有", f"公共代码在 {where} 使用这个接口处理后的页表项", "任务单 定位（EC 公共消费者）")
    if e == "XA":
        return col("有", f"公共调用方在 {where} 调用架构实现（实现里有断言）", "任务单 定位")
    if e == "CTX":
        return col("有", f"在 {where} 的上下文里调用架构钩子", "任务单 定位")
    if e == "TLB":
        return col("部分", f"改动发生在 {where}；改动后的映射在哪里被使用没有追", "任务单 定位")
    if e == "WK":
        return col("部分", f"在 {where} 调用覆盖实现；默认效果被谁依赖没有追", "任务单 定位")
    return col("缺", f"引擎 {e} 没有规则", "—")


def req_state(r):
    p = r.get("prop") or ""
    return col("有" if p else "缺", p or "主表没有性质", SRC_OF.get(r["engine"], "—"))


def horiz(r, card, chain):
    if r["engine"] == "WT":
        if chain is None:
            return col("缺", "没有截断使用链", "widthchain")
        N, Wd = chain["narrow"], chain["wide"]
        if N.get("located") and Wd.get("located"):
            return col("有", f"arm（32 位）：{N['src_type']} → {N['dst_type']}，{'窄化' if N.get('narrow') else '不窄化'}；"
                             f"{Wd['build']}：{Wd['src_type']} → {Wd['dst_type']}，{'窄化' if Wd.get('narrow') else '不窄化'}", "widthchain 两侧")
        miss = N.get("why") if not N.get("located") else Wd.get("why")
        return col("部分", f"只定位到一侧：{miss}", "widthchain")
    dif = card.get("差分对照")
    if isinstance(dif, dict):
        dv = dif.get("deviant")
        if isinstance(dv, list):
            return col("有", f"偏离：{', '.join(dv)}；正常：{', '.join(dif.get('normal') or [])}", f"任务单 差分对照（{dif.get('source', '')}）")
        b = dif.get("bindings") or {}
        bt = "；".join(f"{k}: {', '.join(v)}" for k, v in b.items())
        if dif.get("bindings_differ"):
            return col("部分", f"各构建绑定的实现不同（{bt}）；没判断哪个架构出错", "任务单 差分对照")
        if b:
            return col("部分", f"各构建绑定同一实现（{bt}）；5 个构建里看不出差异", "任务单 差分对照")
    return col("缺", "任务单没有差分对照", "任务单")


def guards_of(r, card):
    g = []
    for ev in r.get("evidence") or []:
        for x in ev.get("guards") or []:
            s = f"{ev.get('build')}：{x}"
            if x not in [y.split("：", 1)[-1] for y in g]:
                g.append(s)
    pre = card.get("前置状态")
    if isinstance(pre, dict):
        for x in pre.get("guards") or []:
            if x not in [y.split("：", 1)[-1] for y in g]:
                g.append(f"任务单：{x}")
    return g


def protect(r, card, chain, proof):
    g = guards_of(r, card)
    gl = "；".join(g[:6]) + (f" 等 {len(g)} 条" if len(g) > 6 else "") if g else "边界处没有记到守卫"
    e = r["engine"]
    if e in ("P1", "XV"):
        pf = proof.get((e, r["file"], r["func"], r["line"], iface_of(r)))
        if pf is not None:
            why = pf["proof"].get("why", "")
            return col("有", f"守卫：{gl}。补证层没证出：{why}", "边界证据守卫 + p1xvprove")
        return col("部分", f"守卫：{gl}。不在补证范围（{r['sig'].split('|')[0]}）；充分性只按引擎规则判", "边界证据守卫")
    if e == "WT" and chain is not None and chain["narrow"].get("located"):
        N = chain["narrow"]
        ub = N.get("upper_bound")
        rv = N.get("reach") or {}
        s = f"守卫：{gl}。可达性：{rv.get('verdict', '—')}（{rv.get('why', '')}）" + (f"；上界检查 {ub['file']}:{ub['line']}" if ub else "")
        return col("有", s, "边界证据守卫 + widthchain")
    # criteria 二: the engine's own judgement counts as a sufficiency conclusion (G4 fix: guards may be empty)
    return col("部分", f"守卫：{gl}。充分性只按引擎规则判（判为未受保护），没做路径或数值分析", "边界证据守卫 + 引擎规则")


def build():
    t = json.load(open(TABLE, encoding="utf-8"))
    proof = {}
    for x in json.load(open(PROOF, encoding="utf-8")):
        k = x["key"][-4:]
        proof[(x["engine"], k[0], k[1], k[2], k[3])] = x
    chains = {c["no"]: c for c in json.load(open(CHAINS, encoding="utf-8"))["chains"]}
    rows = []
    for r in t["rows"]:
        card = json.load(open(CARDS / f"{r['no']:05d}.json", encoding="utf-8"))
        ch = chains.get(r["no"])
        n = dict(r)
        n["依赖操作"] = dep_op(r, card, ch)
        n["要求的状态"] = req_state(r)
        n["各架构的处理"] = horiz(r, card, ch)
        n["路径保护"] = protect(r, card, ch, proof)
        rows.append(n)
    return t, rows


def run():
    ins = {str(p.relative_to(CT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (TABLE, PROOF, CHAINS)}
    save("inputs_sha256", ins)
    t, rows = build()
    g1 = {"rows": len(rows), "empty": sum(1 for r in rows for c in COLS if not r[c].get("内容") or r[c].get("状态") not in ("有", "部分", "缺"))}
    g1["pass"] = g1["empty"] == 0 and len(rows) == 223
    g2 = {"identical_except_new": all({k: v for k, v in a.items() if k not in COLS} == b for a, b in zip(rows, t["rows"]))}
    g2["pass"] = g2["identical_except_new"]
    cov = {e: {c: dict(Counter(r[c]["状态"] for r in rows if r["engine"] == e)) for c in COLS} for e in sorted({r["engine"] for r in rows})}
    tot = {c: dict(Counter(r[c]["状态"] for r in rows)) for c in COLS}
    gaps = Counter()
    for r in rows:
        for c in COLS:
            if r[c]["状态"] != "有":
                txt = r[c]["内容"]
                key = txt.split("（")[0].split("：")[0] if c != "路径保护" else ("充分性只按引擎规则判" if "充分性只按引擎规则判" in txt else txt[:30])
                if c == "依赖操作" and "没有追" in txt:
                    key = txt.split("；")[-1]
                if c == "各架构的处理":
                    key = "没判断哪个架构出错" if "没判断" in txt else ("5 个构建里看不出差异" if "看不出差异" in txt else key)
                gaps[(r["engine"], c, r[c]["状态"], key)] += 1
    gl = [{"engine": e, "列": c, "状态": s, "原因": k, "行数": n} for (e, c, s, k), n in gaps.most_common()]
    OUT.mkdir(exist_ok=True)
    json.dump(dict(t, note=(t.get("note", "") + "；evid4_20261128 补四列：依赖操作、要求的状态、各架构的处理、路径保护"), rows=rows),
              open(OUT / "table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"by_engine": cov, "total": tot, "gaps": gl}, open(OUT / "coverage.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    md = ["# 正式主表的四列证据（evid4_20261128）", "", "| 原号 | 类 | 引擎 | 位置 | 依赖操作 | 要求的状态 | 各架构的处理 | 路径保护 |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        cells = [f"{r[c]['状态']}：{r[c]['内容'][:90]}".replace("|", "/") for c in COLS]
        md.append(f"| {r['no']} | {r['check']} | {r['engine']} | `{r['file']}:{r['line']}` | " + " | ".join(cells) + " |")
    (OUT / "table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    save("G1", g1)
    save("G2", g2)
    save("G3", {"total": tot, "by_engine": cov, "top_gaps": gl[:15]})
    print("G1", g1, "G2", g2)
    print("total", json.dumps(tot, ensure_ascii=False))
    for e, v in cov.items():
        print("  ", e, json.dumps(v, ensure_ascii=False))
    for x in gl[:15]:
        print("  gap", x)


def spot():
    t = json.load(open(OUT / "table.json", encoding="utf-8"))["rows"]
    rng = random.Random(20261128)
    by = defaultdict(list)
    for r in t:
        by[r["engine"]].append(r)
    pick = [rng.choice(v) for e, v in sorted(by.items())]
    rest = [r for r in t if r not in pick]
    rng.shuffle(rest)
    pick += rest[:max(0, 10 - len(pick))]
    L = ["# G4 抽查（种子 20261128，每个引擎至少 1 行）", ""]
    for r in pick:
        L += [f"## 第 {r['no']} 行 {r['engine']} `{r['file']}:{r['line']} {r['func']}`", f"- sig：`{r['sig']}`"]
        for c in COLS:
            L.append(f"- **{c}**（{r[c]['状态']}，{r[c]['来源']}）：{r[c]['内容']}")
        L.append("- 核对：")
        L.append("")
    (OUT / "spotcheck.md").write_text("\n".join(L), encoding="utf-8")
    print("spot", [(r["no"], r["engine"]) for r in pick])


if __name__ == "__main__":
    {"run": run, "spot": spot}[sys.argv[1]]()
