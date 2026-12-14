# P2 executable FIFO prototype

Unlike Phase I's metadata-only observer or P1's standalone slot images, this
manager **executes the transformed RV32 words after copying them into SRAM**.
It is a post-link proof of execution, not yet Miller/Agarwal direct chaining.

From repository root on Linux/WSL, after the documented compiler/simulator setup:

```sh
python3 preprocessing/build_runtime.py benchmarks/fib.elf --out /tmp/fib-runtime --capacity 2
simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim --exit_on_tohost \
  --output_dir=/tmp/fib-runtime /tmp/fib-runtime/runtime.elf
python3 -m unittest discover -s preprocessing/tests -v
```

Choose a **new output directory**; the builder refuses to replace prior artifacts.
`--cc PATH` or `RISCV_GCC` selects another bare-metal RISC-V GCC; otherwise PATH,
then `.tools/usr/bin/riscv64-unknown-elf-gcc`, is used. Capacity is 1–1024 slots.
Generated sources/linker script, `blocks.bin`, `data.bin`, destination/manifest
JSON, ELF/map and `build.json` (command, hashes, compiler version) are retained
locally. Captures under `results/raw/runtime-*/` are ignored; only compact
reference summaries and tool/source versions under `results/reference/runtime/`
are tracked in Git.
An interrupted build leaves its directory for diagnosis rather than overwriting it.

## Execution and safety

- Original initialized data and BSS keep their VMAs. The original application's
  startup instructions establish its original stack/global pointer; their AUIPC
  address materializations are rebased by P1. Original executable `.text` bytes
  are **not** installed at their original virtual addresses.
- Resident manager/tables/stacks start at `0x81000000`; 32-byte executable slots
  start at `0x82000000`. Volatile backing instruction images occupy a separate
  `.backing` section at `0x83000000`, so code-copy traffic can be measured. This prototype accepts only
  audited applications in `0x80000000..0x80feffff`; stack placement must also be
  audited. There is no enforced hardware memory protection. The optional
  additive timing model distinguishes these regions without changing execution.
- Every application exit is an actual machine-mode `ebreak` trap. Entry assembly
  switches stacks using `mscratch`, saves all integer registers in a 128-byte
  frame, and calls C. The C dispatcher identifies the current block and exit
  from physical `mepc`, resolves virtual destinations, checks indirect targets
  against **block entries**, and returns the target physical slot address.
- A miss overwrites the next FIFO slot with eight actual instruction words,
  updates residency and executes `fence.i`. The manager cannot evict itself;
  virtual return addresses do not reference overwritten slots. Capacity 1 is
  supported, including eviction of the block that just trapped.
- The assembly restores all GPRs and uses `mret`; it does not resume after the
  old exit trap. The MPACT `0004` patch supplies retirement-safe decode-cache
  coherence. Application CSRs, interrupts, dynamic code generation and nested
  traps are not supported. Interrupts must stay disabled.
- Unexpected trap cause/address, non-exit words, or unknown indirect addresses
  signal failure via original `tohost` and stop. Runtime failure codes are
  10 bad block, 11 bad trap, 12 empty slot, 13 non-exit, 14 unknown indirect PC.
  The manager requires a `tohost` symbol in original BSS.

`runtime_dispatches`, `runtime_hits`, `runtime_loads`, `runtime_evictions`, and
`runtime_failure` are resident diagnostic symbols, **not automatically exported
by the simulator**. Simulator `.proto` native instruction/cycle counts include
all executed loader/trap/lookup overhead. They are not hardware SRAM/DRAM timing
measurements. The superseded metadata-only observer has been removed. Chaining
and reverse-link invalidation remain pending. See `simulator/TIMING.md` for
actual fetch/copy counters, estimated stalls and total resident memory accounting.
The separate backing layout changed generated instructions; old checkpoint
counts must not be silently mixed with the new timing-study counts.
