#define _POSIX_C_SOURCE 200809L
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include "api.h"
enum { N=(1<<20)+3 };
static uint32_t x[N],y[N],out[N];
static uint16_t src[N],dst[N];
static volatile uint32_t sink;

static uint64_t now(void){
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return t.tv_sec*1000000000ULL+t.tv_nsec;
}
int main(void){
    for(unsigned i=0;i<N;i++){
        x[i]=i*2654435761u+83;
        y[i]=i*2246822519u+13;
        src[i]=(uint16_t)x[i];
    }
    const unsigned sizes[]={0,1,7,8,15,16,31,32,33,255,4096,N};
    for(size_t j=0;j<sizeof sizes/sizeof *sizes;j++){
        unsigned n=sizes[j],sum=0;
        rill_clip(out,x,0x80000007u,n);
        rill_gain(src,dst,257,17,n);
        for(unsigned i=0;i<n;++i){
            sum+=x[i]*y[i];
            assert(out[i]==(x[i]>0x80000007u?0x80000007u:x[i]));
            assert(dst[i]==(uint16_t)(src[i]*257+17));
        }
        assert(sum==rill_dot(x,y,n));
        if(n<4096) continue;
        unsigned reps=(1u<<24)/n;
        for(int batch=-1;batch<7;++batch){
            uint32_t check=0;
            uint64_t start=now();
            for(unsigned i=0;i<reps;++i) check+=rill_dot(x,y,n);
            uint64_t d=now()-start;
            sink=check;
            assert(check==sum*reps);
            start=now();
            for(unsigned i=0;i<reps;++i) rill_clip(out,x,0x80000007u,n);
            uint64_t c=now()-start;
            start=now();
            for(unsigned i=0;i<reps;++i) rill_gain(src,dst,257,17,n);
            uint64_t g=now()-start;
            for(unsigned i=0;i<n;++i){
                assert(out[i]==(x[i]>0x80000007u?0x80000007u:x[i]));
                assert(dst[i]==(uint16_t)(src[i]*257+17));
            }
            if(batch>=0) printf("%u %u %lu %lu %lu\n",n,reps,d,c,g);
        }
    }
}
