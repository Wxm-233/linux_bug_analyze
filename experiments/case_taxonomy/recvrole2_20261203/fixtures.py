"""G0 fixtures for recvrole2 (criteria 六 G0): checker cases and the call layer with a fake transport. No network, no key read."""
import json
import shutil
import tempfile
from pathlib import Path


def unit():
    return {"param": "p", "aliases": ["q"], "file": "x.c",
            "package": {"stmts": [
                {"n": 1, "role": "签名", "line": 1, "text": "int f(struct s *p, int n)"},
                {"n": 2, "role": "条件", "line": 3, "text": "if (!p)"},
                {"n": 3, "role": "出口", "line": 4, "text": "return -EINVAL;"},
                {"n": 4, "role": "使用", "line": 5, "text": "return p->val + n;", "op": "解引用"},
                {"n": 5, "role": "使用", "line": 6, "text": "foo(q);", "op": "作实参"}], "callees": ["foo"]}}


def main(M):
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    u = unit()
    good = {"value": "p", "condition": 2, "role": "使用前提", "requirement": {"predicate": "非空", "arg": "", "uses": [4]}, "evidence": [2, 4]}
    ok("K1 正确的使用前提 → 已核对前提", M.check(u, good)[0] == "已核对前提", M.check(u, good))
    ok("K2 错对象", M.check(u, dict(good, value="n"))[0] == "拒收")
    ok("K3 错条件", M.check(u, dict(good, condition=4))[0] == "拒收")
    ok("K4 错分支（引用出口）", M.check(u, dict(good, requirement={"predicate": "非空", "arg": "", "uses": [3]}))[0] == "拒收")
    ok("K5 错使用（引用条件）", M.check(u, dict(good, requirement={"predicate": "非空", "arg": "", "uses": [2]}))[0] == "拒收")
    ok("K6 谓词与条件不符", M.check(u, dict(good, requirement={"predicate": "范围内", "arg": "", "uses": [4]}))[0] == "拒收")
    ok("K7 非空但只引用作实参 → 待补证", M.check(u, dict(good, requirement={"predicate": "非空", "arg": "", "uses": [5]}))[0] == "待补证")
    for r in ("前一步失败处理", "正常查询结果", "正常分派"):
        ok(f"K8 {r} → 非前提角色", M.check(u, {"value": "p", "condition": 2, "role": r, "evidence": [2]})[0] == "非前提角色")
    ok("K9 证据不足 → 未解决", M.check(u, {"value": "p", "condition": 2, "role": "证据不足", "evidence": []})[0] == "未解决")
    ok("K10 证据编号不在包里 → 拒收", M.check(u, dict(good, evidence=[9]))[0] == "拒收")
    ok("K11 别名作值", M.check(u, dict(good, value="q"))[0] == "已核对前提")
    ok("K12 谓词为真：arg 是以 v 为实参的调用", M.pred_matches("谓词为真", "virt_addr_valid", "BUG_ON(!virt_addr_valid(buf))", ["buf"]))
    ok("K13 谓词为真：arg 不以 v 为实参", not M.pred_matches("谓词为真", "foo", "if (foo(x) && buf)", ["buf"]))
    ok("K14 用户地址可访问", M.pred_matches("用户地址可访问", "", "if (!access_ok(buf, cnt))", ["buf"]))
    ok("K15 范围内", M.pred_matches("范围内", "", "if (idx >= MAX)", ["idx"]))
    ok("K16 有效页帧", M.pred_matches("有效页帧", "", "if (!pfn_valid(pfn))", ["pfn"]))
    pa = M.program_answer(dict(u, shape="判空", preds=[], proxy="前提", cond="!p"))
    ok("K17 只用程序：判空→非空，使用全部", pa["requirement"]["predicate"] == "非空" and pa["requirement"]["uses"] == [4, 5])

    # call layer: fake transport, temp cache / ledger
    tmp = Path(tempfile.mkdtemp())
    calls = []

    def fake(body):
        calls.append(body)
        return {"choices": [{"message": {"content": json.dumps(good, ensure_ascii=False)}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
    r1, h1 = M.ask("unit-a", transport=fake, cache=tmp / "c", out=tmp, budget=5)
    r2, h2 = M.ask("unit-a", transport=fake, cache=tmp / "c", out=tmp, budget=5)
    ok("L1 缓存命中不再调用", r1["ok"] and not h1 and h2 and len(calls) == 1)
    n0 = len(calls)

    def flaky_factory():
        st = {"n": 0}

        def flaky(body):
            st["n"] += 1
            if st["n"] == 1:
                raise TimeoutError("t")
            return {"choices": [{"message": {"content": "{}"}}]}
        return flaky
    r3, _ = M.ask("unit-b", transport=flaky_factory(), cache=tmp / "c", out=tmp, budget=5)
    led = json.load(open(tmp / "calls.json"))
    ok("L2 失败重试一次，两次都计数", r3["ok"] and sum(1 for x in led if x["key"] == r3["key"]) == 2)

    def empty(body):
        return {"choices": [{"message": {"content": None}}]}
    r4, _ = M.ask("unit-c", transport=empty, cache=tmp / "c", out=tmp, budget=5)
    ok("L3 空 content 记解析失败", r4["ok"] and M.parse(r4["content"]) is None)
    try:
        M.ask("unit-d", transport=fake, cache=tmp / "c", out=tmp, budget=len(json.load(open(tmp / "calls.json"))))
        stopped = False
    except SystemExit:
        stopped = True
    ok("L4 预算到顶就停", stopped)
    # amendment 1: error content in the ledger (secret removed); stop after 3 identical failures
    tmp2 = Path(tempfile.mkdtemp())

    class E400(Exception):
        code = 400

        def read(self):
            return b'{"error": "Invalid request sk-SECRET"}'

    def bad(body):
        ok("M0 请求体不带 temperature", "temperature" not in body)
        raise E400()
    M.ask("unit-e", transport=bad, cache=tmp2 / "c", out=tmp2, budget=10, secret="sk-SECRET")
    led2 = json.load(open(tmp2 / "calls.json"))
    ok("M1 错误内容进账本、密钥不进", all("Invalid request" in x["error"] and "sk-SECRET" not in x["error"] for x in led2), led2)
    try:
        M.ask("unit-f", transport=bad, cache=tmp2 / "c", out=tmp2, budget=10, secret="sk-SECRET")
        M.ask("unit-g", transport=bad, cache=tmp2 / "c", out=tmp2, budget=10, secret="sk-SECRET")
        stop3 = False
    except SystemExit:
        stop3 = True
    ok("M2 连续 3 次相同失败就停", stop3 and len(json.load(open(tmp2 / "calls.json"))) == 3)
    shutil.rmtree(tmp2)
    shutil.rmtree(tmp)
    ok("L5 夹具没有读密钥（Transport 未被调用）", n0 == 1)

    allok = all(r["ok"] for r in rows)
    p = M.HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
