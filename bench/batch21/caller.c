#include <stdint.h>
#include <stdlib.h>
extern uint64_t rill_rise(const uint16_t*,uint64_t);
int main(int argc,char **argv){
    uint16_t x[35]={0,1,65535,42,32768,9};
    x[34]=65534;
    if(argc!=2) return 2;
    uint64_t total=0;
    for(int n=0;n<=35;n++){
        if(rill_rise(x,n)!=total) return 1;
        if(n<35) total+=(uint64_t)x[n]*atoi(argv[1]);
    }
    return 0;
}
