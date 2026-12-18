#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <time.h>
uint64_t before(const uint8_t*,uint64_t),after(const uint8_t*,uint64_t);
typedef uint64_t (*Fn)(const uint8_t*,uint64_t);
static uint8_t data[65537];
static uint64_t ns(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return 1000000000ull*t.tv_sec+t.tv_nsec;
}
int main(void){
    for(int i=0;i<65537;i++)data[i]=(73*i+3)&255;
    int lengths[]={1,15,16,17,64,65536};
    Fn f[]={before,after};
    for(int i=0;i<6;i++){
        int n=lengths[i],reps=n<65?300000:128;
        uint64_t expected=0;
        for(int j=1;j<=n;j++){
            int d=(int)data[j]-37;
            expected+=d<0?-d:d;
        }
        for(int pair=0;pair<12;pair++)for(int k=0;k<2;k++){
            int which=k^(pair&1);
            Fn call=f[which];
            if(call(data+1,n)!=expected)return 1;
            uint64_t start=ns(),sum=0;
            for(int j=0;j<reps;j++)sum+=call(data+1,n);
            uint64_t elapsed=ns()-start;
            if(sum!=expected*reps)return 2;
            printf("%d %d %d %.4f\n",n,pair,which,(double)elapsed/reps);
        }
    }
}
