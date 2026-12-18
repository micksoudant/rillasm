#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <time.h>
uint64_t cost(uint16_t,uint16_t),energy(uint16_t*,int),lookup(int),range2(int*,int);
int gain(uint16_t,uint16_t),carry(uint8_t,uint8_t),rolled(uint8_t,uint8_t),jumps(uint16_t*,int);
int flag(uint32_t),below(int,uint32_t);
uint64_t field(uint8_t);
void add(int,uint32_t,uint32_t),clear(void);

int main(void){
    struct timespec a,b;
    uint64_t sum=0;
    uint16_t x[1000];
    int y[1000];
    for(int i=0;i<1000;i++){
        x[i]=i*1171;
        y[i]=i*456781u-12345;
    }
    clock_gettime(CLOCK_MONOTONIC,&a);
#if defined(PRODUCT)
    for(int i=0;i<500000;i++){
        sum+=cost(i,i+1)+gain(i,i+1)+carry(i,i+1)+rolled(i,i+1);
    }
#elif defined(ENERGY)
    for(int i=0;i<4000;i++)sum+=energy(x,1000)+jumps(x,1000);
#elif defined(QUEUE)
    for(int i=0;i<40000;i++){
        clear();
        for(int j=0;j<16;j++){
            add(j%8,i,i+j);
            sum+=lookup((j+2)%8);
        }
    }
#elif defined(FLAGS)
    for(int i=0;i<500000;i++)sum+=flag(i)+below(i-12345,2u*i)+field(i);
#elif defined(SPAN)
    for(int i=0;i<8000;i++)sum+=range2(y,1000);
#endif
    clock_gettime(CLOCK_MONOTONIC,&b);
    printf("%llu %ld\n",(unsigned long long)sum,(b.tv_sec-a.tv_sec)*1000000000L+b.tv_nsec-a.tv_nsec);
}
