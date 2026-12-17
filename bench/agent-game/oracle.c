#define _POSIX_C_SOURCE 200809L
/* Compile separately from the timed benchmark. Check every live RillASM call
   against a scalar oracle and optionally dump the first six voyage traces. */
#include <assert.h>
#include <stdio.h>
#include "rules.h"

static unsigned calls[3];
static int trace;
static uint32_t checked_fare(const uint32_t *a, const uint32_t *b, const uint32_t *c, uint64_t n) {
    uint32_t result=rill_fare(a,b,c,n);
    assert(n==1 && *a>=2 && *a<=3 && *b<8 && (*c==1 || *c==2 || *c==4));
    assert(result==*a-((*b / *c) % 2));
    if(trace) printf("fare,%u,%u,%u,1,%u\n",*a,*b,*c,result);
    calls[0]++;
    return result;
}
static uint32_t checked_strike(const uint32_t *a, const uint32_t *b, const uint32_t *c, uint64_t n) {
    uint32_t result=rill_strike(a,b,c,n);
    int64_t loss=(int64_t)*b-*c;
    int64_t remain=(int64_t)*a-(loss>0?loss:0);
    assert(n==1 && result==(remain>0?remain:0));
    if(trace) printf("strike,%u,%u,%u,1,%u\n",*a,*b,*c,result);
    calls[1]++;
    return result;
}
static uint32_t checked_mend(const uint32_t *a, const uint32_t *b, uint32_t c, uint64_t n) {
    uint32_t result=rill_mend(a,b,c,n);
    uint64_t hp=(uint64_t)*a+*b;
    assert(n==1 && hp<=UINT32_MAX && result==(hp>=c?c:hp));
    if(trace) printf("mend,%u,%u,%u,1,%u\n",*a,*b,c,result);
    calls[2]++;
    return result;
}
#define rill_fare checked_fare
#define rill_strike checked_strike
#define rill_mend checked_mend
#define main timed
#include "replay.c"
#undef main

int main(int argc,char **argv) {
    for(int l=0;l<3;l++) for(int m=0;m<8;m++)
        assert(fare(l,m)==(l?3:2)-((m>>l)&1));
    for(unsigned i=0;i<10000;i++){
        trace=argc>1 && i<6;
        replay(i,i%3);
        if(trace) printf("seed,%u,story,%u,hash,%u\n",i,i%3,digest());
    }
    printf("fare %u strike %u mend %u\n",calls[0],calls[1],calls[2]);
    return 0;
}
