#include "oracle.h"
#include <assert.h>
static void play(Str steps) {
    while (*steps) {
        if (!act(*steps - 48)) {
            dump();
            fprintf(stderr, "Rejected at %s\n", steps);
            exit(1);
        }
        steps++;
    }
}
static void departure(int target, int mask) {
    g.screen = MAP;
    g.mask = mask;
    int laneID = route(g.port, target), raw = laneID ? 3 : 2;
    int expected = raw - ((mask >> laneID) & 1);
    assert(act(target == dest(1) ? 1 : 2) && cost(g.target) == expected);
    assert(act(2) && !g.spent);
    play(target == dest(1) ? "11" : "21");
    assert(g.spent == expected && g.paid == expected);
}
static int tests(void) {
    assert(verifyRules() == 65620);
    reset(17);
    play("111");
    area(1,858,543,388,56);
    assert(g.screen==SAIL && pick(1020,560)==1);
    tick(2);
    input(pick(1020,560));
    assert(g.screen==FIGHT && g.turn==0);
    area(1,34,543,294,81);
    input(1);
    assert(pick(50,560)==0 && g.turn==1);
    input(8);
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            if (i != j)
                for (int mask = 0; mask < 8; mask++) {
                    reset(1);
                    g.port = i;
                    departure(j, mask);
                }
    for (int h = 0; h <= 30; h++)
        for (int p = 0; p <= 45; p++)
            for (int b = 0; b <= 45; b++) {
                assert(strike(h, p, b) == high(0, h - high(0, p - b)));
                assert(mend(h, p) == low(18, h + p));
            }
    puts("48 bidirectional preview/debit checks and 65,596 damage + heal comparisons passed");
    for (int n = 0; n < 10000; n++) {
        reset(n);
        State original = g;
        for (int i = 0; i < 4; i++)
            for (int j = i + 1; j < 4; j++)
                assert(g.people[i].origin != g.people[j].origin);
        for (int m = 0; m < 2; m++) {
            reset(n);
            play("1111");
            assert(!act(4));
            play("13");
            assert(!act(3));
            play("21");
            assert(g.screen == LEARN && g.hp == 16);
            act(m + 1);
            play("111112112111");
            assert(g.screen == FIGHT && g.rival && g.delivery == 2 && g.crew[0] == 0 &&
                   g.crew[1] == 2);
            assert(!act(4));
            play(m ? "321431211" : "32141");
            assert(g.screen == END && g.result == HOME && left() >= 0);
            assert(!memcmp(g.people, original.people, sizeof g.people));
            play("1");
            assert(!memcmp(g.people, original.people, sizeof g.people) && g.screen == MAP &&
                   !g.spent && !g.count);
        }
    }
    puts("10,000 seeds x two spells, stable offers, delivery and restart passed");
    reset(17);
    play("11111321111111211211132141");
    assert(g.result == HOME && g.spent == 8 && g.screen == END);
    reset(1);
    play("11111321111111111");
    assert(g.count == 2 && g.crew[1] == 3 && g.spent == 5 && g.delivery == 2);
    assert(g.screen == OFFER && !act(1));
    play("2211132141");
    assert(g.result == HOME && g.screen == END);
    reset(17);
    play("1111132111111112112");
    assert(g.guest && g.spent == 6 && g.mask == 3);
    play("1");
    assert(!act(1));
    play("2");
    assert(g.screen == MAP); // Can still reach Kite, but not home.
    reset(1);
    g.spent = 8;
    g.screen = RESCUE;
    assert(!act(1));
    assert(act(2) && g.result == LATE);
    reset(1);
    g.count = 2;
    g.port = 1;
    g.target = 2;
    g.spent = 4;
    g.screen = RESCUE;
    play("1");
    assert(!act(1));
    play("2");
    assert(g.guest && g.count == 2);
    reset(1);
    g.spent = 6;
    g.port = 2;
    chart();
    assert(g.screen == END && g.result == STRANDED);
    play("2");
    assert(g.seed != 1);
    reset(1);
    g.port = 1;
    g.people[1].talent = g.people[0].talent = 1;
    offer(0);
    play("1");
    offer(1);
    play("1");
    assert(g.count == 2 && g.mask == 2 && cost(2) == 2);
    reset(1);
    play("11111321111211");
    assert(!g.target && g.screen == FIGHT);
    play("32141");
    assert(g.screen == MAP && !g.port && g.count == 1 && left() == 4);
    reset(17);
    play("1111111111111121121111");
    assert(g.screen == END && g.result == SUNK);
    reset(1);
    play("1111");
    g.spell = 2;
    g.charge = 3;
    g.hp = 17;
    g.turn = 1;
    play("4");
    assert(g.hp == 18 && g.heal == 1 && g.block == 10 && !g.charge);
    g.hp = 1;
    g.foe = 5;
    g.turn = 0;
    g.rival = 1;
    g.target = 0;
    play("1");
    assert(g.hp == 1 && !g.taken);
    reset(1);
    play("1111");
    g.hp = 2;
    play("2");
    assert(g.hp == 2 && g.block == 2);
    play("2");
    assert(!g.hp && g.result == SUNK);
    reset(1);
    play("1111");
    g.rival = 1;
    g.spell = 2;
    for (int i = 0; i < 35 && g.screen == FIGHT; i++)
        act(legal(4) ? 4 : 2);
    assert(g.result == SUNK);
    reset(1);
    play("1");
    U initial = digest();
    for (int i = 0; i < 1000; i++)
        play("12");
    assert(used == 1 && digest() == initial);
    puts("edge cases passed");
    int outcomes[4] = {0};
    for (U seed = 0; seed < 50000; seed++) {
        reset(seed);
        U r = hash(seed + 11);
        play("1");
        for (int turn = 0; g.screen != END; turn++) {
            assert(turn < 200);
            int options[4], n = 0;
            for (int j = 1; j <= 4; j++)
                if (legal(j))
                    options[n++] = j;
            assert(n);
            r = hash(r + turn + 1);
            int k = options[r % n];
            int old = g.spent,
                change = g.screen == PLAN && k == 1 ? cost(g.target) : g.screen == RESCUE && k == 1;
            if (g.screen == FIGHT) {
                Result e = preview(k);
                assert(act(k));
                assert(g.hp == e.hp && g.foe == e.foe);
            } else
                assert(act(k));
            assert(g.spent == old + change && g.spent <= 8 && g.count <= 2);
            if (g.count == 2)
                assert(g.crew[0] != g.crew[1]);
        }
        outcomes[g.result]++;
        if (g.result == HOME)
            assert(g.rival && g.hp > 0 && !g.foe && !g.port && g.count == 2);
        char copy[512];
        strcpy(copy, logbook);
        U last = digest();
        reset(seed);
        play(copy);
        assert(digest() == last);
    }
    printf("50k randomized legal playthroughs and round trips: home %d, sunk %d, late %d, stranded "
           "%d\n",
           outcomes[0], outcomes[1], outcomes[2], outcomes[3]);
    return 0;
}
static int bench(void) {
    U total = 0;
    D t = now();
    for (int i = 0; i < 1000000; i++)
        total += fare(i % 3, i % 8) + strike(18, i % 14, i % 8) + mend(i % 19, 8);
    printf("1M live scalar kernel triples %.3f ms checksum %u\n", (now() - t) * 1000, total);
    total = 0;
    t = now();
    for (int i = 0; i < 100000; i++) {
        reset(i);
        play("11111321111111211211132141");
        total += digest();
    }
    printf("100k voyage replays incl hash %.3f ms checksum %u\n", (now() - t) * 1000, total);
    canvas();
    reset(1);
    play("1111");
    t = now();
    render();
    printf("cold battle %.2f ms\n", (now() - t) * 1000);
    t = now();
    for (int i = 0; i < 100; i++) {
        tick(.033);
        render();
    }
    printf("warm Cairo battle %.3f ms/frame\n", (now() - t) * 10);
    return 0;
}
