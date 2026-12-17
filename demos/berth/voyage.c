#include "voyage.h"
#include "tides.h"
#ifdef TRACE
#include <stdio.h>
static void trace(const char *fn,const uint32_t *a,const uint32_t *b,uint32_t mask,const uint32_t *out,int n) {
    printf("{\"fn\":\"%s\",\"mask\":%u",fn,mask);
    const uint32_t *cols[]={a,b,out};
    const char *names[]={"a","b","out"};
    for(int j=0;j<3;j++){
        printf(",\"%s\":[",names[j]);
        for(int i=0;i<n;i++) printf("%s%u",i?",":"",cols[j][i]);
        printf("]");
    }
    puts("}");
}
#else
#define trace(...) ((void)0)
#endif

Game g;
const uint32_t base[3]={2,3,3}, need[3]={1,2,4};
static uint32_t mix(uint32_t v){
    v^=v>>16; v*=0x7feb352dU; v^=v>>15; v*=0x846ca68bU;
    return v^(v>>16);
}
static void routes(void){
    uint32_t mask=0;
    for(int i=0;i<g.taken;i++) mask|=1u<<g.skill[g.team[i]];
    rill_sail(base,need,mask,g.eta,3);
    trace("sail",base,need,mask,g.eta,3);
}
void start(uint32_t seed){
    g=(Game){.seed=seed,.time=8,.hull=MAX_HULL,.dest=KITE,.team={-1,-1}};
    uint32_t used=0;
    for(int i=0;i<4;i++){
        uint32_t k=seed+0x9e3779b9u*(i+1);
        int p=mix(k)%16;
        while(used&(1u<<p)) p=(p+1)%16;
        used|=1u<<p;
        g.people[i]=p;
        g.skill[i]=mix(k+11)%3;
        g.motif[i]=mix(k+71)%12;
    }
    routes();
}
int edge(int a,int b){return a+b==1?0:a+b==3?1:2;}
int offer(void){
    if(g.phase==CASTAWAY)return RAFT;
    if(g.phase==APPRENTICE)return LIGHT;
    return g.port==KITE?KITE_PIER:BELL_PIER;
}
int intent(void){
    static const int moves[2][5]={{VOLLEY,RAM,OPEN,SHIELD,VOLLEY},{RAM,SHIELD,VOLLEY,RAM,OPEN}};
    return moves[g.boss][g.round%5];
}
int threat(void){
    const int attack[]={3,6,1,0};
    return attack[intent()]+(g.boss && intent()!=OPEN);
}
int armor(void){return intent()==SHIELD?4:0;}
static void duel(int boss){
    g.phase=DUEL; g.boss=boss; g.round=g.last=g.cooldown=g.focus=0;
    g.enemy=boss?21:12; g.magic=g.taken;
}
static void chart(void){
    g.phase=CHART;
    if(g.port==HOME && g.taken==2){g.phase=WON;return;}
    g.dest=g.port==HOME?KITE:g.taken==2?HOME:3-g.port;
    if(g.eta[edge(g.port,g.dest)]>(unsigned)g.time){
        g.dest=3-g.port-g.dest;
        if(g.eta[edge(g.port,g.dest)]>(unsigned)g.time)g.phase=LOST;
    }
}
static void dock(void){
    if(g.port==BELL && g.mission==1){
        g.mission=2;
        g.phase=APPRENTICE;
    }else if(g.port!=HOME && !(g.seen&(1<<g.port))){
        g.seen|=1<<g.port;
        g.phase=ISLAND;
    }else if(g.port==KITE && !g.mission)g.phase=LETTER;
    else chart();
}
static void arrive(void){
    g.port=g.dest;
    if(g.port==HOME && g.taken==2)duel(1);
    else dock();
}
static void cross(void){
    g.time-=g.eta[g.route]+g.delay;
    if(!g.learned)duel(0);
    else if(g.delay)g.phase=CASTAWAY;
    else arrive();
}
static void fight(int move){
    const int cast=move==SPELL;
    const int wave=cast && g.learned==TIDE;
    uint32_t power[]={move==FIRE?4+g.focus:move==CHAIN?2:move==BRACE?0:wave?3:9,threat()};
    uint32_t guard[]={cast?0:armor(),move==CHAIN||wave?9:move==BRACE?6:0},out[2];
    if(intent()==OPEN && power[0])power[0]+=2;
    rill_damage(power,guard,out,2);
    trace("damage",power,guard,0,out,2);
    g.dealt=out[0]; g.enemy-=g.dealt;
    g.hurt=g.enemy<=0?0:out[1];
    g.hull+=wave?5:0;
    if(g.hull>MAX_HULL)g.hull=MAX_HULL;
    g.hull-=g.hurt;
    g.last=move; g.round++;
    if(g.cooldown)g.cooldown--;
    if(move==CHAIN)g.cooldown=2;
    if(move==BRACE)g.focus=2;
    if(move==FIRE)g.focus=0;
    g.magic=cast?0:g.magic+(move==BRACE?2:1);
    if(g.magic>MAX_MAGIC)g.magic=MAX_MAGIC;
    if(g.hull<=0){g.sunk=1;g.hull=0;g.phase=LOST;}
    else if(g.enemy<=0){
        g.enemy=0;
        if(g.boss)g.phase=WON;
        else {g.phase=LEARN;g.hull+=4;if(g.hull>MAX_HULL)g.hull=MAX_HULL;}
    }
}
int enabled(int k){
    switch(g.phase){
    case CHART:
        if(k>=HARBOR && k<=ISLE)return k-HARBOR!=g.port;
        return k==SAIL && g.eta[edge(g.port,g.dest)]<=(unsigned)g.time;
    case CROSSING:return k==PASS || (k==RESCUE && (unsigned)g.time>g.eta[g.route]);
    case CASTAWAY:case ISLAND:case APPRENTICE:return k==PASS || (k==INVITE && g.taken<2);
    case LETTER:return k==TAKE||k==PASS;
    case DUEL:return k==FIRE||k==BRACE||(k==CHAIN&&!g.cooldown)||(k==SPELL&&g.learned&&g.magic==MAX_MAGIC);
    case LEARN:return k==STORM||k==TIDE;
    case WON:case LOST:return k==AGAIN||k==NEW_SEED;
    default:return 0;
    }
}
int act(int k){
    if(!enabled(k))return 0;
    switch(g.phase){
    case CHART:
        if(k!=SAIL){g.dest=k-HARBOR;break;}
        g.route=edge(g.port,g.dest);
        g.delay=0;
        if(g.route==1 && !g.rescued)g.phase=CROSSING;
        else cross();
        break;
    case CROSSING:g.rescued=k==RESCUE?1:-1;g.delay=k==RESCUE;cross();break;
    case CASTAWAY:case ISLAND:case APPRENTICE:
        if(k==INVITE){g.team[g.taken++]=offer();routes();}
        if(g.phase==CASTAWAY)arrive();else dock();
        break;
    case LETTER:g.mission=k==TAKE?1:-1;chart();break;
    case DUEL:fight(k);break;
    case LEARN:g.learned=k;arrive();break;
    case WON:case LOST:start(k==AGAIN?g.seed:g.seed+1);break;
    }
    return 1;
}
