# Executable RV32 Software Instruction Cache — Current Plan

The active, user-approved plan and checkpoint status live in
[`plans/riscv-binary-preprocessing.md`](plans/riscv-binary-preprocessing.md).
The former metadata-only Phase I implementation, data, plots and report were
removed at the user's request. Historical decisions remain in Git and the
append-only [`docs/project-log.md`](docs/project-log.md); they are not current
implementation or report claims.

## Current status
- P1: real post-link RV32IM ELF transformation complete; eight static/CLI tests.
- P2: resident FIFO loader/trap dispatcher executes transformed SRAM blocks;
  twelve workload/capacity configurations and four baseline controls pass.
  Two additional executable fixtures pass. Explicit fetch-provenance traces and
  automatic runtime-counter export remain open.
- P3: direct exit patching/chaining and FIFO/flush unchaining pending.
- P4: full matched optimization matrix and fresh-environment reproducibility checks pending. A five-page IEEE report now documents the current prototype/results and explicitly states remaining gaps.

## Requirements to preserve
Linux/Windows WSL, pinned MPACT-RiscV, reproducible scripts, compact tracked
reference results/tool/source versions, local ignored full raw artifacts, and an
append-only project log. No hardware timing/energy claims from native simulator
instruction counts. Reject unsupported constructs rather than corrupt code.
Do not push until the user authorizes publication.

Final report: at least five IEEE conference pages; one-paragraph abstract;
Ayaan Riaz (`akr6@rice.edu`, `akr6`), YinChuan Lai (`yl505@rice.edu`, `yl505`),
Jared Lai (`jl668@rice.edu`, `jl668`), Rice affiliation; citations, public project
link and explicit AI/agent-use discussion. Preserve the supplied IEEE template,
proposal, rubric screenshot and preliminary report as source material.
