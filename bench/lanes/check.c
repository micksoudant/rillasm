#include "api.h"
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    uint32_t buf[262], buf2[262], dst[262];
    uint32_t *a=buf+1, *b=buf2+1, *o=dst+1;
    const uint32_t edge[]={0,1,7,31,32,33,63,64,0x7fffffffu,0x80000000u,0xfffffffeu,0xffffffffu};
    for (unsigned i=0;i<260;i++) {
        a[i]=i<12?edge[i]:2654435761u*i;
        b[i]=edge[(i+7)%12];
    }
    unsigned runs=0;
    for (unsigned n=0;n<=257;n++) for(unsigned j=0;j<12;j++){
        uint32_t k=edge[j], sum=0;
        o[-1]=o[n]=0x12345678;
        for(unsigned i=0;i<n;i++) sum+=a[i]>k;
        if(rill_hits(a,k,n)!=sum) abort();
        #define VERIFY(call,expr) do { \
            for(unsigned i=0;i<n;i++) o[i]=~(expr); \
            call; \
            for(unsigned i=0;i<n;i++) if(o[i]!=(expr)) abort(); \
            if(o[-1]!=0x12345678 || o[n]!=0x12345678) abort(); \
        } while(0)
        VERIFY(rill_rot(o,a,n), (a[i]<<7)|(a[i]>>25));
        VERIFY(rill_maximum(o,a,b,n), a[i]>b[i]?a[i]:b[i]);
        VERIFY(rill_mixbits(o,a,n), (a[i]^(a[i]>>16))*7u);
        VERIFY(rill_choose(o,a,b,k,n), a[i]<=k?b[i]:a[i]>>(k&31));
        VERIFY(rill_vary(o,a,b,n), a[i]<<(b[i]&31));
        runs+=6;
    }
    printf("%u correct calls\n",runs);
    return 0;
}
