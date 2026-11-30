"""G0 fixtures for recvchk (criteria 三 G0)."""
import json
import shutil
import tempfile
from pathlib import Path

DECOY = "\n".join(f"static int dmap{i}(void)\n{{\n\treturn 0;\n}}\nstatic struct irq_ops{i} ops{i} = {{\n\t.map = dmap{i},\n}};\n" for i in range(120))
MANY = "\n".join(f"int many{i}(void)\n{{\n\treturn common_op({i});\n}}\n" for i in range(25))
FILES = {
    "include/linux/scatterlist.h": """
static inline void sg_set_buf(struct scatterlist *sg, const void *buf, unsigned int buflen)
{
#ifdef CONFIG_DEBUG_SG
	BUG_ON(!virt_addr_valid(buf));
#endif
	sg->length = buflen;
}
static inline void sg_init_one(struct scatterlist *sg, const void *buf, unsigned int buflen)
{
	sg_set_buf(sg, buf, buflen);
}
""",
    "arch/arm/include/asm/memory.h": "#define virt_addr_valid(k) __virt_addr_valid((unsigned long)(k))\n",
    "arch/arm64/include/asm/memory.h": "static inline phys_addr_t virt_to_phys(const volatile void *x)\n{\n\treturn __virt_to_phys((unsigned long)(x));\n}\n",
    "arch/arm64/mm/Makefile": "obj-$(CONFIG_DEBUG_VIRTUAL) += physaddr.o\n",
    "arch/arm64/mm/physaddr.c": "phys_addr_t __virt_to_phys(unsigned long x)\n{\n\tWARN(!__is_lm_address(__tag_reset(x)), \"bad\");\n\treturn x;\n}\n",
    "mm/zsm.c": """
static void *zs_map(void *pool, unsigned long handle)
{
	struct area *area = get_area();
	void *ret;

	area->vm_addr = kmap_atomic(page_of(handle));
	ret = area->vm_addr + 4;
	return ret;
}

static void *zs_zpool_map(void *pool, unsigned long handle)
{
	return zs_map(pool, handle);
}

static struct zpool_driver zs_drv = {
	.map = zs_zpool_map,
};
""",
    "mm/zpool.c": "void *zpool_map_handle(struct zpool *zpool, unsigned long handle)\n{\n\treturn zpool->driver->map(zpool->pool, handle);\n}\n",
    "mm/zsw.c": """
static int zdecomp(struct zpool *zpool, struct entry *entry)
{
	struct scatterlist input;
	u8 *src;

	src = zpool_map_handle(zpool, entry->handle);
	sg_init_one(&input, src, entry->length);
	return 0;
}

int zparam(struct scatterlist *sg, void *p)
{
	sg_init_one(sg, p, 4);
	return 0;
}

int zkm(struct scatterlist *sg)
{
	void *b = kmalloc(16, GFP_KERNEL);

	sg_init_one(sg, b, 16);
	return 0;
}

int zseed(struct scatterlist *sg)
{
	void *v = vmalloc(16);

	sg_init_one(sg, v, 16);
	return 0;
}
""",
    "kernel/btf.c": """
extern char __start_BTF[];
static int some_global;

static int btf_mmap(void)
{
	phys_addr_t addr = virt_to_phys(__start_BTF);

	return addr != 0;
}

static char *gptr;
static char garr[16];

static int gp(void)
{
	return virt_to_phys(gptr) != 0;
}

static int ga(void)
{
	return virt_to_phys(garr) != 0;
}

static int gaddr(void)
{
	return virt_to_phys(&some_global) != 0;
}
""",
    # B1
    "arch/arm64/mm/pageattr.c": "bool can_sdm(void)\n{\n\treturn rodata_full;\n}\n\nint sdm_inv(struct page *page)\n{\n\tif (!can_sdm())\n\t\treturn 0;\n\treturn upd(page);\n}\n",
    "include/linux/set_memory.h": "#ifndef CONFIG_ARCH_HAS_SET_DIRECT_MAP\nstatic inline int sdm_inv(struct page *page)\n{\n\treturn 0;\n}\n#endif\n#ifndef can_sdm\nstatic inline bool can_sdm(void)\n{\n\treturn true;\n}\n#endif\n",
    "mm/secretmem.c": "static int sm_fault(struct page *page)\n{\n\tint err = sdm_inv(page);\n\n\treturn err;\n}\n",
    "kernel/power/snap.c": "static void hib(struct page *p)\n{\n\tif (can_sdm())\n\t\tsdm_inv(p);\n}\n",
    # B2
    "include/linux/hugetlb.h": "#ifndef hps\n#define hps() (HS != 0)\n#endif\n",
    "mm/hugetlb.c": """
void add_hstate(unsigned int order)
{
	hs[order] = 1;
}

static int __init hinit(void)
{
	if (!hps()) {
		pr_warn("not supported\\n");
		return 0;
	}
	add_hstate(3);
	common_op(1);
	ext_op(2);
	return 0;
}

static int __init hsz_setup(char *s)
{
	add_hstate(4);
	return 1;
}

static int __init hok_setup(char *s)
{
	if (!hps())
		return 0;
	add_hstate(5);
	return 1;
}
""",
    "mm/many.c": MANY,
    # amendment 3 fixtures
    "mm/zpath.c": """
int zafter(struct scatterlist *sg)
{
	void *d = kmalloc(8, GFP_KERNEL);

	sg_init_one(sg, d, 8);
	d = vmalloc(8);
	return 0;
}

int zkill(struct scatterlist *sg)
{
	void *d = vmalloc(8);

	d = kmalloc(8, GFP_KERNEL);
	sg_init_one(sg, d, 8);
	return 0;
}

int zbr(struct scatterlist *sg, int x)
{
	void *d;

	if (x) {
		d = vmalloc(8);
	} else {
		d = kmalloc(8, GFP_KERNEL);
	}
	sg_init_one(sg, d, 8);
	return 0;
}
""",
    "mm/page_alloc.c": "void free_one(void *addr)\n{\n\tVM_BUG_ON(!virt_addr_valid(addr));\n}\n\nvoid hfree(void *n, int sz)\n{\n\tif (sz > 4)\n\t\tvfree(n);\n\telse\n\t\tfree_one(n);\n}\n",
    "mm/hu.c": "int hu(void)\n{\n\tvoid *n = vzalloc(8);\n\n\thfree(n, 8);\n\treturn 0;\n}\n\nint hv(void)\n{\n\tvoid *n = vzalloc(8);\n\n\tfree_one(n);\n\treturn 0;\n}\n",
    "drivers/ppc/Makefile": "obj-$(CONFIG_PPC_DRV) += ppcdrv.o\n",
    "drivers/ppc/Kconfig": "config PPC_DRV\n\ttristate \"ppc driver\"\n\tdepends on PPC_PMAC || COMPILE_TEST\n",
    "drivers/ppc/ppcdrv.c": "static char wbuf[8];\n\nint pd(void)\n{\n\treturn virt_to_phys(wbuf) != 0;\n}\n",
    "drivers/a64/Makefile": "obj-$(CONFIG_A64D) += a64d.o\n",
    "drivers/a64/Kconfig": "config A64D\n\ttristate \"arm64 driver\"\n\tdepends on ARM64\n",
    "drivers/a64/a64d.c": "int ad(struct scatterlist *sg, struct page *pg)\n{\n\tvoid *v = kmap_local_page(pg);\n\n\tsg_init_one(sg, v, 4);\n\treturn 0;\n}\n",
    "arch/x86/mm/ioremap.c": "bool phys_addr_valid(resource_size_t addr)\n{\n\treturn addr < 1;\n}\n\nvoid __iomem *ioremap(resource_size_t phys_addr, unsigned long size)\n{\n\tif (!phys_addr_valid(phys_addr))\n\t\treturn NULL;\n\treturn 0;\n}\n",
    "kernel/io.c": "static int gx;\n\nint io(void)\n{\n\treturn ioremap(&gx, 4) != 0;\n}\n",
    "kernel/snap.c": "static void *buffer;\n\nint sf(void)\n{\n\tfree_one(buffer);\n\treturn 0;\n}\n",
    "mm/arr.c": "static char buffer[16];\n",
    "drivers/virtio/ring.c": "unsigned long vq_map(void *vq, void *ptr)\n{\n\tif (WARN_ON_ONCE(is_vmalloc_addr(ptr)))\n\t\treturn 0;\n\treturn virt_to_phys(ptr);\n}\n",
    "drivers/net/vnet.c": "static int vhdr;\n\nint vx(void *vq)\n{\n\treturn vq_map(vq, &vhdr) != 0;\n}\n",
    "drivers/dec.c": DECOY,
    "include/linux/zpool.h": "struct zpool_driver {\n\tvoid *(*map)(void *pool, unsigned long handle);\n};\nstruct zpool {\n\tstruct zpool_driver *driver;\n\tvoid *pool;\n};\n",
    # amendment 1 fixtures
    "mm/zmore.c": """
int zvp(struct scatterlist *sg, void *a)
{
	void *q = vmalloc_to_page(a);

	sg_init_one(sg, q, 4);
	return 0;
}

int znest(struct scatterlist *sg)
{
	void *n = foo(vmalloc(4));

	sg_init_one(sg, n, 4);
	return 0;
}
""",
    "arch/arm64/mm/nc.c": "bool feat_x(void)\n{\n\treturn 1;\n}\n\nint nc_op(struct page *p)\n{\n\tif (!feat_x())\n\t\treturn 0;\n\treturn 1;\n}\n",
    "mm/ncu.c": "int ncu(struct page *p)\n{\n\treturn nc_op(p);\n}\n",
    "mm/other.c": "void ext_op(int x)\n{\n\tg = x;\n}\n",
    "mm/other2.c": "int ext_user(void)\n{\n\text_op(3);\n\treturn 0;\n}\n",
}


def main(M):
    tmp = Path(tempfile.mkdtemp(prefix="recvchk_fx_"))
    try:
        for rel, txt in FILES.items():
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt)
        cands, stats = M.scan(tmp, False, j=2, tag="fx")
    finally:
        shutil.rmtree(tmp)

    def C(func, check):
        return [c for c in cands if c["func"] == func and c["check"] == check]
    chk = []

    def ok(name, cond, got):
        chk.append({"name": name, "ok": bool(cond), "got": got})
        print("OK " if cond else "BAD", name, json.dumps(got, ensure_ascii=False)[:300])
    w = lambda cs: [x for c in cs for x in c.get("why", [])]  # noqa: E731
    ok("A1 经函数指针 ->map 解析到返回 kmap 结果的函数（含左值传递）", C("zdecomp", "A") and any(k[0] in ("返回非线性地址的函数", "函数指针") for k in w(C("zdecomp", "A"))),
       w(C("zdecomp", "A")))
    ok("A2 形参不判", not C("zparam", "A"), C("zparam", "A"))
    ok("A3 反例：局部变量只被 kmalloc 赋值，不报", not C("zkm", "A"), C("zkm", "A"))
    ok("A4 种子 vmalloc", any(k[0].startswith("种子") and k[1] == "vmalloc" for k in w(C("zseed", "A"))), w(C("zseed", "A")))
    ok("A5 链接符号 __start_BTF 传给 arm64 virt_to_phys", any(k[0] == "链接符号" and k[1] == "__start_BTF" for k in w(C("btf_mmap", "A"))),
       w(C("btf_mmap", "A")))
    ok("A6 全局变量取地址", any(k[0] == "全局变量取地址" for k in w(C("gaddr", "A"))), w(C("gaddr", "A")))
    ok("B1-1 B1 已去掉，不报（修订 2）", not [c for c in cands if c["check"] == "B1"], [c["func"] for c in cands if c["check"] == "B1"])
    ok("B1-2 调用前检查了 can_sdm，不报", not C("hib", "B1"), C("hib", "B1"))
    ok("B2-1 B2 已去掉，不报（修订 3）", not [c for c in cands if c["check"] == "B2"], [c["func"] for c in cands if c["check"] == "B2"])
    ok("B2-2 检查了前提，不报", not C("hok_setup", "B2"), C("hok_setup", "B2"))
    ok("B2-3 被 25 个函数调用的 common_op 不算", not any(c["callee"] == "common_op" for c in cands), [c["func"] for c in cands if c["callee"] == "common_op"][:3])
    ok("M1 vmalloc_to_page 不是种子（修订 1）", not C("zvp", "A"), w(C("zvp", "A")))
    ok("M2 只有嵌套调用含种子的表达式不算（修订 1）", not C("znest", "A"), w(C("znest", "A")))
    ok("M3 不带 c 的静默前提不报（修订 1）", not C("ncu", "B1"), C("ncu", "B1"))
    ok("M4 X 不在前提函数的文件里，不报（修订 1）", not C("ext_user", "B2"), C("ext_user", "B2"))
    ok("N1 全局指针直接传入，不报（修订 2）", not C("gp", "A"), w(C("gp", "A")))
    ok("N2 全局数组直接传入，报（修订 2）", any(k[0] == "全局数组" for k in w(C("ga", "A"))), w(C("ga", "A")))
    ok("N3 120 个别的类型的 .map 干扰下，zpool->driver->map 按类型解析（修订 2）", stats["pf_typed"] >= 1 and C("zdecomp", "A"),
       [stats["pf_typed_sample"], w(C("zdecomp", "A"))])
    ok("P1 调用之后的赋值不算（修订 3）", not C("zafter", "A"), w(C("zafter", "A")))
    ok("P2 调用前最后一次赋值覆盖更早的（修订 3）", not C("zkill", "A"), w(C("zkill", "A")))
    ok("P3 if/else 两支的赋值都算（修订 3）", any(k[1] == "vmalloc" for k in w(C("zbr", "A"))), w(C("zbr", "A")))
    ok("P4 接收方在别的分支用 vfree，不报（修订 3）", not C("hu", "A"), w(C("hu", "A")))
    ok("P4b 对照：直接交给只接受线性地址的 free_one，报（修订 3）", C("hv", "A"), w(C("hv", "A")))
    ok("P5 只在 powerpc 上编译的驱动，全局数组不报（修订 3）", not C("pd", "A"), w(C("pd", "A")))
    ok("P6 只在 arm64 上编译的驱动，kmap 来源不报（修订 3）", not C("ad", "A"), w(C("ad", "A")))
    ok("P7 phys_addr_valid 不再是地址类别要求（修订 3）", not C("io", "A"), w(C("io", "A")))
    ok("P8 全局数组要在本文件声明，别处同名数组不算（修订 3）", not C("sf", "A"), w(C("sf", "A")))
    ok("P9 btf 的链接符号带架构 arm64（修订 3）", any(c.get("archs") == ["arm64"] for c in C("btf_mmap", "A")), [c.get("archs") for c in C("btf_mmap", "A")])
    ok("P10 接收方用 is_vmalloc_addr 拒绝时照样报（修订 3a）", C("vx", "A"), w(C("vx", "A")))
    n = sum(1 for c in chk if c["ok"])
    json.dump({"pass": n == len(chk), "ok": n, "n": len(chk), "rows": chk, "stats": stats}, open(M.HERE / "g0.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("G0", n, "/", len(chk))
