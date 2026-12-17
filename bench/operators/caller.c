/* Each expression has a map and a wrapping sum with the same input order. */
#include "api.h"
#include <stdio.h>
#include <stdlib.h>

enum { N=/*N*/, K=/*K*/, L=/*L*/ };
typedef void Map(uint32_t *,const uint32_t *,uint32_t,const uint32_t *,uint64_t);
typedef uint32_t Sum(const uint32_t *,uint32_t,const uint32_t *,uint64_t);
static const struct { Map *map; Sum *sum; } functions[] = {
/*TABLE*/
};

static void read_words(uint32_t *p, size_t count) {
    if (fread(p,sizeof(*p),count,stdin)!=count) exit(2);
}

int main(void) {
    uint32_t a[N+1], b[N+1], buf[N+2], *x=a+1, *y=b+1, *o=buf+1;
    uint32_t ks[K], lengths[L], expected[N], sums[L];
    unsigned calls=0;
    read_words(x,N); read_words(y,N); read_words(ks,K); read_words(lengths,L);
    for (size_t i=0;i<sizeof functions/sizeof *functions;++i) {
        for (size_t j=0;j<K;++j) {
            uint32_t k=ks[j];
            read_words(expected,N); read_words(sums,L);
            for (size_t h=0;h<L;++h) {
                uint32_t n=lengths[h];
                if (n>N) return 2;
                for (uint32_t q=0;q<n;++q) o[q]=~expected[q];
                o[-1]=o[n]=0x1234abcd;
                functions[i].map(o,y,k,x,n);
                uint32_t actual=functions[i].sum(y,k,x,n);
                if (actual!=sums[h] || o[-1]!=0x1234abcd || o[n]!=0x1234abcd) {
                    fprintf(stderr,"sum or guard mismatch at %zu k=%u n=%u\n",i,k,n);
                    return 1;
                }
                for (uint32_t q=0;q<n;++q) if (o[q]!=expected[q]) {
                    fprintf(stderr,"map mismatch at %zu k=%u n=%u lane=%u\n",i,k,n,q);
                    return 1;
                }
                calls+=2;
            }
        }
    }
    if (getchar()!=EOF || ferror(stdin)) return 2;
    printf("%u\n",calls);
    return 0;
}
