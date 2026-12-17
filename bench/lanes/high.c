#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
typedef uint64_t word;
typedef word (*operation)(word,word);
word rill_x(word,word), split_x(word,word), x(word,word);
static uint64_t now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC_RAW,&ts);
    return ts.tv_sec * 1000000000ULL + ts.tv_nsec;
}
int main(void) {
    operation f[]={split_x,rill_x,x};
    const int n=8000000;
    for(int round=0;round<=15;round++) {
        word ref=0;
        double samples[3];
        for(int i=0;i<3;i++) {
            int k=(i+round)%3;
            word v=1;
            uint64_t start=now();
            for(unsigned j=0;j<n;j++)
                v=f[k](v+0x9e3779b97f4a7c15ULL,0xd1b54a32d192ed03ULL+j);
            samples[k]=(now()-start)/(double)n;
            if(i && v!=ref) abort();
            ref=v;
        }
        if(round) printf("%.6f %.6f %.6f\n",samples[0],samples[1],samples[2]);
    }
}
