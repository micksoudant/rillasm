#include "oracle.h"
#include <assert.h>
static void play(Str s) {
    if (!replay(s)) {
        dump();
        fprintf(stderr, "bad sequence %s\n", s);
        exit(1);
    }
}
static int bot(int mode) {
    int cast = 0;
    for (int i = 0; g.screen == FIGHT && i < 9000; i++) {
        Duel *f = &fight;
        if (mode) {
            if (available(4) && (!cast || g.spell == 1 || g.hp < 14)) {
                input(4);
                cast++;
            }
            if (available(1))
                input(1);
            if (available(3) && (f->warning || i == 0))
                input(3);
            if (f->fire < 36 && available(2))
                input(2);
            if (i > 317) {
                Vec delta = sub(f->enemy.pos, f->boat.pos);
                D err = dotv(unit(delta), direction(f->boat.angle));
                D side = dotv(unit(delta), direction(f->boat.angle + 1.57));
                if (length(delta) > 569)
                    err -= .7;
                int bits = mag(err) < .105 ? 0 : err * side > 0 ? 1 : 2;
                if (length(delta) > 595)
                    bits |= 4;
                held(bits);
            }
        }
        liveFrame();
    }
    flushFrames();
    return cast;
}
static Str opening = "11113.90;1.180;12.120;b.30;a.60;1.30;";
static Str fullRun =
    "11113.90;1.180;12.120;b.30;a.60;1.30;11111121121113.90;1.180;12.30;4.60;3.29;";
static void checkLog(void) {
    static char copy[131072];
    flushFrames();
    strcpy(copy, logbook);
    U previous = digest();
    reset(g.seed);
    play(copy);
    assert(previous == digest());
}
static int tests(void) {
    assert(verifyRules() == 65620);
    assert(verifyPigment() == 65536);
    reset(17);
    play("1111.218;2.121;");
    assert(g.hp == MAXHP);
    reset(17);
    play("11113.90;1.180;12.120;b.30;a.60;1.30;2111112112111.1;3.89;1.180;1.50;4.20;2.196;");
    assert(g.hp == MAXHP && fight.note == 4);
    reset(17);
    assert(!replay("1111.;") && !replay(".60001;"));
    reset(17);
    input(4);
    input(2);
    assert(training);
    tick(.5);
    flushFrames();
    assert(!strcmp(logbook, "1"));
    input(5);
    input(1);
    assert(!training && !roam && g.screen == MAP);
    reset(17);
    play(opening);
    play("1111112112");
    assert(g.screen == MAP && g.count == 2 && !legal(8));
    g.hp -= 3;
    input(8);
    assert(g.hp == MAXHP-3 && legal(8));
    for (int i = 0; i < 3; i++)
        for (int j = 0; j < 3; j++)
            if (i != j)
                for (int mask = 0; mask < 8; mask++) {
                    reset(1);
                    g.screen = MAP;
                    g.port = g.target = i;
                    g.mask = mask;
                    int laneID = i + j == 1 ? 0 : i + j == 3 ? 1 : 2, raw = laneID ? 3 : 2;
                    int expected = raw - ((mask >> laneID) & 1);
                    assert(act(j == dest(1) ? 1 : 2) && cost(g.target) == expected);
                    assert(act(2) && !g.spent);
                    play(j == dest(1) ? "11" : "21");
                    assert(g.spent == expected && g.paid == expected);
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
            play(opening);
            assert(g.screen == LEARN);
            act(m + 1);
            play("111112112111");
            assert(g.screen == FIGHT && g.rival && g.delivery == 2 && g.crew[0] == 0 &&
                   g.crew[1] == 2);
            assert(!act(4));
            assert(bot(1) > 0);
            assert(g.screen == END && g.result == HOME && left() >= 0);
            assert(!memcmp(g.people, original.people, sizeof g.people));
            if (n == 1)
                dump();
            play("1");
            assert(!memcmp(g.people, original.people, sizeof g.people) && g.screen == MAP &&
                   !g.spent && !g.count);
        }
    }
    puts("10,000 seeds x two spells, stable offers, delivery and restart passed");
    reset(17);
    play(fullRun);
    assert(g.result == HOME && g.spent == 8 && g.screen == END);
    checkLog();
    reset(1);
    play(opening);
    play("111111111");
    assert(g.count == 2 && g.crew[1] == 3 && g.spent == 5 && g.delivery == 2);
    assert(g.screen == OFFER && !act(1));
    play("22111");
    bot(1);
    assert(g.result == HOME && g.screen == END);
    checkLog();
    dump();
    reset(17);
    play(opening);
    play("11111112112");
    assert(g.guest && g.spent == 6 && g.mask == 3);
    play("1");
    assert(!act(1));
    play("2");
    assert(g.screen == MAP);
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
    play(opening);
    play("111211");
    assert(!g.target && g.screen == FIGHT);
    bot(1);
    assert(g.screen == MAP && !g.port && g.count == 1 && left() == 4);
    reset(17);
    play("1111");
    assert(!act(1) && !act(4));
    assert(act(3) && !act(3));
    bot(0);
    assert(g.screen == END && g.result == SUNK);
    checkLog();
    dump();
    reset(1);
    play("1111");
    g.spell = 2;
    g.charge = 3;
    g.hp = 17;
    play("4");
    assert(g.hp == 18 && fight.ward && !g.charge);
    reset(1);
    play("1111.220;3.60;");
    assert(!fight.warning && fight.slow && fight.note == 7);
    reset(1);
    play("1111.220;b.120;");
    assert(g.hp == 18);
    reset(1);
    play("1111.340;");
    assert(g.hp == 13);
    reset(1);
    play("1");
    U initial = digest();
    for (int i = 0; i < 1000; i++)
        play("12");
    assert(used == 1 && digest() == initial);
    reset(7);
    play(opening);
    play("111");
    g.hp = 12;
    input(3);
    input(1);
    tick(1.3);
    assert(talk == 1);
    input(1);
    input(1);
    input(1);
    assert(g.hp == 14 && !act(7));
    input(3);
    input(3);
    assert(!deck);
    reset(7);
    play("111");
    launchSea(0);
    tick(21);
    assert(g.screen == FIGHT);
    puts("edge cases, deck repairs, auto sailing, interrupt, evasion and idle defeat passed");
    int sunk = 0, win = 0;
    for (unsigned i = 0; i < 500; i++) {
        reset(i);
        play(opening);
        act(1 + i % 2);
        play("111112112111");
        U r = hash(i + 43);
        for (int j = 0; g.screen == FIGHT && j < 400; j++) {
            r = hash(r + j + 25);
            held(r % 16);
            input(1 + ((r >> 6) % 4));
            tick(1.25);
        }
        if (g.screen == END && g.result == SUNK)
            sunk++;
        else if (g.screen == END && g.result == HOME)
            win++;
        checkLog();
    }
    printf("500 random helm and weapon logs, %d won, %d sunk, %d ongoing, 0 mismatches\n", win,
           sunk, 500 - win - sunk);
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
    for (int i = 0; i < 1000; i++) {
        reset(i);
        play(fullRun);
        total += digest();
    }
    printf("1000 live replays incl hash %.3f ms checksum %u\n", (now() - t) * 1000, total);
    canvas();
    reset(1);
    play("1111");
    t = now();
    render();
    printf("cold battle %.2f ms\n", (now() - t) * 1000);
    t = now();
    for (int i = 0; i < 100; i++) {
        tick(1. / 60);
        render();
    }
    printf("warm Cairo battle %.3f ms/frame\n", (now() - t) * 10);
    return 0;
}
