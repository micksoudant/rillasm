#include "lowered.c"

uint64_t scan(const uint64_t *a, uint64_t n) {
    return rill_scan(a, n, n / 64 + (n % 64 != 0));
}
