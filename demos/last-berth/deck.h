static Vec captain, walkingTo;
static int walking, approach, talk, topic, faceRight;
static D stride;
static Vec station(int j) {
    return j == 1 ? (Vec){329, 475} : j == 2 ? (Vec){936, 504} : (Vec){642, 412};
}
static void openDeck(void) {
    deck = 1;
    walking = approach = talk = topic = controls = 0;
    captain = (Vec){618, 560};
}
static void visit(int j) {
    walkingTo = station(j);
    walkingTo.x += j == 1 ? 126 : -118;
    walkingTo.y += 19;
    approach = j;
    walking = 1;
}
static void walkTick(void) {
    if (talk)
        return;
    Vec v = {!!(controls & 2) - !!(controls & 1), !!(controls & 8) - !!(controls & 4)};
    if (controls)
        walking = approach = 0;
    if (walking) {
        v = sub(walkingTo, captain);
        if (length(v) < 7) {
            walking = 0;
            talk = approach;
            topic = 0;
            approach = 0;
            if (talk == 3)
                deck = talk = 0;
            return;
        }
    }
    if (length(v)) {
        faceRight = v.x >= 0;
        stride += .205;
        v = unit(v);
        captain.x = limit(captain.x + v.x * 4.8, 94, 1177);
        captain.y = limit(captain.y + v.y * 3, 402, 590);
    }
}
static void sailor(Vec p, int id, D swing) {
    int crew = id != 0;
    Person m = g.people[crew ? g.crew[id - 1] : 0];
    if (!crew)
        m = (Person){.origin = 4, .face = 33813};
    U coat = !crew ? 0x206680 : id == 1 ? 0x8c374f : 0x366866;
    U boots = 0x14182f, belt = 0x633440;
    D s = .83 + (p.y - 399) * .00145;
    save();
    shift(p.x, p.y);
    scale((crew ? id == 1 : faceRight) ? s : -s, s);
    dot(-4, 1, 55, 9, alpha(ink, .52));
    // Boots, knees and coat tails move in opposing phases.
    for (int i = -1; i <= 1; i += 2) {
        D k = i * swing, dx = 14 * i + 21 * k, dy = -11 * clamp(k);
        line(i * 9, -71, dx * .76 + 6, -39 + dy, boots, 18);
        line(dx * .76 + 6, -39 + dy, dx, -8 + dy, 0x2d2336, 15);
        line(dx, -6 + dy, dx + 13, -5 + dy, boots, 10);
        line(dx - 8, -27 + dy, dx + 7, -25 + dy, gold, 2);
    }
    shift(0, -3 * mag(swing) + 1.4 * sin(timeSea * 2 + id));
    P(coat, -20, -128, 18, -128, 33, -40, 1, -65, -43, -29);
    P(0x121931, -19, -116, 1, -98, 21, -118, 20, -79, -21, -79);
    rect(-22, -86, 45, 11, belt);
    diamond(4, -81, 7, gold);
    for (int i = -1; i <= 1; i += 2) {
        D a = i * (31 - 15 * swing);
        line(23 * i, -119, a, -78, coat, 16);
        line(a - 6, -81, a + 6, -81, gold, 3);
        dot(a, -71, 6, 9, world[m.origin].skin);
    }
    // Reuse the same drawn face from the crew card.
    save();
    oval(0, -139, 38, 49);
    clip();
    portrait(m, 0, -148, .308, crew && g.crew[id - 1] == 3);
    restore();
    if (!crew) {
        P(boots, -49, -171, -23, -200, 0, -191, 27, -200, 49, -174, 16, -168, -17, -168);
        line(-47, -172, 0, -166, gold, 3);
        line(0, -166, 48, -174, gold, 3);
        diamond(0, -184, 7, gold);
        begin();
        M(-15, -121);
        C(-31, -102, -69, -141, -90, -110 + swing * 13);
        C(-57, -119, -27, -91, -15, -121);
        fill(0xc73541);
    }
    restore();
}
static Str memories[] = {"They nest above my window. One knows my whistle.",
                         "The last storm left her sleeping under sailcloth.",
                         "There's a hiss when deep water meets coral.",
                         "She keeps a yellow lamp in the upstairs window.",
                         "I still woke for the midnight watch every night.",
                         "My father taught me their songs on a tin flute.",
                         "He draws islands on every scrap I send home.",
                         "My first captain made us sing in heavy weather.",
                         "His last letter smelled of cedar and black tea.",
                         "I nearly won. Then the owner caught up with me.",
                         "It was bronze, with a swallow on the rim.",
                         "A stranger paid my passage when I had nothing."};
static Str replies[] = {"Teach me that whistle.",           "We'll find some good timber.",
                        "Show me how to listen.",           "We'll look for yellow.",
                        "Take first watch with me.",        "Play something at sunset.",
                        "Let's draw this voyage together.", "Sing us through the next squall.",
                        "Where will you look next?",        "Did you give it back?",
                        "We'll keep an ear out.",           "How will you repay them?"};
static Str answers[] = {"Two low notes, one high. Try it at dawn.",
                        "Cedar, if we can. She loves the smell.",
                        "Close your eyes. Listen past the wind.",
                        "Thank you. I want her to see me wave.",
                        "I was hoping you'd ask, Captain.",
                        "Only if you promise to sing along.",
                        "I'll put your name beside the compass rose.",
                        "I'll need you on the chorus.",
                        "The tea market at Lantern. Someone will know.",
                        "I gave it back with a better sail.",
                        "Two pairs of ears. Twice the luck.",
                        "I'll buy a berth for someone else."};
static void conversation(void) {
    Person p = g.people[g.crew[talk - 1]];
    horizon(g.rival);
    vellum(p, 296, 373, 1.42);
    portrait(p, 296, 373, 1.42, g.crew[talk - 1] == 3);
    paintWash();
    fade(417, 0, 274, 720, alpha(ink, 0), ink, 0);
    rect(691, 0, 589, 720, ink);
    fade(0, 630, 1280, 90, alpha(ink, 0), ink, 1);
    title(name(p), 614, 138, 61, paper);
    cap(fmt("%s   /   %s", world[p.origin].port, skill[p.talent]), 618, 180, 21, gold);
    Str l1 = lines[p.line], l2 = "What is it, Captain?";
    if (topic == 1) {
        l2 = memories[p.line];
    }
    if (topic == 2) {
        l1 = answers[p.line];
        l2 = legal(6 + talk) ? "Come on. Help me patch the planking."
             : g.hp == MAXHP ? "She’s sound. Let’s keep her that way."
                             : "Those patches we set are holding firm.";
    }
    if (topic == 3) {
        l1 = ((Str[]){"I steer by the northern stars.",
                      "I'll set the topsail before the breeze turns.",
                      "I know how to ride the current home."})[p.talent];
        l2 = fmt("We save a watch on %s.", lane[p.talent]);
    }
    if (topic == 4) {
        l1 = "There's still salt on my hands.";
        l2 = "But the hull should hold a little longer.";
    }
    txt(l1, 619, 252, 22, paper);
    txt(l2, 619, 290, 22, paper);
    int repair = legal(6 + talk);
    if (!topic || topic >= 3) {
        panel(1, 615, 362, 607, 58, "1     What brought you to sea?", 1);
        panel(2, 615, 433, 607, 58, "2     How can you help us get home?", 0);
    } else {
        panel(1, 615, 362, 607, 58,
              topic == 1 ? fmt("1     %s", replies[p.line])
              : repair   ? "1     Work together    /    Restore 2 hull"
                         : g.hp == MAXHP ? "1     The hull is sound. Let’s talk."
                         : "1     We already patched it. Let's talk.",
              1);
        panel(2, 615, 433, 607, 58,
              topic == 1 ? "2     Let's talk about the voyage." : "2     Another time.", 0);
    }
    panel(3, 615, 504, 607, 58, "3     Back to the deck", 0);
    cap(fmt("HULL   %d / 18     •     %s", g.hp,
            repair ? "Repair together once" : g.hp == MAXHP ? "Full hull" : "Repairs complete"),
        618, 626, 18, sea);
}
static void deckView(void) {
    if (talk) {
        conversation();
        return;
    }
    horizon(g.rival);
    rng = 135;
    // Taut shrouds, hanging lanterns and a fan of teak planking.
    for (int i = -1; i <= 1; i += 2) {
        save();
        shift(640, 0);
        scale(i, 1);
        for (int j = 0; j < 5; j++)
            line(512 + j * 29, 405, 239 + j * 12, -17, 0x271e36, 4);
        for (int j = 0; j < 17; j++)
            line(240 + 17 * j, 26 * j, 305 + 19 * j, 26 * j + 6, 0x20182a, 3);
        begin();
        M(7, 0);
        C(126, 21, 266, 132, 509, 0);
        L(564, -43);
        L(7, -41);
        gradient(0xffcd86, 0xb1424b, 0, 0, 200, 92);
        line(397, 56, 397, 213, ink, 3);
        rect(383, 203, 28, 48, ink);
        rect(388, 209, 18, 35, 0xffb556);
        glow(396, 224, 79, 0xff912e);
        restore();
    }
    rect(0, 372, 1280, 350, 0x391f36);
    for (int j = -18; j < 18; j++) {
        D x = 640 + j * 39, y = 640 + j * 77;
        begin();
        M(x, 375);
        L(x + 38, 375);
        L(y + 74, 720);
        L(y, 720);
        gradient(mix(0xb05943, 0xffb86e, randf() * .65), mix(0x351e32, 0xad5944, randf() * .51), 0,
                 375, 0, 720);
        for (int i = 0; i < 6; i++) {
            D q = randf(), t = randf() * .79;
            line(lerp(x + q * 39, y + q * 77, t), 375 + t * 345,
                 lerp(x + q * 39, y + q * 77, t + .2), 444 + t * 345, alpha(ink, .21), 1.2);
        }
    }
    for (int j = 0; j < 22; j++) {
        rect(61 * j, 319, 11, 67, 0x382137);
        rect(61 * j, 337, 11, 6, gold);
    }
    rect(0, 313, 1280, 16, 0x341e32);
    rect(0, 313, 1280, 4, gold);
    rect(0, 376, 1280, 12, 0x3e2235);
    rect(610, 0, 54, 386, 0x47273a);
    fade(609, 0, 52, 385, 0xb55c3b, 0x39182d, 0);
    for (int i = 0; i < 7; i++)
        line(600, 214 + i * 6, 668, 219 + i * 6, 0xd99051, 5);
    save();
    shift(638, 345);
    for (int j = 0; j < 8; j++) {
        rotate(TAU / 8);
        line(0, 0, 0, -61, ink, 7);
        dot(0, -59, 4, 10, gold);
    }
    oval(0, 0, 42, 42);
    stroke(ink, 10);
    oval(0, 0, 44, 44);
    stroke(gold, 2);
    dot(0, 0, 11, 11, gold);
    restore();
    if (walking) {
        oval(walkingTo.x, walkingTo.y, 24, 9);
        stroke(sea, 2);
    }
    int did = 0;
    for (int i = 1; i <= g.count; i++) {
        Vec v = station(i);
        if (!did && captain.y < v.y) {
            sailor(captain, 0, sin(stride));
            did = 1;
        }
        sailor(v, i, 0);
    }
    if (!did)
        sailor(captain, 0, sin(stride));
    paintWash();
    for (int i = 1; i <= g.count; i++) {
        Vec v = station(i);
        panel(20 + i, v.x - 97, v.y - 256, 194, 41,
              fmt("%d    %s", i, name(g.people[g.crew[i - 1]])), 0);
        area(20 + i, v.x - 58, v.y - 208, 116, 227);
    }
    panel(23, 558, 147, 157, 42, "E    Helm", 0);
    area(23, 577, 270, 120, 128);
    fade(0, 0, 1280, 130, 0xef07172d, alpha(ink, 0), 1);
    title("Nightjar", 33, 57, 38, paper);
    cap(fmt("ON DECK   /   %d CREW   /   %d HULL", g.count, g.hp), 210, 51, 17, gold);
    fade(0, 568, 1280, 152, alpha(ink, 0), 0xff081225, 1);
    panel(10, 24, 629, 75, 60, "A   ‹", controls & 1);
    panel(11, 107, 629, 75, 60, "D   ›", controls & 2);
    panel(12, 191, 629, 105, 60, "W   Up", controls & 4);
    panel(13, 305, 629, 106, 60, "S   Down", controls & 8);
    txt(g.count ? "Click a sailor to talk, or walk close and press E."
                : "Recruit sailors at a pier to talk with them here.",
        447, 661, 18, paper);
    panel(3, 1063, 626, 192, 60, g.screen == SAIL || roam ? "3    Resume" : "3    Chart", 1);
}
