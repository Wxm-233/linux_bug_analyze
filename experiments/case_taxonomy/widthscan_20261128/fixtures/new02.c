typedef unsigned long long u64;
extern u64 get64(void);
extern u64 virt_to_phys(void *p);
#define PAGE_SHIFT 12
static int g(unsigned long a, unsigned long lim)
{
	return a > lim;
}
int f(void)
{
	u64 big = get64();
	return g(big, 5); /*@*/
}
