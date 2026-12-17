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
enum { OPEN, VOLLEY, GUARD, FIRE };
enum { MAXHP = 18 };
typedef struct {
    U seed;
    Person people[4];
    int screen, port, target, spent, paid, delay, done, delivery, met, guest, who, count, crew[2],
        mask;
    int hp, foe, rival, turn, cool, charge, spell, riposte, move, damage, taken, block, heal,
        result;
} State;
static State g;
static char logbook[512];
static int used;
static void reset(U seed) {
    g = (State){.seed = seed, .hp = MAXHP, .move = -1};
    used = 0;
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
static void crossing(void) {
    if (!g.spell || (!g.target && !g.rival)) {
        g.rival = !g.target;
        g.foe = enemyMax();
        g.turn = g.cool = g.charge = g.riposte = 0;
        g.move = -1;
        g.screen = FIGHT;
    } else
        land();
}
static int intent(void) {
    static const int pattern[2][6] = {{OPEN, VOLLEY, GUARD, FIRE, OPEN, VOLLEY},
                                      {VOLLEY, GUARD, OPEN, FIRE, VOLLEY, OPEN}};
    return pattern[g.rival][g.turn % 6];
}
static int threat(void) {
    static const int shot[2][4] = {{2, 10, 0, 5}, {2, 13, 4, 7}};
    return shot[g.rival][intent()] + 3 * high(0, g.turn - 11);
}
typedef struct {
    int hp, foe, blocked, healed;
} Result;
static Result preview(int m) {
    int ward = 0, hit = 0, armor = intent() == GUARD ? 4 : 0, t = threat(), h = g.hp;
    if (m == 1)
        hit = 5 + 3 * g.riposte + 2 * (intent() == OPEN);
    if (m == 2)
        ward = 7;
    if (m == 3) {
        hit = 3;
        armor = 0;
        if (intent() == VOLLEY)
            ward = t;
    }
    if (m == 4) {
        armor = 0;
        if (g.spell == 1)
            hit = 12;
        else if (g.spell == 2) {
            h = mend(h, 8);
            ward = t;
        }
    }
    int f = strike(g.foe, hit, armor);
    return (Result){strike(h, f ? t : 0, ward), f, f ? low(t, ward) : 0, h - g.hp};
}
static int legal(int m) {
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
        return m == 3 ? !g.cool : m == 4 ? g.spell && g.charge >= 3 : 1;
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
static void roundOfFire(int m) {
    Result r = preview(m);
    g.move = m;
    g.damage = g.foe - r.foe;
    g.taken = g.hp + r.healed - r.hp;
    g.block = r.blocked;
    g.heal = r.healed;
    g.hp = r.hp;
    g.foe = r.foe;
    g.turn++;
    g.cool = m == 3 ? 2 : high(0, g.cool - 1);
    g.charge = g.spell ? (m == 4 ? 0 : low(3, g.charge + 1 + (m == 2))) : 0;
    if (m == 2)
        g.riposte = 1;
    if (m == 1)
        g.riposte = 0;
    if (!g.hp)
        end(SUNK);
    else if (!g.foe) {
        if (g.rival)
            land();
        else
            g.screen = LEARN;
    }
}
static int act(int m) {
    if (!legal(m))
        return 0;
    if (g.screen == END || g.screen == TITLE) {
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
            roundOfFire(m);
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
    if (used < 510) {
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
    return n;
}
