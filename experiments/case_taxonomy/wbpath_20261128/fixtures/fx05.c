extern int ext(int *p);
static int cond;
extern void *memset(void *, int, unsigned long);
struct s { int a; int b; };
static int g(struct s *o)
{
	if (cond)
		return -22;
	o->a = 1;
	return 0;
}
int f(int x)
{
	struct s v;
	memset(&v, 0, sizeof(v));
	g(&v); /*@*/
	return v.a > x;
}
