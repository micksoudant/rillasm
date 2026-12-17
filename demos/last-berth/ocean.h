static State savedVoyage;
static int checkpoint;
static int deck, roam, paused, controls, pointerKey, autoPilot;
static D accumulator;
static Vessel skipper;
static Vec destination;
static int ticks;
static Vec camera;
static D zoom, cy;
static D depth(Vec a) { return zoom / limit(1 - (a.y - camera.y) * zoom * .00148, .39, 9); }
static Vec project(Vec a) {
    D z = depth(a);
    return (Vec){640 + (a.x - camera.x) * z, cy + (a.y - camera.y) * z * .53};
}
static void panel(int k, int x, int y, int w, int h, Str text, int lit) {
    rect(x, y, w, h, lit ? 0xffd697 : 0xe60b1831);
    frame(x, y, w, h, hot == k ? sea : lit ? paper : 0x9a927f);
    center(text, x + w * .5, y + h * .5 + 6, 17, lit ? ink : paper, 1);
    area(k, x, y, w, h);
}
static void pathPoint(Vec v, int start) {
    if (start)
        M(v.x, v.y);
    else
        L(v.x, v.y);
}
static void joinVec(Vec a, Vec b, U c, D w) { line(a.x, a.y, b.x, b.y, c, w); }
static Vec orient(D angle, D fore, D across, D height) {
    return (Vec){cos(angle) * fore - sin(angle) * across,
                 (sin(angle) * fore + cos(angle) * across) * .53 - height};
}
static void wake(Vessel *v) {
    Vec last = {0};
    for (int i = 1; i < 63; i++) {
        Vec p = v->trail[(v->tail + i) % 64], b = v->trail[(v->tail + i - 1) % 64];
        D z = depth(p);
        Vec rel = unit(sub(b, p)), side = (Vec){rel.y, -rel.x};
        Vec a = project(p);
        if (i > 1)
            joinVec(last, a, alpha(0x74f4e3, (64 - i) * .005), z * 31);
        last = a;
        for (int k = -1; k <= 1; k += 2) {
            Vec q = project(add(p, mul(side, k * (13 + i * 1.12 + randf() * 8))));
            dot(q.x, q.y, (6 + randf() * 10) * z, (1 + randf() * 3) * z,
                alpha(0xdbfffc, (64 - i) * .011));
        }
    }
}
static void sailingShip(Vessel *v, int enemy, D life) {
    Vec screen = project(v->pos);
    D z = depth(v->pos), a = v->angle;
    U edge = enemy ? 0xee8973 : 0xffc475, wood = 0x251d35, cloth = enemy ? 0x842240 : 0xca3540;
    save();
    shift(screen.x, screen.y);
    scale(z, z);
    rng = 413;
    // Broken reflections underneath the keel.
    for (int i = 0; i < 60; i++) {
        D q = randf() * 107;
        dot(randf() * 80 - 40, q, randf() * 46, randf() * 3,
            alpha(i % 3 ? ink : edge, .41 * (1 - q / 108)));
    }
    dot(0, 0, absd(cos(a)) * 62 + 36, absd(sin(a)) * 29 + 17, alpha(ink, .55));
    shift(0, 2.4 * sin(timeSea * 2.35 + enemy));
    rotate(.022 * sin(timeSea * 1.82) + v->rudder * .04);
#define O(u, b, h) orient(a, u, b, h)
    for (int band = 0; band <= 8; band++) {
        D f = band / 8., r = .84 + f * .16;
        begin();
        for (int i = 0; i < 48; i++) {
            D t = i * TAU / 48;
            pathPoint(
                O(r * cos(t) * 98, r * sin(t) * (32 - cos(t) * 11), f * (25 + 9 * cos(t) * cos(t))),
                !i);
        }
        fill(band == 8 ? 0xb8674a : band == 4 || band == 7 ? edge : band < 4 ? wood : 0x543044);
    }
    for (int i = -4; i <= 4; i++)
        joinVec(O(-68, 5 * i, 33), O(69, 3 * i, 32), 0x6f3a38, 1.3);
    for (int j = -1; j < 2; j += 2) {
        for (int i = -3; i <= 3; i++) {
            D b = 31 - i * 2;
            Vec tip = O(i * 18, j * (b + 5), 32);
            joinVec(O(i * 18, j * (b - 10), 30), tip, wood, 5);
            dot(tip.x, tip.y, 2.6, 2.2, edge);
        }
    }
    joinVec(O(73, 0, 28), O(129, 0, 56), wood, 4);
    joinVec(O(-12, 0, 20), O(-12, 0, 197), wood, 5);
    joinVec(O(-12, 0, 194), O(126, 0, 54), wood, 1.2);
    for (int j = -1; j < 2; j += 2)
        joinVec(O(-12, 0, 187), O(-84, j * 19, 34), wood, 1.1);
    if (enemy)
        joinVec(O(-71, 0, 33), O(-71, 0, 147), wood, 4);
    // The jib swings on the forestay. The mainsail rotates across the wind.
    D breeze = sin(timeSea * 3.1 + v->angle);
    for (int j = 0; j < 2; j++) {
        D h = j ? 168 : 184, l = j ? 111 : -88;
        D billow = j ? 14 : 35;
        D across = j ? -sin(a) * 20 : 52 * sin(a) + v->rudder * 8;
        for (int i = 0; i < 11; i++) {
            D f = i / 11., t = (i + 1) / 11.;
            Vec A = O(-12 + l * f, across * f, h - (h - 64) * f),
                B = O(-12 + l * t, across * t, h - (h - 64) * t);
            Vec u = O(-12 + l * t, across * t, 49 + 15 * t - 5 * sin(t * 3.14)),
                w = O(-12 + l * f, across * f, 49 + 15 * f - 5 * sin(f * 3.14));
            D f1 = (billow + breeze * 5) * (1 - t), f2 = (billow + breeze * 5) * (1 - f);
            begin();
            pathPoint(A, 1);
            pathPoint(B, 0);
            C(B.x + f1, B.y + 8, u.x + f1, u.y - 9, u.x, u.y);
            pathPoint(w, 0);
            C(w.x + f2, w.y - 9, A.x + f2, A.y + 8, A.x, A.y);
            gradient(i == 0  ? cloth
                     : enemy ? 0xb63752
                             : 0xffedb5,
                     i == 0  ? cloth
                     : enemy ? 0x491937
                             : 0xe28a59,
                     A.x, A.y, w.x, w.y);
            begin();
            pathPoint(B, 1);
            C(B.x + f1, B.y + 8, u.x + f1, u.y - 9, u.x, u.y);
            stroke(alpha(wood, .26), .8);
            joinVec(u, w, cloth, 5);
        }
    }
    // Sail insignia and pennants.
    Vec mast = O(-12, 0, 196);
    pennant(mast.x, mast.y, 74, cloth);
    if (enemy) {
        Vec tip = O(-71, 0, 144);
        pennant(tip.x, tip.y, 58, edge);
    }
    Vec stern = O(-89, 0, 43);
    glow(stern.x, stern.y, 19, 0xf77226);
    dot(stern.x, stern.y, 3, 5, gold);
    for (int i = 0; i < 85; i++) {
        D f = randf(), d = (i % 2 ? 1 : -1) * randf() * 33;
        Vec b = O(103 - 206 * f, d, randf() * 4);
        dot(b.x, b.y, randf() * 9, randf() * 2.2, alpha(0xc9fffa, .28 + randf() * .51));
        if (i % 3 == 0) {
            b = O(86 + randf() * 24, d, randf() * 21 * clamp(v->speed / 110));
            dot(b.x, b.y, 1.5, 1.7, paper);
        }
    }
    if (life < .52) {
        for (int i = 0; i < 19; i++) {
            D b = randf() * 75;
            dot(stern.x - b * .5, stern.y - b, 5 + b * .14, 8, alpha(ink, .52 - b * .006));
            if (life < .26)
                dot(stern.x + randf() * 18, stern.y - b * .26, 5, 9, 0xff682f);
        }
    }
#undef O
    restore();
}
static void seaSurface(int night) {
    horizon(night ? 5 : 4);
    // Foam crests are anchored in the same world as the boat.
    rng = 181;
    D gx = __builtin_floor(camera.x / 128) * 128, gy = __builtin_floor(camera.y / 84) * 84;
    for (int i = -22; i < 10; i++)
        for (int j = -13; j <= 13; j++) {
            Vec v = {gx + j * 128, gy + i * 84};
            D n = noise(v.x / 128, v.y / 84);
            v.x += n * 128 + 11 * sin(timeSea + n * 102);
            v.y += n * 67;
            Vec p = project(v);
            if (p.x < -113 || p.x > 1380 || p.y < 248 || p.y > 725)
                continue;
            D z = depth(v), w = z * (23 + n * 44);
            begin();
            M(p.x, p.y);
            C(p.x + w * .4, p.y + 5 * z, p.x + w * .55, p.y - 7 * z, p.x + w, p.y);
            stroke(alpha(night ? 0x9adaff : 0x99fbe9, .11 + .11 * sin(n * 72 + timeSea * 2)),
                   1.6 * z);
        }
}
static void outcrop(Vec point, U seed, int harbor) {
    D z = depth(point);
    Vec a = project(point);
    if (a.x < -290 || a.x > 1570 || a.y > 850 || a.y < 224)
        return;
    save();
    shift(a.x, a.y);
    scale(z, z);
    rng = seed;
    dot(0, 1, 152, 42, alpha(0x5afde4, .38));
    dot(0, 0, 124, 31, 0xb5e1c4);
    for (int i = 0; i < 32; i++) {
        D x = randf() * 209 - 102, y = randf() * 22 - 15;
        D high = randf() * (1 - absd(x) / 155) * (harbor ? 92 : 69);
        P(0x293456, x - 20, y, x - 9, y - high, x + 12, y - high * .79, x + 24, y);
        P(0x6a5873, x - 19, y, x - 10, y - high, x + 3, y - high * .91, x - 8, y);
        if (i % 2)
            pine(x, y - high * .54, .5 + randf() * .65, 0x184558);
    }
    if (harbor) {
        tower(0, -29, 1, ink);
        tower(53, -15, .57, ink);
    }
    for (int i = 0; i < 27; i++)
        dot(randf() * 240 - 120, randf() * 22 + 13, randf() * 22, 2, alpha(0xd0ffff, .78));
    restore();
}
static void launchSea(int freeMode) {
    roam = freeMode;
    ticks = controls = 0;
    autoPilot = !roam;
    spawnBoat(&skipper, (Vec){0, 0}, -.57, 74);
    destination = (Vec){1410 + 200 * g.paid, -852};
}
static Vec freeAim;
static int steering;
static void travelTick(void) {
    ticks++;
    D turn = !!(controls & 2) - !!(controls & 1);
    if (autoPilot)
        turn = steer(&skipper, destination);
    else if (steering) {
        turn = steer(&skipper, freeAim);
        if (length(sub(freeAim, skipper.pos)) < 80)
            steering = 0;
    }
    D speed = (controls & 4 ? 183 : controls & 8 ? 0 : 106) * (1 + .26 * cos(skipper.angle + .67));
    sailStep(&skipper, turn, speed, ticks);
    D x = __builtin_floor(skipper.pos.x / 1250), y = __builtin_floor(skipper.pos.y / 1000);
    for (int i = -1; i <= 1; i++)
        for (int j = -1; j <= 1; j++) {
            D n = noise(x + j + 4, y + i + 2);
            Vec p = {(x + j) * 1250 + 149 + n * 745, (y + i) * 1000 + 160 + n * 623};
            Vec gap = sub(skipper.pos, p);
            if ((roam || mag(p.y + p.x * .47) > 368) && length(p) > 300 && length(gap) < 187) {
                skipper.pos = add(p, mul(unit(gap), 188));
                skipper.speed *= .65;
                skipper.angle += .018;
            }
        }
    if (!roam && length(sub(destination, skipper.pos)) < 199) {
        act(1);
        controls = 0;
    }
}
static void helmPads(void) {
    panel(10, 24, 629, 75, 60, "A   ‹", controls & 1);
    panel(11, 107, 629, 75, 60, "D   ›", controls & 2);
    panel(12, 191, 629, 105, 60, "W   Full", controls & 4);
    panel(13, 305, 629, 106, 60, "S   Reef", controls & 8);
}
static void passage(void) {
    camera = skipper.pos;
    cy = 513;
    zoom = 1.28;
    seaSurface(!roam && !g.target);
    D x = __builtin_floor(camera.x / 1250), y = __builtin_floor(camera.y / 1000);
    for (int i = -4; i <= 1; i++)
        for (int j = -3; j <= 3; j++) {
            D n = noise(x + j + 4, y + i + 2);
            Vec p = {(x + j) * 1250 + 149 + n * 745, (y + i) * 1000 + 160 + n * 623};
            if ((roam || mag(p.y + p.x * .47) > 368) && length(p) > 300)
                outcrop(p, n * 43254, 0);
        }
    if (!roam)
        outcrop(destination, 844, 1);
    wake(&skipper);
    sailingShip(&skipper, 0, g.hp / 18.);
    paintWash();
    fade(0, 0, 1280, 146, 0xf30a1326, alpha(ink, 0), 1);
    title(roam ? "Free sailing" : place[g.target], 32, 55, 36, paper);
    cap(fmt("%d knots    /    %s", (int)(skipper.speed / 11),
            autoPilot ? "Following course" : "Manual helm"),
        34, 90, 18, sea);
    if (!roam) {
        Vec v = sub(destination, skipper.pos), d = unit(v);
        center(fmt("%d m to port", (int)length(v)), 638, 49, 21, gold, 1);
        save();
        shift(642, 86);
        rotate(0);
        P(gold, 21 * d.x, 21 * d.y, -10 * d.x - 10 * d.y, -10 * d.y + 10 * d.x, -5 * d.x, -5 * d.y,
          -10 * d.x + 10 * d.y, -10 * d.y - 10 * d.x);
        restore();
    }
    fade(0, 544, 1280, 176, alpha(ink, 0), 0xf2071129, 1);
    helmPads();
    txt("Steer with A / D or click the water. Wind blows northeast.", 26, 605, 18, paper);
    panel(3, 817, 629, 180, 60, "3    Walk deck", 0);
    panel(1, 1009, 629, 248, 60, roam ? "1    Return to chart" : "1    Skip passage", 1);
    if (roam)
        panel(2, 572, 629, 230, 60, "2    Practice battle", 0);
    else
        panel(2, 572, 629, 230, 60, autoPilot ? "2    Take the helm" : "2    Resume course", 0);
}
static void combat(void) {
    Duel *f = &fight;
    Vessel *p = &f->boat, *e = &f->enemy;
    Vec d = sub(e->pos, p->pos);
    camera = mul(add(e->pos, p->pos), .5);
    cy = 431;
    zoom = limit(625 / (length(d) + 110), .12, .99);
    zoom = limit(383 / (mag(d.y) + 1), .06, zoom);
    cy = 405;
    seaSurface(g.rival);
    for (int j = -1; j < 2; j += 2) {
        Vec a = project(p->pos);
        begin();
        M(a.x, a.y);
        for (int i = -18; i <= 18; i++) {
            Vec b = project(add(p->pos, mul(direction(p->angle + j * 1.571 + i * .05), 560)));
            L(b.x, b.y);
        }
        L(a.x, a.y);
        fill(alpha(inArc() ? sea : gold, .115));
        for (int i = -1; i < 2; i += 2) {
            Vec b = project(add(p->pos, mul(direction(p->angle + j * 1.571 + i * .9), 560)));
            joinVec(a, b, alpha(ink, .86), 6.5);
            joinVec(a, b, inArc() ? sea : gold, 3.2);
        }
    }
    Vec you = project(p->pos), foe = project(e->pos), aim = project(f->aim);
    wake(p);
    wake(e);
    for (int i = 0; i < 2; i++) {
        int id = (p->pos.y < e->pos.y) == i;
        sailingShip(id ? e : p, id, id ? (D)g.foe / enemyMax() : g.hp / 18.);
    }
    if (f->warning && g.rival && f->salvo % 2) {
        for (int i = -1; i <= 1; i += 2) {
            Vec v = project(add(f->aim, mul(f->spread, i)));
            oval(v.x, v.y, 81 * zoom, 44 * zoom);
            fill(alpha(red, .38));
            oval(v.x, v.y, 81 * zoom, 44 * zoom);
            stroke(red, 2);
        }
    }
    if (f->warning) {
        D r = depth(f->aim) * 82;
        oval(aim.x, aim.y, r, r * .53);
        fill(alpha(0xff372a, .36));
        oval(aim.x, aim.y, r, r * .53);
        stroke(red, 3);
        joinVec(foe, aim, alpha(red, .76), 2);
    }
    if (f->ward) {
        D r = depth(p->pos) * 111;
        oval(you.x, you.y - 51, r, r * .92);
        fill(alpha(sea, .17));
        oval(you.x, you.y - 51, r, r * .92);
        stroke(sea, 3);
        if (f->tideFx)
            for (int j = 0; j < 4; j++) {
                oval(you.x, you.y - j * 35, r - j * 9, r * .21);
                stroke(alpha(sea, .68), 5);
            }
    }
    if (f->stormFx) {
        rng = f->stormFx / 7;
        begin();
        M(foe.x - 39, 90);
        for (int i = 1; i <= 13; i++)
            L(foe.x + randf() * 63 - 31, 90 + (foe.y - 105) * i / 13);
        stroke(0xc9faff, 6);
        glow(foe.x, foe.y - 29, 112, sea);
    }
    for (int i = 0; i < 12; i++) {
        Shot s = f->shots[i];
        if (!s.life || s.type == 4)
            continue;
        D t = (D)s.age / s.life;
        Vec a = project(add(s.from, mul(sub(s.to, s.from), t)));
        a.y -= 34 + 88 * sin(t * 3.14159);
        if (!s.type) {
            Vec impact = project(s.to);
            D r = depth(s.to) * 82;
            oval(impact.x, impact.y, r, r * .53);
            stroke(red, 4);
        }
        int n = s.type == 3 ? 1 : 3;
        for (int k = 0; k < n; k++) {
            D x = a.x + k * 13, y = a.y - 12 * k;
            glow(x, y, 23, s.type == 3 ? sea : 0xff7629);
            dot(x, y, 6, 6, s.type == 3 ? sea : paper);
        }
    }
    if (f->damageFx || f->hitFx) {
        Vec v = f->damageFx ? you : foe;
        glow(v.x, v.y - 42, 82, 0xff783a);
        for (int j = 0; j < 31; j++)
            dot(v.x + randf() * 98 - 49, v.y - randf() * 102, 2, 4, gold);
    }
    paintWash();
    fade(0, 0, 1280, 145, 0xf0081226, alpha(ink, 0), 1);
    meter(29, g.hp, 18, "Nightjar", sea);
    meter(839, g.foe, enemyMax(), g.rival ? "The Widow" : "Reef Raider", red);
    rect(393, 15, 402, 76, 0xe90a1731);
    center(f->warning ? (f->ward >= f->fire+39 ? "Guard up" : !available(2) ? "Turn to dodge incoming fire"
                          : g.rival && f->salvo % 2 ? "Scatter volley! Brace now"
                                                  : "Incoming fire! Turn or brace")
           : f->slow  ? "Enemy rigging tangled"
           : inArc()  ? "Broadside lined up"
                      : "Turn your side to the enemy",
           594, 46, 22, f->warning ? red : paper, 1);
    center(fmt("%d m     /     %s", (int)length(d),
               f->warning ? (available(3) ? "Chain shot interrupts" : "Change course to evade")
               : inArc()  ? (available(1) ? "Fire cannons now" : "Cannons reloading")
                          : "Align the gold arcs"),
           594, 74, 16, gold, 0);
    fade(0, 501, 1280, 219, alpha(ink, 0), 0xff071125, 1);
    rect(0, 606, 1280, 114, 0xf7091328);
    if (f->notice) {
        Str msg[] = {"",
                     "Braced against fire",
                     "Tide restored hull",
                     "Shot evaded",
                     "Blocked!",
                     "Hull struck",
                     "Shot fell wide",
                     "Volley interrupted",
                     "Rigging tangled",
                     "Storm strike",
                     "Direct hit",
                     "Turn broadside to fire",
                     "Weapon unavailable"};
        rect(468, 507, 344, 39, 0xde0d192e);
        center(msg[f->note], 640, 534, 20, paper, 1);
    }
    cap("STEER     /     HOLD TO TURN", 26, 597, 16, gold);
    helmPads();
    for (int i = 1; i <= 4; i++) {
        int x = 430 + (i - 1) * 207;
        Str action = i == 1    ? "Cannons"
                     : i == 2  ? "Brace"
                     : i == 3  ? "Chain shot"
                     : g.spell ? magic[g.spell]
                               : "Sea magic";
        panel(i, x, 625, 198, 45, fmt("%d   %s", i, action), available(i) && i != 2);
        Str detail = f->cd[i - 1] ? fmt("Reload   %d s", (f->cd[i - 1] + 59) / 60)
                     : i == 1     ? (inArc() ? "6 damage   /   Space" : "Outside firing arc")
                     : i == 2     ? "Ward for 2.1 s"
                     : i == 3     ? "Swivel   /   Slow"
                     : !g.spell   ? "Win to learn"
                                  : fmt("%d / 3 charge", g.charge);
        center(detail, x + 99, 698, 16, muted, 0);
    }
    cap(g.spell ? "Hits and blocks charge magic." : "Sail past her. Fire when the arcs turn green.",
        432, 597, 17, paper);
    if (training) {
        cap("5   Exit drill", 989, 597, 16, gold);
        area(5, 970, 553, 145, 60);
    }
    cap("P    Pause", 1141, 597, 16, gold);
    area(14, 1110, 552, 160, 63);
    if (paused) {
        rect(0, 0, 1280, 720, 0xcd06122a);
        nb = 0;
        center("Hold fire", 640, 213, 62, paper, 2);
        center("Turn with A and D. W sets full sail. S reefs it for a tighter pass.", 640, 296, 22,
               paper, 0);
        center("Keep your target between the green lines. Fire with Space or 1.", 640, 341, 22,
               paper, 0);
        center("Dodge red circles, brace with 2 or use 3 to cut their rigging.", 640, 386, 22,
               paper, 0);
        center("Use 4 to cast a learned spell after three hits or blocks.", 640, 431, 22, paper, 0);
        panel(14, 493, 503, 294, 57, "P    Resume battle", 1);
    }
}
