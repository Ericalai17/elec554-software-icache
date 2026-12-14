# Executable-runtime methodology

## Scope
Post-link RV32IM ELF rewriting, not a pre-link relocatable-object rewriter.
The transformer emits eight-word blocks with distinct trap exits, virtual return
links and destination maps. The resident RV32 manager actually copies those words
to FIFO SRAM slots, executes `fence.i`, dispatches machine-mode `ebreak` traps and
restores application registers. Direct chaining is not yet implemented.

The superseded metadata-only model, its sweep and report have been removed.
Historical log entries describe that old work, not the current mechanism.

## Reproduction and interpretation
1. Follow root setup instructions; build benchmarks and the patched simulator.
2. Run `python3 -m unittest discover -s preprocessing/tests -v` (10 tests when
   required compiler/simulator tools are installed).
3. Run `python3 preprocessing/run_runtime_p2.py --out results/raw/runtime-p2-NEW-ID`.
   Never overwrite an earlier local capture. The runner currently requires the
   local `.tools` GCC installation.
4. Require PASS on stdout or stderr, exit 0 and a native `.proto` for each case.
   Compare original workload checksums with transformed execution; unknown
   indirect destinations and unsupported transforms must fail explicitly.

The twelve transformed cases are four workloads × capacities 1/2/8; four controls
execute the original ELFs. Native `num_instructions` and `num_cycles` include all
executed manager/trap overhead. Here cycles equal instructions: there is no
hardware SRAM/DRAM latency measurement. Keep upstream `--icache` unset.

Same binaries/configuration/inputs should give deterministic simulator counters;
wall time, timestamps, paths and toolchain-dependent ELF hashes can vary. No
repeated-identical-run variance study has yet been performed. Whole-file hashes
include metadata; `preprocessing/elf_fingerprint.py` remains a shared utility for
comparing entry point and ordered loadable segments independently of symbols.

## Evidence and limits
Tracked `results/reference/runtime-p2/` contains compact outcomes, ELF hashes,
native counter values and capture-time tool/source versions. Full generated ELFs,
images, maps, invocations, protos and logs are local ignored captures. The initial
capture classified PASS-on-stderr incorrectly; the corrected reference is from
`runtime-p2-20261214T195607Z`.

PASS plus static inspection is not proof of exclusive SRAM instruction fetch.
Fetch-region tracing and resident-counter export remain open. Fixed memory map,
RWX segments, disabled interrupts, unsupported nested traps/CSRs and hidden
relative code pointers are documented in `runtime/README.md` and
`preprocessing/README.md`. Do not present these limitations as already solved.
Append commands, observed failures/successes and AI contributions to the project
log; generate new references from new captures rather than editing raw evidence.
