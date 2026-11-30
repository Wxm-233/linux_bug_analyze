typedef unsigned long long u64;
extern u64 get64(void);
extern u64 virt_to_phys(void *p);
#define PAGE_SHIFT 12
int f(void *p, unsigned long x)
{
	unsigned long v;
	v = virt_to_phys(p); /*@*/
	if (v > x)
		return 1;
	return 0;
}
