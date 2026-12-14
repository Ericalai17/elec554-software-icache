# Software-managed instruction cache (RV32 prototype)

Reproducible **simulator-level model** of software instruction caching using Google's MPACT-RiscV. This is not executable-instruction back-patching or a literal MIPS replication. Source material, plan and rubric live at repository root; see `docs/methodology.md` and the append-only `docs/project-log.md` for experiment provenance.

## Layout
- `simulator/`: pinned upstream checkout instructions and tracked extension patches; installed checkout `simulator/mpact-riscv/` is ignored.
- `preprocessing/`: Python benchmark-preparation and sweep scripts (not executable rewriting).
- `benchmarks/`: four standalone RV32 C workloads and startup code.
- `results/`: immutable raw simulator counters and generated figures.
- `report/`: IEEEtran source, bibliography and final PDF.
- `docs/`: project log, methodology, rubric checklist.

## Setup (Ubuntu Linux / Windows WSL Ubuntu)

1. Clone this project: `git clone <PUBLIC_REPO_URL> && cd elec554-software-icache`. Install Ubuntu/WSL packages: `git`, `curl`, `build-essential`, `openjdk-21-jre`, `python3`, `python3-venv`, a RISC-V bare-metal cross-compiler (`gcc-riscv64-unknown-elf` and `binutils-riscv64-unknown-elf`), and optionally `texlive-latex-extra` for the report. Install Bazelisk following https://github.com/bazelbuild/bazelisk and ensure `bazel` is on PATH. The tested package versions and exact commands will be recorded in `docs/project-log.md` after bootstrap.
2. Create a local Python virtual environment: `python3 -m venv .venv` then `source .venv/bin/activate`. Install `python3-venv` if `ensurepip` is missing. (On this host, the venv was created with `--without-pip` and pip was installed into its site-packages; no system packages were changed.) Use `python -m pip install -r preprocessing/requirements.txt` (resolved versions recorded in `preprocessing/requirements-lock.txt`).
3. Follow `simulator/README.md` to fetch the pinned upstream simulator and apply tracked patches. Then run the four benchmark and experiment commands documented below when implemented. All build commands should be invoked inside WSL/Linux, not Windows PowerShell.

## Commands and expected outcomes (to be filled/verified during implementation)
- Simulator bootstrap/build/test: see `simulator/README.md`.
- Benchmark build and single-run checks: `bash benchmarks/build.sh`; see `benchmarks/README.md`.
- Experiment grid and figures: `python preprocessing/run_sweep.py --out results/raw/sweep-<NEW-ID>` then `python preprocessing/plot_results.py results/raw/sweep-<NEW-ID>/summary.csv`; see `preprocessing/README.md`.
- Report build: see `report/README.md` when available.
- Published GitHub URL: `<PUBLIC_REPO_URL>` (fill and verify before submission).
