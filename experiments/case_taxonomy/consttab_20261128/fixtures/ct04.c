typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
void *f(u64 base, int big)
{
	u64 sz = 0x1000;
	if (big)
		sz = BIT_ULL(16);
	return ioremap(base, sz); /*@*/
}
