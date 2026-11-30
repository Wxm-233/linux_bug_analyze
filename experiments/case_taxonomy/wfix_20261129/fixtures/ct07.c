typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
#define BIT_ULL(n) (1ULL << (n))
#include "ct_hdr.h"
static struct hcfg a = { .win = 0x1000 };
void *f(struct hcfg *c, u64 base)
{
	return ioremap(base, c->win); /*@*/
}
