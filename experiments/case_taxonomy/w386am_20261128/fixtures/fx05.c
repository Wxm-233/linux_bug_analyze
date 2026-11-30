typedef unsigned long long u64;
extern u64 local_clock(void);
extern u64 sched_clock(void);
#define time_after(a,b) ((long)((b) - (a)) < 0)
struct s { u64 f; };
void w(struct s *x)
{
	x->f = local_clock(); /*@*/
}
int r(struct s *y, u64 lim)
{
	return y->f > lim;
}
