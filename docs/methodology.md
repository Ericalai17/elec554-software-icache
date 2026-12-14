# Methodology and artifact index

## Scope and reproducibility
Model a software-managed instruction-block cache in MPACT-RiscV RV32, not native code rewriting or actual hardware-cache energy. Fix program binaries, inputs, native simulator options and decoder behavior across comparisons. Distinguish architectural instruction/cycle counts from extra **modeled** lookup, transfer, installation and invalidation cycles. Use a default eight 32-bit instruction/32-byte aligned block and sweep resident block count; note any limitations due to code layout or compressed instructions.

## Data dictionary (to fill from actual code)
- Baseline: simulator execution without software-cache accounting; native icache disabled.
- No-chain/chain: same cache and replacement policy; only eligible **cross-block** direct taken branch/jump/call lookups bypassed on a valid linked target. The key is `(source exit PC, exact destination PC)` with both source and target resident generation IDs. Indirect jumps/returns always fall back to lookup; non-taken branches do not enter a new block unless the sequential PC crosses a 32-byte boundary. This is metadata-only chaining, not back-patching.
- FIFO/flush: evict oldest block vs clear all resident blocks when full. Invalidate links when source/destination leaves residency; generation checks assert stale links are never reused. `invalidations` counts all dropped links; FIFO charges configurable default 24 cycles per link, whereas flush drops all links without per-link unchaining penalty. `links_installed` charges configurable default 2 cycles per link; flush cost and metadata traversal work are otherwise unmodeled. Link creation after a miss is suppressed if loading the target evicts the source.
- Counters: native executed instructions/`num_cycles` from `<benchmark>.proto`; software model JSON counts `entries`, `lookups`, `hits`, `misses`, `transfers`, `direct_exits`, `indirect_exits`, `sequential_entries`, `evictions`, `flushes`, `flushed_blocks`, `link_hits`, `links_installed`, `invalidations` and modeled `lookup_cycles`, `dram_cycles`, `install_cycles`, `invalidation_cycles`, `modeled_cycles`. Invariants: `entries = lookups + link_hits` and `lookups = hits + misses`. Accounting occurs at first instruction and every cross-block transition, including sequential boundaries. A taken transfer *within* a resident aligned block counts as an exit but has no cache lookup. A final halt does not prefetch next code. Indirect exits use normal lookup when crossing a block.
- Result integrity: exact ELF/input checksum, configuration ID, tool and upstream revision, exit code, expected benchmark checksum. Native instruction/decode cache state is left unchanged; the optional observer does not mutate the architectural state. With `--swcache_blocks=0` no observer or sidecar runs (uncached baseline); model capacity is 1..1024 blocks (maximum 32 KiB). Default lookup penalty = 40 modeled cycles per entry, transfer = 20 modeled cycles per miss; report sensitivity rather than hardware claims.

## Artifact/figure index
| Report item | Source data | Reproduction command | Status |
| --- | --- | --- | --- |
| Baseline table | `results/raw/` | To be recorded | Pending |
| Cycles/lookup/miss figures | `results/raw/` and `results/figures/` | To be recorded | Pending |
| Sensitivity/cost table | `results/raw/` | To be recorded | Pending |

After each run append a corresponding `docs/project-log.md` entry; preserve failures and regenerate aggregate outputs rather than editing raw files.
