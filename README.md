# Software-managed instruction cache (RV32 prototype)

**Phase II in progress:** the post-link RV32 preprocessor now emits real transformed instructions, and a resident FIFO runtime copies and executes them in SRAM. All four benchmarks pass at capacities 1, 2 and 8. Direct chaining and the revised report remain pending; see `plans/riscv-binary-preprocessing.md` and [`runtime/README.md`](runtime/README.md).

The retained `report/main.pdf` and historical sweep document **Phase I's metadata-only cost model**, not executable rewriting. Compact executable-runtime reference results and tool/source versions are tracked under `results/reference/runtime-p2/`; full raw captures remain local and ignored under `results/raw/runtime-p2-*/`. Neither phase is a literal MIPS replication or hardware timing measurement. See the append-only `docs/project-log.md` for provenance.

## Layout
- `simulator/`: pinned upstream checkout instructions and tracked extension patches; installed checkout `simulator/mpact-riscv/` is ignored.
- `preprocessing/`: post-link ELF rewriting, runtime packaging, tests and separate historical model sweep scripts.
- `runtime/`: resident RV32 trap dispatcher, FIFO code loader and startup/register-preservation assembly.
- `benchmarks/`: four standalone RV32 C workloads and startup code.
- `results/`: compact tracked runtime references, local ignored runtime captures, historical Phase I raw counters and generated figures.
- `report/`: IEEEtran source, bibliography and final PDF.
- `docs/`: project log, methodology, rubric checklist.

## Setup (Ubuntu Linux / Windows WSL Ubuntu)

1. Clone this project: `git clone https://github.com/JaredLai/elec554-software-icache.git && cd elec554-software-icache`. Install Ubuntu/WSL packages: `git`, `curl`, `build-essential`, `openjdk-21-jre`, `python3`, `python3-venv`, a RISC-V bare-metal cross-compiler (`gcc-riscv64-unknown-elf` and `binutils-riscv64-unknown-elf`), and optionally `texlive-latex-extra` for the report. Install Bazelisk following https://github.com/bazelbuild/bazelisk and ensure `bazel` is on PATH. The tested versions and actual commands are recorded in `docs/project-log.md`; the pinned simulator commit and module versions are in `simulator/UPSTREAM_VERSION.md`.
2. Create a local Python virtual environment: `python3 -m venv .venv` then `source .venv/bin/activate`. Install `python3-venv` if `ensurepip` is missing. (On this host, the venv was created with `--without-pip` and pip was installed into its site-packages; no system packages were changed.) Use `python -m pip install -r preprocessing/requirements.txt` (resolved versions recorded in `preprocessing/requirements-lock.txt`).
3. Fetch/build the pinned upstream and apply tracked patches: `bash simulator/bootstrap.sh` (requires `bazel` on PATH; see `simulator/README.md`). Build/check benchmarks with `bash benchmarks/build.sh`, then run `.venv/bin/python preprocessing/run_sweep.py --out results/raw/sweep-<NEW-ID>` and `.venv/bin/python preprocessing/plot_results.py results/raw/sweep-<NEW-ID>/summary.csv --figures results/figures`. A new raw directory must be chosen; the runner will not overwrite earlier data. Fresh-clone validation may reuse a host's existing `.tools/usr/bin/riscv64-unknown-elf-gcc` (set `RISCV_GCC` to its absolute path) and `.venv/bin/python` (invoke by absolute path); neither is part of the clone. The baseline manifest's historical whole-ELF hashes include a randomized non-loadable GCC object name; the sweep checks pinned load-image hashes instead (see `benchmarks/README.md`). All build commands should be invoked inside WSL/Linux, not Windows PowerShell.

## Tests and outputs
- Executable rewriting/runtime: `python3 -m unittest discover -s preprocessing/tests -v` (10 tests; actual runtime tests require built MPACT and RISC-V GCC). Build/run an executable: `python3 preprocessing/build_runtime.py benchmarks/fib.elf --out /tmp/fib-runtime --capacity 2`, then `simulator/mpact-riscv/bazel-bin/riscv/rv32g_sim --exit_on_tohost --output_dir=/tmp/fib-runtime /tmp/fib-runtime/runtime.elf`. Choose a new output directory; see `runtime/README.md`.
- Simulator: `bash simulator/bootstrap.sh`; then `(cd simulator/mpact-riscv && CC=/usr/bin/gcc bazel test --repo_env=CC=/usr/bin/gcc //riscv/test:riscv_top_test //riscv/test:riscv32_decoder_test //riscv/test:riscv_i_instructions_test)` (3 expected passes).
- Cache-model unit test: `g++ -std=c++17 -I simulator/mpact-riscv simulator/tests/software_icache_test.cc -o /tmp/software_icache_test && /tmp/software_icache_test`.
- Benchmark build: `bash benchmarks/build.sh` (the executable name may be `riscv64-unknown-elf-gcc` even for RV32; see `benchmarks/README.md`).
- Sweep: `.venv/bin/python preprocessing/run_sweep.py --out results/raw/sweep-<NEW-ID>` (96 PASS cases, `summary.csv`, per-case counter exports); see `preprocessing/README.md`.
- Plots: `.venv/bin/python preprocessing/plot_results.py results/raw/sweep-<NEW-ID>/summary.csv --figures results/figures` (four PDFs and PNGs).
- Report: `(cd report && pdflatex -interaction=nonstopmode -halt-on-error main.tex && pdflatex -interaction=nonstopmode -halt-on-error main.tex)`; `pdfinfo report/main.pdf` (at least five pages). See `report/README.md`.
- Public project/reproducibility link (verified HTTP 200): https://github.com/JaredLai/elec554-software-icache.
