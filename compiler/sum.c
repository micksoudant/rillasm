/* Each block returns a partial sum modulo 2^64. Print once at clean EOF. */
#include <inttypes.h>
#include <stdio.h>
extern uint64_t rill_main(const uint8_t *restrict, uint64_t);

int main(void) {
    static uint8_t in[65536];
    uint64_t total = 0;
    size_t n;
    while ((n = fread(in, 1, sizeof in, stdin)) != 0)
        total += rill_main(in, n);
    if (ferror(stdin)) return 1;
    return printf("%" PRIu64 "\n", total) < 0 || fflush(stdout) == EOF || ferror(stdout);
}
