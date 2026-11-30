typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
struct cfg { u64 win; };
static struct cfg a;
void set(int big)
{
	a.win = big ? BIT_ULL(16) : BIT_ULL(12);
}
void *f(u64 base)
{
	return ioremap(base, a.win); /*@*/
}
