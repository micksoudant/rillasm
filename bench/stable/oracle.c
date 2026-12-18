#include <stdint.h>
#include <assert.h>
#include "api.h"

// Pin the public ABI even if the generator changes header and object together.
uint64_t rill_weighted(const uint16_t *, uint16_t, const uint16_t *, uint64_t);
void rill_wrap(uint8_t, uint8_t *, const uint8_t *, uint64_t);

int main(void) {
    uint16_t src[129], weight[129];
    uint8_t data[129], dst[130];
    for (unsigned i=0; i<129; ++i) {
        src[i] = i%2 ? 65535 : (i*32413u);
        weight[i] = 65535-i;
        data[i] = i*191;
    }
    const uint16_t floors[] = {0, 257, 32768, 65535};
    for (unsigned n=0; n<=129; ++n) {
        for (unsigned j=0; j<4; ++j) {
            uint16_t k = floors[j];
            uint64_t s=0;
            for (unsigned i=0; i<n; ++i)
                if (src[i]>k) s+=(uint64_t)(src[i]-k)*weight[i];
            assert(rill_weighted(src,k,weight,n)==s);
            dst[n]=19;
            rill_wrap((uint8_t)k,dst,data,n);
            for (unsigned i=0; i<n; ++i) assert(dst[i]==(uint8_t)(3*data[i]+k));
            assert(dst[n]==19);
        }
    }
}
