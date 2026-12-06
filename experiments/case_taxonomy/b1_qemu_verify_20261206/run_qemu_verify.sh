#!/bin/bash
set -euo pipefail
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
R=$REPO/experiments/case_taxonomy/b1_qemu_verify_20261206
W=/root/work/b1_qemu_verify
mkdir -p "$W" "$R/logs"
KB="python3 $REPO/tools/kbuild/kbuild.py"

mkinit() {
  local arch=$1
  local st=$W/stage_$arch
  rm -rf "$st"; mkdir -p "$st/dev"
  if [ "$arch" = arm ]; then
    clang --target=armv7a-linux-gnueabihf -march=armv7-a -marm -O2 -ffreestanding -nostdlib -static -fno-pic -fno-stack-protector \
      -fomit-frame-pointer -fuse-ld=lld -Wl,-e,_start -o "$st/init" "$R/init.c"
  else
    gcc -O2 -ffreestanding -nostdlib -static -fno-pic -no-pie -fno-stack-protector -Wl,-e,_start -o "$st/init" "$R/init.c"
  fi
  mknod -m 600 "$st/dev/console" c 5 1
  (cd "$st" && find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --quiet) > "$W/init_$arch.cpio"
}

echo "=== Building ARM32 LPAE plain (P) ==="
IMG_ARM_P=$($KB get df2908090cda arm widearm2 --mut b1qemu.json:P 2> "$R/logs/kbuild_arm_P.log" | tail -1)
sha256sum "$IMG_ARM_P" | tee "$R/logs/image_arm_P.txt"

echo "=== Building ARM32 LPAE fixed (F) ==="
IMG_ARM_F=$($KB get df2908090cda arm widearm2 --mut b1qemu.json:F 2> "$R/logs/kbuild_arm_F.log" | tail -1)
sha256sum "$IMG_ARM_F" | tee "$R/logs/image_arm_F.txt"

echo "=== Building x86_64 64-bit control (P) ==="
IMG_X86_P=$($KB get df2908090cda x86_64 wide2 --mut b1qemu.json:P 2> "$R/logs/kbuild_x86_P.log" | tail -1)
sha256sum "$IMG_X86_P" | tee "$R/logs/image_x86_P.txt"

mkinit arm
mkinit x86

run_arm() {
  local img=$1 name=$2
  timeout 90 qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -smp 1 -m 6G \
    -kernel "$img" -initrd "$W/init_arm.cpio" \
    -append "console=ttyAMA0 earlycon panic=-1 rdinit=/init mem=1G@0x40000000 mem=512M@0x140000000" \
    -nographic -no-reboot </dev/null > "$R/logs/$name.log" 2>&1 || true
  echo "=== $name ==="
  grep -E "B1QEMU_|Kernel panic|Oops|BUG:" "$R/logs/$name.log" || tail -n 15 "$R/logs/$name.log"
}

run_x86() {
  local img=$1 name=$2
  timeout 90 qemu-system-x86_64 -smp 1 -m 2G \
    -kernel "$img" -initrd "$W/init_x86.cpio" \
    -append "console=ttyS0 panic=-1 rdinit=/init" \
    -nographic -no-reboot </dev/null > "$R/logs/$name.log" 2>&1 || true
  echo "=== $name ==="
  grep -E "B1QEMU_|Kernel panic|Oops|BUG:" "$R/logs/$name.log" || tail -n 15 "$R/logs/$name.log"
}

run_arm "$IMG_ARM_P" arm_plain_run1
run_arm "$IMG_ARM_P" arm_plain_run2
run_arm "$IMG_ARM_F" arm_fixed_run1
run_arm "$IMG_ARM_F" arm_fixed_run2
run_x86 "$IMG_X86_P" x86_plain_ctrl

rm -rf "$W"
df -h / | tail -1
