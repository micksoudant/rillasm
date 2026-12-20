#include <stdint.h>
#include <stdio.h>
#include "api.h"

int main(void) {
    uint8_t bytes[257];
#if CASE == 0
    uint16_t data[257];
#endif
    for (unsigned i = 0; i < 257; i++) {
        bytes[i] = (uint8_t)(i * 73);
#if CASE == 0
        data[i] = i % 2 ? UINT16_MAX : (uint16_t)(i * 309);
#endif
    }
    for (unsigned n = 0; n <= 257; n++) {
#if CASE == 0
        uint64_t expected = 0;
        unsigned odd = 0;
        for (unsigned i = 0; i < n; i++) {
            expected += (uint64_t)data[i] * data[i];
            odd += bytes[i] % 2;
        }
        if (rill_moments(data,n) != expected || rill_parity(bytes,n) != (uint8_t)odd)
            return 1;
#else
        uint8_t dst[258] = {0};
        unsigned count = 0;
        for (unsigned i = 0; i < n; i++)
            count += bytes[i] != 0;
        if (rill_pulse(bytes,n) != count) return 1;
        for (unsigned bias = 0; bias <= 255; bias += 17) {
            dst[n] = 77;
            rill_pack(bytes,bias,dst,n);
            if (dst[n] != 77) return 1;
            for (unsigned i = 0; i < n; i++) {
                unsigned sum = (bytes[i] + bias) % 256;
                if (dst[i] != (sum > 223 ? 223 : sum)) return 1;
            }
        }
#endif
    }
    puts("ok");
    return 0;
}
