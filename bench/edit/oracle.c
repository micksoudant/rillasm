/* Call a submission through the original header. ROUND is the author turn. */
#include "api.h"
#include <assert.h>
#include <stdint.h>

#if ROUND < 1 || ROUND > 3
#error "Choose ROUND=1, 2 or 3"
#endif

enum { N = 131073, GUARD = 32 };
static uint16_t src[N], dst[N + GUARD];
#if ROUND != 3
static uint8_t left[N], right[N];
static uint32_t raw[N], bucket[N + GUARD];
static uint16_t clamped[N + GUARD];
#endif

static void check(unsigned n, uint16_t k) {
    for (unsigned i = 0; i < n + GUARD; ++i) {
        dst[i] = 0xaced;
#if ROUND != 3
        bucket[i] = 0xdecafbad;
        clamped[i] = 0xbeef;
#endif
    }
#if ROUND == 3
    (void)k;
    rill_quant(src, dst, n);
    for (unsigned i = 0; i < n; ++i)
        assert(dst[i] == src[i] % 17);
#else
    uint16_t bias = (uint16_t)(n * 53u + 17u);
    uint8_t limit = (uint8_t)k;
    uint64_t score = 0;
    uint32_t hits = 0;
    rill_paint(src, k, dst, bias, n);
    rill_bucket(bucket, raw, n);
    rill_clamp(src, clamped, k, n);
    for (unsigned i = 0; i < n; ++i) {
#if ROUND == 1
        /* Signed differences are bounded by 255, even for left < right. */
        int diff = (int)left[i] - (int)right[i];
        score += (uint64_t)(diff * diff);
        hits += left[i] > limit;
        assert(dst[i] == (uint16_t)((uint32_t)src[i] * k + bias));
        assert(bucket[i] == raw[i] % 13);
        assert(clamped[i] == (src[i] < k ? src[i] : k));
#else
        score += (uint64_t)left[i] * right[i];
        hits += left[i] == limit;
        assert(dst[i] == bias);
        assert(bucket[i] == raw[i] / 16);
        assert(clamped[i] == (src[i] ^ k));
#endif
    }
    assert(rill_score(left, right, n) == score);
    assert(rill_hits(limit, left, n) == hits);
#endif
    for (unsigned i = n; i < n + GUARD; ++i) {
        assert(dst[i] == 0xaced);
#if ROUND != 3
        assert(bucket[i] == 0xdecafbad);
        assert(clamped[i] == 0xbeef);
#endif
    }
}

int main(void) {
    for (unsigned i = 0; i < N; ++i) {
        src[i] = (uint16_t)(i * 65535u);
#if ROUND != 3
        left[i] = (uint8_t)i;
        right[i] = (uint8_t)(255u - i);
        raw[i] = i == 1 ? UINT32_MAX : i < 32 ? i : i * 2654435761u;
#endif
    }
    const uint16_t values[] = {0, 1, 127, 128, 255, 32768, 65534, 65535};
    for (unsigned j = 0; j < sizeof values / sizeof *values; ++j) {
        for (unsigned n = 0; n <= 257; ++n)
            check(n, values[j]);
        check(N, values[j]);
    }
#if ROUND != 3
    /* A score above 2^32 catches narrowing in both reductions. */
    for (unsigned i = 0; i < N; ++i) {
        left[i] = 255;
        right[i] = ROUND == 1 ? 0 : 255;
    }
    check(N, 255);
#endif
}
