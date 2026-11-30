typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
int f(u64 big, unsigned long x)
{
	unsigned long v;
	if (big > 0xffffffffULL)
		return 0;
	v = big; /*@*/
	if (v < x)
		return 1;
	return 0;
}
