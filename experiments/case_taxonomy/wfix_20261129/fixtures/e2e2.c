typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long offset, unsigned long size);
static void *f(u64 x)
{
	return ioremap(x, 4); /*@*/
}
void *c1(void)
{
	return f(0x1000);
}
void *c2(void)
{
	return f(get64());
}
