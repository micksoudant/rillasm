#include <stdint.h>

uint64_t scan(const uint64_t *a, uint64_t n) {
    uint64_t words = n / 64 + (n % 64 != 0);
    for (uint64_t i = 0; i < words; ++i) {
        uint64_t word = a[i];
        if (word) {
            uint64_t pos = 64 * i + __builtin_ctzll(word);
            return pos < n ? pos : n;
        }
    }
    return n;
}
