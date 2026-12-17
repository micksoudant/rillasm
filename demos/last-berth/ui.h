#include <stdarg.h>
#include "voyage.h"
#include "art.h"
static int motion = 1, hot, fx;
static D phase;
static State before;
typedef struct {
    int x, y, w, h, key;
} Hit;
static Hit buttons[24];
static int nb;
// Invalidate the previous hit map whenever an action or animation advances.
// A press begun before a screen change must never act on the next screen.
static U revision;
static void changed(void) {
    ++revision;
    nb = hot = 0;
}
static int pick(int x, int y) {
    for (int i = nb - 1; i >= 0; i--) {
        Hit h = buttons[i];
        if (x >= h.x && y >= h.y && x < h.x + h.w && y < h.y + h.h)
            return h.key;
    }
    return 0;
}
static void area(int key, int x, int y, int w, int h) { buttons[nb++] = (Hit){x, y, w, h, key}; }
static Str fmt(Str s, ...) {
    static char pool[32][256];
    static unsigned n;
    char *out = pool[n++ & 31], *p = out, *end = out + sizeof pool[0] - 1;
    va_list v;
    va_start(v, s);
    for (; *s && p < end; s++) {
        if (*s == '%') {
            s++;
            if (*s == 's') {
                Str t = va_arg(v, Str);
                while (*t && p < end)
                    *p++ = *t++;
            } else {
                unsigned a = va_arg(v, unsigned);
                char tmp[11];
                int i = 0;
                do {
                    tmp[i++] = a % 10 + '0';
                    a /= 10;
                } while (a);
                while (i && p < end)
                    *p++ = tmp[--i];
            }
        } else
            *p++ = *s;
    }
    va_end(v);
    *p = 0;
    return out;
}
static void txt(Str s, D x, D y, D size, U c) { label(s, x, y, size, c, 0, 0); }
static void cap(Str s, D x, D y, D size, U c) { label(s, x, y, size, c, 1, 0); }
static void title(Str s, D x, D y, D size, U c) { label(s, x, y, size, c, 2, 0); }
static void center(Str s, D x, D y, D size, U c, int face) { label(s, x, y, size, c, face, 1); }
static void frame(D x, D y, D w, D h, U c) {
    box(x, y, w, h);
    stroke(c, 1);
}
static U muted = 0xb6c5d5, red = 0xff9080;
static void btn(int key, int x, int y, int w, Str action, Str sub, int main) {
    int on = legal(key), h = sub ? 80 : 56;
    int over = on && key == hot;
    int light = on && (main || over);
    U color = light ? ink : on ? paper : 0x8995ab;
    fade(x, y, w, h, light ? over ? 0xffebad : 0xffdd9b : 0x223653, light ? 0xeca96e : 0x101b32, 1);
    frame(x, y, w, h, light ? paper : on ? 0x998467 : 0x3e4a61);
    rect(x + 15, y + 15, 26, 26, light ? ink : 0x364868);
    center(fmt("%d", key), x + 28, y + 34, 16, light ? gold : paper, 1);
    cap(action, x + 53, y + 35, 21, color);
    if (sub)
        txt(sub, x + 17, y + 64, 17, light ? 0x30243b : on ? muted : 0x93a4b9);
    if (on)
        area(key, x, y, w, h);
}
static void toggle(void) {
    int x = 1084, y = 17;
    rect(x, y, 172, 38, alpha(ink, .83));
    frame(x, y, 172, 38, hot == 9 ? gold : 0x67637a);
    center(motion ? "M    Motion on" : "M    Motion off", x + 86, y + 25, 16, paper, 1);
    area(9, x, y, 172, 38);
}
static void masthead(void) {
    fade(0, 0, 1280, 120, 0xf00a1127, alpha(ink, 0), 1);
    title("Nightjar", 33, 48, 33, paper);
    cap(fmt("HULL   %d / 18", g.hp), 179, 43, 16, g.hp < 6 ? red : sea);
    cap(fmt("CREW   %d / 2", g.count), 336, 43, 16, paper);
    cap(fmt("%d  WATCH%s LEFT", left(), left() == 1 ? "" : "ES"), 780, 43, 17, gold);
    for (int j = 0; j < 8; j++) {
        diamond(533 + 27 * j, 37, 10, j < g.spent ? 0x445470 : gold);
        if (j < g.spent)
            diamond(533 + 27 * j, 37, 7, ink);
    }
}
static void start(void) {
    horizon(3);
    ship(909, 554, 1.22, 0, 1);
    fade(0, 0, 760, 720, 0xfa081329, alpha(ink, 0), 0);
    fade(0, 530, 1280, 190, alpha(ink, 0), 0xea07132a, 1);
    cap("A   P I R A T E   V O Y A G E", 83, 140, 17, gold);
    line(83, 165, 492, 165, alpha(gold, .6), 1);
    diamond(495, 165, 5, gold);
    title("The Last", 77, 269, 114, paper);
    title("Berth", 74, 390, 147, paper);
    txt("Two empty berths. Eight watches.", 84, 448, 23, paper);
    txt("Bring a crew home before the lights go out.", 84, 483, 22, paper);
    btn(1, 84, 539, 269, "Plot a voyage", 0, 1);
    btn(2, 368, 539, 232, "New seed", 0, 0);
    cap(fmt("SEED   %d", g.seed), 85, 661, 16, muted);
    txt("Click a choice or press its number", 867, 673, 19, paper);
}
static void island(int id, int x, int y) {
    save();
    shift(x, y);
    rng = id * 483 + 20;
    for (int i = 0; i < 50; i++) {
        D a = randf() * TAU, d = 111 + randf() * 16;
        dot(cos(a) * d, sin(a) * d * .52, randf() * 9, randf() * 1.7, alpha(0xa6fff6, .57));
    }
    for (int k = 0; k < 4; k++) {
        D a = 1 - k * .13;
        begin();
        for (int j = 0; j < 100; j++) {
            D t = j * TAU / 100, r = (90 + 30 * clouds(5 + 3 * cos(t), 5 + 3 * sin(t))) * a;
            D u = r * cos(t), v = .52 * r * sin(t) - k * 7;
            if (j)
                L(u, v);
            else
                M(u, v);
        }
        fill(((U[]){0x93ead2, 0xecc684, 0x64465c, 0x236266})[k]);
    }
    for (int j = 0; j < 34; j++) {
        D a = randf() * 154 - 77, b = randf() * 33 - 26;
        pine(a, b, .41 + randf() * .5, j % 3 ? 0x144554 : 0x41846c);
    }
    for (int j = 0; j < 18; j++) {
        D a = randf() * 131 - 65, b = randf() * 23 + 3;
        dot(a, b, randf() * 10, 4, 0x30414d);
        line(a - 1, b - 4, a + 4, b - 4, 0xca9558, 1.3);
    }
    if (id == 1) {
        line(0, 0, 0, -80, ink, 3);
        pennant(0, -80, 61, 0xe63942);
        for (int i = -1; i <= 1; i++) {
            D a = i * 29;
            rect(a - 10, -24, 24, 24, ink);
            P(0xd16946, a - 17, -21, a, -46, a + 17, -21);
            rect(a - 3, -19, 8, 10, gold);
        }
    } else
        tower(0, -8, id == 0 ? .79 : .73, ink);
    if (!id) {
        tower(-41, 9, .42, ink);
        tower(44, 13, .4, ink);
    }
    rotate(-.21);
    rect(21, 8, 12, 53, 0x753f38);
    for (int j = 0; j < 10; j++)
        line(20, 10 + j * 5, 34, 10 + j * 5, 0xd39861, 3);
    restore();
}
static void map(void) {
    horizon(2);
    // Compass and rhumb lines
    save();
    shift(715, 550);
    for (int j = 0; j < 8; j++) {
        rotate(TAU / 8);
        D r = j % 2 ? 54 : 31;
        line(0, 0, 0, -790, alpha(gold, .10), 1);
        P(alpha(gold, .75), 0, 0, 0, -r, 8, -10);
        P(alpha(gold, .34), 0, 0, 0, -r, -8, -10);
    }
    oval(0, 0, 39, 39);
    stroke(alpha(gold, .54), 1);
    dot(0, 0, 4, 4, gold);
    center("N", 0, -64, 19, paper, 2);
    restore();
    int x[] = {364, 162, 650}, y[] = {518, 174, 221};
    for (int a = 0; a < 3; a++)
        for (int b = a + 1; b < 3; b++)
            for (int j = 1; j < 26; j++) {
                D f = j / 26.;
                dot(lerp(x[a], x[b], f), lerp(y[a], y[b], f), 3, 3,
                    g.screen != MAP && a != 3 - g.target - g.port && b != 3 - g.target - g.port
                        ? gold
                        : 0xabe7d9);
            }
    for (int i = 0; i < 3; i++) {
        island(i, x[i], y[i]);
        rect(x[i] - 103, y[i] + 60, 206, 35, alpha(ink, .94));
        center(place[i], x[i], y[i] + 85, 22, i == g.port ? gold : paper, 2);
        if (i != g.port && g.screen == MAP)
            area(i == dest(1) ? 1 : 2, x[i] - 107, y[i] - 86, 214, 178);
    }
    if (!g.met) {
        save();
        shift(410, 197 + 3 * sin(timeSea * 2));
        rotate(-.27);
        rect(-32, 0, 64, 9, 0x492c33);
        line(-28, 0, 30, 0, gold, 2);
        dot(6, -13, 6, 6, ink);
        rect(1, -8, 10, 10, ink);
        line(7, 1, 17, -29, ink, 4);
        pennant(17, -32, 45, 0xfb3c49);
        restore();
        center("Red scarf   +1", 410, 240, 17, paper, 1);
    }
    for (int i = 0; i < 3; i++) {
        int a = (int[]){172, 395, 620}[i], b = (int[]){374, 114, 405}[i];
        rect(a - 85, b - 17, 170, 34, alpha(ink, .85));
        center(fmt("%s   %d", skill[i], fare(i, g.mask)), a, b + 6, 17,
               g.mask & (1 << i) ? sea : paper, 1);
    }
    int a = g.port, b = g.screen == SAIL ? g.target : a;
    D t = g.screen == SAIL ? clamp(phase) : 0, u = lerp(x[a], x[b], t) + 78,
      v = lerp(y[a], y[b], t) + 27;
    for (int j = 1; j < 14; j++)
        line(u - 5 * j, v + 2 + j, u - 5 * j, v + 2 - j, alpha(paper, .63 - j * .044), 3);
    ship(u, v, .19, 0, g.hp / 18.);
    fade(0, 630, 828, 90, alpha(ink, 0), 0xd0091527, 1);
    cap(fmt("SEED  %d", g.seed), 30, 691, 15, muted);
    txt(g.guest           ? "Your passenger left safely at the pier."
        : g.delivery == 1 && g.port == 2 ? "Return to Bell Island to try the delivery again."
        : !g.delivery && g.port == 1 ? "Return to Kite Cay to collect the chart."
        : g.delivery == 1 ? "Sealed chart aboard   /   Deliver at Bell Island"
        : g.delivery      ? "Chart delivered   /   Bell Island"
                          : "Sealed chart available at Kite Cay",
        228, 691, 18, paper);
    rect(822, 0, 458, 720, 0x101c34);
    line(822, 74, 822, 720, 0xdfb07b, 2);
    masthead();
    int l = route(g.port, g.target), w = 388;
    if (g.screen == MAP) {
        cap("MOORED AT", 858, 121, 16, gold);
        title(place[g.port], 856, 173, 43, paper);
        txt("Return to Lantern Harbor with two crew.", 858, 214, 19, muted);
        for (int i = 1; i <= 2; i++) {
            int d = dest(i), f = cost(d);
            btn(i, 858, 248 + (i - 1) * 94, w, place[d],
                fmt("%d watch%s   /   %s", f, f == 1 ? "" : "es",
                    f > left()              ? "Out of reach"
                    : d == 0 && !g.rival    ? "Rival at the gate"
                    : !g.spell              ? "Raider off the coast"
                    : d && g.port && !g.met ? "Survivor sighted"
                                            : "Clear passage"),
                i == 1 && f <= left());
        }
        cap("SHIP'S COMPANY", 858, 471, 16, gold);
        for (int i = 0; i < 2; i++) {
            int yy = 514 + i * 57;
            if (i < g.count) {
                Person p = g.people[g.crew[i]];
                cap(name(p), 859, yy, 21, paper);
                txt(skill[p.talent], 1086, yy, 19, sea);
            } else
                txt("Empty berth", 858, yy, 19, muted);
            line(858, yy + 15, 1246, yy + 15, 0x35435e, 1);
        }
        txt(fmt("Magic   /   %s", magic[g.spell]), 858, 645, 19, muted);
    } else {
        cap(g.screen == PLAN ? "PASSAGE TO" : "UNDER WAY", 858, 120, 17, gold);
        title(place[g.target], 855, 174, 44, paper);
        txt(fmt("From %s", place[g.port]), 858, 213, 20, muted);
        line(858, 243, 1246, 243, 0x465269, 1);
        txt(fmt("Base crossing      %d watches", base(l)), 858, 289, 21, paper);
        Str discount = "No discount";
        for (int i = 0; i < g.count; i++) {
            Person p = g.people[g.crew[i]];
            if (p.talent == l) {
                discount = fmt("−1 with %s", name(p));
                break;
            }
        }
        txt(fmt("%s      %s", skill[l], discount), 858, 329, 21, sea);
        txt(drift() ? "Rescue      +1 only if you stop" : "Rescue      No delay", 858, 369, 20,
            paper);
        line(858, 401, 1246, 401, 0x465269, 1);
        cap(fmt("PASSAGE   /   %d WATCH%s", cost(g.target), cost(g.target) == 1 ? "" : "ES"), 858,
            445, 20, gold);
        if (g.screen == PLAN) {
            txt(cost(g.target) > left()
                    ? "Too late for this crossing."
                    : fmt("%d left on arrival without delays", left() - cost(g.target)),
                858, 485, 19, muted);
            btn(1, 858, 533, w, "Set sail", 0, 1);
            btn(2, 858, 602, w, "Back to chart", 0, 0);
        } else
            btn(1, 858, 543, w, "Skip crossing", 0, 1);
    }
}
static void meeting(void) {
    horizon(0);
    int id = g.screen == RESCUE ? 3 : g.who;
    if (g.screen == PARCEL) {
        ship(456, 497, .56, 0, 1);
        tower(257, 573, 3.15, 0x151932);
        P(0x151932, 0, 588, 117, 530, 215, 536, 302, 531, 385, 586, 465, 623, 0, 638);
        for (int j = 0; j < 20; j++)
            pine(55 + randf() * 147, 564, randf() * 1.8, 0x151932);
        for (int j = 0; j < 35; j++)
            line(0, 626 + randf() * 61, randf() * 420, 630 + randf() * 58, alpha(ink, .55), 7);
    } else
        portrait(g.people[id], 340, 370, 1.53, id == 3);
    fade(0, 585, 1280, 135, alpha(ink, 0), 0xff071024, 1);
    fade(479, 0, 277, 720, alpha(ink, 0), 0xfd0b162c, 0);
    rect(756, 0, 524, 720, ink);
    masthead();
    int x = 698;
    if (g.screen == PARCEL) {
        int k = g.port == 1;
        cap(k ? "KITE CAY    /    A FAVOR" : "BELL ISLAND    /    THE KEEPER", x, 165, 18, gold);
        title(k ? "A sealed chart" : "The bell rings", x, 244, 56, paper);
        txt(k ? "“The old route is gone. Take this to the keeper"
              : "“I know that seal. Hand me the chart and I'll",
            x, 319, 22, paper);
        txt(k ? "on Bell Island before the reef claims another.”"
              : "send my best apprentice to meet you.”",
            x, 355, 22, paper);
        txt(k ? "A delivery could earn you a new crewmate."
              : "Meet the apprentice before the pier volunteer.",
            x, 428, 20, sea);
        btn(1, x, 498, 506, k ? "Take the chart" : "Deliver the chart", 0, 1);
        btn(2, x, 570, 506, "Maybe next visit", 0, 0);
    } else if (g.screen == RESCUE) {
        cap("BETWEEN THE ISLANDS    /    DISTRESS", x, 162, 17, gold);
        title("A flash of red", x, 235, 59, paper);
        txt("She waves a red scarf from a broken spar.", x, 296, 22, paper);
        txt("One watch to turn back and haul her aboard.", x, 330, 22, paper);
        if (g.count == 1 && !(g.done & (1 << (g.target - 1))))
            txt(fmt("Pier offer: %s. Home route: %s.", skill[g.people[g.target - 1].talent],
                    skill[g.target == 2 ? 2 : 0]), x, 364, 20, paper);
        else
            txt("She can travel to the next pier as a passenger.", x, 364, 21, paper);
        txt(left() ? fmt("After rescue   /   %d left. Home costs %d now.", left() - 1,
                         fare(g.target == 2 ? 2 : 0, g.mask))
                   : "No watches left to turn back.",
            x, 418, 21, left() ? sea : red);
        btn(1, x, 482, 504, "Rescue her",
            g.count == 2 ? "Full crew   /   Passenger only"
                         : "Invite her or take her ashore as a passenger",
            1);
        btn(2, x, 580, 504, "Hold course", 0, 0);
    } else {
        Person p = g.people[id];
        cap(fmt("%s    /    %s", via[id], world[p.origin].port), x, 156, 20, gold);
        title(name(p), x - 3, 236, 71, paper);
        txt(fmt("“%s”", lines[p.line]), x, 294, 21, paper);
        line(x, 335, 1207, 335, 0x525269, 1);
        oval(x + 23, 381, 16, 16);
        stroke(gold, 3);
        oval(x + 34, 369, 13, 13);
        stroke(sea, 3);
        cap(skill[p.talent], x + 68, 386, 26, sea);
        int duplicate = !!(g.mask & (1 << p.talent));
        txt(fmt("%s   /   %s", duplicate ? "Already aboard" : "Save 1 watch", lane[p.talent]),
            x, 426, 20, paper);
        int home = g.target == 2 ? 2 : 0;
        int now = fare(home, g.mask);
        int next = fare(home, g.mask | (1 << p.talent));
        txt(g.count == 2 ? "Full crew. Your two sailors keep their berths."
                         : fmt("Trip home   /   %d now, %d with %s", now, next, name(p)),
            x, 460, 18, next < now && g.count < 2 ? sea : muted);
        btn(1, x, 492, 506, g.count == 2 ? "Both berths filled" : fmt("Invite %s", name(p)), 0, 1);
        btn(2, x, 565, 506, id == 3 ? "Take ashore as a passenger" : "Pass on this offer", 0, 0);
        txt("Passed offers expire. Invitations cost no time.", x, 669, 18, muted);
    }
}
static void meter(int x, int value, int max, Str title, U c) {
    cap(title, x, 54, 23, paper);
    cap(fmt("%d / %d", value, max), x + 238, 54, 19, c);
    rect(x, 69, 316, 12, 0x445470);
    rect(x, 69, 316. * value / max, 12, c);
}
static void battle(void) {
    horizon(g.rival);
    ship(299, 438, .87, 0, g.hp / 18.);
    ship(980, 435, .73 + .18 * g.rival, 1, (D)g.foe / enemyMax());
    fade(0, 0, 1280, 151, 0xfa060d24, alpha(ink, 0), 1);
    meter(36, g.hp, 18, "Nightjar", sea);
    meter(846, g.foe, enemyMax(), g.rival ? "The Widow" : "Reef Raider", red);
    rect(449, 26, 365, 86, 0xee101c34);
    frame(449, 26, 365, 86, 0xc79973);
    center(fmt("%s    /    %d incoming", ((Str[]){"OPEN", "VOLLEY", "GUARD", "CANNON"})[intent()],
               threat()),
           631, 61, 23, intent() == VOLLEY ? red : gold, 1);
    center(((Str[]){"Broadside deals 2 extra", "Chain shot cancels this attack",
                    "Blocks 4 from a broadside", "Brace to absorb the hit"})[intent()],
           631, 91, 18, paper, 0);
    if (fx) {
        D a = phase;
        if (g.move == 4 && g.spell == 1) {
            // A forked bolt, its corona and a shower of sparks.
            for (int k = 0; k < 3; k++) {
                rng = 42 + (int)(a * 6);
                begin();
                M(881, 92);
                for (int i = 1; i < 17; i++)
                    L(888 + i * 6 + (randf() - .5) * 58, 92 + i * 17);
                stroke(k == 0   ? 0x4784adff
                       : k == 1 ? 0x8597c2ff
                                : 0xeeffff,
                       k == 0   ? 31
                       : k == 1 ? 14
                                : 4);
            }
            for (int i = 0; i < 34; i++) {
                D t = randf() * 6.28, r = (40 + 96 * randf()) * a;
                line(978 + cos(t) * r, 366 + sin(t) * r, 978 + cos(t) * r * 1.22,
                     366 + sin(t) * r * 1.22, sea, 2);
            }
            glow(982, 361, 140, 0xb6edff);
        } else if (g.move != 2 && g.move != 4) {
            for (int i = 0; i < 4; i++) {
                D t = clamp(a * 1.7 - i * .06);
                D x = lerp(339, 973, t), y = 383 - sin(t * 3.14) * (83 + i * 32);
                glow(x, y, 30, 0xff9836);
                dot(x, y, 7, 5, paper);
            }
        }
        if (g.taken && a > .32) {
            D t = (a - .32) * 1.5;
            glow(951 - t * 658, 392 - 74 * sin(t * 3.14), 33, red);
        }
        if (g.move == 4 && g.spell == 2) {
            for (int i = 0; i < 5; i++) {
                D t = a + i * .2;
                if (t > 1)
                    t -= 1;
                oval(291, 437 - 260 * t, 207 - 90 * t, 42);
                stroke(alpha(sea, 1 - t), 9 - 6 * t);
            }
            for (int i = 0; i < 36; i++) {
                D u = randf() * 380 + 94;
                diamond(u, 430 - randf() * 265 * a, 1 + randf() * 4, sea);
            }
        }
        if (g.block || g.move == 2 || (g.move == 4 && g.spell == 2)) {
            oval(291, 325, 209, 177);
            fill(alpha(sea, .18));
            oval(291, 325, 209, 177);
            stroke(sea, 5);
        }
        if (g.damage && a > .47) {
            glow(978, 380, 100, red);
            dot(811, 302 - a * 70, 45, 33, alpha(ink, .9));
            center(fmt("−%d", g.damage), 811, 314 - a * 70, 37, paper, 1);
        }
    }
    fade(0, 442, 1280, 41, alpha(ink, 0), ink, 1);
    rect(0, 483, 1280, 237, ink);
    if (g.turn >= 11)
        cap("The storm builds. Incoming fire rises by 3 each round.", 34, 514, 18, red);
    else if (g.turn)
        cap(fmt("Last exchange     %d dealt     /     %d blocked     /     %d taken     /     %d "
                "healed",
                g.damage, g.block, g.taken, g.heal),
            34, 514, 18, paper);
    else
        cap(g.rival ? "The harbor chain is up. Break through to get home."
                    : "Keep your hull intact. Damage carries into the next fight.",
            34, 514, 19, paper);
    cap(g.spell ? fmt("MAGIC    %d / 3", g.charge) : "MAGIC    /    LOCKED", 947, 514, 17, gold);
    for (int i = 1; i <= 4; i++) {
        Result r = preview(i);
        Str sub = fmt("Deal %d    /    Take %d", g.foe - r.foe, g.hp + r.healed - r.hp);
        if (i == 3 && g.cool)
            sub = fmt("Ready in %d round%s", g.cool, g.cool == 1 ? "" : "s");
        if (i == 4)
            sub = !g.spell       ? "Win to learn a spell"
                  : !legal(4)    ? "Requires 3 charge"
                  : g.spell == 1 ? sub
                                 : fmt("Heal %d    /    Take 0", r.healed);
        if (legal(i) && !r.hp)
            sub = fmt("Deal %d    /    Sinks you", g.foe - r.foe);
        btn(i, 34 + 306 * (i - 1), 543, 294,
            i == 1    ? "Broadside"
            : i == 2  ? "Brace"
            : i == 3  ? "Chain shot"
            : g.spell ? magic[g.spell]
                      : "Sea magic",
            sub, 0);
        txt(i == 1   ? g.riposte ? "Primed   /   +3 damage"
                       : g.spell ? "5 damage   /   +1 charge"
                                 : "5 damage   /   +2 on open"
            : i == 2 ? g.spell ? "Block 7   /   +2 charge" : "Block up to 7 damage"
                     : "",
            36 + 306 * (i - 1), 654, 17, muted);
    }
    txt("Prime next broadside", 342, 681, 17, sea);
    txt("Pierce guard or stop volley", 648, 654, 17, muted);
    txt("Two rounds to reload", 648, 681, 17, muted);
    txt(g.spell == 1   ? "12 piercing damage"
        : g.spell == 2 ? "Heal 8 and block all"
                       : "Combat costs no watches",
        954, 654, 17, muted);
    if (g.spell)
        txt("Cast for 3 charge", 954, 681, 17, gold);
    txt("Strike first. A kill stops fire.", 36, 681, 17, gold);
}
static void learn(void) {
    horizon(0);
    ship(630, 439, .8, 0, g.hp / 18.);
    fade(0, 0, 1280, 198, 0xdd091127, alpha(ink, 0), 1);
    center("The raider falls", 640, 85, 58, paper, 2);
    center(fmt("Hull   %d / 18     •     A drowned voice offers one spell for the return.", g.hp),
           640, 134, 22, paper, 0);
    fade(0, 419, 1280, 301, alpha(ink, 0), 0xff0a162b, 1);
    btn(1, 175, 513, 448, "Stormcall", "Strike for 12 through any guard.", 0);
    btn(2, 657, 513, 448, "Sheltering Tide", "Restore up to 8 hull and block all fire.", 0);
    center("Cast at 3 charge. Earn 1 per attack or 2 when bracing.", 640, 658, 21, paper, 0);
}
static void ending(void) {
    horizon(1);
    if (g.result == SUNK) {
        save();
        box(0, 0, 1280, 492);
        clip();
        shift(891, 571);
        rotate(.28);
        ship(0, 0, .91, 0, 0);
        restore();
        fade(0, 455, 1280, 42, alpha(0x062242, 0), alpha(0x122547, .88), 1);
    } else
        ship(906, 475, .89, 0, g.hp / 18.);
    fade(0, 0, 880, 720, 0xfa081329, alpha(ink, 0), 0);
    fade(0, 483, 1280, 237, alpha(ink, 0), 0xf9081329, 1);
    cap(fmt("NIGHTJAR     /     WATCH  %d OF 8", g.spent), 68, 100, 18, gold);
    title(((Str[]){"Home by moonrise", "Lost at sea", "The lights go out",
                   "Against the tide"})[g.result],
          63, 185, 63, paper);
    txt(((Str[]){"Two hands on deck as the harbor chain rises.",
                 "Your hull gave way under enemy fire.",
                 "The last watch passed before you made it.",
                 "Too little time left for another crossing."})[g.result],
        68, 238, 22, paper);
    for (int i = 0; i < g.count; i++) {
        int id = g.crew[i], y = 330 + 138 * i;
        Person p = g.people[id];
        save();
        oval(118, y, 54, 54);
        clip();
        rect(60, y - 56, 125, 124, 0x465269);
        portrait(p, 118, y, .39, id == 3);
        restore();
        oval(118, y, 54, 54);
        stroke(gold, 2);
        title(fmt("%s   /   %s", name(p), world[p.origin].port), 197, y - 4, 32, paper);
        txt(fmt("%s   •   %s", skill[p.talent], via[id]), 198, y + 32, 20, sea);
    }
    btn(1, 68, 565, 282, "Same seed", 0, 1);
    btn(2, 366, 565, 282, "New voyage", 0, 0);
    cap(fmt("SEED   %d", g.seed), 70, 676, 17, gold);
    txt(fmt("Log   %s%s", used > 78 ? "…" : "", logbook + high(0, used - 78)), 340, 676, 17, muted);
}
static void render(void) {
    nb = 0;
    State after = g;
    if (fx) {
        g = before;
        g.move = after.move;
        g.damage = after.damage;
        g.taken = after.taken;
        g.block = after.block;
    }
    switch (g.screen) {
    case TITLE:
        start();
        break;
    case MAP:
    case PLAN:
    case SAIL:
        map();
        break;
    case OFFER:
    case RESCUE:
    case PARCEL:
        meeting();
        break;
    case FIGHT:
        battle();
        break;
    case LEARN:
        learn();
        break;
    case END:
        ending();
        break;
    }
    if (fx) {
        g = after;
        nb = 0;
        rect(0, 478, 1280, 242, ink);
        center(fmt("%d dealt     /     %d blocked     /     %d taken     /     %d healed", g.damage,
                   g.block, g.taken, g.heal),
               640, 559, 24, paper, 1);
        center("Space or click to skip", 640, 633, 19, gold, 0);
        area(8, 0, 0, 1280, 720);
    }
    if (g.screen != FIGHT && !fx)
        toggle();
    else {
        rect(1177, 29, 76, 51, ink);
        center(motion ? "M  on" : "M  off", 1215, 60, 16, gold, 1);
        area(9, 1177, 29, 76, 51);
    }
}
static void input(int k) {
    if (k == 9) {
        changed();
        motion = !motion;
        if (!motion) {
            fx = 0;
            if (g.screen == SAIL)
                act(1);
        }
        return;
    }
    if (fx) {
        if (k == 8) {
            changed();
            fx = 0;
        }
        return;
    }
    if (k == 8 && g.screen == SAIL)
        k = 1;
    if (!legal(k))
        return;
    changed();
    before = g;
    act(k);
    phase = 0;
    if (before.screen == FIGHT && motion)
        fx = 1;
    if (g.screen == SAIL && !motion)
        act(1);
}
static void tick(D delta) {
    if (!motion)
        return;
    timeSea += delta;
    phase += delta * (fx ? 1.38 : .7);
    if (phase >= 1 && (fx || g.screen == SAIL)) {
        changed();
        fx = 0;
        if (g.screen == SAIL)
            act(1);
    }
}
