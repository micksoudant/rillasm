#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef void sail(const uint32_t*,const uint32_t*,uint32_t,uint32_t*,uint64_t);
typedef void damage(const uint32_t*,const uint32_t*,uint32_t*,uint64_t);
extern sail alpha_sail, flags_sail, new_sail;
extern damage alpha_damage, flags_damage, new_damage;
static sail *const sails[]={alpha_sail, flags_sail, new_sail};
static damage *const damages[]={alpha_damage, flags_damage, new_damage};
struct sample { uint32_t a[3], b[3], mask, expected[3]; };
#include "trace.h"

static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return t.tv_sec*1000000000ull+t.tv_nsec;
}

enum { N=65536 };
static uint32_t x[N], y[N], out[N+1];
static void synthetic(int route, unsigned n, unsigned impl) {
    unsigned reps=(1u<<22)/(n<16?16:n);
    out[n]=17;
    uint64_t t=now();
    if (route) {
        for (unsigned r=0;r<reps;r++) sails[impl](x,y,7,out,n);
    } else {
        for (unsigned r=0;r<reps;r++) damages[impl](x,y,out,n);
    }
    t=now()-t;
    for (unsigned i=0;i<n;i++) {
        uint32_t expected=route?x[i]-!!(y[i]&7):x[i]>y[i]?x[i]-y[i]:0;
        assert(out[i]==expected);
    }
    assert(out[n]==17);
    printf("%u %u %u %u %llu\n",route,n,impl,reps,(unsigned long long)t);
}

#define LENGTH(a) (sizeof(a)/sizeof((a)[0]))
static void replay(int route, unsigned impl) {
    const struct sample *rows=route?travel:hits;
    unsigned count=route?LENGTH(travel):LENGTH(hits), n=route?3:2;
    unsigned reps=(1u<<18)/count+1;
    // Keep distinct results so every recorded row is checked after timing.
    uint32_t (*results)[3]=calloc(count,sizeof(*results));
    assert(results);
    uint64_t t=now();
    if (route) {
        for (unsigned r=0;r<reps;r++)
            for (unsigned i=0;i<count;i++)
                sails[impl](rows[i].a,rows[i].b,rows[i].mask,results[i],3);
    } else {
        for (unsigned r=0;r<reps;r++)
            for (unsigned i=0;i<count;i++)
                damages[impl](rows[i].a,rows[i].b,results[i],2);
    }
    t=now()-t;
    for (unsigned i=0;i<count;i++)
        for (unsigned j=0;j<n;j++)
            assert(results[i][j]==rows[i].expected[j]);
    free(results);
    printf("%u 0 %u %u %llu\n",route,impl,count*reps,(unsigned long long)t);
}

int main(int argc,char **argv) {
    static const unsigned sizes[]={0,1,2,3,4,7,32,257,4096,N};
    for (unsigned i=0;i<N;i++) {
        x[i]=i*2654435761u;
        y[i]=~x[i];
    }
    for (int route=0;route<2;route++)
        for (unsigned k=0;k<LENGTH(sizes);k++)
            for (unsigned round=0;round<=12;round++)
                for (unsigned j=0;j<3;j++) {
                    unsigned impl=(round+(argc==1?j:2-j))%3;
                    if (sizes[k]) synthetic(route,sizes[k],impl);
                    else replay(route,impl);
                }
}
