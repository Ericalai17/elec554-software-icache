# Four deterministic RV32IM bare-metal workloads

Build from project root: `RISCV_GCC=riscv64-unknown-elf-gcc bash benchmarks/build.sh`. For a locally extracted package instead: `RISCV_GCC="$PWD/.tools/usr/bin/riscv64-unknown-elf-gcc" bash benchmarks/build.sh`.

The build prints whole-file and load-image SHA256 hashes. GCC's random temporary-object symbol names may change whole-file hashes without changing executable bytes. Shared utility `preprocessing/elf_fingerprint.py` hashes the entry point, flags and ordered PT_LOAD metadata/bytes, excluding symbols and comments. Capture fresh hashes with each experiment; the obsolete model's pinned-image manifest and sweep were removed.

Each workload writes a 32-bit checksum to `benchmark_result`, compares it with an independently calculated expected constant, and returns zero only on a match. `start.S` sends `(return_code << 1) | 1` to the `tohost` memory-mapped symbol; create a **new** output directory and run `simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim --exit_on_tohost --output_dir=results/raw/<NEW-ID> benchmarks/<name>.elf`. For runtime captures use ignored `results/raw/runtime-p2-<NEW-ID>` paths; do not overwrite earlier local evidence. A zero return and `PASS` are required. These have no libc or input files; their fixed constants and loop sizes are the input IDs.

| Name | Control flow | Expected 32-bit checksum |
| --- | --- | ---: |
| matmul | 4x4 matrix multiplication loops | 4200 |
| qsort | partition and recursive sort of fixed permutation 0..23; rolling hash | 1352992780 |
| fib | six calls to recursive fib(12) | 864 |
| fsm | 120 transitions over eight states; rolling hash | 2682535683 |

`fsm.elf` disassembly with `riscv64-unknown-elf-objdump -d` confirms an eight-entry jump table: a load from a word table followed by `jr a5` in `dispatch`; linker-relaxed direct call sites use `jal` (not `auipc`+`jalr`). RV32IM forbids compressed instructions to make the 32-byte/eight-word block model precise.
