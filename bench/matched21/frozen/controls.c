#include <stdint.h>
uint64_t rill_bill(const uint16_t *q,const uint16_t *p,uint16_t k,uint64_t n){
    uint64_t s=0;
    for(uint64_t i=0;i<n;i++) if(STAGE==1 || ((BAD==2 || STAGE>=3)?q[i]>k:q[i]>=k))
        s+=q[i]*(BAD==1?(uint16_t)(p[i]+k):((uint64_t)p[i]+k));
    return s;
}
uint64_t rill_audit(const uint16_t *x,uint64_t n){
    uint64_t s=0;
    while(n) s+=(BAD==3?8:7)*x[--n];
    return s;
}
void rill_rebate(uint16_t *o,const uint16_t *x,uint16_t k,uint64_t n){
    for(uint64_t i=0;i<n;i++) {
        int d=x[i]-k;
        if(STAGE>1 && BAD!=4 && d<0) d=0;
        if(STAGE==4) d=BAD!=6 && d>32767?65535:d*2;
        o[i]=d;
    }
    if(BAD==5) o[n]=0;
}
