#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

extern uint64_t rill_bill(const uint16_t*,const uint16_t*,uint16_t,uint64_t);
extern uint64_t rill_audit(const uint16_t*,uint64_t);
extern void rill_rebate(uint16_t*,const uint16_t*,uint16_t,uint64_t);
enum { N=65537 };
static uint16_t x[N],y[N],a[N],b[N],dst[N+2];

static uint64_t now(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
int main(int argc,char **argv){
    if(argc!=2) return 9;
    int stage=atoi(argv[1]);
    if(stage<1 || stage>4) return 9;
    int lens[]={0,1,2,3,7,8,15,16,17,31,32,33,255,4096,N};
    int thresholds[]={0,1,2,32767,32768,65534,65535};
    for(int i=0;i<N;i++){
        x[i]=i*513u+65535;
        y[i]=65535-i*37u;
    }
    for(int h=0;h<7;h++){
        uint16_t k=thresholds[h];
        x[1]=k; x[2]=0; x[3]=k+1;
        for(int l=0;l<15;l++){
            int n=lens[l];
            memcpy(a,x,sizeof x); memcpy(b,y,sizeof y);
            memset(dst,0x55,sizeof dst);
            uint64_t charge=0, audit=0;
            for(int i=0;i<n;i++){
                uint64_t q=x[i];
                if(stage==1 || q>k || (stage==2 && q==k))
                    charge+=q*y[i]+q*k;
                audit+=7*q;
            }
            if(rill_bill(a,b,k,n)!=charge) return 1;
            if(rill_audit(a,n)!=audit) return 2;
            rill_rebate(dst+1,a,k,n);
            if(memcmp(a,x,sizeof a)||memcmp(b,y,sizeof b)) return 3;
            if(dst[0]!=0x5555 || dst[n+1]!=0x5555) return 4;
            for(int i=0;i<n;i++){
                int d=(int)x[i]-k;
                if(stage>1 && d<0) d=0;
                if(stage==4) d=d>32767?65535:2*d;
                if(dst[i+1]!=(uint16_t)d) return 5;
            }
        }
    }
    uint64_t s=0,t=now();
    for(int i=0;i<1024;i++){
        uint16_t k=i*67;
        s+=rill_bill(a,b,k,4096);
        rill_rebate(dst+1,a,k,4096);
        s+=dst[1+i];
    }
    printf("%llu %llu\n",(unsigned long long)(now()-t),(unsigned long long)s);
}
