/* Independent Linux caller. Inputs can coincide. Output always has separate storage. */
#define _GNU_SOURCE
#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

/* Reject a header change even when C would allow an implicit conversion. */
typedef const uint32_t *input;
typedef uint32_t *output;
typedef uint32_t (*dot_fn)(input, input, uint64_t);
typedef void (*mix_fn)(uint32_t, input, output, input, uint32_t, uint64_t);
typedef uint32_t (*square_fn)(input, uint64_t);
typedef void (*spread_fn)(input, uint32_t, output, uint32_t, uint64_t);
#define CHECK_ABI(name) _Static_assert(_Generic(&rill_##name, name##_fn: 1, default: 0), #name)
CHECK_ABI(dot);
CHECK_ABI(mix);
CHECK_ABI(square);
CHECK_ABI(spread);

static uint32_t *page(size_t bytes) {
    char *p = mmap(NULL, 3 * bytes, PROT_NONE, MAP_ANONYMOUS | MAP_PRIVATE, -1, 0);
    if (p == MAP_FAILED || mprotect(p + bytes, bytes, PROT_READ | PROT_WRITE)) {
        perror("guarded page");
        exit(1);
    }
    return (uint32_t *)(p + bytes);
}

static uint32_t sample(unsigned i) {
    static const uint32_t edge[] = {0, 1, UINT32_MAX, 0x80000000u, 0x7fffffffu};
    return i % 11 < 5 ? edge[i % 11] : i * 2654435761u;
}

int main(void) {
    long bytes = sysconf(_SC_PAGESIZE);
    if (bytes < 4096) return 1;
    size_t words = (size_t)bytes / sizeof(uint32_t);
    uint32_t *src = page(bytes), *dst = page(bytes);
    for (size_t i = 0; i < words; i++) src[words - 1 - i] = sample(i);
    if (mprotect(src, bytes, PROT_READ)) return 2;
    unsigned calls = 0;
    for (unsigned n = 0; n <= 257; n++) {
        /* At n=0 the end pointers point directly into guard pages. */
        const uint32_t *end = src + words - n;
        uint32_t *out = dst + words - n;
        const int offsets[] = {0, 1, -1, 7, -7, 300};
        for (unsigned j = 0; j < sizeof offsets / sizeof offsets[0]; j++) {
            int delta = offsets[j];
            input a = delta < 0 ? end + delta : end;
            input b = delta > 0 ? end - delta : end;
            uint32_t k = sample(n + j), c = sample(n + 5 + j);
            uint32_t expected[258], dot = 0;
            for (unsigned i = 0; i < n; i++) {
                dot = (uint32_t)(dot + (uint64_t)a[i] * b[i]);
                expected[i] = (uint32_t)((uint64_t)a[i] * k + b[i]) ^ c;
            }
            /* Repeat identical input pointers via ordinary RillASM callers too. */
            for (unsigned via = 0; via <= (delta == 0); via++) {
                uint32_t result = via ? rill_square(a, n) : rill_dot(a, b, n);
                if (result != dot) {
                    fprintf(stderr, "dot length=%u offset=%d wrapper=%u\n", n, delta, via);
                    return 3;
                }
                out[-1] = 0xcafefeedu;
                for (unsigned i = 0; i < n; i++) out[i] = ~expected[i];
                if (via) rill_spread(a, k, out, c, n);
                else rill_mix(k, a, out, b, c, n);
                if (out[-1] != 0xcafefeedu) return 4;
                for (unsigned i = 0; i < n; i++) {
                    if (out[i] != expected[i]) {
                        fprintf(stderr, "mix length=%u offset=%d wrapper=%u index=%u\n", n, delta, via, i);
                        return 5;
                    }
                }
                calls += 2;
            }
        }
    }
    printf("%u\n", calls);
    return 0;
}
