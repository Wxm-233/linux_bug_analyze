typedef unsigned int u32;
typedef unsigned long long u64;
extern u64 get64(void);
extern void *ioremap(unsigned long a, unsigned long s);
extern int pr(const char *);
#define ULONG_MAX (~0UL)
#define U32_MAX ((u32)~0U)
#define upper_32_bits(n) ((u32)(((n) >> 16) >> 16))
#define unlikely(x) __builtin_expect(!!(x), 0)
#define WARN_ON(c) ({ int __r = !!(c); __r; })
struct u { u64 mchbar; };
struct r { unsigned long start; };
void *f(struct u u)
{
	if (u.mchbar != (u32)u.mchbar) {
		pr("x");
		return 0;
	}
	return ioremap(u.mchbar, 4); /*@*/
}
