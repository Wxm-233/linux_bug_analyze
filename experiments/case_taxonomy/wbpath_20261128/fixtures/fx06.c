extern int ext(int *p);
static int cond;
static int g(int *o, int k)
{
	switch (k) {
	case 1:
		*o = 1;
		break;
	default:
		*o = 2;
		break;
	}
	return 0;
}
int f(int x)
{
	int v;
	g(&v, x); /*@*/
	return v > x;
}
