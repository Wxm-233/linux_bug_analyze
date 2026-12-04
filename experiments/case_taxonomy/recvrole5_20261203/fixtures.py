"""G0 fixtures for recvrole5 (criteria 五 G0): path check, multi-word alias, role-only checker, range fix. Pure."""
import json


def path(M, code, cond_line, use_marker):
    """on_path for the statement containing use_marker, condition on cond_line (1-based)"""
    bt = M.R.blank(code)
    ls = M.R1.line_starts(bt)
    ba = bt.find("{")
    bb = M.R.match_paren(bt, ba, "{", "}")
    st0, cq, last, ex = M.R1.cond_span(bt, ls, ba + 1, bb, cond_line)
    p = code.index(use_marker)
    return M.on_path(bt, (ba, bb), st0, last, ex, p)


def main(M):
    rows = []

    def ok(name, cond, info=None):
        rows.append({"name": name, "ok": bool(cond), "info": info})
        print("OK " if cond else "BAD", name, "" if cond else info)

    c1 = """int f(struct s *p)
{
	if (!p)
		return -EINVAL;
	use_a(p);
	return 0;
}
"""
    ok("P1 判断后同一块 → 在路径上", path(M, c1, 3, "use_a"))
    c2 = """int f(struct s *p)
{
	if (blocked) {
		WARN_ON(p->state == 1);
		clear(x);
		return 0;
	}
	use_b(p);
	return 0;
}
"""
    ok("P2 块尾 return，块外 → 不在路径上（N06 形态）", not path(M, c2, 4, "use_b"))
    c3 = """int f(int op, int *p)
{
	switch (op) {
	case 1:
		if (!access_ok(p, 4))
			return -EFAULT;
		use_c(p);
		break;
	case 2:
		use_d(p);
		break;
	}
	use_e(p);
	return 0;
}
"""
    ok("P3 同一 case 内 → 在", path(M, c3, 5, "use_c"))
    ok("P4 别的 case → 不在", not path(M, c3, 5, "use_d"))
    ok("P5 case 以 break 结束，switch 之后 → 在", path(M, c3, 5, "use_e"))
    c4 = """int f(int op, int *p)
{
	switch (op) {
	case 1:
		if (get_user(v, p))
			return -EFAULT;
		return g(v);
	default:
		use_f(p);
	}
	use_g(p);
	return 0;
}
"""
    ok("P6 case 以 return 结束，switch 之后 → 不在", not path(M, c4, 5, "use_g"))
    c5 = """int f(int *p, int k)
{
	if (k) {
		BUG_ON(!p);
		x = 1;
	} else {
		use_h(p);
	}
	use_i(p);
	return 0;
}
"""
    ok("P7 then 分支里的判断，else 分支 → 不在", not path(M, c5, 4, "use_h"))
    ok("P8 if/else 之后 → 在", path(M, c5, 4, "use_i"))
    c6 = """int f(int *p)
{
	if (!p) {
		pr_err("bad %p", p);
		return -EINVAL;
	}
	use_j(p);
	return 0;
}
"""
    ok("P9 出口分支里的语句 → 不在", not path(M, c6, 3, "pr_err"))
    ok("P10 出口之后 → 在", path(M, c6, 3, "use_j"))

    al = M.aliases_of5("\n\tconst char __user *p = buf;\n\tint i;\n", ["file", "buf", "count", "ppos"])
    ok("A1 多类型词声明认作别名", al.get("p") == "buf", al)
    al2 = M.aliases_of5("\n\tx = buf;\n", ["buf"])
    ok("A2 没有类型词的赋值不算", "x" not in al2, al2)

    def U(on_path_uses, params=("p",), cond="if (!p)"):
        return {"param": "p", "aliases": [], "params": list(params),
                "package": {"stmts": [{"n": 1, "role": "签名", "text": "f"}, {"n": 2, "role": "条件", "text": cond},
                                      {"n": 3, "role": "出口", "text": "return -1;"}, {"n": 4, "role": "使用", "text": "g(p);"}],
                            "on_path_uses": on_path_uses}}
    a = {"value": "p", "condition": 2, "role": "使用前提", "evidence": [2]}
    ok("K1 使用前提 + 路径上有使用 → 已核对前提", M.check5(U([4]), a)[0] == "已核对前提")
    ok("K2 使用前提 + 路径上没有 → 待补证", M.check5(U([]), a)[0] == "待补证")
    ok("K3 失败处理 → 非前提角色", M.check5(U([4]), dict(a, role="前一步失败处理"))[0] == "非前提角色")
    ok("K4 错对象 → 拒收", M.check5(U([4]), dict(a, value="q"))[0] == "拒收")
    o, w = M.check5(U([4], params=("p", "vcpu"), cond="if (!vcpu && irq_is_private(p, intid))"), a)
    ok("K5 C10 值归错 → 拒收", o == "拒收" and "C10" in w[0], (o, w))
    ok("K6 证据不足 → 未解决", M.check5(U([4]), dict(a, role="证据不足"))[0] == "未解决")
    ok("K7 正确定义：值对角色对", M.correct5({"role": "使用前提", "value": "p"}, {"aliases": []}, a, "待补证"))
    ok("K8 不能裁定不算对", not M.correct5({"role": "不能裁定", "value": "p"}, {"aliases": []}, a, "已核对前提"))
    ok("R1 范围内匹配不再删 ->", M.pred_range_fixed("res->end > IO_SPACE_LIMIT", ["res"]))

    allok = all(r["ok"] for r in rows)
    p = M.HERE / "result.json"
    d = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    d["G0"] = {"pass": allok, "n": len(rows), "passed": sum(r["ok"] for r in rows), "rows": rows}
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("G0", allok, f"{sum(r['ok'] for r in rows)}/{len(rows)}")
