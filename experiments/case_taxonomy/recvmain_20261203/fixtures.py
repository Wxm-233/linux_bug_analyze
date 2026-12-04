"""G0 for recvmain: receiver extraction, requirement matching, main-table matching / appending, recvrole5 fixtures under this import."""
import importlib.util
import json
import types
from collections import defaultdict


def main(M):
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # recvrole5 fixtures through a shim writing here
    shim = types.SimpleNamespace(**{k: getattr(M.R5, k) for k in dir(M.R5) if not k.startswith("__")})
    shim.HERE = M.HERE
    spec = importlib.util.spec_from_file_location("recvrole5_fixtures_ro", M.R5.HERE / "fixtures.py")
    F5 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F5)
    F5.main(shim)
    d = json.load(open(M.HERE / "result.json", encoding="utf-8"))
    r5 = d.pop("G0")
    ok("recvrole5 夹具在本轮导入下全过", r5["pass"], f"{r5['passed']}/{r5['n']}")

    rec = {"kind": "调用", "iface": "ioremap", "line": 10, "build": "x86_64", "unit": "a.c", "F": {"file": "a.c", "name": "f"},
           "bind": {"def": "arch/x86/mm/ioremap.c:186", "label": "架构层A0"},
           "resources": [{"role": "入参1", "dir": "下行"}, {"role": "入参2", "dir": "下行"}, {"role": "返回", "dir": "上行"}]}
    ok("D1 下行实参 → 形参槽 0、1", M.downstream_slots(rec) == [0, 1])
    ok("D2 绑定到公共层的不算", M.downstream_slots(dict(rec, bind={"def": "mm/x.c:1", "label": "公共层"})) == [])
    ok("D3 包装一层不算", M.downstream_slots(dict(rec, kind="包装一层")) == [])
    ok("D4 接收方 = 绑定文件 + 接口名", M.receiver_of(rec) == ("arch/x86/mm/ioremap.c", "ioremap"))
    drec = dict(rec, bind={"def": "arch/x86/include/asm/io.h:195（声明）", "label": "架构层A0"})
    defs = {("x86", "ioremap"): {"arch/x86/mm/ioremap.c"}}
    ok("D5 修订 2：声明型绑定解析到同架构的定义", M.receivers_of(drec, defs) == [("arch/x86/mm/ioremap.c", "ioremap")])
    ok("D6 找不到定义时保持原样", M.receivers_of(dict(drec, iface="nosuch"), defs) == [("arch/x86/include/asm/io.h", "nosuch")])

    recv = {("arch/x86/mm/ioremap.c", "ioremap"): {0}}
    q = {"kind": "入参", "depth": 0, "shape": "谓词", "holder_file": "arch/x86/mm/ioremap.c", "holder_name": "ioremap", "pos": [0]}
    ok("M1 要求落在接收方的同一形参槽 → 匹配", M.matches(q, recv))
    ok("M2 形参槽不同 → 不匹配", not M.matches(dict(q, pos=[1]), recv))
    ok("M3 depth 2 → 不匹配", not M.matches(dict(q, depth=2), recv))
    ok("M4 前提类（无入参）→ 不匹配", not M.matches(dict(q, kind="前提"), recv))

    idx = defaultdict(list)
    idx[("x86_64", "a.c", "a.c", "f", 10, "ioremap")].append(rec)
    row = {"no": 7, "engine": "WS", "evidence": [{"build": "x86_64", "unit": "a.c", "F": "a.c:3 f", "line": 10, "iface": "ioremap"}]}
    sl = M.row_slots(row, idx, {})
    ok("R1 主构建证据经边界记录取到槽", {(s[0], s[1], s[2]) for s in sl} == {("arch/x86/mm/ioremap.c", "ioremap", 0), ("arch/x86/mm/ioremap.c", "ioremap", 1)}, sl)
    ws = {"no": 8, "engine": "WS", "evidence": [{"build": "i386", "mode": "i386am", "unit": "b.c", "F": "b.c:g", "line": 5, "iface": "ioremap",
                                                 "arg": 0, "bind": None}]}
    by_name = {("ioremap", 0): {("arch/x86/mm/ioremap.c", "ioremap", 0)}, ("ioremap", 1): {("arch/x86/mm/ioremap.c", "ioremap", 1)}}
    sl2 = M.row_slots(ws, {}, by_name)
    ok("R2 32 位证据按架构、接口名、实参位置退路匹配", sl2 == {("arch/x86/mm/ioremap.c", "ioremap", 0, 0, M.Q_WS)}, sl2)
    ws_mips = {"no": 9, "engine": "WS", "evidence": [dict(ws["evidence"][0], mode="mips32")]}
    ok("R3 架构目录不符不匹配", M.row_slots(ws_mips, {}, by_name) == set())

    base = {"no": 1, "engine": "XV", "properties": [{"id": "1.1", "text": "x"}], "evidence": []}
    p = {"uid": "A001", "origin": "arch/x86/mm/ioremap.c:186:__ioremap_caller", "line": 203, "cond": "!phys_addr_valid(phys_addr)",
         "state": {"predicate": "谓词为真", "arg": "phys_addr_valid"}, "model_reason": "r"}
    new = M.append_props(base, [(p, {"file": "f", "name": "ioremap", "slot": 0}, True)])
    ok("W1 只在 properties 末尾追加，原有不变", new["properties"][0] == base["properties"][0] and len(new["properties"]) == 2
       and new["properties"][1]["sources"][0]["kind"] == "接收方用法")
    T = {"rows": [base, {"no": 2, "engine": "P1", "x": 1}]}
    T2 = {"rows": [new, {"no": 2, "engine": "P1", "x": 1}]}
    ok("W2 G2 检查：只追加 → 过", M.g2_check(T, T2)["pass"])
    T3 = {"rows": [new, {"no": 2, "engine": "P1", "x": 2}]}
    ok("W3 G2 检查：别的字段变了 → 不过", not M.g2_check(T, T3)["pass"])

    allok = all(r["ok"] for r in rows)
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows, "recvrole5_fixtures": r5}
    json.dump(d, open(M.HERE / "result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
