/* Native entry point for byte maps. All state belongs to this invocation. */
#include <stdint.h>
#include <stdio.h>
extern void rill_main(const uint8_t *restrict, uint8_t *restrict, uint64_t);

int main(void) {
    static uint8_t in[65536], out[65536];
    size_t n;
    while ((n = fread(in, 1, sizeof in, stdin)) != 0) {
        rill_main(in, out, n);
        if (fwrite(out, 1, n, stdout) != n) return 1;
    }
    return ferror(stdin) || fflush(stdout) == EOF || ferror(stdout);
}
