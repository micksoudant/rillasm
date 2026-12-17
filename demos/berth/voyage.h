#ifndef VOYAGE_H
#define VOYAGE_H
#include <stdint.h>
enum Port { HOME, KITE, BELL };
enum Phase { CHART, CROSSING, CASTAWAY, DUEL, LEARN, ISLAND, LETTER, APPRENTICE, WON, LOST };
enum Action { NONE, HARBOR, CAY, ISLE, SAIL, RESCUE, PASS, INVITE, TAKE, FIRE, CHAIN, BRACE, SPELL, STORM, TIDE, AGAIN, NEW_SEED };
enum Source { KITE_PIER, BELL_PIER, RAFT, LIGHT };
enum Threat { VOLLEY, RAM, SHIELD, OPEN };
enum { MAX_HULL=12, MAX_MAGIC=3 };
typedef struct {
    uint32_t seed;
    int port, phase, dest, route, time, hull, taken, seen, rescued, mission;
    int team[2], people[4], skill[4], motif[4], magic, learned, delay;
    int boss, enemy, round, cooldown, focus, dealt, hurt, last, sunk;
    uint32_t eta[3];
} Game;
extern Game g;
extern const uint32_t base[3], need[3];
void start(uint32_t seed);
int act(int key);
int edge(int a,int b);
int offer(void);
int intent(void);
int threat(void);
int armor(void);
int enabled(int key);
#endif
