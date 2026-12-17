/* Compile once per answer against the unchanged interface. */
#include "api.h"
#include <assert.h>
#include <stdint.h>
#include <string.h>

#if ROUND < 1 || ROUND > 3
#error "Choose ROUND=1, 2 or 3"
#endif

enum { N = 65537, GUARD = 32 };
static uint16_t src[N], dst[N + GUARD];
#if ROUND != 3
static uint8_t left[N], right[N];
static uint32_t raw[N], groups[N + GUARD];
static uint16_t floored[N + GUARD];
#endif

static void check(unsigned n, uint16_t scale) {
    for (unsigned i = 0; i < n + GUARD; ++i) {
        dst[i] = 0xaced;
#if ROUND != 3
        groups[i] = 0xdecafbad;
        floored[i] = 0xbeef;
#endif
    }
#if ROUND == 3
    (void)scale;
    rill_split(src, dst, n);
    for (unsigned i = 0; i < n; ++i)
        assert(dst[i] == src[i] / 19);
#else
    uint16_t bias = (uint16_t)(n * 53u + 17u);
    uint16_t cap = scale;
    uint8_t limit = (uint8_t)scale;
    uint64_t distance = 0;
    uint32_t matches = 0;
    rill_tint(src, scale, dst, bias, n);
    rill_group(groups, raw, n);
    rill_floorval(src, floored, cap, n);
    for (unsigned i = 0; i < n; ++i) {
#if ROUND == 1
        unsigned sum = left[i] + right[i];
        distance += sum * sum;
        matches += left[i] <= limit;
        assert(dst[i] == (uint16_t)((uint32_t)src[i] * scale - bias));
        assert(groups[i] == raw[i] / 7);
        assert(floored[i] == (src[i] > cap ? src[i] : cap));
#else
        distance += left[i] ^ right[i];
        matches += left[i] != limit;
        assert(dst[i] == scale);
        assert(groups[i] == raw[i] % 32);
        assert(floored[i] == (uint16_t)(src[i] + cap));
#endif
    }
    assert(rill_distance(left, right, n) == distance);
    assert(rill_matches(limit, left, n) == matches);
#endif
    for (unsigned i = n; i < n + GUARD; ++i) {
        assert(dst[i] == 0xaced);
#if ROUND != 3
        assert(groups[i] == 0xdecafbad);
        assert(floored[i] == 0xbeef);
#endif
    }
}

int main(void) {
    for (unsigned i = 0; i < N; ++i) {
        src[i] = (uint16_t)(i * 65535u);
#if ROUND != 3
        /* Every pair of byte values, with both operands varying on short runs. */
        left[i] = (uint8_t)i;
        right[i] = (uint8_t)((i >> 8) ^ (i * 37u));
        raw[i] = i == 1 ? UINT32_MAX : i < 64 ? i : i * 2654435761u;
#endif
    }
    const uint16_t values[] = {0, 1, 127, 128, 255, 32768, 65534, 65535};
    for (unsigned j = 0; j < sizeof values / sizeof *values; ++j) {
        for (unsigned n = 0; n <= 257; ++n)
            check(n, values[j]);
        check(N, values[j]);
    }
#if ROUND == 2
    /* Force the XOR sum over UINT32_MAX, as the full pair set does for squares. */
    enum { LONG = UINT32_MAX / 255u + 1 };
    static uint8_t ones[LONG], zeros[LONG];
    memset(ones, 255, LONG);
    assert(rill_distance(ones, zeros, LONG) == (uint64_t)LONG * 255);
#endif
}
