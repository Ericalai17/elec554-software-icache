# Preprocessing

## P1 post-link RV32IM binary transformer — interface v1

Run from repository root:

```sh
python3 preprocessing/rewrite_rv32.py benchmarks/fib.elf --out /tmp/rv32-fib
python3 -m unittest discover -s preprocessing/tests -v
```

`blocks.bin` contains **real transformed machine-code bytes**, contiguous 32-byte blocks (eight little-endian 32-bit RV32IM words each); it is **not** an ELF and cannot run without a separate resident manager and a loader. `data.bin` concatenates initialized allocated sections without modifying their bytes; `initialized_data_sections` records each original VMA, byte offset and size (e.g. qsort's integer `.data`, FSM's absolute-pointer `.rodata` jump table). The loader must restore these bytes at those VMAs, initialize original NOBITS/BSS and stack from the source ELF, and never fetch from original `.text`. `manifest.json` is `rv32im-trap-blocks-v1`: `blocks[id].virtual_entry`, `source_pcs`, `words`, `exits`, `source_to_block` (original byte PC as decimal string -> block ID), `entry_block_id`, SHA256 hashes, and padding/split counts. `destinations.json` is a standalone copy of the manifest's `destinations` table; each record has `block_id`, `word_index` (0–7), `kind` (`direct`, `taken`, `not_taken`, `fallthrough`, `indirect`), `virtual_target` (null for indirect), and a resolved `target_block_id` for direct exits. An indirect exit instead carries `rs1` and signed `imm`. Every original instruction belongs to exactly one block. All block images, including NOP padding, are full 32 bytes; slots must be aligned to 32 bytes.

**Runtime ABI needed (not provided in P1):** install block `id` by copying exactly 32 bytes from `blocks.bin + 32*id` to executable physical SRAM slot `slot_base + 32*slot`; execute `fence.i` before fetching those bytes. Map original **virtual byte addresses** to IDs via `source_to_block`, but only transfer to a block's `virtual_entry`; an address inside a block must not be entered mid-block. Enter at the beginning of the installed slot. At an exit, the RV32 `ebreak` (word `0x00100073`) must trap in machine mode to a resident dispatcher. Resolve the trapped physical `mepc` to `(slot, word_index)` using `slot_base`, then find its exit record for that slot's **currently installed block ID**; do not resume the trap. For `indirect`, evaluate `(saved_gpr[rs1] + imm) & ~1` modulo 2^32 from the trap-frame registers. A direct exit uses its recorded virtual target; taken and not-taken **have distinct trap PCs** (not a flag in a register). Use the virtual target to locate/load a block, then set `mepc` to its current physical slot entry and `mret` with the original GPR state restored. A stale/unmapped indirect virtual target must fail, not jump to arbitrary data. Preserve all architectural state, including `ra`; direct `jal` and indirect `jalr` with `rd != 0` are rewritten as `lui rd, upper(virtual_pc+4); addi rd,rd,lower(virtual_pc+4); ebreak`. Conditional branches retain their condition registers and branch **locally +8 bytes** across the not-taken trap to the taken trap. Synthetic split/fallthrough exits also trap. The dispatcher and trap stack must remain resident outside overwritten slots; establish original data/stack/tohost mappings and keep original virtual PC values meaningful. Original `.text` is *storage only* and must not be fetched as executable code after startup. Cache eviction must update the slot->ID map before new traps can be serviced. P1 does not implement loader, trap handler, memory layout, physical relocation/dispatch, simulator decode invalidation, or a runnable transformed ELF; in particular there is no direct-chaining/patching yet.

**Restriction/failure policy:** linked little-endian ELF32 `ET_EXEC`, uncompressed RV32IM, exactly one aligned executable `.text`, symbols/branch targets aligned within `.text`, initialized allocated data preserved at original VMAs (aligned absolute words pointing into `.text` become CFG leaders), no remaining ELF relocation sections, no unsupported system/CSR/AMO/compressed instructions or out-of-text transfers. AUIPC is accepted only as adjacent `auipc rd,imm; addi rd,rd,imm` with no entry into the ADDI; both words are rebased into an absolute LUI+ADDI materialization, preserving the 32-bit result in any physical slot. Standalone AUIPC, unsupported PC-relative instruction forms and out-of-range or unaligned code pointers are rejected. Data containing **relative** code pointers cannot always be recognized in stripped post-link ELF; callers must not feed relative jump tables or hidden code pointers without relocation metadata or explicit auditing. The current FSM table contains absolute `.text` addresses, so all eight become CFG entries. `jalr rd,imm(rs1)` with `rd==rs1!=0` is rejected because preloading the virtual link would destroy its target. The four current benchmark ELFs can be transformed; this is not a claim they run under a manager. The manager must reject indirect targets that are not block entries. Dynamic code generation, exceptions/interrupts within cache blocks, arbitrary hidden code pointers, and address-dependent instruction/data semantics are not implemented. The strictness is intentional: **do not** claim an executable transformed ELF on these artifacts.

## P2 executable resident FIFO manager

`python3 preprocessing/build_runtime.py benchmarks/fib.elf --out /tmp/fib-runtime --capacity 2`
packages these images with a real resident RV32 manager. Run the resulting
`runtime.elf` using MPACT-RiscV `--exit_on_tohost --output_dir=/tmp/fib-runtime`.
See [`runtime/README.md`](../runtime/README.md) for the memory layout, trap/register
invariants, dependencies and limits. P1 output alone remains non-executable;
P2 is executable but does **not** implement direct chaining yet.

`python3 preprocessing/run_runtime_p2.py` captures a new immutable directory with
four workloads × capacities 1, 2, 8, plus four original-ELF baseline controls.
The runner requires the local `.tools` GCC setup and a built patched simulator.
Actual execution evidence is separate from the historical model sweep below.

## Historical metadata-only model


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
