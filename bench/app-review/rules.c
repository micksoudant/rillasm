// Fixed, trusted microbenchmark for the public array entry points in rules.rk.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "rules.h"

enum { capacity = 262144 };
static uint32_t a[capacity], b[capacity], c[capacity];
static volatile uint32_t sink;

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(2);
    return UINT64_C(1000000000) * t.tv_sec + t.tv_nsec;
}

static uint32_t run(int rule, size_t count) {
    switch (rule) {
    case 0: return rill_fare(a, b, c, count);
    case 1: return rill_strike(a, b, c, count);
    default: return rill_mend(a, b, 40, count);
    }
}

static void verify(size_t count) {
    uint32_t total[3] = {0};
    for (size_t i = 0; i < count; ++i) {
        total[0] += a[i] - ((b[i] & c[i]) != 0);
        int damage = (int)b[i] - (int)c[i];
        if (damage < 0) damage = 0;
        int remaining = (int)a[i] - damage;
        total[1] += remaining > 0 ? remaining : 0;
        uint32_t healed = a[i] + b[i];
        total[2] += healed > 40 ? 40 : healed;
    }
    for (int rule = 0; rule < 3; ++rule) {
        if (run(rule, count) != total[rule]) {
            fprintf(stderr, "Mismatch for rule %d at length %zu\n", rule, count);
            exit(1);
        }
    }
}

int main(void) {
    for (size_t i = 0; i < capacity; ++i) {
        a[i] = 1 + i % 40;
        b[i] = i % 31;
        c[i] = i % 17;
    }
    for (size_t n = 0; n <= 65; ++n) verify(n);
    const size_t sizes[] = {31, 4096, capacity};
    for (int s = 0; s < 3; ++s) verify(sizes[s]);
    for (int s = 0; s < 3; ++s) {
        size_t n = sizes[s], repeats = 4194304 / n;
        for (int round = 0; round < 10; ++round) {
            for (int k = 0; k < 3; ++k) {
                int rule = (round + k) % 3;
                uint64_t start = now();
                for (size_t i = 0; i < repeats; ++i) sink = run(rule, n);
                uint64_t elapsed = now() - start;
                if (round) printf("%d %zu %zu %" PRIu64 "\n", rule, n, repeats, elapsed);
            }
        }
    }
}
