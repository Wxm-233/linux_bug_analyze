"""G0 fixtures for majeff (criteria 三 G0)."""
import json
import shutil
import tempfile
from pathlib import Path

FILES = {
    # F1 icache: arm via 2-level helper, arm64 direct, mips direct, riscv only dcache, x86 none (exempt)
    "arch/arm/kernel/xol.c": "static void arm_inner(void *p)\n{\n\tflush_icache_range(1, 2);\n}\n\nstatic void arm_xol_flush(void *p)\n{\n\tarm_inner(p);\n}\n\nvoid xol(void *p)\n{\n\tmemcpy(p, p, 1);\n\tarm_xol_flush(p);\n}\n",
    "arch/arm64/kernel/xol.c": "void xol(void *p)\n{\n\tmemcpy(p, p, 1);\n\tcaches_clean_inval_pou(1, 2);\n}\n",
    "arch/mips/kernel/xol.c": "void xol(void *p)\n{\n\tmemcpy(p, p, 1);\n\tflush_icache_range(1, 2);\n}\n",
    "arch/riscv/kernel/xol.c": "void xol(void *p)\n{\n\tmemcpy(p, p, 1);\n\tflush_dcache_page(p);\n}\n",
    "arch/x86/kernel/xol.c": "void xol(void *p)\n{\n\tmemcpy(p, p, 1);\n}\n",
    # F2 conditional common call
    "mm/x.c": "void free_default(void)\n{\n\tg_freed = 1;\n}\n",
    "arch/arm/mm/ci.c": "void ci(void)\n{\n\tif (cond())\n\t\tfree_default();\n}\n",
    "arch/arm64/mm/ci.c": "void ci(void)\n{\n\tfree_default();\n}\n",
    "arch/mips/mm/ci.c": "void ci(void)\n{\n\tfree_default();\n}\n",
    "arch/riscv/mm/ci.c": "void ci(void)\n{\n\tfree_default();\n}\n",
    # F3 fewer than 3 impls
    "arch/arm/kernel/two.c": "void two(void)\n{\n\tsmp_mb();\n}\n",
    "arch/arm64/kernel/two.c": "void two(void)\n{\n}\n",
    # F4 not a majority (2/5)
    "arch/arm/kernel/mm1.c": "void mm1(void)\n{\n\tflush_icache_range(1, 2);\n}\n",
    "arch/arm64/kernel/mm1.c": "void mm1(void)\n{\n\tflush_icache_range(1, 2);\n}\n",
    "arch/mips/kernel/mm1.c": "void mm1(void)\n{\n\tnop();\n}\n",
    "arch/riscv/kernel/mm1.c": "void mm1(void)\n{\n\tnop();\n}\n",
    "arch/loongarch/kernel/mm1.c": "void mm1(void)\n{\n\tnop();\n}\n",
    # F5/F6 field writes with / without a common reader
    "arch/arm/kernel/sf.c": "void setf(struct s *p)\n{\n\tp->ready = 1;\n}\n\nvoid setg(struct s *p)\n{\n\tp->other = 1;\n}\n",
    "arch/arm64/kernel/sf.c": "void setf(struct s *p)\n{\n\tp->ready = 1;\n}\n\nvoid setg(struct s *p)\n{\n\tp->other = 1;\n}\n",
    "arch/mips/kernel/sf.c": "void setf(struct s *p)\n{\n\tp->ready = 1;\n}\n\nvoid setg(struct s *p)\n{\n\tp->other = 1;\n}\n",
    "arch/riscv/kernel/sf.c": "void setf(struct s *p)\n{\n\tnop();\n}\n\nvoid setg(struct s *p)\n{\n\tnop();\n}\n",
    "kernel/usef.c": "int use_setf(struct s *x)\n{\n\tsetf(x);\n\tif (x->ready)\n\t\treturn 1;\n\tsetg(x);\n\treturn 0;\n}\n",
    # F7 empty impl; F11 conditional after exiting if
    "arch/arm/kernel/em.c": "void em(void)\n{\n\tsmp_mb();\n}\n\nvoid ce(int x)\n{\n\tdsb(ish);\n}\n",
    "arch/arm64/kernel/em.c": "void em(void)\n{\n\tsmp_mb();\n}\n\nvoid ce(int x)\n{\n\tdsb(ish);\n}\n",
    "arch/mips/kernel/em.c": "void em(void)\n{\n\tsmp_mb();\n}\n\nvoid ce(int x)\n{\n\tdsb(ish);\n}\n",
    "arch/riscv/kernel/em.c": "void em(void)\n{\n}\n\nvoid ce(int x)\n{\n\tif (!x)\n\t\treturn;\n\tdsb(ish);\n}\n",
    # F8 inline asm fence.i
    "arch/arm/kernel/as1.c": "void as1(void)\n{\n\tcaches_clean_inval_pou(1, 2);\n}\n",
    "arch/arm64/kernel/as1.c": "void as1(void)\n{\n\tcaches_clean_inval_pou(1, 2);\n}\n",
    "arch/mips/kernel/as1.c": "void as1(void)\n{\n\tflush_icache_range(1, 2);\n}\n",
    "arch/riscv/kernel/as1.c": "void as1(void)\n{\n\tasm volatile(\"fence.i\" ::: \"memory\");\n}\n",
    # F9 generic default counts as one implementation
    "arch/arm/kernel/gd.c": "void gd(void)\n{\n\tisb();\n}\n",
    "arch/arm64/kernel/gd.c": "void gd(void)\n{\n\tisb();\n}\n",
    "arch/mips/kernel/gd.c": "void gd(void)\n{\n\tnop();\n}\n",
    "kernel/gd.c": "void __weak gd(void)\n{\n\tisb();\n}\n",
}


def main(M):
    tmp = Path(tempfile.mkdtemp(prefix="majeff_fx_"))
    try:
        for rel, txt in FILES.items():
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
        cands, stats = M.scan(tmp, False, j=2)
    finally:
        shutil.rmtree(tmp)
    chk = []

    def C(hook, **kw):
        return [c for c in cands if c["hook"] == hook and all(c.get(k) == v for k, v in kw.items())]

    def ok(name, cond, got):
        chk.append({"name": name, "ok": bool(cond), "got": got})
        print("OK " if cond else "BAD", name, json.dumps(got, ensure_ascii=False)[:220])
    r = C("xol", arch="riscv", effect="icache 维护")
    ok("F1 riscv 缺 icache 维护（多数：arm 经两层展开、arm64、mips）", len(r) == 1 and r[0]["kind"] == "缺" and set(r[0]["have"]) == {"arm", "arm64", "mips"},
       [(x["kind"], x["have"]) for x in r])
    ok("F10 x86 icache 一致，豁免", not C("xol", arch="x86", effect="icache 维护"), [x["effect"] for x in C("xol", arch="x86")])
    r = C("ci", arch="arm", effect="调用 free_default")
    ok("F2 arm 只在条件下调用公共函数，记为条件", len(r) == 1 and r[0]["kind"] == "条件", [(x["kind"], x["dep"]) for x in r])
    ok("F3 不到 3 个实现的钩子不报", not C("two"), C("two"))
    ok("F4 不到 60% 不算多数", not C("mm1", effect="icache 维护"), [x["arch"] for x in C("mm1")])
    r = C("setf", arch="riscv", effect="字段 ready")
    ok("F5 写字段且公共层调用后读，报", len(r) == 1 and "ready" in r[0]["dep"], [x["dep"] for x in r])
    ok("F6 写字段但公共层不读，不报", not C("setg", effect="字段 other"), [x["dep"] for x in C("setg")])
    r = C("em", arch="riscv", effect="内存屏障")
    ok("F7 空实现照报并标出", len(r) == 1 and r[0]["empty"], [(x["kind"], x["empty"]) for x in r])
    ok("F8 内联汇编 fence.i 算 icache 维护", not C("as1", arch="riscv"), [x["effect"] for x in C("as1", arch="riscv")])
    r = C("gd", arch="mips", effect="内存屏障")
    ok("F9 通用默认算一个实现（4 个实现里 3 个有）", len(r) == 1 and r[0]["n_impl"] == 4 and "通用默认" in r[0]["have"],
       [(x["n_impl"], x["have"]) for x in r])
    r = C("ce", arch="riscv", effect="内存屏障")
    ok("F11 提前退出之后的效果算条件", len(r) == 1 and r[0]["kind"] == "条件", [x["kind"] for x in r])
    r = C("xol", arch="arm", effect="icache 维护")
    ok("F12 两层展开后 arm 不算缺", not r, [x["kind"] for x in r])
    n = sum(1 for c in chk if c["ok"])
    json.dump({"pass": n == len(chk), "ok": n, "n": len(chk), "rows": chk, "stats": stats}, open(M.HERE / "g0.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("G0", n, "/", len(chk))
