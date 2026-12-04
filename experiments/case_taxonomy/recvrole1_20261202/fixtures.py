"""G0 fixtures for recvrole1 (criteria 五 G0). Pure functions only; no tree, no model."""
import json


def body_of(M, code):
    raw = code
    bt = M.R.blank(raw)
    ls = M.line_starts(bt)
    ba = bt.find("{")
    bb = M.R.match_paren(bt, ba, "{", "}")
    return raw, bt, ls, ba, bb


def uses(M, code, line, names):
    raw, bt, ls, ba, bb = body_of(M, code)
    cs = M.cond_span(bt, ls, ba + 1, bb, line)
    st0, cq, last, ex = cs
    u, stop = M.uses_after(raw, bt, ls, ba + 1, bb, last + 1, ex, names)
    return u, stop, cs


def main(M):
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    # 1 use statements after an if-exit; exit branch excluded; deref classified
    c1 = """int f(struct s *p, int n)
{
	if (!p)
		return -EINVAL;	/* p not used here */
	n += 1;
	return p->val + n;
}
"""
    u, stop, cs = uses(M, c1, 3, ["p"])
    ok("F1 条件后使用：1 条，解引用", len(u) == 1 and u[0]["op"] in ("解引用", "作返回值") and u[0]["line"] == 6, u)

    # 2 block exit excluded; alias followed; call argument
    c2 = """void g(void *buf, size_t len)
{
	char *q = buf;
	if (len > MAX) {
		pr_err("buf %p", buf);
		return;
	}
	memcpy(q, src, len);
}
"""
    u, stop, cs = uses(M, c2, 4, ["buf", "q"])
    ok("F2 出口块里的 buf 不算；别名 q 作实参", len(u) == 1 and u[0]["op"] == "作实参" and u[0]["var"] == "q", u)

    # 3 assertion form: BUG_ON(cond); then use
    c3 = """unsigned long h(unsigned long x)
{
	BUG_ON(x < PAGE_OFFSET);
	return x - PAGE_OFFSET;
}
"""
    u, stop, cs = uses(M, c3, 3, ["x"])
    ok("F3 断言后使用：作返回值", len(u) == 1 and u[0]["op"] == "作返回值" and cs[3] is None, u)

    # 4 reassignment stops the use list
    c4 = """int k(struct page *pg)
{
	if (!pg)
		return -ENOMEM;
	pg = next_page(pg);
	put_page(pg);
	return 0;
}
"""
    u, stop, cs = uses(M, c4, 3, ["pg"])
    ok("F4 重新赋值后停止", len(u) == 0 and stop and stop["line"] == 5, (u, stop))

    # 5 field assignment is not a reassignment
    c5 = """void m(struct s *p)
{
	if (WARN_ON(!p))
		return;
	p->x = 1;
	q->p = 2;
}
"""
    u, stop, cs = uses(M, c5, 3, ["p"])
    ok("F5 字段赋值不算重新赋值", stop is None and len(u) >= 1, (u, stop))

    # 6 S1: arch holder inheriting an origin from another arch -> rejected; generic origin overridden by holder arch -> rejected
    r17 = {"depth": 2, "holder_layer": "arch", "holder_arch": "x86", "origin_layer": "arch", "origin_arch": "powerpc",
           "origin": "arch/powerpc/include/asm/page_64.h:60:clear_page", "chain": ["clear_page", "clear_pages", "clear_page"]}
    ok("F6 S1 拦下跨架构链", not M.s1_ok(r17, set())[0])
    rg = {"depth": 1, "holder_layer": "arch", "holder_arch": "x86", "origin_layer": "common", "origin_arch": None,
          "origin": "include/linux/mm.h:10:clear_pages", "chain": ["clear_page", "clear_pages"]}
    ok("F7 S1 拦下被本架构覆盖的公共版", not M.s1_ok(rg, {("x86", "clear_pages")})[0])
    rc = dict(rg, holder_layer="common", holder_arch=None)
    ok("F8 S1 不拦公共 holder", M.s1_ok(rc, {("x86", "clear_pages")})[0])

    # 9 S2: lacking arch has any requirement on the same slot -> c invalid; otherwise valid
    r6 = {"flags": ["a", "c"], "c_lack": ["arm", "riscv"], "holder_name": "pud_populate", "pos": [2]}
    hd = {("pud_populate", "arm"): ["arch/arm/x.h:1:pud_populate"], ("pud_populate", "riscv"): ["arch/riscv/y.h:2:pud_populate"]}
    ok("F9 S2 拦下有等价检查的 c", not M.s2_ok(r6, hd, {"arch/arm/x.h:1:pud_populate": {2}})[0])
    ok("F10 S2 不拦确实缺的 c", M.s2_ok(r6, hd, {"arch/arm/x.h:1:pud_populate": {1}})[0])

    # 11 proxy labels: four classes
    base = {"cond": ""}
    ok("F11 代理：失败处理", M.proxy(base, "memtype_kernel_map_sync(addr, size, pcm)", "goto err_free;", "f", set()) == "失败处理")
    ok("F12 代理：查询结果", M.proxy(base, "!pfn_valid(pfn)", "return NULL;", "pfn_to_online_page", set()) == "查询结果")
    ok("F13 代理：分派", M.proxy(base, "!strncmp(str, \"off\", 3)", "return NULL;", "pcibios_setup", set()) == "分派")
    ok("F14 代理：前提（谓词）", M.proxy(base, "!virt_addr_valid(buf)", "", "sg_set_buf", set()) == "前提")
    ok("F15 代理：前提（范围）", M.proxy(base, "addr >= TASK_SIZE", "", "set_pmd_at", set()) == "前提")

    ok("F15b 代理：失败处理（调用以该形参为实参）", M.proxy(base, "get_user(len, optlen)", "return -EFAULT;", "f", set(), ["optlen"]) == "失败处理")
    ok("F15c 代理：调用不含该形参就不是失败处理", M.proxy(base, "foo(bar)", "return -EINVAL;", "f", set(), ["optlen"]) == "前提")

    # 16 package limit
    ok("F16 证据包上限常量", M.MAX_STMTS == 12 and M.MAX_TOK == 3000)

    allok = all(r["ok"] for r in rows)
    p = M.HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
