#define _POSIX_C_SOURCE 200809L
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>

typedef uint64_t counter(const uint8_t *,uint64_t);
extern counter compare, minimum, shifted;
static counter *const variants[] = {compare, minimum, shifted};
static uint8_t data[65537];
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return t.tv_sec*1000000000ull+t.tv_nsec;
}

int main(void) {
    for (unsigned i=0;i<sizeof data;i++) data[i]=i*73+17;
    unsigned expected=0;
    for (unsigned n=0;n<=65536;n++) {
        if (n) expected+=data[n]>127;
        if (n>513 && n!=4096 && n!=65536) continue;
        for (unsigned j=0;j<3;j++)
            if (variants[j](data+1,n)!=expected) abort();
        if (n!=15 && n!=16 && n!=31 && n!=257 && n!=4096 && n!=65536) continue;
        unsigned reps=(1u<<25)/n;
        for (unsigned i=0;i<16;i++)
            for (unsigned k=0;k<3;k++) {
                unsigned j=(i+k)%3;
                uint64_t sum=0,start=now();
                for (unsigned r=0;r<reps;r++) sum+=variants[j](data+1,n);
                uint64_t ns=now()-start;
                if (sum!=(uint64_t)expected*reps) abort();
                if (i) printf("%u %u %u %llu\n",n,j,reps,(unsigned long long)ns);
            }
    }
}
