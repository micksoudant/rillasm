#include <stdint.h>
static uint64_t distance(uint16_t x, uint16_t y){
    if(BAD==3) return (uint16_t)(x-y);
    return x>y?x-y:y-x;
}
uint64_t rill_drift(const uint16_t *x,const uint16_t *y,uint16_t k,uint64_t n){
    uint64_t s=0;
    for(uint64_t i=0;i<n;i++){
        uint64_t d=distance(x[i],y[i]);
        if(BAD==1?d>=k:d>k) s+=BAD==2?(uint16_t)(d*d):d*d;
    }
    return s;
}
void rill_flag(uint16_t *o,const uint16_t *x,const uint16_t *y,uint16_t k,uint64_t n){
    for(uint64_t i=0;i<n;i++){
        uint64_t d=distance(x[i],y[i]);
        o[i]=(BAD==4?d<k:d<=k)?65535:0;
    }
    if(BAD==5) o[n]=0;
}
