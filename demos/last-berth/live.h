// Fixed 60 Hz naval simulation. Angles increase clockwise, in radians.
typedef double D;
extern D sin(D), cos(D);
typedef struct {
    D x, y;
} Vec;
static Vec add(Vec a, Vec b) { return (Vec){a.x + b.x, a.y + b.y}; }
static Vec mul(Vec a, D s) { return (Vec){a.x * s, a.y * s}; }
static Vec sub(Vec a, Vec b) { return add(a, mul(b, -1)); }
static D length(Vec a) { return __builtin_sqrt(a.x * a.x + a.y * a.y); }
static D dotv(Vec a, Vec b) { return a.x * b.x + a.y * b.y; }
static Vec direction(D a) { return (Vec){cos(a), sin(a)}; }
static D limit(D x, D a, D b) { return x < a ? a : x > b ? b : x; }
static D mag(D a) { return a < 0 ? -a : a; }
static Vec unit(Vec a) {
    D l = length(a);
    return mul(a, 1 / (l > .001 ? l : 1));
}
typedef struct {
    Vec pos;
    D angle, speed, rudder;
    Vec trail[64];
    int tail;
} Vessel;
typedef struct {
    Vec from, to;
    int age, life, type, power;
} Shot;
typedef struct {
    Vessel boat, enemy;
    Shot shots[12];
    int frames, keys, cd[4], ward, slow, fire, salvo, warning, damageFx, hitFx, stormFx, tideFx;
    int note, notice;
    Vec aim, spread;
} Duel;
static Duel fight;
static Vec velocity(Vessel v) { return mul(direction(v.angle), v.speed); }
static void spawnBoat(Vessel *v, Vec p, D heading, D speed) {
    *v = (Vessel){.pos = p, .angle = heading, .speed = speed};
    for (int i = 0; i < 64; i++)
        v->trail[i] = sub(p, mul(velocity(*v), i / 20.));
}
static void sailStep(Vessel *v, D rudder, D speed, int frame) {
    v->rudder += .09 * (rudder - v->rudder);
    v->angle += v->rudder * .023;
    v->speed += (speed - v->speed) * .021;
    v->pos = add(v->pos, mul(velocity(*v), 1. / 60));
    if (!(frame % 3)) {
        v->tail = (v->tail + 63) % 64;
        v->trail[v->tail] = v->pos;
    }
}
static D steer(Vessel *v, Vec target) {
    Vec f = direction(v->angle), d = unit(sub(target, v->pos));
    D cross = f.x * d.y - f.y * d.x;
    return dotv(f, d) < 0 ? (cross < 0 ? -1 : 1) : limit(cross * 3, -1, 1);
}
static void beginDuel(void) {
    fight = (Duel){.fire = 300};
    spawnBoat(&fight.boat, (Vec){-315, 152}, 0, 73);
    spawnBoat(&fight.enemy, (Vec){315, -152}, 3.14159265, 66);
}
static int inArc(void) {
    Vec d = sub(fight.enemy.pos, fight.boat.pos);
    return length(d) < 690 && mag(dotv(unit(d), direction(fight.boat.angle))) < .79;
}
static int available(int k) {
    if (k < 1 || k > 4 || fight.cd[k - 1])
        return 0;
    if (k == 1)
        return inArc();
    if (k == 3)
        return length(sub(fight.enemy.pos, fight.boat.pos)) < 870;
    return k != 4 || (g.spell && g.charge >= 3);
}
static void message(int n) {
    fight.note = n;
    fight.notice = 89;
}
static void projectile(Vec start, Vec end, int flight, int kind, int power) {
    for (int i = 0; i < 12; i++)
        if (!fight.shots[i].life) {
            fight.shots[i] = (Shot){start, end, 0, flight, kind, power};
            break;
        }
}
static void shoot(int k) {
    Duel *f = &fight;
    if (!available(k))
        return;
    f->cd[k - 1] = (int[]){164, 382, 334, 360}[k - 1];
    if (k == 2) {
        // A warning precedes impact by 82 countdown ticks plus 38 flight ticks.
        f->ward = high(f->ward,127);
        message(1);
        return;
    }
    if (k == 4) {
        g.charge = 0;
        if (g.spell == 2) {
            g.hp = mend(g.hp, 8);
            f->ward = 226;
            f->tideFx = 100;
            message(2);
        } else {
            f->stormFx = 60;
            projectile(f->boat.pos, f->enemy.pos, 15, 4, 12);
        }
        return;
    }
    int flight = 14 + (int)(length(sub(f->boat.pos, f->enemy.pos)) * .047);
    Vec predicted = add(f->enemy.pos, mul(velocity(f->enemy), flight / 60.));
    projectile(f->boat.pos, predicted, flight, k, k == 1 ? 6 : 3);
}
static void duelTick(void) {
    Duel *f = &fight;
    Vessel *p = &f->boat, *e = &f->enemy;
    f->frames++;
    for (int i = 0; i < 4; i++)
        if (f->cd[i])
            f->cd[i]--;
    if (f->notice)
        f->notice--;
    if (f->ward)
        f->ward--;
    if (f->slow)
        f->slow--;
    if (f->damageFx)
        f->damageFx--;
    if (f->hitFx)
        f->hitFx--;
    if (f->stormFx)
        f->stormFx--;
    if (f->tideFx)
        f->tideFx--;
    int keys = f->keys;
    D speed = (keys & 8 ? 24 : keys & 4 ? 134 : 77) * (1 + .17 * cos(p->angle + .68));
    sailStep(p, !!(keys & 2) - !!(keys & 1), speed, f->frames);
    Vec d = sub(p->pos, e->pos);
    D range = length(d);
    Vec chase = add(p->pos, mul((Vec){-d.y, d.x}, range > 554 ? .25 : range > 310 ? 1.35 : 4.));
    D turn = steer(e, chase);
    if (range < 297)
        turn = -.8;
    if (f->frames < 230)
        turn = 0;
    sailStep(e, f->slow ? turn * .35 : turn,
             f->slow       ? 20
             : range > 588 ? 183
             : g.rival     ? 102
                           : 79,
             f->frames);
    if (range < 155) {
        Vec shove = mul(unit(d), (155 - range) * .52);
        p->pos = add(p->pos, shove);
        e->pos = sub(e->pos, shove);
    }
    // Lock the projected impact point before firing. Turning or changing speed can save the hull.
    if (--f->fire == 82) {
        f->aim = add(p->pos, mul(velocity(*p), 2.02));
        f->warning = 1;
        f->spread = mul(direction(p->angle + 1.57), 119);
    }
    if (!f->fire) {
        projectile(e->pos, f->aim, 39, 0, (g.rival ? 7 : 5) + (f->frames > 3600 ? 3 : 0));
        if (g.rival && f->salvo % 2) {
            Vec offset = f->spread;
            projectile(e->pos, add(f->aim, offset), 39, 0, 4);
            projectile(e->pos, sub(f->aim, offset), 39, 0, 4);
        }
        f->salvo++;
        f->warning = 0;
        f->fire = (g.rival ? 198 : 296);
    }
    int incoming = 0;
    for (int i = 0; i < 12; i++) {
        Shot *s = &f->shots[i];
        if (!s->life || ++s->age < s->life)
            continue;
        s->life = 0;
        if (s->type == 0) {
            if (length(sub(p->pos, s->to)) > 82) {
                incoming = high(incoming,3);
                continue;
            }
            int guard = f->ward ? 10 : 0;
            g.hp = strike(g.hp, s->power, guard);
            if (guard) {
                incoming = high(incoming,4);
                if (g.spell)
                    g.charge = low(3, g.charge + 1);
            } else {
                f->damageFx = 48;
                incoming = high(incoming,5);
            }
        } else {
            if (s->type != 4 && length(sub(e->pos, s->to)) > 94) {
                message(6);
                continue;
            }
            g.foe = strike(g.foe, s->power, 0);
            f->hitFx = 41;
            if (s->type == 3) {
                f->slow = 199;
                if (f->warning) {
                    f->fire = 190;
                    f->warning = 0;
                    message(7);
                } else
                    message(8);
            } else
                message(s->type == 4 ? 9 : 10);
            if (g.spell && s->type != 4)
                g.charge = low(3, g.charge + 1);
        }
        if (!g.hp) {
            end(SUNK);
            return;
        }
        if (!g.foe) {
            if (g.rival)
                land();
            else
                g.screen = LEARN;
            return;
        }
    }
    if (incoming)
        message(incoming);
}
