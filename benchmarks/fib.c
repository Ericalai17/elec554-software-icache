#include <stdint.h>
volatile uint32_t benchmark_result;
__attribute__((noinline)) static uint32_t fib(uint32_t n) {
  if (n < 2u) return n;
  return fib(n - 1u) + fib(n - 2u);
}
int main(void) {
  uint32_t value = 0;
  for (int i = 0; i < 6; ++i) value += fib(12);
  benchmark_result = value;
  return benchmark_result != 864u;
}
