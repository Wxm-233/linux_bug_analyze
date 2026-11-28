#!/bin/bash
# crashfix（criteria 一）：kbuild 变异编修复版内核；QEMU 沿用 crashshrink 的 init.c 和命令行。WSL root。
#   bash run.sh build|qemu|all
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
R=$REPO/experiments/case_taxonomy/crashfix_20261128
S=$REPO/experiments/case_taxonomy/crashshrink_20261128
W=/root/work/crashfix
mkdir -p $W $R/logs
KB="python3 $REPO/tools/kbuild/kbuild.py"

build() {
  for a in "arm widearm2" "x86_64 wide2"; do
    set -- $a
    img=$($KB get df2908090cda $1 $2 --mut crashfix.json:F 2> $R/logs/kbuild_$1.log | tail -1)
    rc=$?
    echo "$1 fixed image: $img (rc=$rc)" | tee $R/logs/image_fixed_$1.txt
    [ -n "$img" ] && sha256sum $img | tee -a $R/logs/image_fixed_$1.txt
    tail -3 $R/logs/kbuild_$1.log
  done
}

mkinit() {  # $1 = arm|x86
  st=$W/stage_$1; rm -rf $st; mkdir -p $st/dev
  if [ $1 = arm ]; then
    clang --target=armv7a-linux-gnueabihf -march=armv7-a -marm -O2 -ffreestanding -nostdlib -static -fno-pic -fno-stack-protector \
      -fomit-frame-pointer -fuse-ld=lld -Wl,-e,_start -o $st/init $S/init.c || exit 1
  else
    gcc -O2 -ffreestanding -nostdlib -static -fno-pic -no-pie -fno-stack-protector -Wl,-e,_start -o $st/init $S/init.c || exit 1
  fi
  mknod -m 600 $st/dev/console c 5 1
  (cd $st && find . -print0 | LC_ALL=C sort -z | cpio --null -o -H newc --quiet) > $W/init_$1.cpio
}

qarm() {  # $1 = image, $2 = crashkernel offset, $3 = log name
  timeout 600 qemu-system-arm -M virt,highmem=on -cpu cortex-a15 -smp 1 -m 6G \
    -kernel $1 -initrd $W/init_arm.cpio \
    -append "console=ttyAMA0 panic=-1 rdinit=/init mem=1G@0x40000000 mem=512M@0x140000000 crashkernel=64M@$2" \
    -nographic -no-reboot > $R/logs/$3.log 2>&1
  echo "exit $? ($3)" | tee -a $R/logs/$3.log
}

qemu() {
  fa=$(awk '/fixed image/{print $4}' $R/logs/image_fixed_arm.txt)
  fx=$(awk '/fixed image/{print $4}' $R/logs/image_fixed_x86_64.txt)
  ba=$($KB get df2908090cda arm widearm2 | tail -1)
  mkinit arm; mkinit x86
  qarm $fa 0x150000000 fixed_arm_high
  qarm $fa 0x60000000 fixed_arm_low
  qarm $ba 0x60000000 base_arm_low
  timeout 600 qemu-system-x86_64 -smp 1 -m 6G -kernel $fx -initrd $W/init_x86.cpio \
    -append "console=ttyS0 panic=-1 rdinit=/init crashkernel=64M@0x150000000" \
    -nographic -no-reboot > $R/logs/fixed_x86.log 2>&1
  echo "exit $? (fixed_x86)" | tee -a $R/logs/fixed_x86.log
}

case $1 in
  build) build ;;
  qemu) qemu ;;
  all) build; qemu ;;
esac
df -h / | tail -1
