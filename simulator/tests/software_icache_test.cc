#include <cassert>
#include "riscv/software_icache.h"
int main() {
  using elec554::SoftwareICache;
  assert(SoftwareICache::Block(0x8000001c) == 0x80000000);
  SoftwareICache m(1, 40, 20);
  m.Observe(0x1000, 0x1004, false, false); // first block
  m.Observe(0x101c, 0x1020, false, false); // sequential boundary
  m.Observe(0x1020, 0x1000, true, true);  // taken direct jump
  const auto& s = m.stats();
  assert(s.entries == 3 && s.transfers == 2);
  assert(s.lookups == 3 && s.misses == 3 && s.hits == 0);
  assert(s.evictions == 2 && s.modeled_lookup_cycles == 120);
  assert(s.direct_exits == 1 && s.indirect_exits == 0 && s.sequential_entries == 1);
  assert(s.modeled_dram_cycles == 60);
  SoftwareICache zero(0, 0, 0);
  zero.Observe(0x1000, 0x1020, true, true);
  zero.Observe(0x1020, 0x1000, true, true);
  assert(zero.stats().entries == 3 && zero.stats().misses == 3);
  assert(zero.stats().evictions == 0);
}
