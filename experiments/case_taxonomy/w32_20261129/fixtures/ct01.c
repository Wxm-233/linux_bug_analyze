typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
struct cfg { int id; u64 win; };
static const struct cfg t[] = { { 1, 0x8000 }, { 2, 0x10000 } };
void *f(const struct cfg *c, u64 base)
{
	return ioremap(base, c->win); /*@*/
}
