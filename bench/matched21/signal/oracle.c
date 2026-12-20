#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
uint64_t rill_drift(const uint16_t *,const uint16_t *,uint16_t,uint64_t);
void rill_flag(uint16_t *,const uint16_t *,const uint16_t *,uint16_t,uint64_t);

enum { N=65537 };
static uint16_t x[N],y[N],a[N],b[N],dst[N+2];

static uint64_t now(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}

int main(void){
    int lengths[]={0,1,2,7,8,15,16,17,31,32,33,255,4096,N};
    int limits[]={0,1,2,255,256,32767,32768,65534,65535};
    for(int i=0;i<N;i++){
        x[i]=i*513u;
        y[i]=65535-i*37u;
    }
    for(int h=0;h<9;h++){
        uint16_t k=limits[h];
        x[1]=65535; y[1]=0;
        x[2]=k; y[2]=0;
        x[3]=0; y[3]=k;
        x[4]=0; y[4]=0;
        for(int l=0;l<14;l++){
            int n=lengths[l];
            memcpy(a,x,sizeof x); memcpy(b,y,sizeof y);
            memset(dst,0x55,sizeof dst);
            uint64_t expected=0;
            rill_flag(dst+1,a,b,k,n);
            if(dst[0]!=0x5555 || dst[n+1]!=0x5555) return 1;
            for(int i=0;i<n;i++){
                int64_t d=(int64_t)x[i]-y[i];
                int inside=d>=-(int64_t)k && d<=k;
                if(!inside) expected+=d*d;
                if(dst[i+1]!=(inside?65535:0)) return 2;
            }
            if(rill_drift(a,b,k,n)!=expected) return 3;
            if(memcmp(a,x,sizeof a)||memcmp(b,y,sizeof b)) return 4;
        }
    }
    uint64_t s=0,t=now();
    for(int i=0;i<1024;i++){
        uint16_t k=i*67;
        s+=rill_drift(a,b,k,4096);
        rill_flag(dst+1,a,b,k,4096);
        s+=dst[1+i];
    }
    printf("%llu %llu\n",(unsigned long long)(now()-t),(unsigned long long)s);
}
