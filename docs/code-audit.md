# Implementation cleanup audit — 2026-12-14

## Scope and findings

Audited tracked source/scripts/patches, retained reference data, the installed
MPACT-RiscV source and simulator binary, and project-local scratch/build artifacts.
The removed metadata-only cache implementation is absent from the active source,
patch set, tests and simulator executable. Documentation and Git history retain
historical provenance; external toolchain packages and shared global caches are
not project implementation and were not deleted.

Found and removed additional leftovers:
- obsolete implementation-detection logic from bootstrap;
- project-history references in active code comments/docstrings;
- local `.tools/software_icache_test` executable and old observer smoke output
  (`.tools/fence-test/fib.swcache.json` and its associated `.proto`);
- an empty intent-to-add entry for `riscv/software_icache.h` in the nested Git index;
- obsolete Python bytecode for the renamed evidence runner.

Comments now describe code behavior and invariants without phase/checkpoint
labels. Runner is `preprocessing/run_runtime.py`; compact results are under
`results/reference/runtime/`. New full captures use ignored
`results/raw/runtime-*/` paths. Historical raw runtime evidence was not rewritten:
old directory names, recorded commands and capture-time source hashes remain
provenance, not an active model implementation.

Shared components deliberately retained: benchmark sources/startup/linker,
load-image fingerprint utility used by `benchmarks/build.sh`, GCC compatibility
patches, instruction-coherence patch, and supplied report templates. None embeds
the removed cache accounting or observer logic.

## Checks performed

- `git grep` over non-Markdown tracked files: no legacy observer/model identifiers,
  obsolete sweep/plotter references, phase names or P1/P2 checkpoint labels.
- `rg` over installed `simulator/mpact-riscv/riscv/`: no old observer/model identifiers.
- `strings` on the rebuilt simulator: no old flag/class/header identifiers.
- Checked local scratch and Bazel output filenames for obsolete model artifacts.
- `bash -n simulator/bootstrap.sh benchmarks/build.sh`: passed.
- `PATH="$PWD/.tools/bin:$PATH" bash simulator/bootstrap.sh`: passed.
- `python3 -m unittest discover -s preprocessing/tests -v`: 10 passed.
- `python3 preprocessing/run_runtime.py --out results/raw/runtime-audit-20261214`:
  12 transformed runs and four original controls passed; all native instruction/
  cycle counter pairs matched `results/reference/runtime/summary.csv`.
- `git diff --check`: passed.

This audit checks removal and regression behavior, not complete runtime
correctness, fetch-provenance exclusivity or hardware memory timing. Existing
RWX/interrupt/hidden-pointer limitations remain documented.
