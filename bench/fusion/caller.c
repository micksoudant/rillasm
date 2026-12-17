#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef void kernel(const uint8_t *, uint8_t *, uint64_t);
extern kernel first, second, third, fused;
enum { large = (16 << 20) + 37 };
static uint8_t input[large + 64], output[large + 64], scratch[large + 64];
static uint8_t expected[256];

#if STAGES == 3
static uint8_t other[large + 64];
#endif

static void separate(const uint8_t *src, uint8_t *dst, uint64_t n) {
    first(src, scratch, n);
#if STAGES == 3
    second(scratch, other, n);
    third(other, dst, n);
#else
    second(scratch, dst, n);
#endif
}

static kernel *const variants[] = {separate, fused};

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

static uint64_t batch(kernel *func, unsigned n, unsigned reps) {
    uint64_t start = now();
    for (unsigned i=0; i<reps; ++i) func(input+1, output+17, n);
    return now()-start;
}

static void verify(unsigned n) {
    for (unsigned i=0; i<n; ++i)
        if (output[i+17] != expected[input[i+1]]) {
            fprintf(stderr, "mismatch n=%u i=%u\n", n, i);
            exit(1);
        }
    for (unsigned i=0; i<17; ++i)
        if (output[i] != 123 || output[n+17+i] != 123) abort();
}

static void check(unsigned n) {
    for (int j=0; j<2; ++j) {
        memset(output, 123, n+34);
        for (unsigned i=0; i<n; ++i)
            output[i+17] = ~expected[input[i+1]];
        variants[j](input+1, output+17, n);
        verify(n);
    }
}

int main(void) {
    if (fread(expected, 1, 256, stdin)!=256) return 1;
    for (unsigned i=0; i<large; ++i) input[i+1] = i*197+19;
    for (unsigned n=0; n<=33; ++n) check(n);
    for (unsigned n=255; n<=272; ++n) check(n);
    const unsigned sizes[] = {7, 32, 257, 4096, 65536, large};
    for (unsigned s=0; s<sizeof sizes/sizeof *sizes; ++s) {
        unsigned n = sizes[s], reps = 1;
        check(n);
        while (reps < (1u<<24)) {
            uint64_t a = batch(separate, n, reps);
            uint64_t b = batch(fused, n, reps);
            if (a>=2000000 && b>=2000000) break;
            reps *= 2;
        }
        for (int sample=0; sample<12; ++sample)
            for (int k=0; k<2; ++k) {
                int j = (sample+k)%2;
                uint64_t ns = batch(variants[j], n, reps);
                printf("%u %d %u %llu\n", n, j, reps, (unsigned long long)ns);
            }
        verify(n);
    }
}
