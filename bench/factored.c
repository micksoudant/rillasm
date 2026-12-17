#include <stdint.h>

// Same arithmetic as the direct emitter, with the invariant outside the sum.
uint32_t checksum(const uint32_t *restrict a, uint64_t n) {
    uint32_t s = 0;
    for (uint64_t i = 0; i < n; ++i) s += a[i] ^ 2654435769u;
    return s * 16777619u;
}
