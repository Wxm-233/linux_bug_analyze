extern int ext(int *p);
static int cond;
static int g(int *o)
{
	if (cond) {
		__asm__ volatile("" : "=m"(*o));
		return 0;
	}
	*o = 1;
	return 0;
}
int f(int x)
{
	int v;
	g(&v); /*@*/
	return v > x;
}
