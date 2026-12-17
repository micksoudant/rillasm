#include "pigment.h"
// Fixed cold-press paper. Samples move across its relief, so pigment doesn't flicker.
extern void liftPaint(U *);
typedef struct {
    short near, far;
    signed char tooth, bloom;
} Paper;
static Paper sheet[1280 * 720];
static U wet[1280 * 720];
static void paperRows(int first, int end, int kind) {
    (void)kind;
    for (int y = first; y < end; y++)
        for (int x = 0; x < 1280; x++) {
            D fiber = noise(x, y) - .5, pulp = clouds(x * .38, y * .49) - .5;
            D big = clouds(x * .019, y * .022) - .5;
            D puddle = clouds(x * .042 + big, y * .056 + big) - .5;
            D wick = clouds(x * .14 + pulp * .65, y * .12 + fiber * .33) - .5;
            D drift = clouds(x * .08 + 100, y * .105 + pulp * .22) - .5;
            D dry = clouds(x * .08 + y * .094, y * .31 - x * .14) - .5;
            int dx = wick * 4.8 + fiber * 1.7 + puddle * 2.7;
            int dy = drift * 4.2 + pulp * 2.4 + big * 3.;
            int u = wick * 18 + dry * 9 + fiber * 4, v = drift * 15 + puddle * 9 + pulp * 7;
            int a = 1280 * y + x;
            int tooth = fiber * 15 + dry * 13 + pulp * 16 + wick * 10;
            int bloom = puddle * 27 + big * 34 + drift * 11;
            if (pulp > .37 && fiber > .14)
                tooth += 21;
            if (fiber > .485 && dry > .2)
                tooth += 28;
            if (x < 22 || x > 1257 || y < 21 || y > 698)
                dx = dy = u = v = 0;
            sheet[a] = (Paper){dy * 1280 + dx, v * 1280 + u, tooth, bloom};
        }
}
static U tint(int a) { return a < 0 ? 0 : a > 255 ? 255 : a; }
static void washRows(int first, int end, int kind) {
    (void)kind;
    for (int i = first * 1280; i < end * 1280; i++) {
        Paper f = sheet[i];
        U a = wet[i + f.near], b = wet[i + f.far], c = wet[i - f.near], d = wet[i];
        // The dryer underdrawing holds 1/4 of the pigment. A wetter pass
        // picks up its neighbours, with a deeper tide mark at drying edges.
        U rb = rill_pigment(&a, &b, &c, &d, 0xff00ff, 1);
        U green = rill_pigment(&a, &b, &c, &d, 0xff00, 1) >> 8;
        int rim = ((int)green - (int)(b >> 8 & 255));
        int paperTone = f.tooth + f.bloom + rim / 6;
        int r = (rb >> 16), g = green, bl = rb & 255;
#ifdef __wasm__
        int tmp = r;
        r = bl;
        bl = tmp;
#endif
        int l = (r + g + bl) / 3;
        int warm = paperTone + (l >> 4);
        r = ((r * 210 + 24 * l) >> 8) + 17 + warm;
        g = ((g * 216 + 24 * l) >> 8) + 14 + warm;
        bl = ((bl * 211 + 22 * l) >> 8) + 18 + warm - f.bloom / 2;
        backdrop[i] = 0xff000000 | (tint(r) << 16) | (tint(g) << 8) | tint(bl);
    }
}
static void paintWash(void) {
    static int made;
    if (!made) {
        runRows(paperRows, 0);
        made = 1;
    }
    liftPaint(wet);
    runRows(washRows, 0);
    pixels(backdrop);
}
// Uneven pools of diluted colour and the narrow bead of darker pigment at the edge.
static void daub(D x, D y, D w, D h, U pigment, D strength) {
    D offset = randf() * 12;
    begin();
    for (int j = 0; j <= 32; j++) {
        D t = j * TAU / 32,
          r = .94 + .085 * sin(t * 5 + offset) + .06 * cos(t * 7 - offset) + .11 * randf();
        D a = x + cos(t) * w * r, b = y + sin(t) * h * r;
        if (j)
            L(a, b);
        else
            M(a, b);
    }
    gradient(alpha(pigment, strength), alpha(pigment, .008), x - w * .77, y - h * .33, x + w * .52,
             y + h);
}
static void pool(D x, D y, D w, D h, U pigment, D strength) {
    for (int i = 0; i < 7; i++) {
        D a = 1 - i * .104;
        daub(x + (randf() - .5) * w * .19, y + (randf() - .5) * h * .15, w * a, h * a, pigment,
             strength * .34);
    }
}
static void vellum(Person p, D x, D y, D z) {
    rng = p.face;
    fade(0, 0, 1280, 720, 0xfff0cf, 0xdac6ba, 1);
    U stain = (U[]){0x435f83, 0x964f54, 0x256d75, 0x795b76}[p.face % 4];
    for (int i = 0; i < 62; i++) {
        D u = randf() * 800, v = randf() * 710;
        daub(u, v, 31 + randf() * 140, 35 + randf() * 125, i % 3 ? stain : 0xfb7f44,
             .07 + randf() * .18);
    }
    for (int i = 0; i < 34; i++) {
        D a = randf() * TAU;
        daub(x + cos(a) * 168, y + sin(a) * 198, 75 + randf() * 95, 66 + randf() * 124,
             i % 3 ? stain : 0x263953, .12 + randf() * .28);
    }
    for (int i = 0; i < 260; i++) {
        D a = randf() * TAU, u = x + cos(a) * (191 + randf() * 149),
          v = y + sin(a) * (192 + randf() * 172), s = randf();
        dot(u, v, 1 + 6 * s * s, 1 + 7 * s * s, alpha(i % 3 ? stain : paper, .2 + randf() * .53));
    }
    // Slim branches in a wet sky.
    for (int i = 0; i < 4; i++) {
        D a = randf() * 145;
        begin();
        M(-14, 501 + a);
        C(89, 443 + a, 50, 268 + a, 219, 196 + a);
        stroke(alpha(0x352938, .43), 1 + i);
        for (int j = 0; j < 20; j++) {
            D t = randf(), u = 181 * t, v = 503 + a - t * 303;
            begin();
            M(u, v);
            C(u - 13, v - 35, u - 40, v - 55, u - 50, v - 47);
            C(u - 40, v - 14, u - 22, v - 26, u, v);
            fill(alpha(j % 2 ? 0x854d4b : stain, .34));
        }
    }
    fade(0, 0, 1280, 147, 0xec102038, alpha(ink, 0), 1);
    (void)z;
}
