#include "filters.h"
#include "kernels.h"
#include <stdio.h>
#include <string.h>

int main(void) {
    uint32_t v[1030], result[1030], ref[1030];
    uint8_t bytes[1030];
    float in[1030], scaled[1030];
    for (unsigned i=0;i<1030;i++) {
        v[i]=0xf000001du*i+0x80000007u;
        bytes[i]=(uint8_t)(i*19+5);
        in[i]=(float)((int)i-401)*0.25f;
    }
    for (unsigned n=0;n<=1025;n++) {
        uint32_t sum=0,square=0,hash=0;
        uint8_t key=(uint8_t)n;
        memset(ref,0xaf,sizeof ref);
        memset(result,0xaf,sizeof result);
        for (unsigned i=0;i<n;i++) {
            uint32_t a=v[i+1], b=v[i+2];
            sum+=a*b;
            square+=(a-b)*(a-b);
            hash+=(a^2654435769u)*16777619u;
            ref[i+1]=a*31u+b;
        }
        rill_mix(result+1,v+1,v+2,31,n);
        if (memcmp(result,ref,sizeof ref)) return 1;
        if (rill_dot(v+1,v+2,n)!=sum) return 2;
        if (rill_distance(v+1,v+2,n)!=square) return 3;
        if (rill_checksum(v+1,n)!=hash) return 4;
        scaled[0]=scaled[n+1]=99;
        rill_scale(scaled+1,in+1,-0.5f,n);
        if (scaled[0]!=99 || scaled[n+1]!=99) return 5;
        for (unsigned i=1;i<=n;i++) if (scaled[i]!=in[i]*-0.5f) return 6;
        uint8_t *p=memchr(bytes+1,key,n);
        if (rill_find(bytes+1,key,n)!=(p?(uint64_t)(p-bytes-1):n)) return 7;
    }
    uint64_t a=0,b=1;
    for (unsigned i=0;i<=24;i++) {
        if (rill_fib(i)!=a) return 8;
        uint64_t next=a+b;
        a=b;
        b=next;
    }
    puts("ok");
    return 0;
}
