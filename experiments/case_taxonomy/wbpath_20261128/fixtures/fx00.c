extern int ext(int *p);
static int cond;
static int g(int *o)
{
	if (cond)
		*o = 1;
	else
		*o = 2;
	return 0;
}
int f(int x)
{
	int v;
	g(&v); /*@*/
	return v > x;
}
