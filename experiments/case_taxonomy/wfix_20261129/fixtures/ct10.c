typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
extern void fill(u64 *p);
void *f(u64 base)
{
	u64 sz = 0x1000;
	fill(&sz);
	return ioremap(base, sz); /*@*/
}
