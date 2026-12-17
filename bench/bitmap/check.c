// Userspace oracle. Put the last legal word immediately before an inaccessible page.
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>

extern uint64_t scan(const uint64_t *, uint64_t);
extern uint64_t rill_scan(const uint64_t *, uint64_t, uint64_t);

static uint64_t seed = 8093;
static uint64_t next(void) {
    seed ^= seed << 13;
    seed ^= seed >> 7;
    seed ^= seed << 17;
    return seed;
}

int main(void) {
    long page = sysconf(_SC_PAGESIZE);
    if (page < 4096) return 1;
    char *p = mmap(NULL, 2 * page, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED || mprotect(p + page, page, PROT_NONE)) return 2;
    uint64_t checks = 0;
    for (uint64_t n = 0; n <= 8192; ++n) {
        uint64_t words = (n + 63) / 64;
        uint64_t *a = (uint64_t *)(p + page) - words;
        for (int kind = 0; kind < 10; ++kind) {
            for (uint64_t i = 0; i < words; ++i)
                a[i] = kind == 1 ? UINT64_MAX : kind == 2 ? next() : 0;
            if (n && kind >= 3) {
                uint64_t bit = kind == 3 ? n - 1 : kind == 4 ? n : next() % n;
                if (bit < words * 64) a[bit / 64] |= UINT64_C(1) << (bit % 64);
            }
            uint64_t k = 0;
            while (k < n && !(a[k / 64] >> (k % 64) & 1)) ++k;
            if (scan(a, n) != k || rill_scan(a, n, words) != k) {
                fprintf(stderr, "n=%lu kind=%d expected=%lu\n", n, kind, k);
                return 3;
            }
            ++checks;
        }
    }
    printf("%lu\n", checks);
    return 0;
}
