typedef unsigned long long u64;
extern u64 get64(void);
extern u64 virt_to_phys(void *p);
#define PAGE_SHIFT 12
struct r { unsigned long start; };
static struct r *g(struct r *p)
{
	u64 base = get64();
	if (!base)
		return 0;
	p->start = base;
	return p;
}
int f(unsigned long x)
{
	struct r s, *m;
	m = g(&s); /*@*/
	if (!m)
		return 0;
	return m->start > x;
}
