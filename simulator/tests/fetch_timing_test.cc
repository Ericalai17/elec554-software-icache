#include <cassert>
#include <sstream>
#include <stdexcept>
#include "riscv/fetch_timing.h"
using mpact::sim::riscv::FetchTiming;

int main() {
  FetchTiming::Config cfg;
  cfg.mode = "uncached";
  FetchTiming uncached(cfg);
  uncached.Fetch(0x80000000); uncached.Fetch(0x80000004);
  assert(uncached.estimated(2) == 40);  // Two total 20-cycle fetches, not 42.

  cfg.mode = "hardware"; cfg.capacity = 32;
  FetchTiming direct(cfg);
  for (auto pc : {0x80000000, 0x80000004, 0x80000020, 0x80000000}) direct.Fetch(pc);
  assert(direct.estimated(4) == 4 + 3 * 27);  // Cold line and two conflict misses.

  cfg.capacity = 64; cfg.ways = 2;
  FetchTiming associative(cfg);
  for (auto pc : {0x80000000, 0x80000020, 0x80000000, 0x80000040, 0x80000020})
    associative.Fetch(pc);
  assert(associative.estimated(5) == 5 + 4 * 27);  // LRU, not FIFO.

  cfg.mode = "software"; cfg.first = 20; cfg.beat = 2; cfg.sram = 3;
  cfg.manager_begin = 0x81000000; cfg.manager_end = 0x81000100;
  cfg.slots_begin = 0x82000000; cfg.slots_end = 0x82000020;
  cfg.backing_begin = 0x83000000; cfg.backing_end = 0x83000040;
  FetchTiming software(cfg);
  software.Fetch(cfg.manager_begin); software.Fetch(cfg.slots_begin);
  for (uint64_t w = 0; w < 8; ++w) {
    software.Memory(cfg.backing_begin + w * 4, 4, false);
    software.Memory(cfg.slots_begin + w * 4, 4, true);
  }
  assert(software.estimated(18) == 18 + 4 + 26 + 16);
  software.Memory(cfg.backing_begin, 4, false);  // Restarted line is a new burst.
  assert(software.estimated(18) == 18 + 4 + 26 + 16 + 19);
  std::ostringstream out; software.Write(out, 18, 18);
  assert(out.str().find("\"backing_bursts\":2") != std::string::npos);
  assert(software.valid());
  software.Fetch(cfg.backing_begin);  // Backing instructions must never execute.
  assert(!software.valid());
  FetchTiming vector(cfg); vector.UnsupportedMemory(); assert(!vector.valid());
  cfg.first = 0;
  bool rejected = false;
  try { FetchTiming bad(cfg); } catch (const std::invalid_argument&) { rejected = true; }
  assert(rejected);
}
