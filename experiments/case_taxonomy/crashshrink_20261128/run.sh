#!/bin/bash
# crashshrink（criteria 二）：复用 kbuild 镜像，QEMU 跑 arm（测试）和 x86_64（对照）。WSL root。
#   bash run.sh arm|x86|both
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
R=$REPO/experiments/case_taxonomy/crashshrink_20261128
W=/root/work/crashshrink
mkdir -p $W $R/logs
KB="python3 $REPO/tools/kbuild/kbuild.py"

mkinit() {  # $1 = arm|x86
  st=$W/stage_$1; rm -rf $st; mkdir -p $st/dev
  if [ $1 = arm ]; then
    clang --target=armv7a-linux-gnueabihf -march=armv7-a -marm -O2 -ffreestanding -nostdlib -static -fno-pic -fno-stack-protector \
      -fomit-frame-pointer -fuse-ld=lld -Wl,-e,_start -o $st/init $R/init.c || exit 1
  else
    gcc -O2 -ffreestanding -nostdlib -static -fno-pic -no-pie -fno-stack-protector -Wl,-e,_start -o $st/init $R/init.c || exit 1
  fi
  mknod -m 600 $st/dev/console c 5 1
  (cd $st && find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --quiet) > $W/init_$1.cpio
}

run_arm() {
  img=$($KB get df2908090cda arm widearm2 | tail -1)
  echo "arm image: $img" | tee $R/logs/image_arm.txt; sha256sum $img | tee -a $R/logs/image_arm.txt
  mkinit arm
  timeout 600 qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -smp 1 -m 6G \
    -kernel $img -initrd $W/init_arm.cpio \
    -append "console=ttyAMA0 panic=-1 rdinit=/init mem=1G@0x40000000 mem=512M@0x140000000 crashkernel=64M@0x150000000" \
    -nographic -no-reboot > $R/logs/run_arm.log 2>&1
  echo "exit $? (arm)" | tee -a $R/logs/run_arm.log
}

run_x86() {
  img=$($KB get df2908090cda x86_64 wide2 | tail -1)
  echo "x86 image: $img" | tee $R/logs/image_x86.txt; sha256sum $img | tee -a $R/logs/image_x86.txt
  mkinit x86
  timeout 600 qemu-system-x86_64 -smp 1 -m 6G \
    -kernel $img -initrd $W/init_x86.cpio \
    -append "console=ttyS0 panic=-1 rdinit=/init crashkernel=64M@0x150000000" \
    -nographic -no-reboot > $R/logs/run_x86.log 2>&1
  echo "exit $? (x86)" | tee -a $R/logs/run_x86.log
}

case $1 in
  arm) run_arm ;;
  x86) run_x86 ;;
  both) run_arm; run_x86 ;;
esac
df -h / | tail -1
