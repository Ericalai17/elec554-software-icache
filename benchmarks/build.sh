#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CC="${RISCV_GCC:-riscv64-unknown-elf-gcc}"
for name in matmul qsort fib fsm; do
  "$CC" -march=rv32im -mabi=ilp32 -O1 -ffreestanding -nostdlib \
    -fno-builtin -fno-pic -msmall-data-limit=0 \
    -Wl,-T,benchmarks/link.ld \
    benchmarks/start.S "benchmarks/$name.c" -o "benchmarks/$name.elf"
  sha256sum "benchmarks/$name.elf"
done
