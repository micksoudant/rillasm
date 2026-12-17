#include "ssd.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    uint32_t a[4096] = {1, 2, 8}, b[4096] = {4, 2, 3};
    assert(rill_ssd(a, b, 0) == 0);
    assert(rill_ssd(a, b, 3) == 34);
    a[0]=UINT32_MAX; a[1]=65536; a[2]=65535; a[3]=512;
    b[0]=b[1]=b[2]=b[3]=0;
    assert(rill_ssd(a, b, 4) == 131074);
    uint64_t expected = 0;
    for (uint32_t i=0; i<4096; ++i) {
        a[i]=UINT32_MAX-i*3456789u; b[i]=i*1234567u;
        uint64_t d=a[i]>b[i] ? a[i]-b[i] : b[i]-a[i];
        expected += d*d;
        assert(rill_ssd(a, b, i+1) == (uint32_t) expected);
    }
    puts("small, wrapping and all lengths 0 to 4096 passed");
}
