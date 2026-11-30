typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
static const u64 sizes[] = { 0x1000, 0x2000, BIT_ULL(20) };
void *f(u64 base, int i)
{
	return ioremap(base, sizes[i]); /*@*/
}
