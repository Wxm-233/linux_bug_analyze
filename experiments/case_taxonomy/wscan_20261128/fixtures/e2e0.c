typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long offset, unsigned long size);
void *f(u64 x)
{
	if (x != (u32)x)
		return 0;
	return ioremap(x, 4); /*@*/
}
