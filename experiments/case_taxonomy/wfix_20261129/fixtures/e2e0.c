typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long offset, unsigned long size);
int f(void)
{
	_Bool b = get64(); /*@*/
	return b;
}
