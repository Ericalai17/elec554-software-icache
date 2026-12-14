# Pinned MPACT-RiscV install and reproducible changes

`UPSTREAM_VERSION.md` records Google's exact MPACT-RiscV Git commit. Local checkout lives at `simulator/mpact-riscv/` and is ignored by the outer project. Do not commit a modified nested repository; record every upstream modification as a tracked patch in `simulator/patches/`. The outer project must remain sufficient to recreate the extension from a clean upstream checkout.

Prerequisites: Linux/WSL, Java runtime, Bazelisk (`bazel`), C++ compiler, Python and RV32 bare-metal cross-compiler; details in root `README.md`.

Bootstrap (once prerequisites are present):
```sh
git clone https://github.com/google/mpact-riscv.git simulator/mpact-riscv
git -C simulator/mpact-riscv checkout f221ddf1b7b7c9b12cf01a46c47e309efd871ac3
# Apply tracked patches in lexical order when present:
for p in simulator/patches/*.patch; do [ -f "$p" ] && git -C simulator/mpact-riscv apply "$(realpath "$p")"; done
cp simulator/MODULE.bazel.lock simulator/mpact-riscv/MODULE.bazel.lock
(cd simulator/mpact-riscv && CC=/usr/bin/gcc bazel build --repo_env=CC=/usr/bin/gcc //riscv:rv32g_sim && CC=/usr/bin/gcc bazel test --repo_env=CC=/usr/bin/gcc //riscv/test:riscv_top_test //riscv/test:riscv32_decoder_test //riscv/test:riscv_i_instructions_test)
```

The pinned checkout requests Bazel 8.6.0 via `.bazelversion` and MPACT-Sim module 1.0.3 via `MODULE.bazel`. GCC 14 needs compatibility patches: replace Clang-only `-ffp-model=strict` with `-frounding-math -ffp-contract=off`, and remove redundant inline-assembly output constraints on x86. These changes may differ in edge-case floating-point behavior from a Clang build; benchmarks use integer RV32IM only. `bazel test //riscv:all` has no tests at that label; use the three focused test labels above (all passed on Ubuntu 25.04). Any changed command should be logged in `docs/project-log.md`. `--icache` enables the upstream cache model and must remain unset for the independent software-cache experiment. Generated simulator counter exports should be saved under `results/raw/`. Run `g++ -std=c++17 -I simulator/mpact-riscv simulator/tests/software_icache_test.cc -o /tmp/software_icache_test && /tmp/software_icache_test` for the standalone model invariants. Example: `simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim --exit_on_tohost --swcache_blocks=32 --swcache_lookup_cycles=40 --swcache_dram_cycles=20 --output_dir=results/raw/nochain-smoke benchmarks/fsm.elf`; sidecar `fsm.swcache.json` records model counters while `fsm.proto` retains original simulator counters. `--swcache_blocks=0` (default) is the unmodified baseline; maximum 1024 blocks is 32 KiB. Optional model flags: `--swcache_chain=true`, `--swcache_policy=fifo|flush`, `--swcache_install_cycles=2`, `--swcache_invalidate_cycles=24`; lookup/DRAM costs default to 40/20. Chaining links only direct cross-block taken exits (`jal`, conditional branches) where both source and destination remain resident; indirect `jalr`/returns always fall back. Results are **modeled cycles**, not hardware measurements.
