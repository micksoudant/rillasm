#include <stdint.h>

uint32_t dot(const uint32_t *restrict a, const uint32_t *restrict b, uint64_t n) {
    uint32_t s = 0;
    for (uint64_t i = 0; i < n; ++i) s += a[i] * b[i];
    return s;
}

void mix(uint32_t *restrict out, const uint32_t *restrict a, const uint32_t *restrict b, uint32_t gain, uint64_t n) {
    for (uint64_t i = 0; i < n; ++i) out[i] = a[i] * gain + b[i];
}

uint32_t distance(const uint32_t *restrict a, const uint32_t *restrict b, uint64_t n) {
    uint32_t s = 0;
    for (uint64_t i = 0; i < n; ++i) {
        uint32_t d = a[i] - b[i];
        s += d * d;
    }
    return s;
}

uint32_t checksum(const uint32_t *restrict a, uint64_t n) {
    uint32_t s = 0;
    for (uint64_t i = 0; i < n; ++i) s += (a[i] ^ 2654435769u) * 16777619u;
    return s;
}
