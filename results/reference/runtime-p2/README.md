# Compact P2 reference results

Tracked reference from the local `runtime-p2-20261214T195607Z` capture:
- `summary.csv`: 12 transformed FIFO runs (four workloads × capacities 1/2/8),
  four original-ELF controls, outcomes, ELF hashes and native instruction/cycle counts.
- `versions.json`: tool versions, simulator hash and per-case captured source hashes.
  The base Git HEAD alone does not identify the then-uncommitted implementation.

All 16 runs passed with exit 0. Counts include executed resident-manager overhead;
cycles equal instructions in this simulator configuration, not hardware memory
latencies. No chaining, fetch-region proof or automatic runtime-counter export is
claimed. Ten preprocessing/runtime tests also passed. Repeated identical-run
variance has not yet been explicitly tested.

## Regenerate

Build the benchmarks and patched simulator using the root setup instructions, then:

```sh
python3 -m unittest discover -s preprocessing/tests -v
python3 preprocessing/run_runtime_p2.py --out results/raw/runtime-p2-NEW-ID
```

The runner currently expects GCC under `.tools/usr/bin/` and the built simulator
under `simulator/mpact-riscv/bazel-bin/riscv/`. Use a new output directory.

Full generated ELFs, images, maps, manifests, raw protos and logs remain local and
are ignored by Git. The recorded proto filenames identify files in that local
capture; they are not links to tracked files. Superseded Phase I data and model
code were removed in a separate cleanup commit; Git history retains prior versions. Same binaries/configuration/inputs should yield
the same simulator counters; wall time, timestamps, paths and rebuilt ELF hashes
can differ across environments or compiler versions.

After removing the obsolete observer, a rebuilt simulator reran all 16 cases in
local `results/raw/runtime-p2-phase1-removal-20261214/`: all PASS, with every native
instruction/cycle count matching this reference. Original reference version/hash
metadata are retained as capture-time provenance, not relabeled as the new build.
This regression comparison used different simulator builds, not an identical-build
variance experiment.

The earlier local `runtime-p2-20261214T195528Z` capture had a classification bug:
PASS was checked only on stdout, but the simulator prints it on stderr. It is not
used as the reference. Both local captures are retained without overwriting them.
