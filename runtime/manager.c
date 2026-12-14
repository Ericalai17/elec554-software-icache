/* Resident RV32 machine-mode manager. Application registers live in the trap
 * frame, not in C locals: compiled manager code may freely use the normal ABI.
 * P2 deliberately traps on every exit; direct chaining is a later checkpoint. */
#include <stdint.h>
#include "image.h"

extern uint32_t cache_slots[];
extern volatile uint32_t tohost;
#define EMPTY UINT32_MAX
static uint32_t resident[CACHE_CAPACITY];
static uint32_t fifo_next;
/* These are real executed-manager counters, not the Phase I timing model. */
volatile uint32_t runtime_dispatches, runtime_hits, runtime_loads, runtime_evictions;
volatile uint32_t runtime_failure;

static void fail(uint32_t code) {
  runtime_failure = code;
  tohost = (code << 1) | 1;
  for (;;) __asm__ volatile("j .");
}

static uint32_t install(uint32_t id) {
  if (id >= BLOCK_COUNT) fail(10);
  for (uint32_t s = 0; s < CACHE_CAPACITY; ++s) {
    if (resident[s] == id) {
      ++runtime_hits;
      return (uint32_t)&cache_slots[8 * s];
    }
  }
  uint32_t slot = fifo_next;
  fifo_next = (fifo_next + 1) % CACHE_CAPACITY;
  if (resident[slot] != EMPTY) ++runtime_evictions;
  /* Trap code, its stack, source images and tables are resident elsewhere.
   * Therefore even the block that trapped can safely be overwritten here. No
   * old physical return address survives: links contain original virtual PCs. */
  for (uint32_t w = 0; w < 8; ++w)
    ((volatile uint32_t *)cache_slots)[slot * 8 + w] = block_images[id][w];
  resident[slot] = id;
  ++runtime_loads;
  /* Publish all copied words before execution; MPACT also drops cached decodes
   * at retirement of this fence. A compiler barrier prevents reordering. */
  __asm__ volatile("fence.i" ::: "memory");
  return (uint32_t)&cache_slots[slot * 8];
}

uint32_t runtime_init(void) {
  for (uint32_t s = 0; s < CACHE_CAPACITY; ++s) resident[s] = EMPTY;
  return install(ENTRY_BLOCK);
}

uint32_t runtime_dispatch(uint32_t *gpr, uint32_t pc, uint32_t cause) {
  ++runtime_dispatches;
  uint32_t base = (uint32_t)cache_slots;
  if (cause != 3 || pc < base || pc >= base + 32 * CACHE_CAPACITY || (pc & 3))
    fail(11);
  uint32_t slot = (pc - base) / 32, word = ((pc - base) % 32) / 4;
  uint32_t id = resident[slot];
  if (id == EMPTY) fail(12);
  const struct Exit *exit = &exits[id][word];
  if (!exit->valid) fail(13);
  uint32_t target = exit->target;
  if (exit->indirect) {
    /* uint32_t addition implements RV32 wrapping; JALR clears only bit zero.
     * x0 is explicitly stored as zero in the trap frame by entry.S. */
    uint32_t virtual_pc = (gpr[exit->rs1] + exit->imm) & ~1u;
    target = EMPTY;
    for (uint32_t b = 0; b < BLOCK_COUNT; ++b)
      if (virtual_entries[b] == virtual_pc) { target = b; break; }
    if (target == EMPTY) fail(14);  /* Never enter the middle of a block. */
  }
  return install(target);
}
