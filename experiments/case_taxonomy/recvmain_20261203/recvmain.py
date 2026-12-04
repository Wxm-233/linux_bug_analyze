"""recvmain_20261203 (criteria 6b021b8b...): the receiver-use step (LLM judges the role, program checks) wired into the main line, current
scope only. recvrole5 / recvrole1 / recvreq imported read-only. WSL.

    python3 recvmain.py fixtures     G0
    python3 recvmain.py units        downstream boundary receivers x recvreq requirements -> anchors with packages (out/units.json)
    python3 recvmain.py run          ask Kimi (budget 320) + check5 -> out/answers.json
    python3 recvmain.py write        out/receiver_premises.json, out/table.json, out/cards/   (+ G2)
    python3 recvmain.py g34          replay from cache (G3), key leak + source tree (G4)
"""
import copy
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CT = HERE.parent
sys.path.insert(0, str(CT / "recvrole5_20261203"))
import recvrole5 as R5  # noqa: E402   (applies recvrole4/5 run-time replacements)

R4, R3, R2, R1 = R5.R4, R5.R3, R5.R2, R5.R1
R = R1.R
V = "df2908090cda"
REC = Path("/root/work/anyver/df2908090cda")
BUILDS = ("riscv", "arm64", "x86_64", "arm", "powerpc")
TABLE = CT / "pathall_20261202" / "out" / "table.json"
CARDS = CT / "pathall_20261202" / "out" / "cards"
OUT = HERE / "out"
BUDGET = 320
ROLE_RE = re.compile(r"入参(\d+)")
SHAPE2PRED = {"判空": "非空", "错误指针": "非错误指针", "对齐": "对齐", "范围": "范围内", "谓词": "谓词为真", "其他": "其他"}


def jdump(o, p):
    R2.jdump(o, p)


def jload(p):
    return R1.jload(p)


# ------------------------------------------------------------------ 1 downstream receivers
def downstream_slots(r):
    """boundary record -> list of 0-based argument slots passed downward (call / macro bound to an arch definition)"""
    if r.get("kind") not in ("调用", "宏") or not (r.get("bind") or {}).get("label", "").startswith("架构层"):
        return []
    out = []
    for res in r.get("resources") or []:
        m = ROLE_RE.fullmatch(res.get("role", ""))
        if m and res.get("dir") == "下行":
            out.append(int(m.group(1)) - 1)
    return out


def receiver_of(r):
    return r["bind"]["def"].rsplit(":", 1)[0], r["iface"]


_DEFS = {}


def arch_defs():
    """(arch, name) -> files of arch-layer definitions (recvrole1's df function table)"""
    if not _DEFS:
        for f in jload(R1.OUT / V / "funcs.json.gz"):
            if f["layer"] == "arch":
                _DEFS.setdefault((f["arch"], f["name"]), set()).add(f["file"])
    return _DEFS


def receivers_of(r, defs=None):
    """amendment 2: a binding to a declaration resolves to the same-name arch definitions in that arch directory"""
    f, n = receiver_of(r)
    if "（声明）" in r["bind"]["def"]:
        m = re.match(r"arch/([^/]+)/", f)
        hit = (defs if defs is not None else arch_defs()).get((m.group(1), n)) if m else None
        if hit:
            return [(x, n) for x in sorted(hit)]
    return [(f, n)]


def load_records():
    for b in BUILDS:
        for r in jload(REC / f"rec_{b}.json.gz"):
            yield r


# ------------------------------------------------------------------ 2 + 3 anchors and packages
def matches(req, recv):
    """recvreq requirement on a receiver's parameter slot (criteria 一.2)"""
    if req["kind"] != "入参" or req["depth"] > 1 or req["shape"] == "配置":
        return False
    slots = recv.get((req["holder_file"], req["holder_name"]))
    return bool(slots) and bool(set(req["pos"]) & slots)


def units():
    recv = defaultdict(set)
    callers = defaultdict(list)
    n = 0
    for r in load_records():
        for s in downstream_slots(r):
            n += 1
            for k in receivers_of(r):
                recv[k].add(s)
                if len(callers[(k, s)]) < 3:
                    callers[(k, s)].append(f"{r['build']}:{r['F']['file']}:{r['line']} {r['F']['name']}")
    reqs = jload(R1.OUT / V / "reqs.json.gz")
    funcs = jload(R1.OUT / V / "funcs.json.gz")
    archdefs = {(f["arch"], f["name"]) for f in funcs if f["layer"] == "arch"}
    anchors, s1_drop = {}, 0
    for q in reqs:
        if not matches(q, recv):
            continue
        ok1, _ = R1.s1_ok(q, archdefs)
        if not ok1:
            s1_drop += 1
            continue
        key = (q["origin"], q["line"], q["params"][0])
        a = anchors.setdefault(key, {"origin": q["origin"], "line": q["line"], "slot": q["params"][0], "cond": q["cond"], "shape": q["shape"],
                                     "preds": q["preds"], "debug": q["debug"], "origin_arch": q["origin_arch"], "origin_layer": q["origin_layer"],
                                     "chains": [], "receivers": []})
        a["debug"] = a["debug"] and q["debug"]
        a["chains"].append({"holder": q["holder"], "chain": q["chain"], "depth": q["depth"], "via_line": q.get("via_line")})
        for s in q["pos"]:
            if s in recv[(q["holder_file"], q["holder_name"])]:
                rk = {"file": q["holder_file"], "name": q["holder_name"], "slot": s}
                if rk not in a["receivers"]:
                    a["receivers"].append(rk)
    C = R3.VCtx(V)
    us, st = [], Counter()
    for i, (k, a) in enumerate(sorted(anchors.items()), 1):
        exit_txt = ""
        u = R5.unit_from(C, dict(a, ver=V), f"A{i:03d}", {"proxy": "前提", "fam": None})
        if not u.get("package"):
            u = dict(a, ver=V, **u)
        if u.get("package"):
            ex = [x for x in u["package"]["stmts"] if x["role"] == "出口"]
            exit_txt = ex[0]["text"] if ex else ""
            u["proxy"] = R1.proxy(a, a["cond"], exit_txt, a["origin"].split(":")[-1], set(), [u["param"]] + u["aliases"])
        u["callers"] = {f"{r['name']}#{r['slot']}": callers[((r["file"], r["name"]), r["slot"])] for r in a["receivers"]}
        st[u.get("status")] += 1
        us.append(u)
    jdump({"downstream_entries": n, "receivers": len(recv), "anchors": len(anchors), "s1_dropped": s1_drop, "status": dict(st), "units": us},
          OUT / "units.json")
    print("downstream entries", n, "receivers", len(recv), "anchors", len(anchors), "S1 dropped", s1_drop, dict(st))


# ------------------------------------------------------------------ 4 + 5 ask and check
def run():
    D = jload(OUT / "units.json")
    C = R3.VCtx(V)
    res = []
    for u in D["units"]:
        if u.get("status") != "有使用证据":
            res.append({"uid": u["uid"], "outcome": "未送模型", "why": [u.get("status")]})
            continue
        rec, hit = R2.ask(R5.package_text(u), cache=OUT / "cache", out=OUT, budget=BUDGET)
        a1 = R2.parse(rec.get("content")) if rec.get("ok") else None
        e = {"uid": u["uid"], "first": {"ok": rec.get("ok"), "cached": hit, "secs": rec.get("secs"), "error": rec.get("error")}}
        final = a1
        need = a1.get("need") if isinstance(a1, dict) else None
        if need and need in u["package"]["callees"]:
            d = R3.callee_def(C, u, need)
            if d:
                rec2, hit2 = R2.ask(R5.package_text(u, d), cache=OUT / "cache", out=OUT, budget=BUDGET)
                e["second"] = {"need": need, "where": d["where"], "ok": rec2.get("ok")}
                final = R2.parse(rec2.get("content")) if rec2.get("ok") else None
        oc, why = R5.check5(u, final) if final is not None else ("未解决", ["请求失败或解析失败"])
        e.update(final=final, outcome=oc, why=why)
        res.append(e)
        jdump(res, OUT / "answers.json")
        print(u["uid"], oc, why, json.dumps(final, ensure_ascii=False)[:160], flush=True)


# ------------------------------------------------------------------ 6 + 7 premises, table, cards
def state_of(u):
    p = SHAPE2PRED.get(u["shape"], "其他")
    arg = (u["preds"][0] if u["preds"] else "") if p == "谓词为真" else (u["cond"] if p == "其他" else "")
    return {"predicate": p, "arg": arg}


def premises():
    D = jload(OUT / "units.json")
    A = {a["uid"]: a for a in jload(OUT / "answers.json")}
    rows = []
    for u in D["units"]:
        a = A.get(u["uid"], {})
        f = a.get("final") or {}
        rows.append({"uid": u["uid"], "origin": u["origin"], "line": u["line"], "param": u.get("param"), "cond": u["cond"],
                     "receivers": u["receivers"], "callers": u.get("callers"), "debug": u["debug"], "status": u.get("status"),
                     "state": state_of(u), "model_role": f.get("role"), "model_value": f.get("value"), "model_reason": f.get("reason"),
                     "outcome": a.get("outcome"), "why": a.get("why"),
                     "on_path_uses": [x for x in (u.get("package") or {}).get("stmts", []) if x.get("on_path")]})
    return rows


ARCHDIR = {"i386": "x86", "i386am": "x86", "x86_64": "x86", "arm32": "arm", "arm": "arm", "mips32": "mips", "ppc32": "powerpc",
           "powerpc": "powerpc", "rv32": "riscv", "riscv": "riscv", "arm64": "arm64"}
Q_REC = "边界条目（绑定文件、接口名、入参槽）"
Q_WS = "按架构、接口名和实参位置（32 位构建无边界记录）"


def row_slots(row, idx, by_name):
    """(file, iface, slot, arg, quality) for the downstream arguments behind a main-table row's evidence.
    Main-build evidence: through the boundary records. 32-bit (WS) evidence without records: amendment 1 fallback."""
    out = set()
    for e in row.get("evidence") or []:
        if not e.get("F") or not e.get("iface"):
            continue
        ffile, _, rest = e["F"].partition(":")
        fname = rest.split(" ", 1)[1] if " " in rest else rest
        arg = e.get("arg") if isinstance(e.get("arg"), int) else None
        recs = idx.get((e.get("build"), e.get("unit"), ffile, fname, e.get("line"), e["iface"]), ())
        for r in recs:
            for s in downstream_slots(r):
                for f, n in receivers_of(r):
                    out.add((f, n, s, arg, Q_REC))
        if not recs and arg is not None and e.get("bind") in (None, ""):
            ad = ARCHDIR.get(e.get("mode") or e.get("build"))
            for f, n, s in by_name.get((e["iface"], arg), ()):
                if ad and f.startswith(f"arch/{ad}/"):
                    out.add((f, n, s, arg, Q_WS))
    return out


def append_props(row, hits):
    new = copy.deepcopy(row)
    props = new.setdefault("properties", [])
    base = len(props)
    for k, (p, rk, same) in enumerate(hits, 1):
        props.append({"id": f"{row['no']}.r{k}", "text": f"接收方 {rk['name']}() 要求第 {rk['slot'] + 1} 个入参满足：{p['cond']}",
                      "predicate": p["state"]["predicate"], "arg": p["state"]["arg"], "rank": base + k,
                      "sources": [{"kind": "接收方用法", "tag": "大模型判角色 + 程序复核", "rule": "RECV"}],
                      "receiver": rk, "anchor": f"{p['origin']}#{p['line']}", "model_reason": p["model_reason"],
                      "same_arg_as_row": same})
    return new


def write():
    P = premises()
    jdump({"criteria": "6b021b8b", "threshold": "获准精度门槛 85%（用户 12-03 调低，原 90%）", "premises": P}, OUT / "receiver_premises.json")
    acc = [p for p in P if p["outcome"] == "已核对前提"]
    by_recv = defaultdict(list)
    for p in acc:
        for rk in p["receivers"]:
            by_recv[(rk["file"], rk["name"], rk["slot"])].append((p, rk))
    idx = defaultdict(list)
    for r in load_records():
        idx[(r["build"], r["unit"], r["F"]["file"], r["F"]["name"], r["line"], r["iface"])].append(r)
    by_name = defaultdict(set)
    for f, n, s in by_recv:
        by_name[(n, s)].add((f, n, s))
    T = jload(TABLE)
    new_rows, touched, quality = [], Counter(), Counter()
    for row in T["rows"]:
        hits, seen = [], set()
        for f, n, s, arg, q in sorted(row_slots(row, idx, by_name), key=lambda x: (x[0], x[1], x[2], x[4])):
            for p, rk in by_recv.get((f, n, s), ()):
                key = (p["uid"], rk["name"], rk["slot"])
                if key in seen:
                    continue
                seen.add(key)
                hits.append((p, dict(rk, match=q), None if arg is None else (arg == s)))
                quality[q] += 1
        if hits:
            new_rows.append(append_props(row, hits))
            touched[row["engine"]] += 1
        else:
            new_rows.append(row)
    T2 = dict(T, rows=new_rows, note=T.get("note", "") + "；recvmain_20261203 给接收方有获准使用前提的行追加候选性质（来源：接收方用法，大模型判角色 + 程序复核，门槛 85%）")
    jdump(T2, OUT / "table.json")
    if (OUT / "cards").exists():
        shutil.rmtree(OUT / "cards")
    (OUT / "cards").mkdir(parents=True)
    by_no = {r["no"]: r for r in new_rows}
    for c in sorted(CARDS.glob("*.json")):
        card = json.load(open(c, encoding="utf-8"))
        r = by_no.get(card.get("no"))
        extra = [x for x in (r or {}).get("properties", []) if any(s.get("kind") == "接收方用法" for s in x.get("sources", []))]
        if extra:
            card["接收方用法"] = [{"receiver": x["receiver"], "要求": x["text"], "状态": x["predicate"], "锚点": x["anchor"],
                                "模型理由": x["model_reason"], "与本行同一实参": x["same_arg_as_row"]} for x in extra]
        json.dump(card, open(OUT / "cards" / c.name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    g2 = g2_check(T, T2)
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res.update(G2=g2, summary={"anchors": len(P), "sent": sum(p["status"] == "有使用证据" for p in P),
                               "outcomes": dict(Counter(p["outcome"] for p in P)), "accepted": len(acc),
                               "accepted_states": dict(Counter(p["state"]["predicate"] for p in acc)),
                               "rows_with_receiver_property": sum(touched.values()), "rows_by_engine": dict(touched),
                               "match_quality": dict(quality)})
    jdump(res, HERE / "result.json")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:3000])


def g2_check(T, T2):
    a, b = T["rows"], T2["rows"]
    bad = []
    if len(a) != len(b):
        return {"pass": False, "why": "行数变了"}
    for x, y in zip(a, b):
        if x["no"] != y["no"]:
            bad.append((x["no"], "行序"))
            continue
        for k in set(x) | set(y):
            if k == "properties":
                px, py = x.get(k) or [], y.get(k) or []
                if py[:len(px)] != px:
                    bad.append((x["no"], "properties 原有部分变了"))
            elif x.get(k) != y.get(k):
                bad.append((x["no"], k))
    return {"pass": not bad, "bad": bad[:20], "rows": len(b)}


# ------------------------------------------------------------------ G3 / G4
def g34():
    D = jload(OUT / "units.json")
    A = {a["uid"]: a for a in jload(OUT / "answers.json")}
    C = R3.VCtx(V)
    same = n = 0
    for u in D["units"]:
        if u.get("status") != "有使用证据":
            continue
        n += 1
        rec, _ = R2.ask(R5.package_text(u), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
        a = R2.parse(rec.get("content"))
        o = A[u["uid"]]
        if o.get("second"):
            d = R3.callee_def(C, u, o["second"]["need"])
            rec2, _ = R2.ask(R5.package_text(u, d), transport=R2._no_net, cache=OUT / "cache", out=OUT, budget=BUDGET)
            a = R2.parse(rec2.get("content"))
        oc, _ = R5.check5(u, a) if a is not None else ("未解决", [])
        same += (oc == o["outcome"] and a == o["final"])
    keys = [R2.KEYFILE.read_text().strip(), (R2.REPO / "DEEPSEEK_API_KEY").read_text().strip()]
    leak = [str(p) for p in HERE.rglob("*") if p.is_file() and any(k in p.read_text(errors="ignore") for k in keys)]
    head = subprocess.run(["git", "-C", "/root/repos/linux", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", "/root/repos/linux", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    calls = json.load(open(OUT / "calls.json")) if (OUT / "calls.json").exists() else []
    secs = sorted(c["secs"] for c in calls if c["ok"])
    res = jload(HERE / "result.json") if (HERE / "result.json").exists() else {}
    res["G1"] = {"calls": len(calls), "failed": sum(not c["ok"] for c in calls), "budget": BUDGET,
                 "all_sent_have_outcome": all(A.get(u["uid"], {}).get("outcome") for u in D["units"]),
                 "secs_median": secs[len(secs) // 2] if secs else None, "pass": len(calls) <= BUDGET and all(A.get(u["uid"], {}).get("outcome") for u in D["units"])}
    res["G3"] = {"replay_same": f"{same}/{n}", "pass": same == n}
    res["G4"] = {"leak_files": leak, "head": head[:12], "clean_tree": not st, "pass": not leak and head.startswith(V) and not st}
    jdump(res, HERE / "result.json")
    print({k: res[k] for k in ("G1", "G3", "G4")})


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    a = sys.argv[1:]
    if a[0] == "fixtures":
        import importlib.util
        spec = importlib.util.spec_from_file_location("recvmain_fixtures", HERE / "fixtures.py")
        FX = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(FX)
        FX.main(sys.modules[__name__])
    else:
        {"units": units, "run": run, "write": write, "g34": g34}[a[0]]()
