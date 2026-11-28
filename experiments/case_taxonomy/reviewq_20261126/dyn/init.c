/* reviewq dyn（plan.md）：/init，无 libc。arm（EABI）和 x86_64 共用。
 *   arm:    clang --target=armv7a-linux-gnueabihf -marm -O2 -ffreestanding -nostdlib -static -fno-pic -fuse-ld=lld -Wl,-e,_start
 *   x86_64: gcc -O2 -ffreestanding -nostdlib -static -fno-pic -no-pie -fno-stack-protector -Wl,-e,_start
 * 步骤：挂 proc/sysfs/tracefs/tmpfs；打开 rcu_batch_start/end 跟踪点；16 轮“建 20000 个文件再删掉”；把 trace 打到串口；关机。
 */
#if defined(__arm__)
#define NR_exit 1
#define NR_read 3
#define NR_write 4
#define NR_open 5
#define NR_close 6
#define NR_unlink 10
#define NR_mount 21
#define NR_mkdir 39
#define NR_reboot 88
#define NR_nanosleep 162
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
#define NR_nanosleep 35
#define NR_exit 60
#define NR_mkdir 83
#define NR_unlink 87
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
#define O_CREAT 0100
#define ROUNDS 16
#define NFILES 20000

static unsigned long slen(const char *s) { unsigned long n = 0; while (s[n]) n++; return n; }
static void out(const char *s) { sc(NR_write, 1, (long)s, slen(s), 0, 0); }
static void dec(long v)
{
	char b[24]; int i = 23; unsigned long u = v < 0 ? -v : v;
	b[i] = 0;
	do { b[--i] = '0' + u % 10; u /= 10; } while (u);
	if (v < 0) b[--i] = '-';
	out(b + i);
}
static void wfile(const char *path, const char *s)
{
	long fd = sc(NR_open, (long)path, O_WRONLY, 0, 0, 0);
	if (fd < 0) { out("open fail "); out(path); out(" "); dec(fd); out("\n"); return; }
	long r = sc(NR_write, fd, (long)s, slen(s), 0, 0);
	if (r < 0) { out("write fail "); out(path); out(" "); dec(r); out("\n"); }
	sc(NR_close, fd, 0, 0, 0, 0);
}
static void mnt(const char *src, const char *dst, const char *type)
{
	sc(NR_mkdir, (long)dst, 0755, 0, 0, 0);
	long r = sc(NR_mount, (long)src, (long)dst, (long)type, 0, 0);
	out("mount "); out(dst); out(" "); dec(r); out("\n");
}
static void name(char *b, int i)
{
	const char *p = "/t/f";
	int k = 0, d;
	while (p[k]) { b[k] = p[k]; k++; }
	for (d = 10000; d; d /= 10) b[k++] = '0' + (i / d) % 10;
	b[k] = 0;
}
static char buf[65536];

int main(void)
{
	char nb[32];
	int r, i;
	struct { long s, ns; } ts = { 0, 300000000 };

	out("REVIEWQ_INIT start\n");
	mnt("proc", "/proc", "proc");
	mnt("sysfs", "/sys", "sysfs");
	mnt("tracefs", "/sys/kernel/tracing", "tracefs");
	mnt("tmpfs", "/t", "tmpfs");
	wfile("/sys/kernel/tracing/buffer_size_kb", "16384");
	wfile("/sys/kernel/tracing/events/rcu/rcu_batch_end/filter", "callbacks_invoked > 0");
	wfile("/sys/kernel/tracing/events/rcu/rcu_batch_start/enable", "1");
	wfile("/sys/kernel/tracing/events/rcu/rcu_batch_end/enable", "1");
	wfile("/sys/kernel/tracing/tracing_on", "1");
	for (r = 0; r < ROUNDS; r++) {
		for (i = 0; i < NFILES; i++) {
			long fd;
			name(nb, i);
			fd = sc(NR_open, (long)nb, O_WRONLY | O_CREAT, 0644, 0, 0);
			if (fd >= 0)
				sc(NR_close, fd, 0, 0, 0, 0);
		}
		for (i = 0; i < NFILES; i++) {
			name(nb, i);
			sc(NR_unlink, (long)nb, 0, 0, 0, 0);
		}
		out("REVIEWQ_ROUND "); dec(r); out("\n");
	}
	sc(NR_nanosleep, (long)&ts, 0, 0, 0, 0);
	wfile("/sys/kernel/tracing/tracing_on", "0");
	out("REVIEWQ_TRACE_BEGIN\n");
	{
		long fd = sc(NR_open, (long)"/sys/kernel/tracing/trace", 0, 0, 0, 0), n;
		while (fd >= 0 && (n = sc(NR_read, fd, (long)buf, sizeof(buf), 0, 0)) > 0)
			sc(NR_write, 1, (long)buf, n, 0, 0);
	}
	out("REVIEWQ_TRACE_END\n");
	sc(NR_reboot, 0xfee1dead, 672274793, 0x4321fedc, 0, 0);
	return 0;
}

#if defined(__arm__)
__attribute__((naked, noreturn)) void _start(void)
{
	__asm__ volatile("bl main\n\tmov r7, #1\n\tsvc #0\n");
}
#else
__attribute__((naked, noreturn)) void _start(void)
{
	__asm__ volatile("andq $-16, %rsp\n\tcall main\n\tmov $60, %eax\n\tsyscall\n");
}
#endif
