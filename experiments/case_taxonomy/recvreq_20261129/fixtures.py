"""G0 fixtures for recvreq (criteria 四 G0): a tiny fake tree, run build+analyse, check each expectation."""
import json
import shutil
import tempfile
from pathlib import Path

FILES = {
    # F1/F2 common inline with arch predicate, debug-only via #ifdef
    "include/linux/sgl.h": """
#ifndef _SGL_H
#define _SGL_H
static inline void sg_set(struct s *sg, void *buf, unsigned int len)
{
#ifdef CONFIG_DEBUG_SG
	BUG_ON(!vav(buf));
#endif
	sg->len = len;
}
/* F3 propagation with a cast */
static inline void sg_one(struct s *sg, const void *buf, unsigned int len)
{
	sg_set(sg, (void *)buf, len);
}
/* N3 arithmetic: no inheritance */
static inline void sg_ar(struct s *sg, void *buf)
{
	sg_set(sg, buf + 1, 4);
}
#endif
""",
    "arch/arm64/include/asm/mem.h": """
#define vav(x) __vav_impl((unsigned long)(x))
static inline phys_addr_t v2p(const volatile void *x)
{
	return __v2p((unsigned long)(x));
}
""",
    # F4 debug-only file by Makefile
    "arch/arm64/mm/Makefile": "obj-y += pageattr.o\nobj-$(CONFIG_DEBUG_VIRTUAL) += physaddr.o\n",
    "arch/arm64/mm/physaddr.c": """
phys_addr_t __v2p(unsigned long x)
{
	WARN(!__is_lm(__tag_reset(x)),
	     "virt_to_phys used for non-linear address: %pK\\n", (void *)x);
	return __v2p_nodebug(x);
}
""",
    # F6 other archs: v2p without requirement (riscv via forwarding macro to a function without one)
    "arch/riscv/include/asm/page.h": """
#define v2p(x) __v2p_rv((unsigned long)(x))
static inline unsigned long __v2p_rv(unsigned long x)
{
	return x - 1;
}
""",
    "arch/x86/include/asm/io.h": """
static inline phys_addr_t v2p(volatile void *address)
{
	return __pa(address);
}
/* F14 forwarding macro inherits from an x86 function */
#define v2px(x) __v2p_x(x)
static inline unsigned long __v2p_x(unsigned long x)
{
	VIRTUAL_BUG_ON(!valid_x(x));
	return x;
}
""",
    "arch/arm/include/asm/memory.h": "static inline phys_addr_t v2p(const volatile void *x)\n{\n\treturn (phys_addr_t)x;\n}\n",
    "arch/powerpc/include/asm/io.h": "static inline unsigned long v2p(const volatile void *address)\n{\n\treturn (unsigned long)address;\n}\n",
    # F7 premise, silent exit, arch + generic default
    "arch/arm64/mm/pageattr.c": """
int sdm_inv(struct page *page)
{
	pgprot_t m = __pgprot(1);

	if (!can_sdm())
		return 0;

	return upd(page, m);
}
""",
    "include/linux/set_memory.h": """
#ifndef CONFIG_ARCH_HAS_SET_DIRECT_MAP
static inline int sdm_inv(struct page *page)
{
	return 0;
}
#endif
""",
    "mm/secretmem.c": """
static int sm_fault(struct page *page)
{
	int err = sdm_inv(page);
	return err;
}
""",
    # F5 common caller of v2p
    "kernel/btf.c": "static int btf_mmap(void)\n{\n\treturn v2p(__start_BTF) != 0;\n}\n",
    # F8 premise in common, arch predicate via overridable macro
    "include/linux/hugetlb.h": "#ifndef hps\n#define hps() (HS != 0)\n#endif\n",
    "mm/hugetlb.c": """
static int __init hinit(void)
{
	if (!hps()) {
		pr_warn("HugeTLB: not supported\\n");
		return 0;
	}
	return 1;
}
""",
    # F9..F13, N1, N2
    "mm/misc.c": """
struct page *getp(struct foo *f)
{
	if (!f)
		return NULL;
	return f->page;
}

int al(void *p)
{
	unsigned long a = (unsigned long)p;

	if (a & ~PAGE_MASK)
		return -EINVAL;
	return 0;
}

int rg(int n)
{
	if (n > 16)
		return -EINVAL;
	return n;
}

int gt(void *p)
{
	if (IS_ERR(p))
		goto out;
	return 1;
out:
	return 0;
}

int wi(void *p)
{
	if (WARN_ON(!p))
		return -EINVAL;
	return 0;
}

int bb(struct foo *x)
{
	BUILD_BUG_ON(sizeof(*x) > 8);
	return 0;
}

int lo(int n)
{
	int k = n * 2;

	if (k > 3)
		return -EINVAL;
	return 0;
}

int tb(struct foo *f)
{
	if (test_bit(1, &f->state))
		return -EBUSY;
	return 0;
}

void cp(void *d)
{
	memcpy(d, src, 4);
}

int ge(void *p)
{
	if (!p)
		goto err_inval;
	return 0;
err_inval:
	return -EINVAL;
}

int lp(int *a, int n)
{
	int i;

	for (i = 0; i < n; i++) {
		if (a[i] < 0)
			return -EINVAL;
	}
	return 0;
}

const char *kd(const char *s)
{
	if (is_rodata(s))
		return s;
	return dup(s);
}

int fl(unsigned long w)
{
	if (__builtin_constant_p(w))
		return -EINVAL;
	return 0;
}

void ca(struct clk *c)
{
	if (!(c->flags & 1))
		return;
	enable(c);
}

int fp(void)
{
	if (!feat()) {
		cleanup();
		return 0;
	}
	return 1;
}

bool bf(struct d *d)
{
	if (!d)
		return false;
	return true;
}
""",
    # amendment 3 fixtures
    "arch/x86/lib/string_32.c": "size_t strlen(const char *s)\n{\n\treturn 0;\n}\n",
    "include/linux/minmax.h": "#define mn(a, b) ((a) < (b) ? (a) : (b))\n",
    "arch/arm/include/asm/mnx.h": "#define mn(a, b) __mn_arm(a, b)\n",
    "kernel/pt.c": """
#ifdef CONFIG_HAVE_ARCH_TRACEHOOK
static int opf(struct task *c)
{
	return 1;
}
#endif

int pt(struct task *child)
{
	if (opf(child) != 3)
		return -EINVAL;
	return 0;
}

int nm(const char *name)
{
	if (strlen(name) > 8)
		return -EINVAL;
	return 0;
}

int cm(int n)
{
	if (mn(n, 4) > 2)
		return -EINVAL;
	return 0;
}
""",
    "arch/powerpc/kernel/sys.c": "SYSCALL_DEFINE1(rt, int, x)\n{\n\tif (!capable(CAP_SYS_ADMIN))\n\t\treturn -EPERM;\n\treturn 0;\n}\n",
    "arch/x86/kernel/sys.c": "SYSCALL_DEFINE1(other, int, x)\n{\n\treturn x;\n}\n",
    "arch/riscv/kernel/sys.c": "SYSCALL_DEFINE1(other, int, x)\n{\n\treturn x;\n}\n",
    "arch/arm64/kernel/sys.c": "SYSCALL_DEFINE1(other, int, x)\n{\n\treturn x;\n}\n",
    "arch/arm/kernel/sys.c": "SYSCALL_DEFINE1(other, int, x)\n{\n\treturn x;\n}\n",
    # amendment 1 fixtures
    "arch/x86/include/asm/bitops.h": "static inline bool test_bit(long nr, const volatile unsigned long *addr)\n{\n\treturn 1;\n}\n",
    "arch/x86/boot/compressed/string.c": "void *memcpy(void *d, const void *s, size_t n)\n{\n\tif (d > s)\n\t\treturn d;\n\treturn s;\n}\n",
    "mm/a.c": "static int chk(void *p)\n{\n\tif (!p)\n\t\treturn -EINVAL;\n\treturn 0;\n}\n\nint user_a(void *q)\n{\n\treturn chk(q);\n}\n",
    "mm/b.c": "int user_b(void *q)\n{\n\treturn chk(q);\n}\n",
}


def main(M):
    tmp = Path(tempfile.mkdtemp(prefix="recvreq_fx_"))
    try:
        for rel, txt in FILES.items():
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
        funcs, macros, calls_common, meta = M.build(tmp, git=False, j=2)
        allreq, cross, archdef = M.analyse(funcs, macros, calls_common)
    finally:
        shutil.rmtree(tmp)

    def R(holder, **kw):
        return [r for r in allreq if r["holder_name"] == holder and all(r.get(k) == v for k, v in kw.items())]

    def X(holder, **kw):
        return [r for r in cross if r["holder_name"] == holder and all(r.get(k) == v for k, v in kw.items())]
    chk = []

    def ok(name, cond, got):
        chk.append({"name": name, "ok": bool(cond), "got": got})
        print("OK " if cond else "BAD", name, json.dumps(got, ensure_ascii=False)[:300])
    r = R("sg_set", depth=0)
    ok("F1 公共函数上的架构谓词断言，标记 b", len(r) == 1 and r[0]["shape"] == "谓词" and r[0]["preds"] == ["vav"] and r[0]["pos"] == [1]
       and "b" in (X("sg_set")[0]["flags"] if X("sg_set") else []), [(x["shape"], x["preds"], x["pos"]) for x in r])
    ok("F2 #ifdef CONFIG_DEBUG_SG 下的断言记为只在调试配置下", r and r[0]["debug"], [x["debug"] for x in r])
    r = R("sg_one")
    ok("F3 去掉类型转换后向上传一层", len(r) == 1 and r[0]["depth"] == 1 and r[0]["pos"] == [1] and r[0]["chain"] == ["sg_one", "sg_set"], [(x["depth"], x["pos"], x["chain"]) for x in r])
    r = R("__v2p", depth=0)
    ok("F4 Makefile 只在 CONFIG_DEBUG_VIRTUAL 下编译的文件，WARN 断言记为调试", len(r) == 1 and r[0]["debug"] and r[0]["preds"][:1] == ["__is_lm"] and r[0]["form"] == "断言",
       [(x["debug"], x["preds"], x["form"]) for x in r])
    r = X("v2p", holder_arch="arm64")
    ok("F5 arm64 内联 v2p 继承，被公共层调用，标记 a", len(r) == 1 and "a" in r[0]["flags"] and r[0]["depth"] == 1, [(x["flags"], x["depth"]) for x in r])
    ok("F6 v2p 的要求因架构而异，标记 c，只有 arm64 有", r and "c" in r[0]["flags"] and r[0].get("c_have") == ["arm64"], [(x.get("c_have"), x.get("c_lack")) for x in r])
    r = X("sdm_inv", holder_arch="arm64")
    ok("F7 前提要求，静默退出，标记 a、c", len(r) == 1 and r[0]["kind"] == "前提" and r[0]["exit"] == "静默退出" and set(r[0]["flags"]) >= {"a", "c"}
       and r[0]["preds"] == ["can_sdm"], [(x["kind"], x["exit"], x["flags"], x["preds"]) for x in r])
    r = X("hinit")
    ok("F8 公共函数里的前提，谓词可被架构覆盖，标记 b，静默退出", len(r) == 1 and r[0]["shape"] == "前提谓词" and r[0]["exit"] == "静默退出" and "b" in r[0]["flags"],
       [(x["shape"], x["exit"], x["flags"]) for x in r])
    r = R("getp")
    ok("F9 判空，报错退出（返回 NULL）", len(r) == 1 and r[0]["shape"] == "判空" and r[0]["exit"] == "报错退出", [(x["shape"], x["exit"]) for x in r])
    r = R("al")
    ok("F10 形参经别名，对齐", len(r) == 1 and r[0]["shape"] == "对齐" and r[0]["pos"] == [0], [(x["shape"], x["pos"]) for x in r])
    r = R("rg")
    ok("F11 范围，报错退出", len(r) == 1 and r[0]["shape"] == "范围" and r[0]["exit"] == "报错退出", [(x["shape"], x["exit"]) for x in r])
    ok("F12 goto out 不是错误标签，不算（修订 2）", not R("gt"), [(x["shape"], x["exit"]) for x in R("gt")])
    r = R("ge")
    ok("F18 goto err_inval 算跳转退出（修订 2）", len(r) == 1 and r[0]["shape"] == "判空" and r[0]["exit"] == "跳转退出", [(x["shape"], x["exit"]) for x in r])
    ok("N4 循环体内的退出不算（修订 2）", not R("lp"), R("lp"))
    ok("N5 返回变量的退出不算（修订 2）", not R("kd"), R("kd"))
    ok("N6 含 __builtin_constant_p 不算（修订 2）", not R("fl"), R("fl"))
    ok("N7 入参要求的静默退出不算（修订 2）", not R("ca"), R("ca"))
    ok("N8 前提静默退出分支里有非打印语句，不算（修订 2）", not R("fp"), R("fp"))
    ok("N9 return false 不算（修订 2）", not R("bf"), R("bf"))
    r = R("SYSCALL_DEFINE1")
    ok("F19 SYSCALL_DEFINE1 提出要求但不做跨架构比较（修订 2）", len(r) == 1 and not any("c" in x["flags"] for x in X("SYSCALL_DEFINE1")),
       [len(r), [x["flags"] for x in X("SYSCALL_DEFINE1")]])
    r = R("wi")
    ok("F13 if (WARN_ON(!p)) 只记一条，判空、带 WARN", len(r) == 1 and r[0]["shape"] == "判空" and r[0]["warn"], [(x["shape"], x["warn"], x["form"]) for x in r])
    r = R("v2px")
    ok("F14 转发宏继承 x86 函数的要求", len(r) == 1 and r[0]["depth"] == 1 and r[0]["preds"][:1] == ["valid_x"], [(x["depth"], x["preds"]) for x in r])
    ok("N1 BUILD_BUG_ON 不算", not R("bb"), R("bb"))
    ok("N2 条件只有局部变量，不算", not R("lo"), R("lo"))
    ok("N3 传参时有算术，不继承", not R("sg_ar"), R("sg_ar"))
    ok("F15 static 函数只在本文件继承（修订 1）", len(R("user_a")) == 1 and not R("user_b"), [len(R("user_a")), len(R("user_b"))])
    ok("F16 arch/x86/boot 不属于内核本体，不解析、不继承（修订 1）", not R("memcpy") and not R("cp"), [len(R("memcpy")), len(R("cp"))])
    r = R("tb")
    ok("F17 谓词作用在形参的字段上，不带标记 b（修订 1）", len(r) == 1 and not X("tb"), [(x["preds"], x.get("bpreds")) for x in r] + [len(X("tb"))])
    for nm_, title in (("nm", "F20 字符串函数 strlen 的条件，不带 b（修订 3）"),
                       ("pt", "F21 只在 #ifdef CONFIG_HAVE_ARCH_ 里的公共定义，不算架构谓词（修订 3）"),
                       ("cm", "F22 有不可覆盖的公共定义的宏 mn，不算架构谓词（修订 3）")):
        r = R(nm_)
        ok(title, len(r) == 1 and not X(nm_), [(x["preds"], x.get("bpreds")) for x in r] + [[x["flags"] for x in X(nm_)]])
    n = sum(1 for c in chk if c["ok"])
    json.dump({"pass": n == len(chk), "ok": n, "n": len(chk), "rows": chk}, open(M.HERE / "g0.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("G0", n, "/", len(chk))
