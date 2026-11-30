typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
struct cfg { u64 win; };
static struct cfg a = { .win = 0x1000 };
extern void fill(u64 *p);
void set(void)
{
	fill(&a.win);
}
void *f(u64 base)
{
	return ioremap(base, a.win); /*@*/
}
