"""G0 fixtures for pathchk (criteria 三 G0)."""
import json
import shutil
import tempfile
from pathlib import Path

FILES = {
    "mm/a.c": """
void a1(pte_t *pte)
{
	pte_t p = ptep_get(pte);

	if (pte_present(p))
		use_pte(pte);
}

void a2(pte_t *ptep)
{
	pte_t ptent = ptep_get(ptep);

	if (!pte_present(ptent))
		return;
	use_pte(ptent);
}

void a3(pte_t *ptep)
{
	pte_t ptent = ptep_get(ptep);

	if (!pte_none(ptent))
		use_pte(ptent);
}

void a4(pmd_t *pmdp)
{
	pmd_t pmd = pmdp_get(pmdp);

	if (pmd_leaf(pmd))
		use_pmd(pmd);
}

void a5(pte_t *ptep, pte_t *q)
{
	pte_t p = ptep_get(ptep);

	if (!pte_present(p))
		return;
	p = ptep_get(q);
	use_pte(p);
}

void a6(pmd_t *pmdp)
{
	pmd_t pmd = pmdp_get(pmdp);

	if (!pmd_present(pmd)) {
		other(pmd);
	} else {
		use_pmd(pmd);
	}
}

void a7(pte_t *ptep, int n)
{
	int i;

	for (i = 0; i < n; i++) {
		pte_t p = ptep_get(ptep + i);

		if (!pte_present(p))
			continue;
		use_pte(p);
	}
}

void s1(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	if (is_swap_pte(e))
		swp_use(e);
}

void s2(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	if (!pte_present(e) && !pte_none(e))
		swp_use(e);
}

void s3(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	if (!pte_present(e))
		swp_use(e);
}
""",
    "mm/b.c": """
static void helper(pte_t pte)
{
	use_pte(pte);
}

void c1(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	if (!pte_present(e))
		return;
	helper(e);
}

static void leafy(pmd_t pmd)
{
	use_pmd(pmd);
}

static void mid(pmd_t pmd)
{
	leafy(pmd);
}

void top(pmd_t *pmdp)
{
	pmd_t pmd = pmdp_get(pmdp);

	if (pmd_trans_huge(pmd))
		mid(pmd);
}

static void h3(pte_t pte)
{
	use_pte(pte);
}

void ok3(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	if (pte_present(e))
		h3(e);
}

void bad3(pte_t *ptep)
{
	pte_t e = ptep_get(ptep);

	h3(e);
}

static bool canw(pmd_t pmd)
{
	return use_pmd(pmd);
}

static void fhp(pmd_t *pmd)
{
	pmd_t pmdval = *pmd;

	canw(pmdval);
}

void fpm(pmd_t *pmdp)
{
	pmd_t v = pmdp_get(pmdp);

	if (!pmd_trans_huge(v))
		return;
	fhp(pmdp);
}

static void cb(pte_t pte)
{
	use_pte(pte);
}

static struct ops o = {
	.fn = cb,
};
""",
    "mm/o.c": """
void o1(gfp_t g)
{
	if (HPAGE_PMD_ORDER > MAX_PAGECACHE_ORDER)
		return;
	folio_alloc(g, HPAGE_PMD_ORDER);
}

void o2(gfp_t g)
{
	BUILD_BUG_ON(HPAGE_PMD_ORDER > MAX_PAGECACHE_ORDER);
	folio_alloc(g, HPAGE_PMD_ORDER);
}

void o3(gfp_t g)
{
	if (HPAGE_PMD_ORDER > MAX_PAGE_ORDER)
		return;
	folio_alloc(g, HPAGE_PMD_ORDER);
}

static void o4(gfp_t g)
{
	folio_alloc(g, PMD_ORDER);
}

void o4caller(gfp_t g)
{
	if (PMD_ORDER > MAX_PAGECACHE_ORDER)
		return;
	o4(g);
}

void o5(gfp_t g)
{
	folio_alloc(g, PMD_ORDER);
}

void o6(gfp_t g, int x)
{
	if (x) {
		folio_alloc(g, PMD_ORDER);
		return;
	}
	if (PMD_ORDER > MAX_PAGECACHE_ORDER)
		return;
	folio_alloc(g, PMD_ORDER);
}
""",
}


def main(M):
    tmp = Path(tempfile.mkdtemp(prefix="pathchk_fx_"))
    try:
        for rel, txt in FILES.items():
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
        M.ROOT[0] = str(tmp)
        M.GITMODE[0] = False
        M.parsed.cache_clear()
        M.callers_of.cache_clear()
        chk = []

        def run(rel, func, token, v, need):
            P = M.parsed(rel)
            f = next(x for x in P["funcs"] if x["name"] == func)
            u = f["body"].index(token)
            return M.check(rel, func, f, P, u, v, need)

        def ok(name, cond, got):
            chk.append({"name": name, "ok": bool(cond), "got": got})
            print("OK " if cond else "BAD", name, json.dumps(got, ensure_ascii=False)[:200])
        cases = [
            ("1 包住 pte_present，别名 ptep_get", ("mm/a.c", "a1", "use_pte", "*pte", "present"), "充分保护（本函数）"),
            ("2 提前返回 !pte_present", ("mm/a.c", "a2", "use_pte", "ptent", "present"), "充分保护（本函数）"),
            ("3 只有 !pte_none，不充分", ("mm/a.c", "a3", "use_pte", "ptent", "present"), "守卫不充分"),
            ("4 pmd_leaf 不充分", ("mm/a.c", "a4", "use_pmd", "pmd", "present"), "守卫不充分"),
            ("5 守卫后重新赋值，守卫作废（修订 2 后值来自形参 q，往上找不到调用方为说不清）", ("mm/a.c", "a5", "use_pte", "p", "present"), "说不清"),
            ("6 else 分支取反", ("mm/a.c", "a6", "use_pmd", "pmd", "present"), "充分保护（本函数）"),
            ("7 循环里的 continue", ("mm/a.c", "a7", "use_pte", "p", "present"), "充分保护（本函数）"),
            ("8 交换项 is_swap_pte", ("mm/a.c", "s1", "swp_use", "e", "swap"), "充分保护（本函数）"),
            ("9 交换项 !present && !none", ("mm/a.c", "s2", "swp_use", "e", "swap"), "充分保护（本函数）"),
            ("10 交换项只有 !present，不充分", ("mm/a.c", "s3", "swp_use", "e", "swap"), "守卫不充分"),
            ("11 调用方 1 层建立", ("mm/b.c", "helper", "use_pte", "pte", "present"), "充分保护（调用方 1 层）"),
            ("12 调用方 2 层建立（pmd_trans_huge）", ("mm/b.c", "leafy", "use_pmd", "pmd", "present"), "充分保护（调用方 2 层）"),
            ("13 两个调用方之一没建立（修订 2 后没建立的那支会继续往上，找不到调用方时为说不清）", ("mm/b.c", "h3", "use_pte", "pte", "present"), "说不清"),
            ("14 作为回调被取地址", ("mm/b.c", "cb", "use_pte", "pte", "present"), "说不清"),
            ("21 值经 pmdval = *pmd 别名，上一层 pmd_trans_huge 建立（修订 2）", ("mm/b.c", "canw", "use_pmd", "pmd", "present"), "充分保护（调用方 2 层）"),
            ("15 ORD 和 MAX_PAGECACHE_ORDER 比较后退出", ("mm/o.c", "o1", "folio_alloc", "HPAGE_PMD_ORDER", "ord"), "充分保护（本函数）"),
            ("16 ORD BUILD_BUG_ON", ("mm/o.c", "o2", "folio_alloc", "HPAGE_PMD_ORDER", "ord"), "充分保护（本函数）"),
            ("17 ORD 只比 MAX_PAGE_ORDER，不充分", ("mm/o.c", "o3", "folio_alloc", "HPAGE_PMD_ORDER", "ord"), "守卫不充分"),
            ("18 ORD 调用方比较后再调", ("mm/o.c", "o4", "folio_alloc", "PMD_ORDER", "ord"), "充分保护（调用方 1 层）"),
        ]
        for name, args, want in cases:
            r = run(*args)
            ok(name, r["verdict"] == want, [r["verdict"], r.get("why"), r.get("stop")])
        rows = [{"no": 1, "engine": "ORD", "rule_id": "ORD", "file": "mm/o.c", "func": "o6", "line": 1, "sig": "PMD_ORDER",
                 "evidence": [{"F": "mm/o.c:1 o6", "line": 0, "iface": "PMD_ORDER"}, {"F": "mm/o.c:1 o6", "line": 0, "iface": "PMD_ORDER"}]}]
        P = M.parsed("mm/o.c")
        f6 = next(x for x in P["funcs"] if x["name"] == "o6")
        ls = sorted({P["line_of"](f6["boff"] + m.start()) for m in __import__("re").finditer(r"PMD_ORDER", f6["body"])})
        ls_use = [ln for ln in ls if "folio_alloc" in P["t"].split("\n")[ln - 1]]
        rows[0]["evidence"] = [{"F": "mm/o.c:1 o6", "line": ln, "iface": "PMD_ORDER"} for ln in ls]
        rr = M.run_row(rows[0])
        ok("20 同一函数两个使用点只保护了一个；守卫那一行不算使用点（修订 1）",
           len(ls) == 3 and len(ls_use) == 2 and len(rr["per"]) == 2 and not rr["verdict"].startswith("充分保护")
           and sorted(p["verdict"] for p in rr["per"])[0].startswith("充分保护"),
           [rr["verdict"], [p["verdict"] for p in rr["per"]]])
        r = run("mm/o.c", "o5", "folio_alloc", "PMD_ORDER", "ord")
        ok("19 ORD 没有调用方、没有守卫", r["verdict"] in ("说不清", "无保护"), [r["verdict"], r.get("stop")])
    finally:
        shutil.rmtree(tmp)
    n = sum(1 for c in chk if c["ok"])
    json.dump({"pass": n == len(chk), "ok": n, "n": len(chk), "rows": chk}, open(M.HERE / "g0.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("G0", n, "/", len(chk))
