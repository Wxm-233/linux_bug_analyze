typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long offset, unsigned long size);
struct r { unsigned long start; };
static int g(struct r *p)
{
	u64 b = get64();
	if (b != (unsigned long)b)
		return -1;
	p->start = b;
	return 0;
}
int f(unsigned long y)
{
	struct r s;
	g(&s); /*@*/
	return s.start > y;
}
