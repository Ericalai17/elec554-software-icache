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
2. Run `python3 -m unittest discover -s preprocessing/tests -v` (13 tests when
   required compiler/simulator tools are installed).
3. Run `python3 preprocessing/run_runtime.py --out results/raw/runtime-NEW-ID`.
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
Tracked `results/reference/runtime/` contains compact outcomes, ELF hashes,
native counter values and capture-time tool/source versions. Full generated ELFs,
images, maps, invocations, protos and logs are local ignored captures. The initial
capture classified PASS-on-stderr incorrectly; the corrected reference is from
`runtime-p2-20261214T195607Z`.

PASS plus static inspection alone is not proof of exclusive SRAM instruction fetch.
The optional timing study now counts dynamic fetches within exact manager-text
and slot intervals and fails on violations; detailed entry/exit tracing and
manager hit/eviction-counter export remain open. Fixed memory map,
RWX segments, disabled interrupts, unsupported nested traps/CSRs and hidden
relative code pointers are documented in `runtime/README.md` and
`preprocessing/README.md`. Do not present these limitations as already solved.
Append commands, observed failures/successes and AI contributions to the project
log; generate new references from new captures rather than editing raw evidence.

## Conditional fetch-latency study
`preprocessing/run_fetch_study.py` captures 40 actual executions and reprices their
fixed access counts into 640 analytical scenarios. `simulator/TIMING.md` defines
total versus additional cycles, cold LRU line fills, the sequential external-word
buffer assumption and unmodeled effects. Estimates never replace native counters
or change cycle CSRs; these are not measured hardware slowdowns.

The software images now reside in separate external backing storage and use
volatile word reads. Native counts consequently differ from the older executable
checkpoint above. Current compact event counts, assumptions and sensitivity
results are under `results/reference/fetch-timing/`. The full verified capture is
local/ignored `results/raw/runtime-fetch-reference-20261214/`.

Comparisons include uncached originals, equal-slot hardware data capacity, and a
power-of-two hardware data capacity fitting within software resident-plus-slot
bytes. Resident code/tables/state/two stacks are explicitly reported; hardware
tag storage/control area, overlap, precise trap/fence costs and energy are not.
Do not call byte-budget comparisons equal-area hardware comparisons.
