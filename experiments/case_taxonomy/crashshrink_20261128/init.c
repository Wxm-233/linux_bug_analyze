/* crashshrink（criteria 二）：/init，无 libc，arm（EABI）和 x86_64 共用。
 * 挂 proc/sysfs；打印 iomem 的 Crash 行、kexec_crash_size、zoneinfo 的 zone 名和 managed；写 0 缩小保留区；再打印一遍；关机。
 */
#if defined(__arm__)
#define NR_exit 1
#define NR_read 3
#define NR_write 4
#define NR_open 5
#define NR_close 6
#define NR_mount 21
#define NR_mkdir 39
#define NR_reboot 88
static long sc(long n, long a, long b, long c, long d, long e)
{
	register long r0 __asm__("r0") = a;
	register long r1 __asm__("r1") = b;
	register long r2 __asm__("r2") = c;
	register long r3 __asm__("r3") = d;
	register long r4 __asm__("r4") = e;
	register long r7 __asm__("r7") = n;
	__asm__ volatile("svc #0" : "+r"(r0) : "r"(r1), "r"(r2), "r"(r3), "r"(r4), "r"(r7) : "memory");
	return r0;
}
#elif defined(__x86_64__)
#define NR_read 0
#define NR_write 1
#define NR_open 2
#define NR_close 3
#define NR_exit 60
#define NR_mkdir 83
#define NR_mount 165
#define NR_reboot 169
static long sc(long n, long a, long b, long c, long d, long e)
{
	long r;
	register long r10 __asm__("r10") = d;
	register long r8 __asm__("r8") = e;
	__asm__ volatile("syscall" : "=a"(r) : "a"(n), "D"(a), "S"(b), "d"(c), "r"(r10), "r"(r8) : "rcx", "r11", "memory");
	return r;
}
#endif

#define O_WRONLY 1
static char buf[1 << 17];

static unsigned long slen(const char *s) { unsigned long n = 0; while (s[n]) n++; return n; }
static void outn(const char *s, unsigned long n) { sc(NR_write, 1, (long)s, n, 0, 0); }
static void out(const char *s) { outn(s, slen(s)); }
static void dec(long v)
{
	char b[24]; int i = 23; unsigned long u = v < 0 ? -v : v;
	b[i] = 0;
	do { b[--i] = '0' + u % 10; u /= 10; } while (u);
	if (v < 0) b[--i] = '-';
	out(b + i);
}
static int has(const char *l, unsigned long n, const char *w)
{
	unsigned long m = slen(w), i, j;
	for (i = 0; i + m <= n; i++) {
		for (j = 0; j < m && l[i + j] == w[j]; j++)
			;
		if (j == m)
			return 1;
	}
	return 0;
}
/* print the lines of path that contain any of w1/w2/w3 (NULL = all lines) */
static void grep(const char *tag, const char *path, const char *w1, const char *w2, const char *w3)
{
	long fd = sc(NR_open, (long)path, 0, 0, 0, 0), n = 0, r;
	if (fd < 0) { out("open fail "); out(path); out(" "); dec(fd); out("\n"); return; }
	while ((r = sc(NR_read, fd, (long)buf + n, sizeof(buf) - 1 - n, 0, 0)) > 0)
		n += r;
	sc(NR_close, fd, 0, 0, 0, 0);
	long s = 0, i;
	for (i = 0; i <= n; i++) {
		if (i == n || buf[i] == '\n') {
			unsigned long L = i - s;
			if (L && (!w1 || has(buf + s, L, w1) || (w2 && has(buf + s, L, w2)) || (w3 && has(buf + s, L, w3)))) {
				out(tag); outn(buf + s, L); out("\n");
			}
			s = i + 1;
		}
	}
}
static void snap(const char *tag)
{
	grep(tag, "/proc/iomem", "Crash", "System RAM", 0);
	grep(tag, "/sys/kernel/kexec_crash_size", 0, 0, 0);
	grep(tag, "/proc/zoneinfo", "zone", "managed", 0);
	grep(tag, "/proc/meminfo", "MemTotal", "HighTotal", "LowTotal");
}

void _start(void)
{
	sc(NR_mkdir, (long)"/proc", 0755, 0, 0, 0);
	sc(NR_mkdir, (long)"/sys", 0755, 0, 0, 0);
	out("mount proc "); dec(sc(NR_mount, (long)"proc", (long)"/proc", (long)"proc", 0, 0)); out("\n");
	out("mount sysfs "); dec(sc(NR_mount, (long)"sysfs", (long)"/sys", (long)"sysfs", 0, 0)); out("\n");
	out("=== BEFORE\n");
	snap("B| ");
	long fd = sc(NR_open, (long)"/sys/kernel/kexec_crash_size", O_WRONLY, 0, 0, 0);
	out("=== SHRINK write 0 -> ");
	if (fd < 0) { out("open fail "); dec(fd); }
	else { dec(sc(NR_write, fd, (long)"0\n", 2, 0, 0)); sc(NR_close, fd, 0, 0, 0, 0); }
	out("\n=== AFTER\n");
	snap("A| ");
	out("=== DONE\n");
	sc(NR_reboot, 0xfee1dead, 672274793, 0x4321fedc, 0, 0);
	sc(NR_exit, 0, 0, 0, 0, 0);
	for (;;)
		;
}
