#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "voyage.h"

static unsigned replay(unsigned seed, int story){
    reset(seed);
    const char *script[]={
        "1111" "1311" "1" "11" "111" "2" "112" "111" "3242324",
        "1111" "1311" "2" "11" "111" "2" "112" "111" "3211411",
        "1111" "1111" "1" "11" "111" "2" "112" "111" "1"
    };
    for(const char *p=script[story]; *p; ++p) {
        if(!act(*p-'0')) abort();
    }
    if(g.screen!=END || g.result!=(story==2?SUNK:HOME)) abort();
    return g.hp+g.spent*19+g.mask*257+g.result;
}

int main(void){
    unsigned n=900000;
    unsigned checksum=0;
    struct timespec start,stop;
    clock_gettime(CLOCK_MONOTONIC,&start);
    for(unsigned i=0;i<n;++i)checksum+=replay(i,i%3);
    clock_gettime(CLOCK_MONOTONIC,&stop);
    printf("%u %.3f\n",checksum,((stop.tv_sec-start.tv_sec)*1e9+stop.tv_nsec-start.tv_nsec)/n);
}
