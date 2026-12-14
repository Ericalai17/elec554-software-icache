#include <stdint.h>
volatile uint32_t benchmark_result;
static int32_t data[24] = {9, 2, 18, 1, 12, 5, 7, 23, 4, 20, 11, 3,
                           17, 8, 14, 6, 22, 0, 15, 10, 21, 13, 19, 16};
__attribute__((noinline)) static void sort(int lo, int hi) {
  int i = lo, j = hi;
  int32_t pivot = data[(lo + hi) / 2];
  while (i <= j) {
    while (data[i] < pivot) ++i;
    while (data[j] > pivot) --j;
    if (i <= j) { int32_t t = data[i]; data[i++] = data[j]; data[j--] = t; }
  }
  if (lo < j) sort(lo, j);
  if (i < hi) sort(i, hi);
}
int main(void) {
  sort(0, 23);
  uint32_t sum = 0;
  for (int i = 0; i < 24; ++i) sum = sum * 31u + (uint32_t)data[i];
  benchmark_result = sum;
  return benchmark_result != 1352992780u;
}
