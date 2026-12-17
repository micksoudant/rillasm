#include "ui.h"
#include "oracle.h"
void *memcpy(void *to, const void *from, unsigned n) {
    unsigned char *p = to;
    const unsigned char *q = from;
    while (n--)
        *p++ = *q++;
    return to;
}
void *memset(void *to, int a, unsigned n) {
    unsigned char *p = to;
    while (n--)
        *p++ = a;
    return to;
}
void launch(U seed, int still) {
    changed();
    reset(seed);
    motion = !still;
    timeSea = phase = fx = 0;
}
void paint(D seconds) {
    tick(seconds);
    render();
}
int point(int x, int y, int click) {
    int k = pick(x, y);
    hot = k;
    if (click && k)
        input(k);
    return k;
}
void key(int k) { input(k); }
U summary(void) { return digest(); }
int step(int k) { return act(k); }
U frameId(void) { return revision; }
int moving(void) { return motion; }
Str historyText(void) { return logbook; }
U loadTest(int n) {
    U total = 0;
    for (int i = 0; i < n; i++)
        total += fare(i % 3, i % 8) + strike(18, i % 14, i % 8) + mend(i % 19, 8);
    return total;
}
U replays(int n) {
    U total = 0;
    for (int i = 0; i < n; i++) {
        reset(i);
        for (Str a = "11111321111111211211132141"; *a; a++)
            act(*a - 48);
        total += digest();
    }
    return total;
}
