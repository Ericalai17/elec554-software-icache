# Python experiment and plots (no binary rewriting)

Prepare on Linux/WSL: `python3 -m venv .venv && source .venv/bin/activate && python -m pip install -r preprocessing/requirements.txt`. `preprocessing/requirements-lock.txt` records the resolved Python 3.13 versions used here. On a machine without `python3-venv`, install that OS package first; the development host used a pip-only workaround documented in the project log.

From repository root, after `bash benchmarks/build.sh` and MPACT-RiscV build:
```sh
python preprocessing/run_sweep.py --out results/raw/sweep-2026-12-14-1 \
  --capacities 2 8 32 --dram-costs 15 20 --lookup-cost 40 \
  --install-cost 2 --invalidate-cost 24
python preprocessing/plot_results.py results/raw/sweep-2026-12-14-1/summary.csv \
  --figures results/figures --dram-cost 20
```

Choose a **new** `--out` on each run: the runner refuses to overwrite a raw data directory. It runs 96 matched combinations (4 benchmarks × 3 capacities × 2 DRAM costs × FIFO/flush × off/on chaining); `results/raw/baseline/` holds the four uncached controls. Every case has original simulator `.proto`, model `.swcache.json` and an `invocation.json` with exact flags, checksum and exit status. `run-manifest.json` records tool versions/commit/options and `summary.csv` consolidates results. The runner checks four benchmark PASS outcomes, pinned load-image SHA256s (see `benchmarks/README.md`), unchanged instruction/native cycle counters, and model invariants. `elf_sha256` in new rows is the actual whole-file checksum, which can differ from the published baseline manifest because of a random non-loadable symbol; `load_image_sha256` is the pinned comparable checksum. The original raw manifest and sweep remain immutable. Plots are **derived** PDF/PNG artifacts; regenerate them from the committed summary. All cost savings are modeled, not actual hardware timing.
