typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
int f(unsigned long x)
{
	unsigned long j;
	j = local_clock(); /*@*/
	if (time_after(j, x))
		return 1;
	return 0;
}
