#include "api.h"
#include <assert.h>

int main(void) {
    uint8_t x[257], inv[258], bright[258];
    uint16_t row[257];
    uint32_t a[257], b[257], mask[258], clip[258];
    for (unsigned i=0; i<257; ++i) {
        x[i]=i;
        row[i]=i*257u;
        a[i]=i*2654435761u;
        b[i]=~a[i];
    }
    a[1]=UINT32_MAX;
    for (unsigned n=0; n<=257; ++n) {
        uint32_t k=n*123456789u, lo=k>>1, hi=lo|0x80000000u;
        uint16_t cut=n*257u;
        uint32_t product=0;
        uint64_t above=0;
        inv[n]=bright[n]=mask[n]=clip[n]=42;
        rill_main(x,inv,n);
        rill_bright(n,x,bright,n);
        rill_mask(mask,a,k,n);
        rill_range(clip,a,lo,hi,n);
        for (unsigned i=0; i<n; ++i) {
            assert(inv[i]==255-x[i]);
            assert(bright[i]==(uint8_t)(x[i]+n));
            assert(mask[i]==(a[i]&k));
            assert(clip[i]==(a[i]<lo?lo:a[i]>hi?hi:a[i]));
            product+=a[i]*b[i];
            above+=row[i]>cut;
        }
        assert(inv[n]==42 && bright[n]==42 && mask[n]==42 && clip[n]==42);
        assert(rill_product(a,b,n)==product);
        assert(rill_above(row,cut,n)==above);
    }
}
