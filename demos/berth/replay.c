/* Exercise the native public interface with turn sequences from the headless prototype. */
#include "voyage.h"
#include <assert.h>

static void step(int action){
    int ok=act(action);
    assert(ok);
    for(int i=0;i<3;i++){
        int bonus=0;
        for(int j=0;j<g.taken;j++)bonus|=g.skill[g.team[j]]==i;
        assert(g.eta[i]==base[i]-bonus);
    }
}
static void outward(uint32_t seed,int spell){
    start(seed);
    step(SAIL);
    assert(g.phase==DUEL && g.time==6);
    step(FIRE);
    step(CHAIN);
    assert(!enabled(CHAIN));
    step(FIRE);
    assert(g.phase==LEARN);
    step(spell);
    assert(g.phase==ISLAND);
    step(INVITE);
    step(TAKE);
    step(ISLE);
    step(SAIL);
    assert(g.phase==CROSSING);
}
static void home(int rescue){
    int before=g.time;
    int duration=g.eta[1];
    if(rescue){
        step(RESCUE);
        assert(g.phase==CASTAWAY);
        step(INVITE);
    }else step(PASS);
    assert(g.time==before-duration-rescue && g.phase==APPRENTICE);
    step(rescue?PASS:INVITE);
    assert(g.phase==ISLAND && !enabled(INVITE));
    step(PASS);
    if(g.phase!=LOST){
        step(HARBOR);
        if(enabled(SAIL))step(SAIL);
    }
}
static void win(void){
    assert(g.phase==DUEL && g.boss);
    step(CHAIN);
    step(SPELL);
    assert(!enabled(SPELL));
    step(BRACE);
    step(CHAIN);
    step(FIRE);
    if(g.phase==DUEL){
        step(BRACE);
        step(SPELL);
        step(FIRE);
    }
    assert(g.phase==WON);
}
int main(void){
    int rescues=0,late=0,duplicate=0;
    for(uint32_t seed=1;seed<=12;seed++){
        outward(seed,seed%2?STORM:TIDE);
        home(0);
        duplicate+=g.skill[g.team[0]]==g.skill[g.team[1]];
        win();
        step(AGAIN);
        assert(g.phase==CHART && g.seed==seed && !g.taken);
        outward(seed,STORM);
        home(1);
        if(g.phase==DUEL){rescues++;win();}
        else {late++;assert(g.time<3);}
    }
    assert(duplicate && rescues && late);
    outward(7,TIDE);
    home(0);
    for(int n=0;n<6 && g.phase==DUEL;n++)step(FIRE);
    assert(g.phase==LOST && g.sunk);
    step(NEW_SEED);
    assert(g.seed==8 && g.time==8);
}
