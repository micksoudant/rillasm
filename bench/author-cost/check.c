#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <assert.h>

extern uint64_t toll(uint16_t *, int32_t, uint16_t);
static uint16_t p[4096], copy[4096];

static uint64_t slow(int n, int k) {
    uint64_t sum = 0;
    for(int i=0; i<n; i++) {
        int64_t d = (int64_t)copy[i] + 1 - k;
        if(d>0) sum += d*d;
    }
    return sum;
}

static uint64_t ns(void) {
    struct timespec t;
    assert(clock_gettime(CLOCK_MONOTONIC, &t)==0);
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

int main(void) {
    uint32_t r=17437;
    const int k[]={0,1,126,127,128,32768,65534,65535};
    const int n[]={0,1,2,7,8,15,16,17,31,32,33,255,256,257,4095,4096};
    for(int pattern=0;pattern<3;pattern++) {
        for(int i=0;i<4096;i++) {
            r=r*1664525u+1013904223u;
            p[i]=pattern==0 ? 65535 : pattern==1 ? k[i%8] : r>>16;
        }
        memcpy(copy,p,sizeof(p));
        for(int j=0;j<8;j++) for(int l=0;l<16;l++) {
            if(toll(p,n[l],k[j])!=slow(n[l],k[j]) || memcmp(copy,p,sizeof(p))) return 1;
        }
    }
    uint64_t expected=0, sum=0;
    for(int i=0;i<8;i++) expected+=slow(4096,k[i]);
    uint64_t t=ns();
    for(int i=0;i<2048;i++) sum+=toll(p,4096,k[i%8]);
    t=ns()-t;
    if(sum!=expected*256 || memcmp(copy,p,sizeof(p))) return 2;
    printf("%llu\n",(unsigned long long)t);
}
