#include "api.h"
#include <stdio.h>
int main(void) {
    uint32_t x[129],y[129];
    uint8_t src[129],mapped[131];
    double samples[129];
    uint64_t data[129],old[129],dst[131];
    uint32_t expected=0;
    double sum=0;
    for (unsigned n=0;n<=129;n++) {
        if (n) {
            unsigned i=n-1;
            x[i]=(i+1)*2654435761u;
            y[i]=3*i+1;
            expected+=y[i]-5*x[i];
            samples[i]=(double)i-64;
            sum+=samples[i]*0.5;
            src[i]=(uint8_t)(2*i);
            old[i]=~(data[i]=((uint64_t)i<<53)+3*i);
        }
        if (rill_tax(y,x,n)!=expected || rill_mass(samples,0.5,n)!=sum) return 1;
        mapped[0]=mapped[n+1]=12;
        dst[0]=dst[n+1]=7;
        uint64_t tag=0x80000000000000ffULL;
        for (unsigned i=1;i<=n;i++) { mapped[i]=0; dst[i]=0; }
        rill_remap(14,src,mapped+1,174,n);
        rill_stamp(tag,data,old,dst+1,n);
        if (mapped[0]!=12 || mapped[n+1]!=12 || dst[0]!=7 || dst[n+1]!=7) return 2;
        for (unsigned i=0;i<n;i++) {
            int v=src[i];
            if (v<14) v=14;
            if (v>174) v=174;
            if (mapped[i+1]!=v || dst[i+1]!=(data[i]^tag)) return 3;
        }
    }
    puts("520");
}
