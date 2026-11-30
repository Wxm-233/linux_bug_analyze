typedef unsigned long long u64;
extern u64 get64(void);
extern u64 virt_to_phys(void *p);
#define PAGE_SHIFT 12
int f(u64 x)
{
	u64 v;
	v = get64(); /*@*/
	if (v > x)
		return 1;
	return 0;
}
