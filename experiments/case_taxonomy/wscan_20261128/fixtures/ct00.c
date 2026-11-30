typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
struct cfg { int id; u64 win; };
static struct cfg a = { .id = 1, .win = BIT_ULL(15) };
static struct cfg b = { .win = BIT_ULL(16), .id = 2 };
void *f(struct cfg *c, u64 base)
{
	return ioremap(base, c->win); /*@*/
}
