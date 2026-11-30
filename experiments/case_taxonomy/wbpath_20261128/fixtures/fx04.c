extern int ext(int *p);
static int cond;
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
	struct s v = { };
	g(&v); /*@*/
	return v.a > x;
}
