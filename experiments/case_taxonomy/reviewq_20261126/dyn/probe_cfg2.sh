#!/bin/bash
for t in df2908090cda_arm64_widemte2 df2908090cda_arm64_widemte df2908090cda_x86_64_wide2 df2908090cda_riscv_wide2 df2908090cda_arm64_dbgvm df2908090cda_x86_64_dbgvm; do
  f=/root/work/kbuild/trees/$t/out/.config
  echo "== $t $(grep -cE '^CONFIG_EVENT_TRACING=y' $f) $(grep -E '^CONFIG_(FTRACE|TRACING|RCU_TRACE|TREE_RCU|SMP|TMPFS)=' $f | tr '\n' ' ')"
done
