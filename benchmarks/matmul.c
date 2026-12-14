#include <stdint.h>
volatile uint32_t benchmark_result;
__attribute__((noinline)) static uint32_t kernel(void) {
  int32_t a[4][4], b[4][4], c[4][4];
  uint32_t checksum = 0;
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j) { a[i][j] = i * 3 + j + 1; b[i][j] = (i + 1) * (j + 2); }
  for (int i = 0; i < 4; ++i)
    for (int j = 0; j < 4; ++j) {
      int32_t v = 0;
      for (int k = 0; k < 4; ++k) v += a[i][k] * b[k][j];
      c[i][j] = v;
      checksum += (uint32_t)c[i][j];
    }
  return checksum;
}
int main(void) { benchmark_result = kernel(); return benchmark_result != 4200u; }
