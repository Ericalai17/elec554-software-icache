# Software-managed instruction cache (RV32 prototype)

Post-link RV32 ELF preprocessing with a resident FIFO runtime on Google's
MPACT-RiscV. Transformed instructions are copied into SRAM slots and executed.
All four benchmarks pass at capacities 1, 2 and 8; direct chaining, explicit
the full optimization study remain pending. An optional additive fetch/transfer
model now supplies explicit latency estimates and per-run fetch-region checks;
see `simulator/TIMING.md`.

The superseded Phase I metadata-only model, results and report have been removed.
Its history remains in Git and the append-only `docs/project-log.md`.

## Layout
- `preprocessing/`: RV32 ELF transformer, runtime packager and tests.
- `runtime/`: resident RV32 loader, trap dispatcher and register-preserving entry.
- `simulator/`: pinned upstream bootstrap, compiler compatibility and `fence.i` patches.
- `benchmarks/`: four deterministic RV32IM workloads, startup and linker script.
- `results/reference/runtime/`: historical executable-checkpoint outcomes and versions.
- `results/reference/fetch-timing/`: current access counts and conditional latency estimates.
- `results/raw/runtime-*/`: local ignored generated binaries, protos and logs.
- `plans/riscv-binary-preprocessing.md`: current implementation checkpoints.
- `report/`: current seven-page IEEE report (`main.tex`/`main.pdf`) and supplied template.

## Setup (Ubuntu Linux / Windows WSL Ubuntu)

Install `git`, `curl`, `build-essential`, `openjdk-21-jre`, `python3`,
`gcc-riscv64-unknown-elf`, and `binutils-riscv64-unknown-elf`. Install Bazelisk
as `bazel` on PATH. Python scripts use only the standard library; no pip packages
are needed. Run all commands in Linux/WSL, not Windows PowerShell.

```sh
git clone https://github.com/JaredLai/elec554-software-icache.git
cd elec554-software-icache
bash simulator/bootstrap.sh
bash benchmarks/build.sh
python3 -m unittest discover -s preprocessing/tests -v
python3 preprocessing/build_runtime.py benchmarks/fib.elf --out /tmp/fib-runtime --capacity 2
simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim --exit_on_tohost \
  --output_dir=/tmp/fib-runtime /tmp/fib-runtime/runtime.elf
```

Choose a **new** output directory for each build. Set `RISCV_GCC` to an absolute
compiler path if needed. The evidence runner currently expects the compiler at
`.tools/usr/bin/riscv64-unknown-elf-gcc`; see `runtime/README.md` for limits.
If reusing a checkout from the removed observer implementation, move that nested
checkout aside and bootstrap a clean one; do not apply current patches over it.

## Verification and results

- Thirteen tests cover transformed bytes/CFG, runtime execution and fetch accounting. Missing
  simulator/compiler dependencies cause runtime tests to skip, not prove success.
- `python3 preprocessing/run_runtime.py --out results/raw/runtime-NEW-ID`
  captures four workloads × capacities 1/2/8 and four original-ELF controls.
- Tracked reference: `results/reference/runtime/` (16 PASS). Full artifacts
  remain local and ignored; timestamps, paths and rebuilt ELF hashes may differ.
- `python3 preprocessing/run_fetch_study.py --out results/raw/runtime-fetch-NEW-ID`
  captures 40 matched executions and derives 640 latency-sensitivity estimates.
  `--cc`/`RISCV_GCC` or PATH selects the compiler. See `simulator/TIMING.md` for
  equations, memory budgets and the optimistic external buffering assumption.
- Native instruction/cycle counts include manager overhead and are **not hardware
  SRAM/DRAM latency measurements**. Estimates are separate `.timing.json` output;
  they do not change native execution. Repeated-identical-run variance has not yet
  been explicitly tested.
- See `simulator/README.md` for upstream tests and instruction-coherence fixtures,
  `docs/methodology.md` for interpretation, and `docs/project-log.md` for provenance.
