#!/bin/bash
# Same commands as wtrange_20261121/build_i386.sh, for three more 32-bit defconfigs (-k: keep going past link failures;
# the compile database only needs the per-object .cmd files).
source /mnt/d/homework/software/linux_bug_analyze/linux_bug_analyze/tools/wsl_env.sh
set -uo pipefail
cd "$KSRC"
echo "src $(git rev-parse HEAD)"
for spec in "arm32 arm multi_v7_defconfig" "mips32 mips malta_defconfig" "ppc32 powerpc pmac32_defconfig"; do
  set -- $spec; name=$1; arch=$2; cfg=$3
  out=/root/work/w32/$name
  mkdir -p "$out"
  echo "== $(date +%T) $name ($arch $cfg)"
  make O="$out" ARCH=$arch LLVM=1 $cfg > "$out/config.log" 2>&1 || { echo "$name defconfig-fail"; tail -5 "$out/config.log"; continue; }
  grep -E '^CONFIG_(64BIT|32BIT|ARM_LPAE|PHYS_ADDR_T_64BIT|ARCH_DMA_ADDR_T_64BIT|CPU_MIPS32_R2|PPC32|XPA)=' "$out/.config" | tr '\n' ' '; echo
  /usr/bin/time -v make O="$out" ARCH=$arch LLVM=1 -k -j20 > "$out/build.log" 2>&1; echo "make rc=$?"
  python3 scripts/clang-tools/gen_compile_commands.py -d "$out" -o "$out/compile_commands.json" > "$out/cc.log" 2>&1 || { echo "$name cc-fail"; continue; }
  echo "cc entries $(grep -c '"file"' "$out/compile_commands.json")"
  grep -E "Elapsed" "$out/build.log"; grep -c " error:" "$out/build.log" | sed 's/^/errors: /'
  echo success > "$out/status.txt"
done
df -h / | tail -1
