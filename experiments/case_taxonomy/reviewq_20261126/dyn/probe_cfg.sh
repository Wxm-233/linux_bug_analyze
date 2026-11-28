#!/bin/bash
# reviewq dyn: 只读查看两个现有 kbuild 树的配置（不构建）
for t in df2908090cda_arm_widearm2 df2908090cda_arm64_widemte2; do
  f=/root/work/kbuild/trees/$t/out/.config
  echo "== $t"
  grep -E '^CONFIG_(RCU_TRACE|EVENT_TRACING|TREE_RCU|SMP|HZ|NR_CPUS|TMPFS|SHMEM|BLK_DEV_INITRD|RCU_DOUBLE_CHECK_CB_TIME|RCU_NOCB_CPU|ARM64_MTE|ARM_LPAE|64BIT|TRACEFS|DEBUG_FS)=' "$f" | tr '\n' ' '
  echo
done
ls -la /root/work/kbuild/images/df2908090cda_arm_widearm2_-.img /root/work/kbuild/images/df2908090cda_arm64_widemte2_-.img
