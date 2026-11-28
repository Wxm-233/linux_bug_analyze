typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
int f(unsigned long x)
{
	unsigned long v;
	v = local_clock(); /*@*/
	v = 5;
	if (v > x)
		return 1;
	return 0;
}
