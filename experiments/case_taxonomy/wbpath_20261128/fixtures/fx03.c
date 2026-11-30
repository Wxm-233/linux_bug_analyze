extern int ext(int *p);
static int cond;
static int g(int *o)
{
	if (cond)
		return 0;
	*o = 1;
	return 1;
}
int f(int x)
{
	int v;
	int ret = g(&v); /*@*/
	if (ret)
		return 0;
	return v > x;
}
