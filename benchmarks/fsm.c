#include <stdint.h>
volatile uint32_t benchmark_result;
__attribute__((noinline)) static uint32_t dispatch(uint32_t state, uint32_t input) {
  switch (state) {
    case 0: return (input + 1u) & 7u;
    case 1: return (input ^ 3u) & 7u;
    case 2: return (input * 5u) & 7u;
    case 3: return (input + 4u) & 7u;
    case 4: return (input ^ 6u) & 7u;
    case 5: return (input * 3u + 1u) & 7u;
    case 6: return (input + 7u) & 7u;
    case 7: return (input ^ 5u) & 7u;
    default: return 0;
  }
}
int main(void) {
  uint32_t state = 0, sum = 0;
  for (uint32_t i = 0; i < 120; ++i) {
    state = dispatch(state, i);
    sum = (sum * 33u) ^ state;
  }
  benchmark_result = sum;
  return benchmark_result != 2682535683u;
}
