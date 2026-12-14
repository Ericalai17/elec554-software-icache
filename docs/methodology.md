# Methodology and artifact index

## Scope and reproducibility
Model a software-managed instruction-block cache in MPACT-RiscV RV32, not native code rewriting or actual hardware-cache energy. Fix program binaries, inputs, native simulator options and decoder behavior across comparisons. Distinguish architectural instruction/cycle counts from extra **modeled** lookup, transfer, installation and invalidation cycles. Use a default eight 32-bit instruction/32-byte aligned block and sweep resident block count; note any limitations due to code layout or compressed instructions.

## Data dictionary (to fill from actual code)
- Baseline: simulator execution without software-cache accounting; native icache disabled.
- No-chain/chain: same cache and replacement policy; only eligible direct taken branch/jump/call lookups bypassed on a valid linked target.
- FIFO/flush: evict oldest block vs clear all resident blocks when full. Invalidate links when source/destination leaves residency.
- Counters: executed instructions and simulator cycles, modeled lookup hits/misses, block transfers, link hits, installs, invalidations, capacity evictions and each modeled cycle component.
- Result integrity: exact ELF/input checksum, configuration ID, tool and upstream revision, exit code, expected benchmark checksum.

## Artifact/figure index
| Report item | Source data | Reproduction command | Status |
| --- | --- | --- | --- |
| Baseline table | `results/raw/` | To be recorded | Pending |
| Cycles/lookup/miss figures | `results/raw/` and `results/figures/` | To be recorded | Pending |
| Sensitivity/cost table | `results/raw/` | To be recorded | Pending |

After each run append a corresponding `docs/project-log.md` entry; preserve failures and regenerate aggregate outputs rather than editing raw files.
