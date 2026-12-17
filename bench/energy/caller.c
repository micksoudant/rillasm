#define _POSIX_C_SOURCE 200809L
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

typedef uint64_t energy(const uint8_t *,uint64_t);
#include "variants.h"
enum { large=(8<<20)+37 };
static uint8_t data[large+1];
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return t.tv_sec*1000000000ull+t.tv_nsec;
}

int main(void) {
    unsigned sizes[]={0,1,3,4,7,8,15,16,31,32,63,64,257,4096,65536,large};
    unsigned count=sizeof variants/sizeof *variants;
    for (unsigned pattern=0;pattern<2;pattern++) {
        uint64_t expected=0;
        for (unsigned n=0;n<=large;n++) {
            if (n) {
                unsigned v=pattern ? ((73*n+1)&255) : 255;
                data[n]=v;
                expected+=(uint64_t)v*v;
            }
            if (n<=513 || (n>=65520 && n<=65552) || n==66052 ||
                    n==131072 || n==262145 || n==large)
                for (unsigned j=0;j<count;j++)
                    if (variants[j](data+1,n)!=expected) abort();
        }
    }
    for (unsigned i=0;i<sizeof sizes/sizeof *sizes;i++) {
        unsigned n=sizes[i], reps=(1u<<24)/(n<8 ? 8 : n);
        uint64_t expected=0;
        for (unsigned k=1;k<=n;k++) expected+=(uint64_t)data[k]*data[k];
        for (unsigned round=0;round<=count*3;round++)
            for (unsigned k=0;k<count;k++) {
                unsigned j=(round+k)%count;
                uint64_t sum=0,start=now();
                for (unsigned r=0;r<reps;r++) sum+=variants[j](data+1,n);
                uint64_t ns=now()-start;
                if (sum!=expected*reps) abort();
                if (round) printf("%u %u %u %llu\n",n,j,reps,(unsigned long long)ns);
            }
    }
}
