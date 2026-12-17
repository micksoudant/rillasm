#ifdef BERTH_APP
#include "game.h"
#include "format.h"
#include "rows.h"
int rgba(void) { return 1; }
#else
#include "ui.h"
#endif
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
#ifndef BERTH_APP
void launch(U seed, int still) {
    reset(seed);
    motion = !still;
    timeSea = phase = accumulator = pending = deck = roam = training = talk = controls = paused = 0;
}
void paint(D seconds) {
    tick(seconds);
    render();
}
int point(int x, int y, int click) {
    int k = pick(x, y);
    hot = k;
    if (click)
        clickAt(x, y);
    return k;
}
void key(int k) { input(k); }
U summary(void) { return digest(); }
void press(int bit, int down) { held(down ? controls | bit : controls & ~bit); }
void lift(void) {
    if (pointerKey) {
        held(controls & ~pointerKey);
        pointerKey = 0;
    }
}
void blurGame(void) {
    releaseAll();
    if (g.screen == FIGHT)
        paused = 1;
}
static char command[131072];
char *payload(void) { return command; }
int runLog(void) { return replay(command); }
int status(void) { return g.screen + 10 * deck + 20 * !!talk + 40 * roam + 80 * paused; }
int ready(int n) { return g.screen == FIGHT && available(n); }
void steps(int frames) {
    while (frames-- > 0)
        tick(1. / 60);
}

int moving(void) { return motion || active(); }
Str historyText(void) {
    flushFrames();
    return logbook;
}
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
        if (!replay(command))
            return 0;
        total += digest();
    }
    return total;
}
#endif
