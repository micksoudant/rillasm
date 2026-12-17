#include "rules.h"
typedef uint32_t U;
typedef const char *Str;
static int low(int a, int b) { return a < b ? a : b; }
static int high(int a, int b) { return a > b ? a : b; }
static U hash(U x) {
    x ^= x >> 16;
    x *= 0x7feb352d;
    x ^= x >> 15;
    x *= 0x846ca68b;
    return x ^ (x >> 16);
}
typedef struct {
    Str port, a, b;
    U skin;
} Origin;
static const Origin world[] = {
    {"Porto", "Inês", "Leonor", 0xe99d77},       {"Zanzibar", "Asha", "Neema", 0x914b38},
    {"Nagasaki", "Rin", "Kaede", 0xf4af89},      {"Cartagena", "Alba", "Marisol", 0xb76746},
    {"Muscat", "Salma", "Maha", 0xd98b5f},       {"Kochi", "Anjali", "Meera", 0xb56442},
    {"Marseille", "Maëlle", "Jeanne", 0xffbd9d}, {"Dakar", "Aminata", "Fatou", 0x814233},
    {"Surabaya", "Wulan", "Indah", 0xd88659},    {"Busan", "Jinju", "Nari", 0xffbb95},
    {"Valparaíso", "Lucía", "Isabel", 0xe5966e}, {"Alexandria", "Laila", "Nadia", 0xc57a52}};
static Str lines[] = {
    "I follow the swallows. They always find land.", "I owe my mother a roof before the rains.",
    "I can hear a reef before I can see it.",        "My wife is waiting under the harbor lights.",
    "I've spent ten years ashore. That's enough.",   "Take me where the whales sing at dusk.",
    "I want to draw a map my son can sail by.",      "I know a song for every knot in a rope.",
    "My brother sailed west. I mean to follow.",     "I once raced the tide in a stolen skiff.",
    "My village lost a bell. I hear it out here.",   "I have one last debt to pay at Lantern."};
static Str place[] = {"Lantern Harbor", "Kite Cay", "Bell Island"};
static Str skill[] = {"Navigator", "Rigger", "Helmsman"};
static Str lane[] = {"Lantern Harbor  /  Kite Cay", "Kite Cay  /  Bell Island",
                     "Bell Island  /  Lantern Harbor"};
static Str via[] = {"Kite pier", "Bell pier", "Chart delivery", "Sea rescue"};
static Str magic[] = {"Unlearned", "Stormcall", "Sheltering Tide"};
typedef struct {
    int origin, talent, line;
    U face;
} Person;
static Str name(Person p) { return p.face & 1 ? world[p.origin].a : world[p.origin].b; }
enum { TITLE, MAP, PLAN, SAIL, FIGHT, LEARN, RESCUE, OFFER, PARCEL, END };
enum { HOME, SUNK, LATE, STRANDED };

enum { MAXHP = 18 };
typedef struct {
    U seed;
    Person people[4];
    int screen, port, target, spent, paid, delay, done, delivery, met, guest, who, count, crew[2],
        mask;
    int hp, foe, rival, charge, spell, result;
} State;
static State g;
static char logbook[131072];
static int used, pending, training;
static void reset(U seed) {
    g = (State){.seed = seed, .hp = MAXHP};
    used = pending = training = 0;
    logbook[0] = 0;
    U pool[12];
    for (int i = 0; i < 12; i++)
        pool[i] = i;
    for (U i = 0; i < 4; i++) {
        U k = hash(seed + 0x9e3779b9u * (i + 1)), j = hash(k ^ 92) % (12 - i);
        g.people[i] =
            (Person){pool[j], hash(k ^ 184) % 3, (hash(seed ^ 75) + i * 5) % 12, hash(k ^ 257)};
        pool[j] = pool[11 - i];
    }
}
static int route(int a, int b) { return a + b == 1 ? 0 : a + b == 3 ? 1 : 2; }
static int base(int l) { return l ? 3 : 2; }
static int fare(int l, U mask) {
    U f = base(l), s = 1u << l;
    return rill_fare(&f, &mask, &s, 1);
}
static int strike(U hp, U power, U guard) { return rill_strike(&hp, &power, &guard, 1); }
static int mend(U hp, U gain) { return rill_mend(&hp, &gain, MAXHP, 1); }
static int left(void) { return 8 - g.spent; }
static int cost(int port) { return fare(route(g.port, port), g.mask); }
static int drift(void) { return g.port && g.target && !g.met; }
static int dest(int slot) { return (g.port + slot) % 3; }
static void end(int result) {
    g.screen = END;
    g.result = result;
}
static void chart(void) {
    g.target = g.port;
    if (!g.port && g.count == 2)
        end(HOME);
    else if (!left())
        end(LATE);
    else if (cost(dest(1)) > left() && cost(dest(2)) > left())
        end(STRANDED);
    else
        g.screen = MAP;
}
static void offer(int i) {
    g.who = i;
    g.done |= 1 << i;
    g.screen = OFFER;
}
static void dock(void) {
    g.port = g.target;
    if (!g.port && g.count == 2) {
        end(HOME);
        return;
    }
    if (!left()) {
        end(LATE);
        return;
    }
    if ((g.port == 1 && !g.delivery) || (g.port == 2 && g.delivery == 1)) {
        g.screen = PARCEL;
        return;
    }
    if (g.port && !(g.done & (1 << (g.port - 1))))
        offer(g.port - 1);
    else
        chart();
}
static void land(void) {
    if (drift()) {
        g.met = 1;
        g.screen = RESCUE;
    } else
        dock();
}
static int enemyMax(void) { return g.rival ? 30 : 16; }
#include "live.h"
static void crossing(void) {
    if (!g.spell || (!g.target && !g.rival)) {
        g.rival = !g.target;
        g.foe = enemyMax();
        g.charge = 0;
        beginDuel();
        g.screen = FIGHT;
    } else
        land();
}
static int legal(int m) {
    if ((g.screen == MAP || g.screen == SAIL) && m >= 7 && m <= 8)
        return g.hp < MAXHP && g.count > m - 7 && !(g.done & (1 << m));
    if (m < 1 || m > 4)
        return 0;
    switch (g.screen) {
    case TITLE:
    case END:
        return m <= 2;
    case MAP:
        return m <= 2;
    case PLAN:
        return m == 2 || (m == 1 && cost(g.target) <= left());
    case SAIL:
        return m == 1;
    case FIGHT:
        return available(m);
    case LEARN:
        return m <= 2;
    case RESCUE:
        return m == 2 || (m == 1 && left());
    case OFFER:
        return m == 2 || (m == 1 && g.count < 2);
    case PARCEL:
        return m <= 2;
    }
    return 0;
}
static int act(int m) {
    if (!legal(m))
        return 0;
    if (m >= 7) {
        g.done |= 1 << m;
        g.hp = mend(g.hp, 2);
    } else if (g.screen == END || g.screen == TITLE) {
        reset(m == 1 ? g.seed : hash(g.seed + 1));
        g.screen = MAP;
    } else
        switch (g.screen) {
        case MAP:
            g.target = dest(m);
            g.screen = PLAN;
            break;
        case PLAN:
            if (m == 2) {
                chart();
                if (used > 0)
                    logbook[--used] = 0;
                return 1;
            } else {
                g.paid = cost(g.target);
                g.delay = g.guest = 0;
                g.spent += g.paid;
                g.screen = SAIL;
            }
            break;
        case SAIL:
            crossing();
            break;
        case FIGHT:
            shoot(m);
            break;
        case LEARN:
            g.spell = m;
            land();
            break;
        case RESCUE:
            if (m == 1) {
                g.delay = 1;
                g.spent++;
                offer(3);
            } else
                dock();
            break;
        case PARCEL:
            if (m == 1) {
                if (g.port == 1)
                    g.delivery = 1;
                else {
                    g.delivery = 2;
                    offer(2);
                    break;
                }
            }
            if (!(g.done & (1 << (g.port - 1))))
                offer(g.port - 1);
            else
                chart();
            break;
        case OFFER:
            if (m == 1) {
                g.crew[g.count++] = g.who;
                g.mask |= 1 << g.people[g.who].talent;
            } else if (g.who == 3)
                g.guest = 1;
            if (g.who == 3)
                dock();
            else if (g.who == 2 && !(g.done & 2))
                offer(1);
            else
                chart();
            break;
        }
    if (!training && used < 131040) {
        logbook[used] = '0' + (!used ? 1 : m);
        used++;
        logbook[used] = 0;
    }
    return 1;
}
static U digest(void) {
    const unsigned char *p = (const unsigned char *)&g;
    U n = 2166136261u;
    for (unsigned i = 0; i < sizeof g; i++)
        n = (n ^ p[i]) * 16777619u;
    // Include combat state, quantizing floats so different libm implementations
    // can agree within a thousandth of a world unit.
    if (g.screen == FIGHT) {
        const Duel *f = &fight;
        #define MIX(x) n = (n ^ (U)(x)) * 16777619u
        #define REAL(x) MIX((int64_t)((x)*1000.0+((x)<0?-.5:.5)))
        #define POS(v) do { REAL((v).x); REAL((v).y); } while (0)
        MIX(f->frames); MIX(f->keys); MIX(f->ward); MIX(f->slow);
        MIX(f->fire); MIX(f->warning); MIX(f->salvo);
        POS(f->aim); POS(f->spread);
        for (int i=0; i<4; i++) { MIX(f->cd[i]); }
        for (int i=0; i<2; i++) {
            const Vessel *v = i ? &f->enemy : &f->boat;
            POS(v->pos); REAL(v->speed); REAL(v->angle); REAL(v->rudder);
        }
        for (int i=0; i<12; i++) {
            const Shot *s=&f->shots[i];
            MIX(s->life);
            if (s->life) { MIX(s->type); MIX(s->power); MIX(s->age); POS(s->to); }
        }
        #undef POS
        #undef REAL
        #undef MIX
    }
    return n;
}

// Encode only simulation time and changes to helm inputs between decisions.

static void recordChar(char c) {
    if (!training && used < 131040) {
        logbook[used++] = c;
        logbook[used] = 0;
    }
}
static void flushFrames(void) {
    if (!pending)
        return;
    recordChar('.');
    char d[12];
    int n = 0;
    while (pending) {
        d[n++] = pending % 10 + 48;
        pending /= 10;
    }
    while (n)
        recordChar(d[--n]);
    recordChar(';');
}
static void liveFrame(void) {
    if (g.screen != FIGHT)
        return;
    duelTick();
    pending++;
    if (g.screen != FIGHT || pending == 60000)
        flushFrames();
}
static void helm(int bits) {
    if (g.screen != FIGHT || fight.keys == bits)
        return;
    flushFrames();
    fight.keys = bits;
    recordChar('a' + bits);
}
static int replay(Str s) {
    while (*s) {
        if (*s == '.') {
            int n = 0;
            s++;
            if (*s < '0' || *s > '9') return 0;
            while (*s >= '0' && *s <= '9') {
                n = n * 10 + *s++ - 48;
                if (n > 60000)
                    return 0;
            }
            if (*s++ != ';')
                return 0;
            while (n--) {
                if (g.screen != FIGHT)
                    return 0;
                liveFrame();
            }
        } else if (*s >= 'a' && *s <= 'p') {
            if (g.screen != FIGHT)
                return 0;
            helm(*s++ - 'a');
        } else {
            flushFrames();
            if (!act(*s++ - 48))
                return 0;
        }
    }
    flushFrames();
    return 1;
}
