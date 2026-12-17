typedef double D;
extern D sin(D), cos(D), exp(D), pow(D, D);
static D absd(D x) { return x < 0 ? -x : x; }
static D clamp(D x) { return x > 1 ? 1 : x < 0 ? 0 : x; }
#define TAU 6.283185307
// Narrow drawing interface shared by Cairo and Canvas.
extern void save(void), restore(void), shift(D, D), scale(D, D), rotate(D), begin(void), M(D, D),
    L(D, D), C(D, D, D, D, D, D), fill(U), stroke(U, D), clip(void), gradient(U, U, D, D, D, D),
    label(Str, D, D, D, U, int, int), pixels(U *), cache(int);
static D timeSea;
static U alpha(U c, D a) { return (c & 0xffffff) | ((U)(1 + clamp(a) * 254) << 24); }
static U mix(U a, U b, D t) {
    t = clamp(t);
    int x = a >> 16 & 255, y = a >> 8 & 255, z = a & 255;
    return ((int)(x + ((int)(b >> 16 & 255) - x) * t) << 16) |
           ((int)(y + ((int)(b >> 8 & 255) - y) * t) << 8) | (int)(z + ((int)(b & 255) - z) * t);
}
static U ink = 0x0b162c, gold = 0xffd28a, paper = 0xffefd0, sea = 0x81eddd;
static U rng;
static D randf(void) {
    rng = rng * 1664525u + 1013904223;
    return (rng >> 8) / 16777216.;
}
static void box(D x, D y, D w, D h) {
    begin();
    M(x, y);
    L(x + w, y);
    L(x + w, y + h);
    L(x, y + h);
    L(x, y);
}
static void rect(D x, D y, D w, D h, U c) {
    box(x, y, w, h);
    fill(c);
}
static void fade(D x, D y, D w, D h, U a, U b, int vertical) {
    box(x, y, w, h);
    gradient(a, b, x, y, x + (!vertical ? w : 0), y + (vertical ? h : 0));
}
static void line(D x, D y, D u, D v, U c, D w) {
    begin();
    M(x, y);
    L(u, v);
    stroke(c, w);
}
static void oval(D x, D y, D w, D h) {
    D a = w * .5523, b = h * .5523;
    begin();
    M(x + w, y);
    C(x + w, y + b, x + a, y + h, x, y + h);
    C(x - a, y + h, x - w, y + b, x - w, y);
    C(x - w, y - b, x - a, y - h, x, y - h);
    C(x + a, y - h, x + w, y - b, x + w, y);
}
static void dot(D x, D y, D w, D h, U c) {
    oval(x, y, w, h);
    fill(c);
}
static void glow(D x, D y, D r, U color) {
    for (int i = 10; i; i--)
        dot(x, y, r * i / 10, r * i / 10, alpha(color, .045));
}
static void poly(U c, int n, D *a) {
    begin();
    M(a[0], a[1]);
    for (int i = 2; i < n; i += 2)
        L(a[i], a[i + 1]);
    fill(c);
}
#define P(color, ...) poly(color, sizeof((D[]){__VA_ARGS__}) / sizeof(D), (D[]){__VA_ARGS__})
static void diamond(D x, D y, D r, U c) { P(c, x - r, y, x, y - r, x + r, y, x, y + r); }
static D noise(int x, int y) { return (hash((U)x * 833u + (U)y * 19339u) >> 8) / 16777216.; }
static D lerp(D a, D b, D k) { return a + (b - a) * k; }
static D clouds(D x, D y) {
    x += 500;
    y += 500;
    int i = x, j = y;
    D a = x - i, b = y - j;
    a = a * a * (3 - 2 * a);
    b = b * b * (3 - 2 * b);
    return lerp(lerp(noise(i, j), noise(i + 1, j), a),
                lerp(noise(i, j + 1), noise(i + 1, j + 1), a), b);
}
static D fbm(D x, D y) {
    D a = .51, v = 0;
    for (int i = 0; i < 6; i++) {
        v += a * clouds(x, y);
        a *= .5;
        x = x * 2.08 + 17;
        y = y * 2.03 + 53;
    }
    return v;
}
static U backdrop[1280 * 720];
#include "rows.h"
static void skyRows(int first, int end, int kind) {
    int night = kind == 1 || kind == 5, chart = kind == 2;
    int h = kind >= 4   ? 232
            : kind == 3 ? 468
                        : 405,
        sx = kind == 3 ? 835 : 644,
        sy = kind >= 4 ? 139
             : night   ? 192
                       : h - 99;
    for (int y = first; y < end; y++)
        for (int x = 0; x < 1280; x++) {
            D u = x - sx, v = y - sy, d = __builtin_sqrt(u * u + v * v);
            U c;
            if (chart) {
                D a = fbm(x * .008, y * .008), b = fbm(x * .015 + 6, y * .06);
                c = mix(0x0c2343, 0x217882, a * 1.6 - .28 + .14 * b);
                for (int j = 0; j < 3; j++) {
                    D dx = x - (j == 0   ? 364
                                : j == 1 ? 162
                                         : 650),
                      dy = y - (j == 0   ? 518
                                : j == 1 ? 174
                                         : 221);
                    D t = __builtin_sqrt(dx * dx + dy * dy * 2) - a * 126;
                    c = mix(c, 0x42cabb, clamp((155 - t) / 160) * (.48 + b * .52));
                    if (absd(t - 69) < 1.4 || absd(t - 108) < 1)
                        c = mix(c, paper, .23);
                }
            } else if (y < h) {
                D s = (D)y / h;
                c = s < .63 ? mix(night ? 0x08122f : 0x303165, night ? 0x565591 : 0xf3938b, s / .63)
                            : mix(night ? 0x565591 : 0xf3938b, night ? 0x74d9de : 0xffe6a1,
                                  (s - .63) / .37);
                c = mix(c, night ? 0xa4ecff : 0xffd991, exp(-d / 195));
                D a = fbm(x * .004, (y + absd(u) * .105) * .011),
                  b = fbm(x * .009 + a * 3, y * .016 + a * 3);
                D t = a * .75 + b * .25 + .09 * absd(u) / 640 + .06 * (1 - s);
                U dark = mix(night ? 0x111533 : 0x393363, night ? 0x484883 : 0xc36579, s * s);
                U cloud = mix(night ? 0x99aede : 0xffce97, dark, clamp((t - .495) * 9 + .1));
                c = mix(c, cloud,
                        clamp((t - .49) * 20) * clamp(d / 265 + .12) * clamp((h - y) / 18.));
                c = mix(c, night ? 0xacddff : 0xfff9c2, .68 * exp(-d / 75));
                if (d < (night ? 51 : 39))
                    c = mix(night ? 0xecffff : 0xfffee4, c, b * .19);
                if (night && t < .53 && noise(x, y) > .998)
                    c = paper;
            } else {
                D f = (y - h) / (D)(720 - h), wave = fbm(x / (13 + f * 62), y / (1.45 + f * 5.4)),
                  w = wave - .5;
                D gl = exp(-absd(u + w * 210) / (69 + f * 95));
                c = mix(night ? 0x495491 : 0xc4798c, night ? 0x0e3962 : 0x24708a,
                        clamp(f * 4 + w * 1.6));
                c = mix(c, night ? 0x060f29 : 0x0b1c42, clamp(f * .92 + w * 2.3));
                c = mix(c, night ? 0x54f1f2 : 0x4fe8df, clamp((-w - .09) * 4.5) * (.5 + f * .42));
                c = mix(c, night ? 0xaef8ff : 0xffb378, clamp(gl * 1.12 - w * .82) * (.8 - f * .5));
                c = mix(c, night ? 0xd4ffff : 0xffefb7, clamp((gl * .49 + (.62 - wave) - .35) * 5));
            }
            D grain = (noise(x, y) - .5) * .045;
            c = mix(c, grain > 0 ? 0xffffff : 1, absd(grain));
            backdrop[y * 1280 + x] = 0xff000000 | c;
        }
}
static void atmosphere(int kind) {
    runRows(skyRows, kind);
    pixels(backdrop);
}
static void pine(D x, D y, D s, U c) {
    save();
    shift(x, y);
    scale(s, s);
    P(c, -2, 0, 1, -57, 3, 0);
    for (int j = 0; j < 13; j++) {
        D a = randf() * 22 - 11, b = -54 + j * 3;
        P(c, a * .6, b - 7, a - 9, b + 5, a, b + 4, a + 9, b + 6);
    }
    restore();
}
static void tower(D x, D y, D size, U c) {
    save();
    shift(x, y);
    scale(size, size);
    P(c, -17, 0, -12, -79, 12, -79, 18, 0);
    line(0, -75, 0, -153, c, 2);
    for (int j = 0; j < 3; j++) {
        D a = 34 - j * 5, b = -39 - j * 29;
        rect(-a * .51, b - 4, a * 1.02, 17, c);
        for (int k = -1; k <= 1; k++)
            rect(k * 8 - 2, b + 4, 4, 7, gold);
        begin();
        M(-a, b - 7);
        C(-a * .6, b - 4, -6, b - 18, 0, b - 29);
        C(7, b - 17, a * .7, b - 4, a, b - 7);
        L(a * .64, b + 3);
        L(-a * .64, b + 3);
        fill(c);
        line(-a * .82, b - 4, 0, b - 11, 0xe68860, 1.3);
    }
    glow(0, -91, 30, 0xff9637);
    dot(0, -137, 3, 3, gold);
    restore();
}
static void isles(int kind) {
    int night = kind == 1 || kind == 5, h = kind >= 4 ? 232 : kind == 3 ? 468 : 405;
    rng = 979;
    for (int j = 0; j < 4; j++) {
        U c = (U[]){0xca7481, 0x8b567c, 0x483a65, 0x212849}[j];
        if (night)
            c = mix(c, 0x0e1e4a, .65);
        int b = h + j * 7;
        for (int x = 0; x < 1280; x += 2) {
            D k = absd(x - (kind == 3 ? 830 : 630)) / 635;
            D z = high(0, (k - .14 - j * .115) * (90 + j * 66) * (fbm(x * .011, j * 9) * 2 - .39));
            z +=
                clamp((k - .44 - j * .11) * 6) * pow(clamp(clouds(x * .019, j * 5) * 1.3), 4) * 112;
            if (z > 1) {
                rect(x, b - z, 2, z + 1, c);
                if (randf() < .21)
                    pine(x, b - z + 2, (.09 + j * .06) * randf(), c);
                if (j == 3 && randf() < .17)
                    dot(x, b - z * .5, 1.6, 1, gold);
            }
        }
    }
    U rock = night ? 0x15203f : 0x202449;
    P(rock, 1045, h + 21, 1115, h - 52, 1136, h - 85, 1174, h - 86, 1189, h - 48, 1232, h - 34,
      1280, h - 4, 1280, h + 21);
    P(rock, 0, h + 19, 60, h - 20, 110, h - 69, 138, h - 69, 221, h + 19);
    for (int j = 0; j < 30; j++) {
        pine(1121 + randf() * 76, h - 56, .55 * randf(), rock);
        pine(87 + randf() * 78, h - 40, .6 * randf(), rock);
    }
    tower(1152, h - 84, .98, 0x202449);
    tower(1214, h - 32, .54, 0x202449);
    tower(121, h - 68, .73, 0x252447);
    for (int i = 0; i < 350; i++) {
        D a = randf(), x = a * 1280, y = h + randf() * 98;
        if (absd(x - 640) > 500)
            line(x, y, x + randf() * 65, y, alpha(0x171c47, .32), randf() * 4);
    }
}
static void horizon(int kind) {
    static int old = -1;
    if (old != kind) {
        cache(0);
        atmosphere(kind);
        if (kind != 2)
            isles(kind);
        old = kind;
        cache(1);
    }
    cache(2);
    rng = 901;
    if (kind != 2) {
        int h = kind >= 4 ? 232 : kind == 3 ? 468 : 405;
        for (int i = 0; i < 74; i++) {
            D a = randf() * 1280, b = randf() * 330 + 83, t = timeSea * .64 + i;
            dot(a + 24 * sin(t * .4), b + 13 * cos(t), 1 + randf(), 1 + randf(),
                alpha(kind == 1 || kind == 5 ? sea : gold, .34 + .27 * sin(t)));
        }
        for (int i = 0; i < 225; i++) {
            D a = randf() * 1280, b = randf(), y = h + 5 + b * 260 + 2 * sin(timeSea * 2 + a);
            line(a, y, a + randf() * (6 + b * 35), y,
                 alpha(kind == 1 ? 0x82eafc : 0xfff5ba,
                       .08 + .27 * randf() * (1 + sin(a + timeSea * 2))),
                 1 + b);
        }
        for (int j = 0; j < 9; j++) {
            D x = 460 + randf() * 314 + sin(timeSea * .21 + j) * 18, y = 99 + randf() * 115,
              s = randf() * 8 + 4;
            begin();
            M(x - s, y);
            C(x - 3, y, x - 2, y + 2, x, y + s * .42);
            C(x + 2, y, x + 5, y - 2, x + s, y - 2);
            stroke(0x302a4b, 1.6);
        }
    }
}
static void pennant(D x, D y, D length, U cloth) {
    D w = sin(timeSea * 3 + x) * 7;
    begin();
    M(x, y);
    C(x - length * .32, y - 9 + w, x - length * .56, y + 14, x - length, y - 2 + w);
    L(x - length * .79, y + 12 + w);
    L(x - length * 1.12, y + 22 + w);
    C(x - length * .59, y + 30, x - length * .46, y + 6 + w, x, y + 18);
    fill(cloth);
}
static void ship(D x, D y, D s, int enemy, D health) {
    save();
    shift(x, y);
    scale(enemy ? -s : s, s);
    U trim = enemy ? 0xee867f : 0xfcc177, cloth = enemy ? 0x691937 : 0xb92935;
    U wood = 0x20182e;
    rng = 776;
    for (int i = 0; i < 110; i++) {
        D a = randf() * 428 - 248, b = randf() * 80;
        line(a - b * .7, b, a - b * .7 + randf() * 90, b,
             alpha(i % 3 ? wood : cloth, .44 * (1 - b / 90)), randf() * 6);
    }
    shift(0, 3 * sin(timeSea * 1.8 + enemy));
    rotate(.016 * sin(timeSea * 1.6 + enemy));
    if (enemy) {
        // A second mast and battened lateen sail give the rival a taller stern.
        line(-137, -50, -137, -285, wood, 5);
        line(-221, -149, -134, -271, wood, 5);
        begin();
        M(-140, -266);
        C(-182, -221, -221, -199, -229, -131);
        L(-141, -111);
        gradient(0x291733, 0xaf2543, -211, -142, -141, -195);
        for (int j = 0; j < 4; j++)
            line(-224 + j * 16, -135 - j * 25, -142, -118 - j * 37, wood, 2);
        pennant(-136, -283, 84, cloth);
    }
    line(-49, -29, -49, -366, wood, 7);
    line(-48, -24, -48, -353, trim, 1);
    line(-180, -125, -49, -323, wood, 6);
    line(-192, -95, -47, -84, wood, 5);
    line(121, -53, 254, -111, wood, 6);
    for (int j = 0; j < 4; j++) {
        line(-49, -352 + j * 11, 234 - j * 22, -102 + j * 10, wood, 1.5);
        line(-49, -344 + j * 42, -183 + j * 5, -69, wood, 1.5);
    }
    D wind = sin(timeSea * 2.7) * 6;
    // Fan of seams in the gaff sail
    save();
    begin();
    M(-55, -310);
    C(-122, -251, -188 + wind, -179, -181, -104);
    C(-143, -100, -103, -114 + wind, -55, -94);
    L(-55, -310);
    clip();
    fade(-210, -320, 167, 244, enemy ? 0x361634 : 0xb14342, enemy ? 0xbf3347 : 0xffe6ac, 0);
    for (int i = 0; i < 10; i++) {
        D a = i * 19 - 198;
        begin();
        M(-54, -310);
        C(a - 21, -196, a + wind, -136, a, -91);
        stroke(alpha(wood, .23), 1.6);
    }
    line(-210, -125, -40, -121, cloth, 11);
    line(-209, -138, -43, -134, trim, 2);
    restore();
    for (int j = 0; j < 2; j++) {
        D a = j ? 40 : -40, b = j ? -244 : -325, d = j ? 220 : 135;
        save();
        begin();
        M(a, b);
        C(a + 38, b + 47, d - 60 + wind, -151, d, -99);
        C(d - 86, -124 + wind, a + 57, -74, a - 3, -82);
        C(a + 15 + wind, -145, a + 18, -223, a, b);
        clip();
        fade(a - 9, b, d - a + 20, -b, enemy ? 0x341939 : 0xffdfa1, enemy ? 0xbd2546 : 0xb5443d, 0);
        for (int k = 0; k < 8; k++) {
            D u = a + (d - a) * k / 7;
            begin();
            M(a, b);
            C(a + 49, b + 61, u - 11 + wind, -153, u, -83);
            stroke(alpha(wood, .23), 1.4);
        }
        begin();
        M(a, b);
        C(a + 44, b + 58, d - 72 + wind, -145, d, -92);
        stroke(cloth, 22);
        if (!j) {
            line(a, -121, d, -140, cloth, 10);
            line(a, -136, d, -155, trim, 2);
            if (enemy) {
                // The Widow flies a harpoon and twin barbs.
                P(trim, 12, -248, 31, -198, 16, -208, 16, -163, 39, -188, 31, -162, 12, -148, -10,
                  -166, -19, -192, 8, -163, 8, -208, -9, -198);
                diamond(12, -213, 5, ink);
            } else {
                dot(14, -181, 25, 30, cloth);
                dot(22, -189, 23, 26, enemy ? 0x55213c : 0xedaa6b);
                diamond(11, -191, 9, cloth);
            }
        }
        restore();
    }
    for (int i = 0; i < 4; i++)
        line(-49, -310, -102 + 21 * i, -36, wood, 1);
    for (int i = 0; i < 17; i++)
        line(-98 + i * 2.6, -53 - i * 12, -42 - i * .4, -53 - i * 12, wood, 1.3);
    line(-199, -89, 244, -110, wood, 2);
    pennant(-48, -365, 147, cloth);
    pennant(-49, -342, 90, trim);
    pennant(-177, -123, 72, cloth);
    // stern gallery and brass gunwales
    P(wood, -191, -106, -123, -94, -108, -52, -168, -63);
    for (int i = 0; i < 6; i++)
        rect(-181 + i * 10, -94 + i * 1.5, 6, 12, trim);
    begin();
    M(-195, -82);
    C(-62, -41, 101, -43, 205, -93);
    L(136, -6);
    C(76, 8, -66, 12, -148, -6);
    L(-195, -82);
    gradient(0x653047, 0x0c1128, 0, -80, 0, -5);
    for (int j = 0; j < 3; j++) {
        D a = j * 7;
        begin();
        M(-194 + a, -80 + a * 1.6);
        C(-62, -39 + a, 101, -43 + a, 203 - a, -91 + a * 1.5);
        stroke(trim, j ? 1.6 : 5);
    }
    for (int i = 0; i < 12; i++) {
        D a = -147 + i * 25, b = -36 - a * a * .00073;
        rect(a, b, 13, 11, wood);
        line(a, b, a + 13, b, trim, 2);
        dot(a + 5, b + 5, 3, 2, i % 3 ? trim : cloth);
    }
    for (int i = 0; i < 4; i++) {
        D a = i == 3 ? 175 : -181 + i * 47, b = i == 3 ? -100 : -117 + i * 18;
        line(a, b, a, -51, wood, 2);
        glow(a, b, 32, 0xfa6b17);
        dot(a, b, 4, 7, 0xffdb79);
    }
    if (enemy) {
        P(wood, 119, -33, 215, -86, 251, -79, 213, -70, 236, -62, 206, -65, 168, -29);
        line(145, -39, 216, -79, trim, 2);
        dot(217, -78, 4, 3, gold);
        for (int j = 0; j < 7; j++)
            P(wood, -188 + 12 * j, -99, -202 + j * 12, -138 + j * 6, -176 + j * 12, -99);
    }
    if (health < .65) {
        for (int i = 0; i < 24; i++) {
            D a = randf() * 65 - 110, b = randf() * 100;
            dot(a - b * .5, -71 - b * 1.35, 12 + b * .19, 16, alpha(wood, .48 - b * .0034));
            if (health < .31)
                P(0xff7936, a, -59, a - 9, -53, a + wind, -98 - b * .53);
        }
    }
    for (int i = 0; i < 240; i++) {
        D a = randf() * 393 - 233, b = randf(), f = absd(a) / 232;
        D yy = 2 + sin(a + timeSea * 4) * 6 - 23 * b * f;
        dot(a, yy, randf() * 15 + 1, randf() * 3 + .6,
            alpha(i % 3 ? 0xbffffd : 0x42c8d2, .34 + .53 * b));
        if (i % 2)
            dot(153 + randf() * 47, yy - 44 * randf(), randf() * 2, 2, 0xecfff8);
    }
    restore();
}
#include "watercolor.h"
static void portrait(Person p, D x, D y, D z, int scarf) {
    save();
    shift(x, y);
    scale(z, z);
    rng = p.face;
    U hair = (U[]){0x1b1930, 0x422337, 0x692731, 0x222139, 0x573241, 0x221f34}[p.face % 6];
    U sheen = mix(hair, 0xdf957c, .34), shade = mix(hair, ink, .5);
    U skin = world[p.origin].skin, blush = mix(skin, 0x812d41, .54),
      dark = mix(skin, 0x4f1427, .76), light = mix(skin, 0xffdbac, .4);
    U silk = scarf ? 0xc52e46
                   : (U[]){0x236885, 0x177677, 0x843761, 0xa73449, 0x554997}[(p.face >> 9) % 5];
    U eye = (U[]){0x29716c, 0x986029, 0x485783, 0x58372d}[(p.face >> 5) % 4];
    int style = p.face >> 11 & 3;
    D tilt = (int)(p.face >> 3 & 7) - 3;
    if (style == 2 || style == 3) {
        daub(58, -105, 59, 58, hair, 1);
        for (int i = 0; i < 18; i++) {
            D px = 57 + randf() * 86;
            D py = -101 + randf() * 157;
            daub(px, py, 37, 46, shade, .89);
        }
    }
    begin();
    M(-96, 204);
    C(-122, 88, -112, -108, -45, -122);
    C(10, -157, 106, -134, 99, -18);
    C(87, 91, 157, 154, 144, 236);
    gradient(hair, shade, 0, -120, 0, 180);
    for (int i = 0; i < 19; i++) {
        D a = randf() * 123;
        begin();
        M(-66, -96);
        C(-142, -2, -57, 70, -214 + a, 167 + randf() * 70);
        C(-83, 120, -44, 50, -55, 19);
        fill(i % 3 ? hair : shade);
    }
    // neck, lapels and two-tone scarf
    begin();
    M(-32, 50);
    C(-28, 120, -34, 113, -124, 160);
    L(-29, 257);
    L(48, 241);
    L(126, 161);
    C(38, 127, 33, 106, 38, 46);
    gradient(dark, skin, 0, 78, 10, 161);
    P(0x12182c, -231, 295, -184, 179, -56, 118, 2, 226, 76, 108, 193, 166, 224, 312);
    for (int j = -1; j < 2; j += 2) {
        save();
        scale(j, 1);
        P(0x273753, 12, 244, 64, 92, 155, 159, 106, 170, 134, 192, 50, 272);
        line(18, 245, 65, 99, gold, 3);
        line(65, 99, 145, 157, 0xbf755a, 3);
        for (int i = 0; i < 4; i++) {
            dot(172 - i * 22, 181 + i * 18, 7, 7, 0xa6593c);
            dot(171 - i * 22, 179 + i * 18, 4, 4, gold);
        }
        restore();
    }
    begin();
    M(-83, 103);
    C(-30, 132, 22, 153, 95, 89);
    L(78, 158);
    L(-12, 206);
    L(-71, 167);
    gradient(silk, mix(silk, ink, .66), 0, 126, 0, 179);
    begin();
    M(-86, 119);
    C(-38, 172, 26, 166, 86, 125);
    C(59, 181, -53, 201, -86, 119);
    fill(silk);
    diamond(-10, 188, 23, 0xba7449);
    diamond(-10, 185, 18, gold);
    diamond(-10, 185, 13, 0x186574);
    if (scarf) {
        begin();
        M(-60, 125);
        C(-159, 80, -112, 210, -296, 121);
        L(-240, 188);
        L(-296, 200);
        C(-151, 232, -133, 95, -56, 154);
        gradient(silk, 0x651529, -160, 132, -121, 204);
    }
    rotate(tilt * .031);
    scale(.95 + ((p.face >> 18) & 3) * .016, 1.04);
    for (int i = -1; i <= 1; i += 2) {
        dot(76 * i, 10, 16, 27, blush);
        dot(i * 79, 13, 6, 13, dark);
        oval(i * 83, 46, 9, 20);
        stroke(gold, 2.4);
        diamond(i * 83, 72, 8, gold);
    }
    save();
    begin();
    M(-81, -44);
    C(-74, -114, 59, -148, 78, -44);
    C(86, 18, 63, 59, 48, 69);
    C(28, 85, 11, 101, -3, 100);
    C(-19, 99, -60, 64, -68, 43);
    C(-75, 25, -79, -12, -81, -44);
    clip();
    // First wash, then transparent rose madder, sienna and cool reflected shadow.
    fade(-88, -126, 180, 244, mix(skin, paper, .44), mix(skin, 0x542c48, .56), 0);
    pool(-15, 8, 83, 115, light, .52);
    pool(-28, -28, 76, 45, skin, .6);
    pool(62, 23, 39, 80, 0x853e54, .45);
    pool(-9, 69, 55, 47, skin, .42);
    pool(5, 73, 25, 11, dark, .24);
    pool(-8, 84, 24, 16, light, .53);
    pool(-8, -43, 32, 28, 0xffdb94, .28);
    pool(10, 18, 14, 39, dark, .48);
    pool(-7, 24, 8, 29, 0xffe6c6, .4);
    pool(1, 32, 16, 9, 0xc84646, .36);
    pool(-4, 39, 13, 5, dark, .41);
    for (int i = -1; i <= 1; i += 2) {
        save();
        scale(i, 1);
        pool(44, 23, 45, 27, 0xd94743, .39);
        pool(38, 11, 30, 11, 0xac4c42, .4);
        pool(37, -11, 32, 20, 0x4b2640, .55);
        pool(50, 41, 20, 40, dark, .27);
        pool(32, 18, 22, 10, 0xffdfae, .43);
        pool(18, -30, 18, 15, light, .29);
        pool(21, -2, 13, 17, dark, .27);
        for (int j = 0; j < 20; j++) {
            D u = randf() * 38 + 12;
            line(u, 18 + randf() * 9, u + 6, 10 + randf() * 11, alpha(j % 3 ? 0xb6392b : paper, .2),
                 .6 + randf());
        }
        // Arch is suggested by many tapering hairs.
        for (int j = 0; j < 13; j++) {
            D b = randf() * 5 - 3;
            begin();
            M(11 + randf() * 9, -21 + tilt + b);
            C(24, -23 + b, 39, -40 + b, 60 + randf() * 6, -27 + b * .3);
            stroke(alpha(hair, .24 + randf() * .25), .42 + randf());
        }
        // Lids, iris and a pinprick of reserved white paper
        shift(2, 0);
        scale(.94, .91);
        begin();
        M(14, 3);
        C(23, -10, 38, -14, 57, -6);
        C(50, 5, 30, 10, 14, 3);
        gradient(0xaf796d, 0xffeed5, 29, -11, 30, 5);
        save();
        begin();
        M(14, 3);
        C(23, -10, 38, -14, 57, -6);
        C(50, 5, 30, 10, 14, 3);
        clip();
        D gx = 34 + i * ((int)(p.face >> 13 & 7) - 4) * .68;
        dot(gx, -2, 10, 11, 0x321f2c);
        oval(gx, -2, 9, 10);
        gradient(0x171421, mix(eye, gold, .42), gx, -6, gx, 8);
        for (int j = 0; j < 18; j++) {
            D a = randf() * TAU;
            line(gx + 4 * cos(a), -2 + 4 * sin(a), gx + 9 * cos(a), -2 + 9 * sin(a),
                 alpha(gold, .27), .7);
        }
        dot(gx, -3, 5.4, 6.8, 0x271829);
        dot(gx - i * 4, -5, 2.1, 2.1, 0xfff8d7);
        dot(gx + i * 4, 2, 1.3, 1.1, 0xffd692);
        restore();
        begin();
        M(13, 4);
        C(23, -15, 47, -11, 62, -14);
        L(55, -6);
        C(41, -10, 26, -9, 13, 4);
        fill(0x301c28);
        for (int j = 0; j < 9; j++) {
            D u = 46 + j * 1.25;
            begin();
            M(u, -8);
            C(u + 3, -9, u + 7, -13, u + 8, -16 - randf() * 3);
            stroke(hair, .77);
        }
        begin();
        M(54, -2);
        C(46, 8, 24, 8, 18, 5);
        stroke(alpha(dark, .84), 1);
        begin();
        M(20, -10);
        C(26, -17, 48, -18, 57, -14);
        stroke(alpha(dark, .68), 1.2);
        line(20, 6, 27, 7, alpha(paper, .78), 1);
        if (style == 1 || style == 3)
            for (int j = 0; j < 29; j++)
                dot(14 + randf() * 44, 13 + randf() * 15, .3 + randf(), .4 + randf(),
                    alpha(dark, .47));
        restore();
    }
    // A soft edge on the nose and two strokes under the tip.
    begin();
    M(6, 5);
    C(3, 19, 6, 24, 10, 32);
    stroke(alpha(dark, .42), .87);
    line(-10, 34, -5, 36, dark, 1.2);
    line(7, 35, 11, 34, dark, 1.2);
    dot(-5, 29, 3.8, 1.7, alpha(paper, .7));
    line(-3, 13, -4, 23, alpha(paper, .69), 1.4);
    D smile = (int)(p.face >> 22 & 7) - 4;
    pool(0, 55, 24, 10, 0x9e2737, .59);
    begin();
    M(-22, 54 + smile);
    L(-5, 49);
    L(0, 51);
    L(6, 49);
    L(21, 53);
    C(9, 65, -10, 65, -22, 54 + smile);
    gradient(0x862337, 0xe37267, 0, 49, 0, 62);
    begin();
    M(-23, 54 + smile);
    C(-11, 52, 5, 57, 22, 53);
    stroke(0x632133, 1.3);
    line(-9, 58, -1, 59, alpha(paper, .57), 1.3);
    dot(3, 59, 1.2, .9, paper);
    dot(35, 21, 1.2, 1.2, dark);
    restore();
    // Windblown forelock
    begin();
    M(-85, 48);
    C(-130, -100, -50, -144, 18, -124);
    C(63, -110, -7, -37, -59, -31);
    C(-43, -40, -27, -62, -23, -75);
    C(-83, -12, -80, -49, -85, 48);
    gradient(sheen, hair, -62, -124, -24, -48);
    begin();
    M(1, -90);
    C(48, -158, 116, -82, 82, 33);
    C(67, 14, 57, -53, 23, -59);
    C(59, -30, 49, -17, 50, -10);
    C(38, -45, 1, -29, 1, -90);
    fill(hair);
    for (int j = 0; j < 20; j++) {
        D a = randf() * 70;
        begin();
        M(20 - a * .46, -128 + randf() * 16);
        C(-24 - a, -114, -124 + a, -4, -112 + a, 95 - a * 1.6);
        stroke(j % 4 ? hair : sheen, randf() * 5 + .8);
        begin();
        M(19, -121);
        C(70 + a * .42, -112, 62 + a * .5, -35, 96 - a * .3, 40 + a);
        stroke(j % 4 ? hair : sheen, randf() * 4 + 1);
    }
    if (style < 2) {
        begin();
        M(-97, -53);
        C(-54, -104, 32, -115, 91, -63);
        L(86, -95);
        C(24, -140, -59, -119, -93, -85);
        fill(silk);
        begin();
        M(-94, -72);
        C(-53, -117, 37, -120, 90, -75);
        stroke(gold, 2);
        diamond(43, -96, 14, gold);
        diamond(43, -96, 9, eye);
    } else {
        line(42, -67, 111, -128, gold, 4);
        diamond(104, -124, 12, gold);
        diamond(113, -127, 8, silk);
    }
    // Strand groups, fine dry lines and thin pools of reflected colour.
    for (int j = 0; j < 104; j++) {
        int side = j % 2 ? 1 : -1;
        D a = randf(), b = randf();
        save();
        scale(side, 1);
        U c = mix(hair, side > 0 ? 0xc9876a : 0xc2b0b4, b * .73);
        begin();
        M(-8, -121 + randf() * 13);
        C(43 + a * 68, -122 + b * 19, 61 + a * 56, -63, 78 + a * 38, -5 + a * 83);
        stroke(alpha(c, .08 + b * .44), .3 + randf() * 1.74);
        if (j % 3 == 0) {
            begin();
            M(73 + a * 22, -33);
            C(78 + a * 64, 63 + b * 34, 96 + a * 56, 105 + b * 45, 160 + a * 53, 138 + b * 74);
            stroke(alpha(j % 4 ? hair : sheen, .54), .5 + randf() * 1.7);
        }
        restore();
    }
    for (int j = 0; j < 23; j++) {
        D a = randf() * 59;
        begin();
        M(-6 + a * .24, -107);
        C(0 - a * .58, -34, -125 + a, -89, -81 + a * .52, 22 + randf() * 31);
        stroke(alpha(j % 4 ? hair : sheen, .4 + randf() * .4), .33 + randf() * 1.43);
    }
    if (z > 1) {
        for (int j = 0; j < 92; j++) {
            D t = randf(), u = randf() * 165;
            int side = j % 2 ? -1 : 1;
            daub(side * (70 + u * .44), 137 + t * 104, 10 + randf() * 45, 12 + randf() * 21,
                 j % 4 ? 0x567495 : 0xbba0af, .13 + randf() * .31);
        }
        for (int j = 0; j < 98; j++) {
            D t = randf(), u = randf() * 30;
            int side = j % 2 ? -1 : 1;
            line(side * (45 + t * 118), 112 + t * 60 + u, side * (93 + t * 108), 166 + t * 48 + u,
                 alpha(j % 5 ? sheen : gold, .26), .38 + randf() * 1.52);
        }
        for (int j = 0; j < 108; j++) {
            D a = randf() * TAU, r = randf() * 63 + 98;
            dot(r * cos(a), r * sin(a) * 1.24, randf() * 1.4 + .2, randf() * 1.2 + .22,
                alpha(j % 2 ? gold : paper, randf() * .76));
        }
    }
    restore();
}
