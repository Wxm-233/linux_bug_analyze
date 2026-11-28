typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
long f(long r)
{
	long t;
	t = local_clock() + r; /*@*/
	if (local_clock() >= t)
		return 1;
	return 0;
}
