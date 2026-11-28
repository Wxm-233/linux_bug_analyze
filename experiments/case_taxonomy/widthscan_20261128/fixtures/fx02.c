typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
static void add(u64 *p, unsigned long v)
{
	*p += v;
}
void f(u64 *s)
{
	u64 st = sched_clock();
	u64 d;
	d = sched_clock() - st;
	add(s, d); /*@*/
}
