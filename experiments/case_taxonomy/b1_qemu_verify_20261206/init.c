/* Minimal freestanding /init that prints B1QEMU_INIT_DONE and powers off cleanly. */
#if defined(__arm__)
static inline long sc4(long n, long a, long b, long c, long d) {
    register long r7 __asm__("r7") = n;
    register long r0 __asm__("r0") = a;
    register long r1 __asm__("r1") = b;
    register long r2 __asm__("r2") = c;
    register long r3 __asm__("r3") = d;
    __asm__ volatile("svc #0" : "+r"(r0) : "r"(r7), "r"(r1), "r"(r2), "r"(r3) : "memory");
    return r0;
}
#define SYS_WRITE 4
#define SYS_REBOOT 88
#else
static inline long sc4(long n, long a, long b, long c, long d) {
    long ret;
    register long r10 __asm__("r10") = d;
    __asm__ volatile("syscall" : "=a"(ret) : "a"(n), "D"(a), "S"(b), "d"(c), "r"(r10) : "rcx", "r11", "memory");
    return ret;
}
#define SYS_WRITE 1
#define SYS_REBOOT 169
#endif

void _start(void) {
    static const char msg[] = "B1QEMU_INIT_DONE\n";
    sc4(SYS_WRITE, 1, (long)msg, sizeof(msg) - 1, 0);
    /* LINUX_REBOOT_MAGIC1, MAGIC2, LINUX_REBOOT_CMD_POWER_OFF */
    sc4(SYS_REBOOT, 0xfee1deadL, 672274793L, 0x4321fedcL, 0);
    for (;;) {}
}
