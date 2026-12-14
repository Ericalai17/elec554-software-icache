#include <cassert>
#include "riscv/software_icache.h"
using elec554::SoftwareICache;

int main() {
  assert(SoftwareICache::Block(0x8000001c) == 0x80000000);
  SoftwareICache m(1, 40, 20);
  m.Observe(0x1000, 0x1004, false, false); // first block
  m.Observe(0x101c, 0x1020, false, false); // sequential boundary
  m.Observe(0x1020, 0x1000, true, true);  // taken direct jump
  const auto& s = m.stats();
  assert(s.entries == 3 && s.transfers == 2);
  assert(s.lookups == 3 && s.misses == 3 && s.hits == 0);
  assert(s.evictions == 2 && s.modeled_lookup_cycles == 120);
  assert(s.modeled_dram_cycles == 60);
  assert(s.direct_exits == 1 && s.indirect_exits == 0 && s.sequential_entries == 1);
  SoftwareICache zero(0, 0, 0);
  zero.Observe(0x1000, 0x1020, true, true);
  zero.Observe(0x1020, 0x1000, true, true);
  assert(zero.stats().entries == 3 && zero.stats().misses == 3);
  assert(zero.stats().evictions == 0);

  // Reuse a direct branch once its source and target are resident.
  SoftwareICache chained(3, 40, 20, true);
  chained.Observe(0x1000, 0x1020, true, true); // link A -> B installed
  chained.Observe(0x1020, 0x1000, true, true); // B -> A installed
  chained.Observe(0x1000, 0x1020, true, true); // chained hit
  assert(chained.stats().link_hits == 1 && chained.stats().links_installed == 2);
  assert(chained.stats().entries == chained.stats().lookups + chained.stats().link_hits);
  // FIFO eviction of a third block invalidates incoming and outgoing links.
  chained.Observe(0x1020, 0x1040, false, false);
  chained.Observe(0x1040, 0x1060, false, false); // evicts A
  assert(chained.stats().evictions == 1 && chained.stats().invalidations == 2);
  assert(chained.stats().modeled_invalidation_cycles == 48);
  chained.Observe(0x1060, 0x1000, true, true); // cannot use stale link
  assert(chained.stats().link_hits == 1);
  // Evict an unrelated old block: the A->B link must still work.
  SoftwareICache survivor(4, 40, 20, true);
  survivor.Observe(0x1080, 0x1000, false, false); // oldest block C
  survivor.Observe(0x1000, 0x1020, true, true);  // A -> B
  survivor.Observe(0x1020, 0x1040, false, false); // fill fourth slot D
  survivor.Observe(0x1040, 0x1060, false, false); // evict C, not A/B
  assert(survivor.stats().invalidations == 0);
  survivor.Observe(0x1060, 0x1000, true, false); // return/indirect, still resident
  survivor.Observe(0x1000, 0x1020, true, true); // A->B remains chained
  assert(survivor.stats().link_hits == 1);
  // Source evicted on fill at one-block capacity: no link can be installed.
  SoftwareICache one(1, 40, 20, true);
  one.Observe(0x1000, 0x1020, true, true);
  one.Observe(0x1020, 0x1000, true, true);
  assert(one.stats().links_installed == 0 && one.stats().link_hits == 0);
  // Flush drops all links without individual unchaining cost.
  SoftwareICache flush(2, 40, 20, true, SoftwareICache::Policy::kFlush);
  flush.Observe(0x1000, 0x1020, true, true);
  flush.Observe(0x1020, 0x1000, true, true);
  flush.Observe(0x1000, 0x1040, false, false); // full flush
  assert(flush.stats().flushes == 1 && flush.stats().flushed_blocks == 2);
  assert(flush.stats().invalidations == 2 && flush.stats().modeled_invalidation_cycles == 0);
  // Indirect return never bypasses the lookup.
  flush.Observe(0x1040, 0x1000, true, false);
  assert(flush.stats().indirect_exits == 1);
}
