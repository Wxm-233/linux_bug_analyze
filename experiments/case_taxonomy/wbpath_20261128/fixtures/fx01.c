extern int ext(int *p);
static int cond;
static int g(int *o)
{
	if (cond)
		return -22;
	*o = 1;
	return 0;
}
int f(int x)
{
	int v;
	if (g(&v)) /*@*/
		return 0;
	return v > x;
}
