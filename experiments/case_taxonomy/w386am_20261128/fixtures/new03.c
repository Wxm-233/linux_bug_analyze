typedef unsigned long long u64;
extern u64 get64(void);
extern u64 virt_to_phys(void *p);
#define PAGE_SHIFT 12
struct s { unsigned long f; };
static void g(struct s *p)
{
	p->f = get64();
}
int f(unsigned long x)
{
	struct s t;
	g(&t); /*@*/
	return t.f > x;
}
