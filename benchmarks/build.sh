#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
CC="${RISCV_GCC:-riscv64-unknown-elf-gcc}"
for name in matmul qsort fib fsm; do
  "$CC" -march=rv32im -mabi=ilp32 -O1 -ffreestanding -nostdlib \
    -fno-builtin -fno-pic -msmall-data-limit=0 \
    -Wl,-T,benchmarks/link.ld \
    benchmarks/start.S "benchmarks/$name.c" -o "benchmarks/$name.elf"
  # GCC gives the temporary start.S object a random name in the ELF symbol table.
  # Print the whole-file hash for provenance and the pinned load-image hash for comparison.
  sha256sum "benchmarks/$name.elf"
  python3 preprocessing/elf_fingerprint.py "benchmarks/$name.elf"
done
